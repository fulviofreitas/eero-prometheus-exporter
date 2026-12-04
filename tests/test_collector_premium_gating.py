"""Tests for the subscription gate: `--no-premium` and the per-product flags.

The six subscription-gated endpoint labels (`PREMIUM_ENDPOINT_PRODUCT`) are
skipped before the adapter is called when `include_premium` or the product's
own flag is off (or the `_premium_blocked` hook says so). A skipped read is
not counted, records no `api_requests` status, creates no coroutine, and
retires the series it would have refreshed. Run this file with
`-W error::RuntimeWarning` to prove no coroutine is left un-awaited.
"""

import copy
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from eero_exporter.collector import PREMIUM_ENDPOINT_PRODUCT, EeroCollector
from eero_exporter.config import ExporterConfig
from eero_exporter.eero_adapter import EeroPremiumRequiredError
from eero_exporter.metrics import (
    DEVICE_INSIGHTS_TOTAL,
    EERO_CHANNEL_UTILIZATION_AVG_PERCENT,
    EERO_EERO_ROLE_INFO,
    EXPORTER_API_REQUESTS,
    EXPORTER_API_REQUESTS_LAST_CYCLE,
    INSIGHTS_ADBLOCK_TOTAL,
    NETWORK_PREMIUM_ENABLED,
    PREMIUM_PRODUCTS,
    PROFILE_INSIGHTS_TOTAL,
)
from tests.test_collector_readonly import _full_mock_client

NET = "999001"
INSIGHT_ENDPOINTS = (
    "insights_adblock",
    "insights_blocked",
    "insights_inspected",
    "profiles_insights",
    "devices_insights",
)
LEGACY_ENDPOINTS = ("dns_filter", "current_usage")


def _cfg(**overrides: Any) -> ExporterConfig:
    defaults: dict[str, Any] = {
        "eeros_from_envelope": False,
        "data_usage_periods": ["day", "week", "month"],
        "include_per_device": True,  # devices_insights is a per_device-tier read
    }
    defaults.update(overrides)
    return ExporterConfig(**defaults)


def _client(*, premium: bool = True) -> Any:
    client = _full_mock_client()

    async def insights(network_id: str, **kw: Any) -> dict[str, Any]:
        return {"totals": {kw["insight_type"]: 5}}

    client.get_insights = AsyncMock(side_effect=insights)
    if not premium:
        envelope = copy.deepcopy(client.get_network.return_value)
        envelope["premium_status"] = "none"
        envelope["premium_details"] = {}
        client.get_network = AsyncMock(return_value=envelope)
    return client


async def _run(
    client: Any, config: ExporterConfig, collector: EeroCollector | None = None
) -> EeroCollector:
    collector = collector or EeroCollector(
        session_file="/tmp/session.json", config=config  # nosec B108
    )
    with patch("eero_exporter.collector.EeroClient", return_value=client):
        assert await collector.collect() is True
    return collector


def _statuses() -> dict[tuple[str, str], float]:
    return {k: v._value.get() for k, v in EXPORTER_API_REQUESTS._metrics.items()}


def _delta(before: dict[tuple[str, str], float]) -> dict[str, float]:
    """Per-endpoint request-count change since `before`."""
    out: dict[str, float] = {}
    for key, value in _statuses().items():
        diff = value - before.get(key, 0)
        if diff:
            out[key[0]] = out.get(key[0], 0) + diff
    return out


def _insight_calls(client: Any) -> dict[str, int]:
    return {
        "insights": client.get_insights.await_count
        + client.get_profiles_insights.await_count
        + client.get_devices_insights.await_count,
        "channel_utilization": client.get_channel_utilization.await_count,
    }


def _series_for(metric: Any, network_id: str = NET) -> int:
    return sum(1 for key in metric._metrics if key[0] == network_id)


# ---------------------------------------------------------------------------
# Product table
# ---------------------------------------------------------------------------


