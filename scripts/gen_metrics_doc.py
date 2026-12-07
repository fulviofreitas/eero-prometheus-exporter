#!/usr/bin/env python3
"""Render ``docs/src/content/docs/reference/metrics.md`` from the metrics registry.

Every entry in the generated page comes from the registry
(:func:`eero_exporter.metrics.describe_metrics`: name, type, labels, tier,
family, source path, evidence level) plus the HELP text that the metric
objects themselves carry, so the page can't drift from the code:
``tests/test_metrics_doc.py`` asserts that the committed page equals this
script's output.

Usage::

    uv run python scripts/gen_metrics_doc.py            # rewrite the Starlight page
    uv run python scripts/gen_metrics_doc.py --stdout   # print instead
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import fields, replace
from pathlib import Path

from prometheus_client import CollectorRegistry

from eero_exporter import metrics as m
from eero_exporter.config import ExporterConfig
from eero_exporter.metrics import MetricProvenance

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "docs" / "src" / "content" / "docs" / "reference" / "metrics.md"

# ---------------------------------------------------------------------------
# Presentation metadata. Everything that is *data* (names, labels, tiers,
# sources, HELP text) comes from the registry; this block only holds prose,
# ordering, and the unit table.
# The generator refuses to run if a family, tier or removed metric is missing
# from these maps, so adding one to metrics.py forces a docs update.
# ---------------------------------------------------------------------------

#: Display order and titles for the per-resource sections.
FAMILY_TITLES: dict[str, str] = {
    "exporter": "Exporter self-observability",
    "account": "Account",
    "network": "Network identity, health, and speed test",
    "network_features": "Network settings and feature flags",
    "network_capabilities": "Network capabilities",
    "guest": "Guest network",
    "eeros": "Eeros",
    "radio": "Eero radios (per band)",
    "ethernet": "Ethernet ports",
    "devices": "Client devices",
    "profiles": "Profiles",
    "data_usage": "Data usage",
    "insights": "Insights (eero Secure)",
    "wan_burst": "WAN throughput sampling (opt-in)",
    "port_forwards": "Port forwards",
    "reservations": "DHCP reservations",
    "blacklist": "Blocked devices",
    "entitlements": "Entitlements and subscription",
    "security": "Wireless security",
    "permissions": "Account permissions",
    "members": "Network members",
    "notifications": "Notification settings",
    "dns_policy": "DNS policy (eero Secure)",
    "subnets": "Subnets",
    "profile_insights": "Profile insights",
    "rf": "RF channel utilization",
    "per_profile": "Per-profile reads",
    "per_device": "Per-device reads",
    "device_insights": "Device insights",
    "per_eero": "Per-eero reads",
    "unverified": "Unverified-shape families",
}

#: Tier -> (enabling flag, default, cost note). Costs are GETs per network per
#: collection cycle as measured by ``tests/test_collector_readonly.py`` and
#: the ``EeroCollector.collect()`` docstring for the probed network
#: (4 eeros, 137 devices, 10 profiles).
TIER_TABLE: dict[str, tuple[str, str, str]] = {
    "core": (
        "Per-family `--include-*` flags",
        "on",
        "About 16 GETs: account and networks (2), network envelope, eeros, devices, profiles, "
        "data usage (one per period plus one breakdown), insights (3), port forwards, "
        "reservations, and blocked devices.",
    ),
    "extended": (
        "`--include-extended`",
        "on",
        "+12 GETs, fixed cost: entitlements, WPA3 per band, fast transition, permissions, "
        "members, notification settings, unread flag, DNS content filter, subnets, and "
        "profile insights (3).",
    ),
    "rf": (
        "`--include-rf`",
        "on",
        "+1 GET: one unparameterized channel-utilization call that covers every eero and band.",
    ),
    "per_profile": (
        "`--include-per-profile`",
        "off",
        "+1 GET per profile (DNS policy applications; needs eero Secure).",
    ),
    "per_device": (
        "`--include-per-device`",
        "off",
        "+3 GETs (list-level device insights, one per insight type). High series cardinality "
        "on large networks.",
    ),
    "per_eero": (
        "`--include-per-eero`",
        "off",
        "+3 GETs per eero: nightlight (Beacon only), connections, and OUI check.",
    ),
    "unverified": (
        "`--include-unverified`",
        "off",
        "+12 GETs for families whose payload was empty or absent on the probed network. The "
        "parsers are defensive and log the keys they see at DEBUG level.",
    ),
}

#: Metric-name suffix -> unit, checked in order (first match wins). The names
#: follow the Prometheus naming conventions; each suffix was checked against
#: the HELP text of every metric that carries it. Names without a matching
#: suffix have no physical unit and fall through to :func:`unit_for`'s
#: "none" cases.
UNIT_SUFFIXES: tuple[tuple[str, str], ...] = (
    ("_timestamp_seconds", "seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)"),
    ("_seconds", "seconds"),
    ("_bytes", "bytes"),
    ("_mbps", "megabits per second"),
    ("_dbm", "dBm (decibel-milliwatts)"),
    ("_percent", "percent"),
    ("_mhz", "megahertz"),
    ("_minutes", "minutes"),
    ("_ppm", "parts per million"),
    ("_bars", "bars (0 to 5)"),
    ("_packets", "packets"),
    ("_drops", "dropped packets"),
    ("_retries", "transmit retries"),
    ("_count", "none (a count)"),
)

#: Matches the state legend that boolean gauges put in their HELP text, such
#: as ``(1=yes, 0=no)`` or ``(1=supported)``.
_STATE_LEGEND = re.compile(r"\(1=([^,()]+?)(?:, 0=([^()]+?))?\)")

#: ``eero_exporter_api_requests_total{status}`` -- the closed vocabulary from
#: :data:`eero_exporter.metrics.API_STATUS_VALUES` with its meaning.
STATUS_MEANINGS: dict[str, str] = {
    "success": "The request completed and the exporter parsed its payload.",
    "error": "A generic API error that no more specific status covers, for example a blocked "
    "client version or an unrecognized domain error.",
    "auth": "HTTP 401 that the SDK couldn't refresh. The exporter aborts the collection cycle, "
    "`eero_up` drops to 0, and the SDK deletes the session file. Run `eero-exporter login` "
    "again.",
    "not_found": "HTTP 404: the resource or feature doesn't exist on this network. This is an "
    "expected state, not an error (for example `multistaticip` on most networks).",
    "access_denied": "HTTP 403: the account role lacks the permission "
    "(see `eero_network_permission`).",
    "premium_required": "The endpoint needs an eero Plus or Secure subscription. This is an "
    "expected state.",
    "feature_unavailable": "The eero is offline, or the feature doesn't exist on this hardware "
    "(for example nightlight on an eero that isn't a Beacon). This is an expected state.",
    "rate_limited": "HTTP 429 or `error.rate.limit`. Increase `--interval` or disable optional "
    "tiers.",
    "validation": "The SDK rejected an argument before sending it, or the API returned a 400 "
    "form error. This usually means a malformed identifier. Report it as a bug.",
    "transport": "DNS failure, connection error, or timeout. This is transient; the bounded "
    "`--get-retries` setting applies.",
}

#: Removed metric -> (replacement or "", reason).
REMOVED_METRICS: dict[str, tuple[str, str]] = {
    "eero_eero_memory_usage_percent": ("", "No such field on the eero resource."),
    "eero_eero_temperature_celsius": ("", "No such field on the eero resource."),
    "eero_eero_backup_connection": ("", "No such field on the eero resource."),
    "eero_device_prioritized": ("", "The API has no `prioritized` field."),
    "eero_device_signal_strength_avg_dbm": (
        "",
        "`connectivity.signal_avg` is null on every device.",
    ),
    "eero_device_rx_bandwidth_mhz": ("", "No such field on the device resource."),
    "eero_device_tx_bandwidth_mhz": ("", "No such field on the device resource."),
    "eero_device_adblock_enabled": (
        "eero_network_ad_block_enabled",
        "Ad blocking is a network-level setting; no per-device field exists.",
    ),
    "eero_sqm_upload_bandwidth_mbps": (
        "eero_network_sqm_enabled",
        "SQM is a single boolean in the API.",
    ),
    "eero_sqm_download_bandwidth_mbps": (
        "eero_network_sqm_enabled",
        "SQM is a single boolean in the API.",
    ),
    "eero_guest_network_access_duration_enabled": (
        "",
        "The guest network object has only `enabled`, `name` and `password`.",
    ),
    "eero_network_auto_update_enabled": (
        "eero_network_update_available",
        "No `auto_update` field; the updates object carries `has_update`.",
    ),
    "eero_security_threats_blocked_total": (
        "eero_insights_blocked_total",
        "Never populated; insights cover blocked threats by category.",
    ),
    "eero_security_scans_blocked_total": (
        "eero_insights_blocked_total",
        "Never populated; insights cover blocked threats by category.",
    ),
    "eero_ethernet_port_power_saving": (
        "",
        "Never populated by the 3.x parser and dropped with the Ethernet family rewrite.",
    ),
    "eero_exporter_scrape_success": (
        "eero_up",
        "Deprecated since 3.x; `eero_up` and `eero_exporter_scrape_errors_total` cover it.",
    ),
    "eero_network_download_bytes_total": (
        "eero_network_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_network_upload_bytes_total": (
        "eero_network_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_device_download_bytes_total": (
        "eero_device_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_device_upload_bytes_total": (
        "eero_device_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_eero_rx_bytes_total": (
        "eero_eero_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_eero_tx_bytes_total": (
        "eero_eero_data_usage_bytes",
        "Transfer statistics are inaccessible (403/404); use the data-usage family.",
    ),
    "eero_diagnostics_internet_latency_ms": (
        "",
        "`get_diagnostics` returns `{status}` only; results need a write-triggered run.",
    ),
    "eero_diagnostics_dns_latency_ms": (
        "",
        "`get_diagnostics` returns `{status}` only; results need a write-triggered run.",
    ),
    "eero_diagnostics_gateway_latency_ms": (
        "",
        "`get_diagnostics` returns `{status}` only; results need a write-triggered run.",
    ),
    "eero_diagnostics_last_run_timestamp_seconds": (
        "",
        "`get_diagnostics` returns `{status}` only; results need a write-triggered run.",
    ),
    "eero_thread_device_count": (
        "eero_network_thread_enabled",
        "`get_thread` carries no device count (mostly key material).",
    ),
    "eero_thread_border_router": (
        "eero_network_thread_enabled",
        "`get_thread` carries no border-router field.",
    ),
    "eero_eero_nightlight_ambient_enabled": (
        "",
        "`ambient_light_enabled` is a pre-v8 key that no longer exists.",
    ),
    "eero_backup_enabled": (
        "eero_network_backup_internet_enabled",
        "The backup endpoints were removed from the SDK and never returned data.",
    ),
    "eero_backup_active": (
        "",
        "The backup endpoints were removed from the SDK and never returned data.",
    ),
    "eero_backup_connected": (
        "eero_backup_access_point_connectivity_info (unverified tier)",
        "The backup endpoints were removed from the SDK and never returned data.",
    ),
    "eero_backup_data_used_bytes_total": (
        "eero_cellular_backup_usage_items_count (unverified tier)",
        "The backup endpoints were removed from the SDK and never returned data.",
    ),
    "eero_backup_signal_strength": (
        "",
        "The backup endpoints were removed from the SDK and never returned data.",
    ),
    "eero_account_premium_expiration_timestamp_seconds": (
        "eero_account_premium_next_renewal_timestamp_seconds",
        "Renamed: the field is the next billing/renewal date, not an expiry.",
    ),
    "eero_data_usage_active_clients": (
        "eero_network_clients_count",
        "`get_data_usage` has no `totals` object; the value never populated.",
    ),
}

PROMQL_EXAMPLES = """\
```promql
# Is the exporter collecting successfully?
eero_up == 1

# API calls that did not succeed, by endpoint and status (5-minute rate)
sum by (endpoint, status) (rate(eero_exporter_api_requests_total{status!="success"}[5m]))

# Expected non-success states that you can ignore on most networks
eero_exporter_api_requests_total{status=~"premium_required|feature_unavailable|not_found"}

# Requests issued per collection cycle (the API allows about 100 per minute)
eero_exporter_api_requests_last_cycle

# Eeros with a firmware update pending
eero_eero_update_available == 1

# Devices with a weak signal (below -70 dBm)
eero_device_signal_strength_dbm < -70

# Busiest radios in the network (per eero and band)
topk(5, eero_eero_radio_channel_utilization_percent)

# Top 10 devices by download in the current data-usage period
topk(10, eero_device_data_usage_bytes{period="current", direction="download"})

# Premium features that the network is entitled to
eero_network_feature_entitled == 1
```"""


#: The one family whose metrics depend on the opt-in burst-reporter request.
BURST_FAMILY = "wan_burst"

#: Tag variants (CSS classes ``api-tag--<variant>``) for each metric type.
TYPE_TAGS = frozenset({"gauge", "counter", "info"})
EVIDENCE_TAGS = frozenset({"verified", "documented", "inferred"})

_STATE_SET_UNIT = "none (info metric: value is 1, labels carry the data)"


def _code(value: str) -> str:
    """Wrap a value in an inline code span."""
    if "`" in value:
        raise SystemExit(f"cannot render a backtick inside a code span: {value!r}")
    return f"`{value}`"


def _cell(value: str) -> str:
    """Escape pipes so the value can sit in a Markdown table cell."""
    return value.replace("|", "\\|")


def _tick(value: str) -> str:
    """Wrap a value in backticks, escaping pipes for Markdown tables."""
    return f"`{_cell(value)}`"


def _prose(text: str) -> str:
    """Escape HTML-significant characters outside of inline code spans."""
    parts = text.split("`")
    for index in range(0, len(parts), 2):
        parts[index] = parts[index].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return "`".join(parts)


def _labels(labels: tuple[str, ...]) -> str:
    return ", ".join(_code(label) for label in labels) if labels else "none"


def _tag(variant: str) -> str:
    return f'<span class="api-tag api-tag--{variant}">{variant}</span>'


def _full_config() -> ExporterConfig:
    """Return a config with every tier, family, and opt-in flag switched on."""
    base = ExporterConfig()
    switches = {
        f.name: True
        for f in fields(base)
        if isinstance(getattr(base, f.name), bool)
        and (f.name.startswith("include_") or f.name == "wan_burst")
    }
    return replace(base, **switches)


def collect_help(rows: list[MetricProvenance]) -> dict[str, str]:
    """Read the HELP text of every declared metric from a private registry.

    The registry's ``collect()`` reports Counter families without the
    ``_total`` suffix and Info families without ``_info``; this maps each
    family back to its declared name.

    Raises:
        SystemExit: If a declared metric has no HELP text.
    """
    registry = CollectorRegistry()
    m.register_metrics(_full_config(), registry)
    documentation = {family.name: family.documentation for family in registry.collect()}

    help_text: dict[str, str] = {}
    for row in rows:
        candidates = [row.name]
        if row.type == "counter" and row.name.endswith("_total"):
            candidates.append(row.name.removesuffix("_total"))
        if row.type == "info" and row.name.endswith("_info"):
            candidates.append(row.name.removesuffix("_info"))
        text = next((documentation[c] for c in candidates if c in documentation), "").strip()
        if not text:
            raise SystemExit(f"{row.name} has no HELP text in the registry")
        help_text[row.name] = text
    return help_text


def help_sentence(text: str) -> str:
    """Return the HELP text as an escaped sentence that ends in a period."""
    sentence = text if text.endswith(".") else text + "."
    return _prose(sentence)


def unit_for(row: MetricProvenance, help_text: str) -> str:
    """Return the unit line for one metric.

    The unit comes from the name suffix (see :data:`UNIT_SUFFIXES`). Metrics
    without a physical unit say so: info metrics, counters, and boolean
    gauges (whose HELP text carries a ``(1=..., 0=...)`` legend) get a precise
    description, and everything else is "none".
    """
    if row.type == "info":
        return _STATE_SET_UNIT
    if row.type == "counter":
        return "none (cumulative count since the exporter started)"
    for suffix, unit in UNIT_SUFFIXES:
        if row.name.endswith(suffix):
            return unit
    if row.name.endswith("_total"):
        return "none (a count)"
    legend = _STATE_LEGEND.search(help_text)
    if legend:
        one, zero = legend.group(1), legend.group(2)
        states = f"1 = {one}, 0 = {zero}" if zero else f"1 = {one}"
        return f"none ({states})"
    return "none"


def _gate_text(family: str, tier: str) -> str:
    """Describe how a family is switched on, with the flag and its default."""
    if tier == "core":
        flag_name = m._FAMILY_INCLUDE_FLAG.get(family)
        if flag_name is None:
            return "always on"
        default = "on" if getattr(ExporterConfig(), flag_name) else "off"
        return f"toggled by `--{flag_name.replace('_', '-')}` (default {default})"
    flag, default, _ = TIER_TABLE[tier]
    return f"toggled by {flag} (default {default})"


def _validate(rows: list[MetricProvenance]) -> None:
    """Fail loudly when the registry has something this page doesn't describe."""
    families = {row.family for row in rows}
    missing_families = families - FAMILY_TITLES.keys()
    if missing_families:
        raise SystemExit(f"FAMILY_TITLES lacks: {sorted(missing_families)}")

    tiers = set(m.FAMILY_TIER.values())
    missing_tiers = tiers - TIER_TABLE.keys()
    if missing_tiers:
        raise SystemExit(f"TIER_TABLE lacks: {sorted(missing_tiers)}")

    missing_status = set(m.API_STATUS_VALUES) - STATUS_MEANINGS.keys()
    extra_status = STATUS_MEANINGS.keys() - set(m.API_STATUS_VALUES)
    if missing_status or extra_status:
        raise SystemExit(
            f"STATUS_MEANINGS out of sync: missing={sorted(missing_status)} "
            f"extra={sorted(extra_status)}"
        )

    missing_removed = set(m.REMOVED_IN_4_0_0) - REMOVED_METRICS.keys()
    extra_removed = REMOVED_METRICS.keys() - set(m.REMOVED_IN_4_0_0)
    if missing_removed or extra_removed:
        raise SystemExit(
            f"REMOVED_METRICS out of sync: missing={sorted(missing_removed)} "
            f"extra={sorted(extra_removed)}"
        )

    for row in rows:
        if row.type not in TYPE_TAGS:
            raise SystemExit(f"{row.name}: no tag style for metric type {row.type!r}")
        if row.evidence not in EVIDENCE_TAGS:
            raise SystemExit(f"{row.name}: no tag style for evidence level {row.evidence!r}")


