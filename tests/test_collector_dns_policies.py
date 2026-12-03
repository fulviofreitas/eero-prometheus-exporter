"""Tests for the 8.5.x DNS-policy metrics.

Covers `eero_network_dns_policies_enabled` (envelope switch, distinct from
capabilities) and the opt-in `eero_profile_content_filter_enabled` (read from
the profiles list -- no `get_profile_dns_policies` GET, ever).
"""

import copy
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from prometheus_client import CollectorRegistry

from eero_exporter.collector import EeroCollector
from eero_exporter.config import ExporterConfig
from eero_exporter.metrics import (
    NETWORK_DNS_POLICIES_ENABLED,
    PROFILE_CONTENT_FILTER_ENABLED,
    PROFILE_CONTENT_FILTER_FLAGS,
    describe_metrics,
    register_metrics,
)

FIXTURES = Path(__file__).parent / "fixtures" / "v8"


def _load(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text())


def _config(**overrides: object) -> ExporterConfig:
    defaults: dict[str, object] = {
        "include_thread": False,
        "include_port_forwards": False,
        "include_reservations": False,
        "include_blacklist": False,
        "include_insights": False,
        "include_profiles": True,
        "include_devices": False,
        "include_data_usage": False,
        "include_premium": False,
        "include_extended": False,
        "include_rf": False,
        "include_per_profile": False,
        "include_per_device": False,
        "include_per_eero": False,
        "include_unverified": False,
        "data_usage_periods": [],
    }
    defaults.update(overrides)
    return ExporterConfig(**defaults)  # type: ignore[arg-type]


def _client(network_id: str, network: dict[str, Any], profiles: Any) -> MagicMock:
    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock(return_value=False)
    client.get_networks = AsyncMock(
        return_value=[{"id": network_id, "name": "N", "url": f"/2.2/networks/{network_id}"}]
    )
    client.get_network = AsyncMock(return_value=network)
    client.get_eeros = AsyncMock(return_value=_load("eeros.json"))
    client.get_profiles = AsyncMock(return_value=profiles)
    client.get_dns_policy_applications = AsyncMock(return_value={"applications": []})
    client.get_profile_dns_policies = AsyncMock(return_value={})
    return client


def _network(**premium_dns: object) -> dict[str, Any]:
    network = copy.deepcopy(_load("network.json"))
    network["premium_dns"] = {"dns_policies": {"ad_block": True}, **premium_dns}
    return network


async def _collect(collector: EeroCollector, client: MagicMock) -> None:
    with patch("eero_exporter.collector.EeroClient", return_value=client):
        assert await collector.collect() is True


def _enabled_samples(network_id: str) -> dict[tuple[str, str], float]:
    out: dict[tuple[str, str], float] = {}
    for family in PROFILE_CONTENT_FILTER_ENABLED.collect():
        for sample in family.samples:
            if sample.labels["network_id"] == network_id:
                out[(sample.labels["profile_id"], sample.labels["filter"])] = sample.value
    return out


def _dns_enabled_samples(network_id: str) -> list[float]:
    return [
        sample.value
        for family in NETWORK_DNS_POLICIES_ENABLED.collect()
        for sample in family.samples
        if sample.labels["network_id"] == network_id
    ]


# ---------------------------------------------------------------------------
# eero_network_dns_policies_enabled
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("premium_dns", "expected"),
    [
        ({"dns_policies_enabled": True}, [1.0]),
        ({"dns_policies_enabled": False}, [0.0]),
        ({}, []),
        ({"dns_policies_enabled": "true"}, []),
        ({"dns_policies_enabled": 1}, []),
        ({"dns_policies_enabled": None}, []),
    ],
)
async def test_dns_policies_enabled(premium_dns: dict[str, object], expected: list[float]) -> None:
    network_id = f"dnsp-{abs(hash(json.dumps(premium_dns, default=str)))}"
    collector = EeroCollector(session_file="/tmp/s.json", config=_config())  # nosec B108
    await _collect(collector, _client(network_id, _network(**premium_dns), []))
    assert _dns_enabled_samples(network_id) == expected


@pytest.mark.asyncio
async def test_dns_policies_enabled_ignores_capability() -> None:
    network_id = "dnsp-cap"
    network = _network()
    network["capabilities"] = {"premium_dns": {"capable": True}}
    collector = EeroCollector(session_file="/tmp/s.json", config=_config())  # nosec B108
    await _collect(collector, _client(network_id, network, []))
    assert _dns_enabled_samples(network_id) == []


@pytest.mark.asyncio
async def test_dns_policies_enabled_survives_non_dict_premium_dns() -> None:
    network = _load("network.json")
    network["premium_dns"] = "nope"
    collector = EeroCollector(session_file="/tmp/s.json", config=_config())  # nosec B108
    await _collect(collector, _client("dnsp-bad", network, []))
    assert _dns_enabled_samples("dnsp-bad") == []