def test_product_table_covers_the_six_labels_with_known_products() -> None:
    assert PREMIUM_PRODUCTS == ("insights", "channel_utilization")
    assert set(PREMIUM_ENDPOINT_PRODUCT) == {*INSIGHT_ENDPOINTS, "channel_utilization"}
    assert set(PREMIUM_ENDPOINT_PRODUCT.values()) <= set(PREMIUM_PRODUCTS)
    assert not set(LEGACY_ENDPOINTS) & set(PREMIUM_ENDPOINT_PRODUCT)


# ---------------------------------------------------------------------------
# Defaults and per-product flags
# ---------------------------------------------------------------------------


async def test_defaults_call_every_gated_read() -> None:
    client = _client()
    before = _statuses()

    await _run(client, _cfg())

    assert client.get_insights.await_count == 3
    assert client.get_profiles_insights.await_count == 3
    assert client.get_devices_insights.await_count == 3
    assert client.get_channel_utilization.await_count == 1
    seen = _delta(before)
    for label in (*PREMIUM_ENDPOINT_PRODUCT, *LEGACY_ENDPOINTS):
        assert seen.get(label, 0) > 0, label


async def test_insights_flag_skips_only_insights_reads() -> None:
    client = _client()
    before = _statuses()

    await _run(client, _cfg(include_premium_insights=False))

    assert _insight_calls(client) == {"insights": 0, "channel_utilization": 1}
    seen = _delta(before)
    assert all(label not in seen for label in INSIGHT_ENDPOINTS)
    assert seen["channel_utilization"] == 1
    assert seen["dns_filter"] == 1 and seen["current_usage"] == 1


async def test_channel_utilization_flag_skips_only_that_read() -> None:
    client = _client()
    before = _statuses()

    await _run(client, _cfg(include_premium_channel_utilization=False))

    calls = _insight_calls(client)
    assert calls["channel_utilization"] == 0
    assert calls["insights"] == 9
    seen = _delta(before)
    assert "channel_utilization" not in seen
    assert all(seen[label] > 0 for label in INSIGHT_ENDPOINTS)


async def test_no_premium_skips_all_six_labels_and_the_legacy_reads() -> None:
    client = _client()
    before = _statuses()

    await _run(client, _cfg(include_premium=False))

    assert _insight_calls(client) == {"insights": 0, "channel_utilization": 0}
    client.get_advanced_content_filter.assert_not_awaited()
    client.get_data_usage.assert_awaited()  # the core data-usage periods still run
    seen = _delta(before)
    for label in (*PREMIUM_ENDPOINT_PRODUCT, *LEGACY_ENDPOINTS):
        assert label not in seen, label


async def test_no_premium_overrides_product_flags_that_are_on() -> None:
    client = _client()

    await _run(
        client,
        _cfg(
            include_premium=False,
            include_premium_insights=True,
            include_premium_channel_utilization=True,
        ),
    )

    assert _insight_calls(client) == {"insights": 0, "channel_utilization": 0}


async def test_no_premium_still_emits_network_premium_enabled() -> None:
    client = _client()
    NETWORK_PREMIUM_ENABLED.clear()

    await _run(client, _cfg(include_premium=False))

    assert NETWORK_PREMIUM_ENABLED.labels(network_id=NET, name="Test Network")._value.get() == 1


async def test_no_premium_gauge_follows_the_envelope_without_entitlements() -> None:
    """With the extended tier off there is no entitlements read: envelope fallback."""
    client = _client(premium=False)
    NETWORK_PREMIUM_ENABLED.clear()

    await _run(client, _cfg(include_premium=False, include_extended=False))

    assert NETWORK_PREMIUM_ENABLED.labels(network_id=NET, name="Test Network")._value.get() == 0


# ---------------------------------------------------------------------------
# Skipped reads are not requests
# ---------------------------------------------------------------------------


