---
title: Development
description: Set up a development environment for eero-prometheus-exporter with uv, run the same lint, format, type, and test gates as CI, learn the metrics registry design, add a metric, regenerate the docs and dashboard, and build this site locally.
---

Set up a development environment to change the exporter's code, its metrics, or this documentation. To propose a change, also read [Contributing](/project/contributing/).

## Set up

You need Python 3.12 or later and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/fulviofreitas/eero-prometheus-exporter.git
cd eero-prometheus-exporter
uv sync --frozen --extra dev
```

`--frozen` installs the exact versions in `uv.lock`, the same versions that CI and the container image use. Run project commands through `uv run`, for example `uv run eero-exporter version`.

## Run the gates

CI runs these checks on every pull request. Run them before you push:

```bash
uv run ruff check src/ tests/ scripts/      # lint
uvx black --check src/ tests/               # formatting
uvx isort --check-only src/ tests/          # import order
uv run mypy src/                            # type check
uv run pytest -q                            # tests
uv run pytest --cov=eero_exporter --cov-report=term-missing
```

:::caution[Format with Black, not ruff format]
The project formats code with Black and isort, configured in `pyproject.toml` with a line length of 100. Ruff is the linter only. Don't run `ruff format`: it disagrees with Black on several files, and CI fails on the result. To fix formatting, run `uvx black src/ tests/` and `uvx isort src/ tests/`.
:::

CI runs the tests on Python 3.12, 3.13, 3.14, and 3.15, and once more against the lowest eero-api version that `pyproject.toml` allows. It also runs a Semgrep security scan and builds the container image for amd64 and arm64 and checks that it starts. A change that touches only documentation, such as files under `docs/`, skips those jobs, except when it changes one of the generated pages.

## Code layout

```text
src/eero_exporter/
├── cli.py            Typer commands; describe_options() walks the command tree
├── config.py         ExporterConfig, precedence (CLI > env > YAML > default), envvar_name()
├── eero_adapter.py   The only module that imports eero-api; read-only surface; error mapping
├── collector.py      EeroCollector: one client and one network envelope per cycle, tiers
├── metrics.py        The registry: every metric with family, tier, source, and evidence
├── probe.py          The read-only live API probe: write guard, budget, redaction
└── server.py         /metrics, /health, /ready, /, and the opt-in /auth page
scripts/
├── gen_metrics_doc.py           Renders the metrics reference page
├── gen_config_doc.py            Renders the option tables of the configuration page
├── gen_dashboard.py             Renders grafana/eero-dashboard.json
├── render_dashboard_preview.py  Screenshots the dashboard with synthetic data
└── probe_api.py                 Wrapper around `eero-exporter probe`
tests/fixtures/v8/               Redacted API payloads, one per endpoint
```

## How the exporter uses eero-api

- `eero_adapter.py` is the only module that imports the SDK. It exposes read methods only, plus sign-in and the single sanctioned write, `request_wan_burst`.
- The SDK returns raw `{"meta": ..., "data": ...}` envelopes, not model objects. The adapter extracts `data`, and the collector parses dictionaries and lists defensively: it checks `isinstance` before every `.get()` and treats every field as nullable.
- `get_network()` is called once per network per cycle. The collector reads DNS, DHCP, updates, health, the speed test, capabilities, the guest network, and premium status from that one envelope.
- Each family runs isolated. A payload that a family doesn't expect costs that family only, logs a traceback, and counts in `eero_exporter_scrape_errors_total{error_type="collector"}`.

### Error mapping

The adapter maps each SDK exception to a local exception **by class**, and `collector._record_api_result()` turns it into the `status` label. The API response never reaches an exception message or a log line, because it can carry account data.

| SDK exception | Local class | `status` |
|---|---|---|
| `EeroAuthenticationException` | `EeroAuthError` (a sibling of `EeroAPIError`, not a subclass) | `auth`; aborts the cycle |
| `EeroNotFoundException` | `EeroNotFoundError` | `not_found` |
| `EeroAccessDeniedException` | `EeroAccessDeniedError` | `access_denied` |
| `EeroPremiumRequiredException` | `EeroPremiumRequiredError` | `premium_required` |
| `EeroFeatureUnavailableException` | `EeroFeatureUnavailableError` | `feature_unavailable` |
| `EeroRateLimitException` | `EeroRateLimitError` | `rate_limited` |
| `EeroValidationException` | `EeroValidationError` | `validation` |
| `EeroNetworkException`, `EeroTimeoutException` | `EeroTransportError` | `transport` |
| Any other `EeroException` | `EeroAPIError` | `error` |

`metrics.API_STATUS_VALUES` is the closed set of `status` values, and `tests/test_collector_api_status.py` pins it. Never classify an error by its message text.

## The metrics registry

`metrics.py` declares every metric through `_gauge`, `_counter`, or `_info`, with four provenance fields:

```python
EERO_UPTIME_SECONDS = _gauge(
    f"{PREFIX}_eero_uptime_seconds",
    "Eero device uptime in seconds since last reboot.",
    ("network_id", "eero_id", "location"),
    family="eeros",
    source="eeros.data[].uptime.since_last_reboot_s",
    evidence="verified",  # verified | documented | inferred
    tier="core",          # core | extended | rf | per_profile | per_device | per_eero | unverified
)
```

- `family` groups the metric with the others from the same API resource. `FAMILY_TIER` maps each family to its tier.
- `source` is the API path that the value comes from.
- `evidence` says how well that path is verified: `verified` (seen by the probe on a live network), `documented` (named in the eero-api documentation), or `inferred` (kept from before 4.0.0 and parsed defensively).
- Metrics are created unregistered. `register_metrics(config)` registers only the families whose tier and family flags are on, so `/metrics` never shows empty `# HELP` lines.
- `describe_metrics()` returns the provenance records that the generators read. `REMOVED_IN_4_0_0` lists names that must never come back.