def _family_order(rows: list[MetricProvenance]) -> list[str]:
    present = {row.family for row in rows}
    return [family for family in FAMILY_TITLES if family in present]


def _anchor(title: str) -> str:
    """Heading anchor as Starlight (github-slugger) builds it."""
    keep = "".join(ch for ch in title.lower() if ch.isalnum() or ch in " -_")
    return keep.replace(" ", "-")


def _replacement_cell(replacement: str) -> str:
    """Format a replacement name, keeping a trailing note outside the code span."""
    if not replacement:
        return "none"
    name, _, note = replacement.partition(" (")
    return _tick(name) + (f" ({note}" if note else "")


def exposed_name(row: MetricProvenance) -> str:
    """Return the sample name that ``/metrics`` exposes for ``row``.

    ``prometheus_client`` appends ``_info`` to every info metric, so the
    declared name and the name you query differ for that type.
    """
    return f"{row.name}_info" if row.type == "info" else row.name


def _render_metric(row: MetricProvenance, help_text: str) -> list[str]:
    """Render one metric entry."""
    tags = [_tag(row.type), _tag(row.evidence)]
    if row.family == BURST_FAMILY:
        tags.append(_tag("burst"))
    lines = [
        f"### {_code(row.name)}",
        " ".join(tags),
        "",
        help_sentence(help_text),
        "",
    ]
    if row.type == "info":
        lines.append(f"- **Query as:** {_code(exposed_name(row))}")
    return lines + [
        f"- **Labels:** {_labels(row.labels)}",
        f"- **Unit:** {unit_for(row, help_text)}",
        f"- **Tier:** {_code(row.tier)} ({_gate_text(row.family, row.tier)})",
        f"- **Source:** {_code(row.source)}",
        "",
    ]