async def test_skipped_reads_are_not_counted_in_the_cycle_request_total() -> None:
    full = _client()
    await _run(full, _cfg())
    full_count = EXPORTER_API_REQUESTS_LAST_CYCLE._value.get()

    gated = _client()
    await _run(gated, _cfg(include_premium=False))
    gated_count = EXPORTER_API_REQUESTS_LAST_CYCLE._value.get()

    # 3 insights + 3 profile insights + 3 device insights + 1 channel
    # utilization + dns_filter + current_usage
    assert full_count - gated_count == 12


async def test_skipped_reads_do_not_build_coroutines_or_call_the_adapter() -> None:
    collector = EeroCollector(
        session_file="/tmp/session.json", config=_cfg(include_premium=False)
    )  # nosec B108
    factory_calls = 0

    def factory() -> Any:
        nonlocal factory_calls
        factory_calls += 1
        raise AssertionError("factory must not run for a skipped read")

    before = _statuses()
    result = await collector._premium_get("insights_adblock", NET, factory)

    assert result == (None, None, True)
    assert factory_calls == 0
    assert collector._api_requests_this_cycle == 0
    assert _delta(before) == {}


async def test_premium_get_delegates_to_api_get_when_enabled() -> None:
    collector = EeroCollector(session_file="/tmp/session.json", config=_cfg())  # nosec B108

    async def ok() -> dict[str, int]:
        return {"x": 1}

    result, exc, skipped = await collector._premium_get("channel_utilization", NET, ok)

    assert (result, exc, skipped) == ({"x": 1}, None, False)
    assert collector._api_requests_this_cycle == 1


async def test_premium_get_reports_failure_not_skip() -> None:
    collector = EeroCollector(session_file="/tmp/session.json", config=_cfg())  # nosec B108
    before = _statuses()

    async def boom() -> None:
        raise EeroPremiumRequiredError("nope")

    result, exc, skipped = await collector._premium_get("insights_adblock", NET, boom)

    assert result is None and isinstance(exc, EeroPremiumRequiredError) and skipped is False
    assert _delta(before) == {"insights_adblock": 1}


async def test_premium_blocked_hook_skips_one_product() -> None:
    class Blocking(EeroCollector):
        def _premium_blocked(self, network_id: str, product: str) -> bool:
            return product == "insights" and network_id == NET

    client = _client()
    collector = Blocking(session_file="/tmp/session.json", config=_cfg())  # nosec B108
    await _run(client, _cfg(), collector)

    assert _insight_calls(client) == {"insights": 0, "channel_utilization": 1}


async def test_default_hook_blocks_nothing() -> None:
    collector = EeroCollector(session_file="/tmp/session.json", config=_cfg())  # nosec B108
    assert all(not collector._premium_blocked(NET, p) for p in PREMIUM_PRODUCTS)


# ---------------------------------------------------------------------------
# Family / tier flags keep their meaning
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ({"include_insights": False}, {"get_insights": 0, "get_profiles_insights": 3}),
        ({"include_extended": False}, {"get_insights": 3, "get_profiles_insights": 0}),
        ({"include_per_device": False}, {"get_devices_insights": 0, "get_insights": 3}),
        ({"include_rf": False}, {"get_channel_utilization": 0, "get_insights": 3}),
    ],
)
async def test_family_and_tier_flags_still_gate_their_reads(
    flags: dict[str, bool], expected: dict[str, int]
) -> None:
    client = _client()

    await _run(client, _cfg(**flags))

    for method, count in expected.items():
        assert getattr(client, method).await_count == count, method


async def test_premium_flags_never_turn_a_family_flag_on() -> None:
    client = _client()

    await _run(
        client,
        _cfg(
            include_insights=False,
            include_rf=False,
            include_per_device=False,
            include_premium_insights=True,
            include_premium_channel_utilization=True,
        ),
    )

    client.get_insights.assert_not_awaited()
    client.get_devices_insights.assert_not_awaited()
    client.get_channel_utilization.assert_not_awaited()


