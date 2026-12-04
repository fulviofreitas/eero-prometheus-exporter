"""Tests for the premium_required backoff and its gauge.

A subscription-gated read rejected with `EeroPremiumRequiredError` parks its
product on that network for 1 h, doubling on each consecutive rejection up to
`premium_backoff_max`; a success clears it. The clock is injected. Run with
`-W error::RuntimeWarning`.
"""

from typing import Any
from unittest.mock import AsyncMock

import pytest

from eero_exporter.collector import EeroCollector, _PremiumBackoff
from eero_exporter.eero_adapter import EeroPremiumRequiredError
from eero_exporter.metrics import (
    EERO_UP,
    EXPORTER_API_REQUESTS,
    EXPORTER_PREMIUM_BACKOFF_SECONDS,
    INSIGHTS_ADBLOCK_TOTAL,
    PREMIUM_PRODUCTS,
)
from tests.test_collector_premium_gating import NET, _cfg, _client, _run, _series_for

HOUR = 3600.0
KEY = (NET, "insights")


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _rejecting(client: Any, *, insights: bool = True, channel: bool = True) -> Any:
    rejection = EeroPremiumRequiredError("error.premium.user_not_subscribed")
    if insights:
        client.get_insights = AsyncMock(side_effect=rejection)
        client.get_profiles_insights = AsyncMock(side_effect=rejection)
        client.get_devices_insights = AsyncMock(side_effect=rejection)
    if channel:
        client.get_channel_utilization = AsyncMock(side_effect=rejection)
    return client


def _calls(client: Any) -> tuple[int, int]:
    insights = (
        client.get_insights.await_count
        + client.get_profiles_insights.await_count
        + client.get_devices_insights.await_count
    )
    return insights, client.get_channel_utilization.await_count


def _collector(clock: FakeClock, max_seconds: int = 86400) -> EeroCollector:
    collector = EeroCollector(
        session_file="/tmp/session.json", config=_cfg(premium_backoff_max=max_seconds)  # nosec B108
    )
    collector._premium_backoff = _PremiumBackoff(max_seconds, clock)
    return collector


def _gauge(product: str, network_id: str = NET) -> float:
    return EXPORTER_PREMIUM_BACKOFF_SECONDS.labels(
        network_id=network_id, product=product
    )._value.get()


def _gauge_series() -> list[tuple[str, ...]]:
    return list(EXPORTER_PREMIUM_BACKOFF_SECONDS._metrics)


# -- the helper ----------------------------------------------------------------


def test_helper_schedule_doubles_caps_and_clears() -> None:
    clock = FakeClock()
    backoff = _PremiumBackoff(20000, clock)

    assert backoff.blocked(KEY) is False
    assert backoff.reject(KEY) == HOUR
    assert backoff.blocked(KEY) and backoff.remaining(KEY) == HOUR
    clock.now += HOUR
    assert backoff.blocked(KEY) is False  # expired, entry kept
    assert backoff.reject(KEY) == 2 * HOUR
    assert backoff.reject(KEY) == 4 * HOUR
    assert backoff.reject(KEY) == 20000  # capped
    assert backoff.reject(KEY) == 20000
    assert backoff.clear(KEY) is True
    assert backoff.clear(KEY) is False
    assert backoff.reject(KEY) == HOUR


def test_helper_cap_below_one_hour_and_disabled() -> None:
    assert _PremiumBackoff(600, FakeClock()).reject(KEY) == 600
    disabled = _PremiumBackoff(0, FakeClock())
    assert disabled.enabled is False
    assert disabled.reject(KEY) == 0
    assert disabled.blocked(KEY) is False


# -- through the collector ----------------------------------------------------


async def test_rejection_parks_the_product_and_the_next_cycle_skips_it() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    first = _rejecting(_client())
    await _run(first, _cfg(), collector)
    # Insights: first read rejected, the other 8 skipped (per-call check).
    assert _calls(first) == (1, 1)
    assert collector._premium_backoff.blocked(KEY)

    clock.now += 60
    second = _rejecting(_client())
    await _run(second, _cfg(), collector)
    assert _calls(second) == (0, 0)


async def test_skipped_reads_record_no_status_and_cycle_stays_up() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client()), _cfg(), collector)
    before = {k: v._value.get() for k, v in EXPORTER_API_REQUESTS._metrics.items()}

    await _run(_rejecting(_client()), _cfg(), collector)  # asserts collect() is True

    after = {k: v._value.get() for k, v in EXPORTER_API_REQUESTS._metrics.items()}
    for label in (
        "insights_adblock",
        "profiles_insights",
        "devices_insights",
        "channel_utilization",
    ):
        assert {k: v for k, v in after.items() if k[0] == label} == {
            k: v for k, v in before.items() if k[0] == label
        }
    assert EERO_UP._value.get() == 1