`tests/test_metrics_registry.py` checks that every metric has complete provenance, that tiers gate registration, that no metric declares a forbidden label name (`ip`, `public_ip`, `password`, `ssid`, `email`, `phone`, `bssid`, `subdomain`, `serial`, `url`, or `mac_address`), and that removed names stay removed. New metrics use the `eero_` prefix, snake case, and base units in the name.

## Add a metric

1. **Capture the response shape first.** Run `eero-exporter probe` against a real network and read the key tree for the endpoint. Never guess keys.
2. Add or extend a fixture in `tests/fixtures/v8/` that has the same shape as the real envelope. Use placeholder values; types and key names must match.
3. Declare the metric in `metrics.py` with `family`, `source`, `evidence`, and `tier`. A family whose cost grows with the number of items belongs in an opt-in tier. A payload that the probe hasn't seen belongs in `unverified`.
4. Parse it in `collector.py` through `_api_get()`, so that failures are classified and isolated per item.
5. Add a fixture-driven test to the matching `tests/test_collector_*.py` file.
6. Regenerate the docs and the dashboard, and commit them with the code:

   ```bash
   uv run python scripts/gen_metrics_doc.py
   uv run python scripts/gen_dashboard.py
   uv run python scripts/gen_config_doc.py   # only if you added or changed an option
   ```

7. Run the gates.

Any new adapter method must call a documented read in the [eero-api reference](https://eero-api-docs.pages.dev/). `tests/readonly_names.py` defines a read as an SDK method whose name starts with `get_`, `list_`, or `has_`; the read-only tests reject any other name, so a write can't slip in unnoticed.

## Add an option

Every CLI option needs an environment variable derived by `config.envvar_name()`; a test walks the Typer command tree and fails otherwise. A new `ExporterConfig` field also needs a flag, a YAML key, an entry in `to_dict()`, and a pass-through in `merge_overrides()`. CLI options default to `None`, so that a flag that isn't passed doesn't override the YAML file. After the change, run `scripts/gen_config_doc.py`.

## Generated files

Three files are generated from the code. Never edit them by hand; change the code or the generator and regenerate.

| Generator | Writes | Drift check |
|---|---|---|
| `uv run python scripts/gen_metrics_doc.py` | `docs/src/content/docs/reference/metrics.md` | `tests/test_metrics_doc.py` compares the page with the generator's output. |
| `uv run python scripts/gen_config_doc.py` | The block between the `BEGIN GENERATED: options` and `END GENERATED: options` markers in `docs/src/content/docs/configure/configuration.md` | `tests/test_metrics_doc.py` compares the block with the generator's output. The prose around the block is hand-written. |
| `uv run python scripts/gen_dashboard.py` | `grafana/eero-dashboard.json` | `tests/test_dashboard.py` runs `gen_dashboard.py --check`, which exits with `1` if the file would change. |

`gen_metrics_doc.py` refuses to run when a family, tier, or removed metric has no description in its metadata, so a new family forces a documentation update. Both documentation generators accept `--stdout` to print instead of writing.

### Dashboard preview

`scripts/render_dashboard_preview.py` renders the dashboard against synthetic data and takes a screenshot, to review dashboard changes and to refresh `docs/images/grafana-dashboard.png`. It needs no eero account: it invents every sample from the registry and a fictional network. It needs standalone Prometheus and Grafana builds and Playwright with Chromium; the script's docstring lists the exact commands for its `backfill`, `serve`, and `screenshot` steps. `serve` binds both services to `127.0.0.1` only.

## The read-only probe

`eero-exporter probe` walks a fixed list of documented read endpoints against your live network and writes a redacted report. Use it to design a metric from the real response shape.

```bash
uv run eero-exporter probe --dry-run           # lists the steps; no request
uv run eero-exporter probe --out ./probes      # GET only, 1 request per second, on a copy of the session
```

`python scripts/probe_api.py` does the same as `eero-exporter probe`, for a virtual environment where the console script isn't on `PATH`.

The report contains types, lengths, enumeration values, and timestamps, never values that identify a person or a device. It still describes the layout of one household's network, so **don't commit probe reports to the repository**. Build fixtures from them by hand, with placeholder values.

The probe is strictly read-only: it replaces the SDK's write methods with functions that raise before a request is built. For the guarantees, see [Probe report redaction](/configure/security/#probe-report-redaction).

## Build the documentation site

This site is an Astro and Starlight project in `docs/`. It needs Node.js 22.23.4 or later.

```bash
cd docs
npm ci
npm run dev       # local preview with live reload
npm run build     # production build into docs/dist/
```

Pages live in `docs/src/content/docs/`. The sidebar is defined in `docs/astro.config.mjs`. Every push to `master` that changes `docs/` deploys the site; see [Contributing](/project/contributing/#documentation-changes).

## Related pages

- [Contributing](/project/contributing/): commit messages, pull requests, and releases.
- [Security](/configure/security/#read-only-guarantee): the tests that enforce the read-only guarantee.
- [Metrics reference](/reference/metrics/): the generated page.