# ---------------------------------------------------------------------------
# current_usage decoupled from the envelope's premium flag
# ---------------------------------------------------------------------------


async def test_current_usage_runs_when_envelope_says_not_premium() -> None:
    client = _client(premium=False)
    before = _statuses()

    await _run(client, _cfg())

    assert _delta(before)["current_usage"] == 1
    assert any(c.kwargs.get("cadence") == "hourly" for c in client.get_data_usage.await_args_list)


async def test_a_rejected_read_does_not_stop_current_usage() -> None:
    client = _client()
    client.get_channel_utilization = AsyncMock(side_effect=EeroPremiumRequiredError("no"))
    before = _statuses()

    await _run(client, _cfg())

    assert _delta(before)["current_usage"] == 1


# ---------------------------------------------------------------------------
# Series of a skipped product are pruned
# ---------------------------------------------------------------------------


async def test_skipping_insights_prunes_their_series() -> None:
    client = _client()
    collector = await _run(client, _cfg())
    for metric in (INSIGHTS_ADBLOCK_TOTAL, PROFILE_INSIGHTS_TOTAL, DEVICE_INSIGHTS_TOTAL):
        assert _series_for(metric) > 0, metric._name

    collector._include_premium_products["insights"] = False
    await _run(_client(), _cfg(), collector)

    for metric in (INSIGHTS_ADBLOCK_TOTAL, PROFILE_INSIGHTS_TOTAL, DEVICE_INSIGHTS_TOTAL):
        assert _series_for(metric) == 0, metric._name


async def test_skipping_channel_utilization_prunes_rf_series_but_not_insights() -> None:
    client = _client()
    collector = await _run(client, _cfg())
    assert _series_for(EERO_CHANNEL_UTILIZATION_AVG_PERCENT) > 0
    assert _series_for(EERO_EERO_ROLE_INFO) > 0

    collector._include_premium_products["channel_utilization"] = False
    await _run(_client(), _cfg(), collector)

    assert _series_for(EERO_CHANNEL_UTILIZATION_AVG_PERCENT) == 0
    assert _series_for(EERO_EERO_ROLE_INFO) == 0
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) > 0


async def test_no_premium_prunes_every_gated_series() -> None:
    collector = await _run(_client(), _cfg())

    collector._include_premium = False
    await _run(_client(), _cfg(), collector)

    for metric in (
        INSIGHTS_ADBLOCK_TOTAL,
        PROFILE_INSIGHTS_TOTAL,
        DEVICE_INSIGHTS_TOTAL,
        EERO_CHANNEL_UTILIZATION_AVG_PERCENT,
    ):
        assert _series_for(metric) == 0, metric._name


async def test_a_failed_read_does_not_prune() -> None:
    """Skipped is deliberate (prunes); failed is transient (keeps the last value)."""
    collector = await _run(_client(), _cfg())
    assert _series_for(EERO_CHANNEL_UTILIZATION_AVG_PERCENT) > 0

    failing = _client()
    failing.get_channel_utilization = AsyncMock(side_effect=EeroPremiumRequiredError("no"))
    await _run(failing, _cfg(), collector)

    assert _series_for(EERO_CHANNEL_UTILIZATION_AVG_PERCENT) > 0


async def test_pruning_one_network_leaves_another_alone() -> None:
    collector = await _run(_client(), _cfg())
    INSIGHTS_ADBLOCK_TOTAL.labels(network_id="other-net", category="adblock").set(1)

    collector._include_premium_products["insights"] = False
    await _run(_client(), _cfg(), collector)

    assert _series_for(INSIGHTS_ADBLOCK_TOTAL, "other-net") == 1
    INSIGHTS_ADBLOCK_TOTAL.remove("other-net", "adblock")