def render() -> str:
    """Build the whole Markdown page."""
    rows = m.describe_metrics()
    _validate(rows)
    help_texts = collect_help(rows)

    by_family: dict[str, list[MetricProvenance]] = {}
    for row in rows:
        by_family.setdefault(row.family, []).append(row)

    tier_counts: dict[str, int] = {}
    for row in rows:
        tier_counts[row.tier] = tier_counts.get(row.tier, 0) + 1

    out: list[str] = []
    out.append("---")
    out.append("title: Metrics reference")
    out.append(
        f'description: "Reference for all {len(rows)} Prometheus metrics that the eero exporter '
        "declares. Each entry gives the metric type, labels, unit, help text, collection tier, "
        'source path, and evidence level."'
    )
    out.append("tableOfContents:")
    out.append("  minHeadingLevel: 2")
    out.append("  maxHeadingLevel: 2")
    out.append("---")
    out.append("")
    out.append(
        "<!-- GENERATED FILE: do not edit by hand. Regenerate with "
        "`uv run python scripts/gen_metrics_doc.py`; tests/test_metrics_doc.py "
        "fails when this page and src/eero_exporter/metrics.py drift. -->"
    )
    out.append("")
    out.append(
        f"The exporter declares **{len(rows)} metrics** in {len(by_family)} families. "
        "It reads network data from the eero cloud API with GET requests and never changes "
        "anything on your network. The one exception is the opt-in `--wan-burst` family: its "
        "burst-reporter POST asks the cloud to refresh live per-device usage and changes no "
        "setting."
    )
    out.append("")
    out.append(
        "Each entry lists the metric type, labels, unit, help text, collection tier, API "
        "source path, and evidence level. If a family is disabled, its metrics don't appear "
        "on `/metrics`, not even as empty `# HELP` lines."
    )
    out.append("")
    out.append(
        "The tags next to each metric name show its type and evidence level. Metrics "
        'tagged <span class="api-tag api-tag--burst">burst</span> depend on the '
        "opt-in burst-reporter request that the exporter sends when you set "
        "`--wan-burst`."
    )
    out.append("")
    out.append(
        "Each heading is the name declared in the metrics registry. For info metrics, "
        "`/metrics` appends `_info` to that name, so each info entry also shows the name "
        "to use in PromQL on its **Query as** line."
    )
    out.append("")
    out.append("## Evidence levels")
    out.append("")
    out.append("| Level | Meaning |")
    out.append("|---|---|")
    out.append(
        "| `verified` | The read-only probe called the path on a live network, and the "
        "payload parses as declared. |"
    )
    out.append(
        "| `documented` | The [eero-api documentation](https://eero-api-docs.pages.dev/) "
        "names the path, but the probe found it empty or absent. |"
    )
    out.append(
        "| `inferred` | The path comes from a metric that existed before 4.0.0, and the probe "
        "didn't re-verify it. The exporter parses it defensively. |"
    )
    out.append("")

    # -- tiers ---------------------------------------------------------------
    out.append("## Collection tiers")
    out.append("")
    out.append(
        "The exporter groups families into tiers. To enable a tier, use one `serve` flag, "
        "its `EERO_EXPORTER_*` environment variable, or its YAML key (see "
        "[Configuration](/configure/configuration/)). The GET counts below are per network "
        "per collection cycle on the reference network (4 eeros, 137 devices, 10 profiles): "
        "**29 with the defaults** and **66 with every tier on**."
    )
    out.append("")
    out.append(":::caution")
    out.append(
        "The eero API allows about 100 requests per minute. Each tier adds GET requests to "
        "every collection cycle, so increase `--interval` before you enable more tiers."
    )
    out.append(":::")
    out.append("")
    out.append("| Tier | Enable with | Default | Metrics | Cost per cycle |")
    out.append("|---|---|---|---:|---|")
    for tier, (flag, default, cost) in TIER_TABLE.items():
        out.append(f"| `{tier}` | {flag} | {default} | {tier_counts.get(tier, 0)} | {cost} |")
    out.append("")
    gated_present = sorted(
        (family, flag) for family, flag in m._FAMILY_INCLUDE_FLAG.items() if family in by_family
    )
    gated_absent = sorted(
        flag for family, flag in m._FAMILY_INCLUDE_FLAG.items() if family not in by_family
    )
    out.append(
        "These core families have their own flag: "
        + ", ".join(f"`{family}` (`--{flag.replace('_', '-')}`)" for family, flag in gated_present)
        + ". Every other core family is always on."
    )
    if gated_absent:
        out.append("")
        out.append(
            "These flags gate reads inside other families, not a family of their own: "
            + ", ".join(f"`--{flag.replace('_', '-')}`" for flag in gated_absent)
            + ". `--include-premium` is the master switch for every subscription-gated read "
            "(insights, channel utilization, advanced content filter, and current usage); "
            "to turn it off, use `--no-premium`. The exporter accepts `--include-thread`, but "
            "no metric depends on it: `eero_network_thread_enabled` is always on."
        )
    out.append("")

    # -- table of contents ---------------------------------------------------
    out.append("## Table of contents")
    out.append("")
    for family in _family_order(rows):
        title = FAMILY_TITLES[family]
        out.append(f"- [{title}](#{_anchor(title)}) ({len(by_family[family])})")
    out.append("- [API request status values](#api-request-status-values)")
    out.append("- [PromQL examples](#promql-examples)")
    out.append("- [Removed in 4.0.0](#removed-in-400)")
    out.append("")

    # -- per-family entries --------------------------------------------------
    for family in _family_order(rows):
        title = FAMILY_TITLES[family]
        tier = m.FAMILY_TIER[family]
        out.append(f"## {title}")
        out.append("")
        out.append(f"Family `{family}`, tier `{tier}`: {_gate_text(family, tier)}.")
        out.append("")
        for row in sorted(by_family[family], key=lambda r: r.name):
            out.extend(_render_metric(row, help_texts[row.name]))

    # -- status enum ---------------------------------------------------------
    out.append("## API request status values")
    out.append("")
    out.append(
        "`eero_exporter_api_requests_total{endpoint,status}` uses a closed `status` "
        "vocabulary. The adapter derives the value from the exception class it raised, "
        "never from message text and never from the raw API `error_code`. To count "
        'failures, sum `status!="success"`. The three expected states (`premium_required`, '
        "`feature_unavailable`, and `not_found`) aren't failures."
    )
    out.append("")
    out.append("| `status` | Meaning |")
    out.append("|---|---|")
    for status in sorted(m.API_STATUS_VALUES):
        out.append(f"| `{status}` | {STATUS_MEANINGS[status]} |")
    out.append("")
    out.append(
        "`eero_exporter_scrape_errors_total{error_type}` counts whole-cycle failures. "
        "`error_type` is one of `auth`, `api`, `network`, `rate_limit`, or `unknown`, plus "
        "`collector`: one family failed on an unexpected payload shape, and the exporter "
        "skipped it while the rest of the cycle completed. The exporter logs the traceback "
        "at ERROR level. Report it as a bug."
    )
    out.append("")

    # -- PromQL --------------------------------------------------------------
    out.append("## PromQL examples")
    out.append("")
    out.append(PROMQL_EXAMPLES)
    out.append("")

    # -- removed -------------------------------------------------------------
    out.append("## Removed in 4.0.0")
    out.append("")
    out.append(
        f"These {len(m.REMOVED_IN_4_0_0)} metric names no longer exist. Each had no source in "
        "the eero API (most never produced a sample) or was renamed. Update the dashboards "
        "and alerts that reference them."
    )
    out.append("")
    out.append("| Removed metric | Replacement | Reason |")
    out.append("|---|---|---|")
    for name in sorted(m.REMOVED_IN_4_0_0):
        replacement, reason = REMOVED_METRICS[name]
        out.append(f"| {_tick(name)} | {_replacement_cell(replacement)} | {reason} |")
    out.append("")
    out.append(
        "This release also removed the `original_speed` and `derated_reason` fields of "
        "`eero_ethernet_port_info` (they were always null), the `endpoint` values `backup`, "
        "`backup_status`, `premium`, and `sqm` on `eero_exporter_api_requests_total` "
        "(the network envelope now covers those reads), and the catch-all meaning of "
        '`status="error"` (see the status table above).'
    )
    out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdout", action="store_true", help="print instead of writing")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    text = render()
    if args.stdout:
        sys.stdout.write(text)
        return 0
    args.output.write_text(text, encoding="utf-8")
    print(f"wrote {args.output} ({len(m.describe_metrics())} metrics)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