# ---------------------------------------------------------------------------
# eero_profile_content_filter_enabled
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_content_filter_emitted_one_series_per_known_flag() -> None:
    network_id = "cf-basic"
    profiles = _load("profiles.json")
    profiles[0]["unified_content_filters"]["dns_policies"]["made_up_flag"] = True
    client = _client(network_id, _network(), profiles)
    collector = EeroCollector(
        session_file="/tmp/s.json",  # nosec B108
        config=_config(include_per_profile=True),
    )
    await _collect(collector, client)

    samples = _enabled_samples(network_id)
    assert len(samples) == 2 * len(PROFILE_CONTENT_FILTER_FLAGS)
    assert {flt for (_pid, flt) in samples} == set(PROFILE_CONTENT_FILTER_FLAGS)
    assert samples[("1", "block_social_content")] == 1.0
    assert samples[("1", "safe_search_enabled")] == 1.0
    assert samples[("1", "block_gaming_content")] == 0.0
    assert all(value == 0.0 for (pid, _f), value in samples.items() if pid == "2")


@pytest.mark.asyncio
async def test_content_filter_makes_no_extra_adapter_call() -> None:
    client = _client("cf-calls", _network(), _load("profiles.json"))
    collector = EeroCollector(
        session_file="/tmp/s.json",  # nosec B108
        config=_config(include_per_profile=True),
    )
    await _collect(collector, client)

    client.get_profile_dns_policies.assert_not_called()
    assert client.get_profiles.await_count == 1


@pytest.mark.asyncio
async def test_content_filter_not_emitted_when_tier_off() -> None:
    client = _client("cf-off", _network(), _load("profiles.json"))
    collector = EeroCollector(session_file="/tmp/s.json", config=_config())  # nosec B108
    await _collect(collector, client)
    assert _enabled_samples("cf-off") == {}


@pytest.mark.asyncio
async def test_content_filter_skips_non_bool_and_missing() -> None:
    profiles = _load("profiles.json")
    flags = profiles[0]["unified_content_filters"]["dns_policies"]
    flags["block_gaming_content"] = "yes"
    flags["block_violent_content"] = 1
    flags["youtube_restricted"] = None
    del flags["block_shopping_content"]
    del profiles[1]["unified_content_filters"]["dns_policies"]
    collector = EeroCollector(
        session_file="/tmp/s.json",  # nosec B108
        config=_config(include_per_profile=True),
    )
    await _collect(collector, _client("cf-nonbool", _network(), profiles))

    samples = _enabled_samples("cf-nonbool")
    assert {f for (_p, f) in samples} == set(PROFILE_CONTENT_FILTER_FLAGS) - {
        "block_gaming_content",
        "block_violent_content",
        "youtube_restricted",
        "block_shopping_content",
    }
    assert {p for (p, _f) in samples} == {"1"}


@pytest.mark.asyncio
async def test_content_filter_malformed_profile_is_isolated() -> None:
    good = _load("profiles.json")[0]
    profiles = [
        "garbage",
        {"url": "/2.2/profiles/7", "unified_content_filters": {"dns_policies": [1, 2]}},
        {"url": "/2.2/profiles/8", "unified_content_filters": "x"},
        {"unified_content_filters": {"dns_policies": {"block_social_content": True}}},
        good,
    ]
    collector = EeroCollector(
        session_file="/tmp/s.json",  # nosec B108
        config=_config(include_per_profile=True),
    )
    await _collect(collector, _client("cf-malformed", _network(), profiles))

    samples = _enabled_samples("cf-malformed")
    assert {p for (p, _f) in samples} == {"1"}
    assert len(samples) == len(PROFILE_CONTENT_FILTER_FLAGS)


@pytest.mark.asyncio
async def test_content_filter_series_pruned_when_profile_disappears() -> None:
    network_id = "cf-prune"
    profiles = _load("profiles.json")
    client = _client(network_id, _network(), profiles)
    collector = EeroCollector(
        session_file="/tmp/s.json",  # nosec B108
        config=_config(include_per_profile=True),
    )
    await _collect(collector, client)
    assert {p for (p, _f) in _enabled_samples(network_id)} == {"1", "2"}

    client.get_profiles = AsyncMock(return_value=profiles[:1])
    await _collect(collector, client)
    assert {p for (p, _f) in _enabled_samples(network_id)} == {"1"}

    client.get_profiles = AsyncMock(return_value=[])
    await _collect(collector, client)
    assert _enabled_samples(network_id) == {}


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


_PROV = {m.name: m for m in describe_metrics()}


def test_registry_declarations() -> None:
    cf = _PROV["eero_profile_content_filter_enabled"]
    assert cf.labels == ("network_id", "profile_id", "filter")
    assert (cf.family, cf.tier) == ("per_profile", "per_profile")
    en = _PROV["eero_network_dns_policies_enabled"]
    assert en.labels == ("network_id", "name")
    assert (en.family, en.tier) == ("network_features", "core")
    assert en.source == "network.data.premium_dns.dns_policies_enabled"


def test_content_filter_registered_only_with_per_profile_tier() -> None:
    on, off = CollectorRegistry(), CollectorRegistry()
    register_metrics(_config(include_per_profile=True), registry=on)
    register_metrics(_config(include_per_profile=False), registry=off)
    names_on = {m.name for m in on.collect()}
    names_off = {m.name for m in off.collect()}
    assert "eero_profile_content_filter_enabled" in names_on
    assert "eero_profile_content_filter_enabled" not in names_off
    assert "eero_network_dns_policies_enabled" in names_off