# ---------------------------------------------------------------------------
# Entitlement gate (probe 2026-12-04: unsubscribed -> `entitlements == []`)
# ---------------------------------------------------------------------------

UNSUBSCRIBED: dict[str, Any] = {"entitlements": [], "features": {}}
GATED_LABELS = set(PREMIUM_ENDPOINT_PRODUCT)


def _with_entitlements(client: Any, payload: Any) -> Any:
    client.get_entitlement_features = AsyncMock(return_value=payload)
    return client


def _gated_calls(client: Any) -> int:
    return sum(_insight_calls(client).values())


def _premium_value(network_id: str = NET, name: str = "Test Network") -> float:
    return NETWORK_PREMIUM_ENABLED.labels(network_id=network_id, name=name)._value.get()


def _premium_series(network_id: str = NET) -> list[tuple[str, ...]]:
    return [key for key in NETWORK_PREMIUM_ENABLED._metrics if key[0] == network_id]


async def test_empty_entitlements_skip_all_six_labels_with_no_rejected_call() -> None:
    client = _with_entitlements(_client(), UNSUBSCRIBED)
    before = _statuses()

    await _run(client, _cfg())

    assert _gated_calls(client) == 0
    seen = _delta(before)
    for label in GATED_LABELS:
        assert label not in seen


async def test_active_entitlement_attempts_every_read() -> None:
    client = _client()  # fixture entitlements: one Active entitlement

    await _run(client, _cfg())

    assert _insight_calls(client) == {"insights": 9, "channel_utilization": 1}


@pytest.mark.parametrize(
    "payload",
    [
        {"features": {}},  # key missing
        {"entitlements": None},
        {"entitlements": {}},  # not a list
        {"entitlements": "none"},
        ["not", "a", "dict"],
        {"entitlements": [{"state": "Expired"}]},  # non-empty, unobserved state
    ],
)
async def test_unknown_entitlement_shapes_fail_open(payload: Any) -> None:
    client = _with_entitlements(_client(), payload)

    await _run(client, _cfg())

    assert _insight_calls(client) == {"insights": 9, "channel_utilization": 1}


async def test_failed_entitlement_read_fails_open() -> None:
    client = _client()
    client.get_entitlement_features = AsyncMock(side_effect=EeroPremiumRequiredError("no"))

    await _run(client, _cfg())

    assert _insight_calls(client) == {"insights": 9, "channel_utilization": 1}
    assert client.get_entitlement_features.await_count == 1


async def test_extended_off_means_no_gate_and_no_entitlement_read() -> None:
    client = _with_entitlements(_client(), UNSUBSCRIBED)

    await _run(client, _cfg(include_extended=False))

    client.get_entitlement_features.assert_not_awaited()
    assert client.get_insights.await_count == 3
    assert client.get_channel_utilization.await_count == 1


async def test_exactly_one_entitlement_get_per_network_per_cycle() -> None:
    client = _client()
    collector = await _run(client, _cfg())
    assert client.get_entitlement_features.await_count == 1

    await _run(client, _cfg(), collector)
    assert client.get_entitlement_features.await_count == 2  # one more, not two


async def test_entitlements_family_still_exported_from_the_shared_read() -> None:
    from eero_exporter.metrics import NETWORK_FEATURE_ENTITLED

    await _run(_client(), _cfg())

    assert any(key[0] == NET for key in NETWORK_FEATURE_ENTITLED._metrics)


async def test_entitlements_are_read_before_insights_and_rf() -> None:
    client = _client()
    order: list[str] = []

    for name in ("get_entitlement_features", "get_insights", "get_channel_utilization"):
        original = getattr(client, name)

        async def spy(*a: Any, _n: str = name, _o: Any = original, **kw: Any) -> Any:
            order.append(_n)
            return await _o(*a, **kw)

        setattr(client, name, AsyncMock(side_effect=spy))

    await _run(client, _cfg())

    assert order[0] == "get_entitlement_features"
    assert order.count("get_entitlement_features") == 1