async def test_retry_after_expiry_makes_one_call_per_product_and_reparks() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client()), _cfg(), collector)

    clock.now += HOUR
    retry = _rejecting(_client())
    await _run(retry, _cfg(), collector)

    # One call for insights across all nine reads, one for channel utilization.
    assert _calls(retry) == (1, 1)
    assert collector._premium_backoff.remaining(KEY) == 2 * HOUR


async def test_retry_with_one_call_each_across_the_three_insights_groups() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client(), channel=False), _cfg(), collector)
    clock.now += HOUR

    retry = _rejecting(_client(), channel=False)
    await _run(retry, _cfg(), collector)

    assert retry.get_insights.await_count == 1
    assert retry.get_profiles_insights.await_count == 0
    assert retry.get_devices_insights.await_count == 0


async def test_successful_retry_clears_the_entry_and_runs_the_rest() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client()), _cfg(), collector)
    clock.now += HOUR

    ok = _client()
    await _run(ok, _cfg(), collector)

    assert _calls(ok) == (9, 1)
    assert collector._premium_backoff.remaining(KEY) == 0
    assert (NET, "insights") not in collector._premium_backoff._entries
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) > 0


async def test_consecutive_rejections_double_up_to_the_cap() -> None:
    clock = FakeClock()
    collector = _collector(clock, max_seconds=5 * 3600)
    waits = []
    for _ in range(5):
        await _run(_rejecting(_client()), _cfg(), collector)
        waits.append(collector._premium_backoff.remaining(KEY))
        clock.now += waits[-1]

    assert waits == [HOUR, 2 * HOUR, 4 * HOUR, 5 * HOUR, 5 * HOUR]


async def test_products_are_parked_independently() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client(), insights=False), _cfg(), collector)

    follow = _client()
    await _run(follow, _cfg(), collector)

    assert follow.get_channel_utilization.await_count == 0
    assert follow.get_insights.await_count == 3


async def test_zero_disables_backoff_and_the_gauge() -> None:
    clock = FakeClock()
    collector = _collector(clock, max_seconds=0)
    for _ in range(2):
        client = _rejecting(_client())
        await _run(client, _cfg(premium_backoff_max=0), collector)
        # no parking: every insights read is attempted each cycle
        assert _calls(client) == (9, 1)

    assert _gauge_series() == []


async def test_gauge_reports_seconds_remaining_and_zero_otherwise() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client(), channel=False), _cfg(), collector)

    assert _gauge("insights") == HOUR
    assert _gauge("channel_utilization") == 0
    assert {k[1] for k in _gauge_series() if k[0] == NET} == set(PREMIUM_PRODUCTS)

    clock.now += 600
    await _run(_client(), _cfg(), collector)
    assert _gauge("insights") == HOUR - 600


async def test_series_are_pruned_while_parked() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_client(), _cfg(), collector)
    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) > 0

    await _run(_rejecting(_client()), _cfg(), collector)  # rejected: kept (transient)
    clock.now += 60
    await _run(_client(), _cfg(), collector)  # parked: deliberate skip -> pruned

    assert _series_for(INSIGHTS_ADBLOCK_TOTAL) == 0


async def test_other_errors_do_not_park() -> None:
    from eero_exporter.eero_adapter import EeroNotFoundError

    clock = FakeClock()
    collector = _collector(clock)
    client = _client()
    client.get_channel_utilization = AsyncMock(side_effect=EeroNotFoundError("gone"))
    await _run(client, _cfg(), collector)

    assert collector._premium_backoff.blocked((NET, "channel_utilization")) is False


async def test_gauge_series_dropped_when_a_network_disappears() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    EXPORTER_PREMIUM_BACKOFF_SECONDS.labels(network_id="gone", product="insights").set(5)

    await _run(_client(), _cfg(), collector)

    assert not [k for k in _gauge_series() if k[0] == "gone"]
    assert [k for k in _gauge_series() if k[0] == NET]


async def test_gauge_series_dropped_when_backoff_is_disabled_at_runtime() -> None:
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_client(), _cfg(), collector)
    assert _gauge_series()

    collector._premium_backoff = _PremiumBackoff(0, clock)
    await _run(_client(), _cfg(), collector)

    assert _gauge_series() == []


async def test_backoff_logs_wait_at_info_and_network_only_at_debug(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("DEBUG", logger="eero_exporter.collector")
    clock = FakeClock()
    collector = _collector(clock)
    await _run(_rejecting(_client(), channel=False), _cfg(), collector)
    clock.now += HOUR
    await _run(_client(), _cfg(), collector)

    info = [r for r in caplog.records if r.levelname == "INFO"]
    texts = [r.getMessage() for r in info]
    assert any("insights rejected" in t and "3600" in t for t in texts)
    assert any("insights accepted again" in t for t in texts)
    assert all(NET not in t for t in texts)
    assert any(NET in r.getMessage() for r in caplog.records if r.levelname == "DEBUG")