async def test_default_budget_is_29_when_subscribed() -> None:
    await _run(_client(), _cfg(include_per_device=False))

    assert EXPORTER_API_REQUESTS_LAST_CYCLE._value.get() == 29


async def test_unsubscribed_budget_is_29_minus_the_seven_default_tier_reads() -> None:
    client = _with_entitlements(_client(), UNSUBSCRIBED)

    await _run(client, _cfg(include_per_device=False))

    assert EXPORTER_API_REQUESTS_LAST_CYCLE._value.get() == 29 - 7


async def test_gate_prunes_series_and_lifts_when_entitlements_return() -> None:
    collector = await _run(_client(), _cfg())
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) > 0

    gated = _with_entitlements(_client(), UNSUBSCRIBED)
    await _run(gated, _cfg(), collector)
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) == 0
    assert _series_for(EERO_CHANNEL_UTILIZATION_AVG_PERCENT) == 0

    back = _client()
    await _run(back, _cfg(), collector)
    assert back.get_insights.await_count == 3
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) > 0


async def test_gate_flip_is_logged_once_without_the_network_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("INFO", logger="eero_exporter.collector")
    collector = EeroCollector(session_file="/tmp/session.json", config=_cfg())  # nosec B108

    for _ in range(3):
        await _run(_with_entitlements(_client(), UNSUBSCRIBED), _cfg(), collector)

    flips = [r for r in caplog.records if "subscription-gated reads" in r.getMessage()]
    assert len(flips) == 1
    assert "insights" in flips[0].getMessage()
    assert NET not in flips[0].getMessage()


async def test_gate_applies_only_to_the_unsubscribed_network() -> None:
    collector = EeroCollector(session_file="/tmp/session.json", config=_cfg())  # nosec B108
    collector._unsubscribed_networks.add("other-net")

    assert collector._premium_blocked("other-net", "insights") is True
    assert collector._premium_blocked(NET, "insights") is False


# ---------------------------------------------------------------------------
# eero_network_premium_enabled from entitlements
# ---------------------------------------------------------------------------


async def test_premium_enabled_is_1_for_an_active_entitlement() -> None:
    await _run(_client(premium=False), _cfg())  # envelope says no; entitlements win

    assert _premium_value() == 1


async def test_premium_enabled_is_0_for_empty_entitlements_despite_the_envelope() -> None:
    await _run(_with_entitlements(_client(premium=True), UNSUBSCRIBED), _cfg())

    assert _premium_value() == 0


async def test_premium_enabled_unset_for_an_unobserved_state_and_stale_removed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    collector = await _run(_client(), _cfg())
    assert _premium_series() != []

    caplog.set_level("DEBUG", logger="eero_exporter.collector")
    unknown = _with_entitlements(_client(), {"entitlements": [{"state": "Grace"}], "features": {}})
    await _run(unknown, _cfg(), collector)

    assert _premium_series() == []
    assert any("Grace" in r.getMessage() for r in caplog.records)


async def test_premium_enabled_envelope_fallback_when_extended_off() -> None:
    await _run(
        _with_entitlements(_client(premium=False), UNSUBSCRIBED), _cfg(include_extended=False)
    )
    assert _premium_value() == 0
    await _run(_client(premium=True), _cfg(include_extended=False))
    assert _premium_value() == 1


async def test_premium_enabled_envelope_fallback_when_the_read_failed() -> None:
    client = _client(premium=True)
    client.get_entitlement_features = AsyncMock(side_effect=EeroPremiumRequiredError("no"))

    await _run(client, _cfg())

    assert _premium_value() == 1


async def test_premium_enabled_still_emitted_under_no_premium() -> None:
    await _run(_with_entitlements(_client(), UNSUBSCRIBED), _cfg(include_premium=False))

    assert _premium_value() == 0
