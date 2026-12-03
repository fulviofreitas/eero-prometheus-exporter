"""Tests for eero Multi-Admin network handling in `EeroCollector.collect()`.

The SDK (8.4.2+) appends networks the account only administers to the
owned list, with no owner/admin marker. With ``include_admin_networks`` off
(default) the collector classifies by the permissions ``role``
(``standard-admin`` means admin) and scrapes only the owned networks.
"""

import copy
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from eero_exporter.collector import EeroCollector
from eero_exporter.config import ExporterConfig
from eero_exporter.eero_adapter import EeroAuthError, EeroRateLimitError, EeroTransportError
from eero_exporter.metrics import (
    ACCOUNT_NETWORKS_COUNT,
    ACCOUNT_NETWORKS_EXCLUDED_COUNT,
    EERO_UP,
    EXPORTER_API_REQUESTS,
    EXPORTER_SCRAPE_ERRORS,
)
from tests.test_collector_readonly import _full_mock_client

OWNED = {"id": "111", "name": "owned", "url": "/2.2/networks/111"}
ADMIN = {"id": "222", "name": "admin", "url": "/2.2/networks/222"}
ADMIN_B = {"id": "333", "name": "admin-b", "url": "/2.2/networks/333"}
ROLES = {"111": "owner", "222": "standard-admin", "333": "standard-admin"}


def _counter(endpoint: str, status: str) -> float:
    return EXPORTER_API_REQUESTS.labels(endpoint=endpoint, status=status)._value.get()


def _errors(error_type: str) -> float:
    return EXPORTER_SCRAPE_ERRORS.labels(error_type=error_type)._value.get()


def _client(networks: list[dict[str, Any]], roles: dict[str, Any] | None = None) -> Any:
    client = _full_mock_client()
    client.get_networks = AsyncMock(return_value=copy.deepcopy(networks))
    role_map = ROLES if roles is None else roles

    async def permissions(network_id: str) -> dict[str, Any]:
        data: dict[str, Any] = {"permissions": {}}
        if network_id in role_map:
            data["role"] = role_map[network_id]
        return data

    client.get_permissions = AsyncMock(side_effect=permissions)
    client.get_account = AsyncMock(return_value={"networks": {}})
    return client


async def _run(client: Any, **cfg: Any) -> tuple[EeroCollector, bool]:
    config = ExporterConfig(
        eeros_from_envelope=False, data_usage_periods=["day", "week", "month"], **cfg
    )
    collector = EeroCollector(session_file="/tmp/session.json", config=config)  # nosec B108
    with patch("eero_exporter.collector.EeroClient", return_value=client):
        return collector, await collector.collect()


def _collected_ids(client: Any) -> list[str]:
    return [c.args[0] for c in client.get_network.await_args_list]


def _permission_ids(client: Any) -> list[str]:
    return [c.args[0] for c in client.get_permissions.await_args_list]


async def test_default_off_collects_only_owned_network() -> None:
    client = _client([OWNED, ADMIN])

    _, ok = await _run(client)

    assert ok is True
    assert _collected_ids(client) == ["111"]
    assert ACCOUNT_NETWORKS_EXCLUDED_COUNT._value.get() == 1
    assert ACCOUNT_NETWORKS_COUNT._value.get() == 2
    client.get_account.assert_not_awaited()


async def test_permissions_fetched_once_per_network_and_reused() -> None:
    client = _client([OWNED, ADMIN])

    await _run(client)

    # One prefetch per visible network; the owned network's permissions
    # family reuses its stash rather than issuing a second GET.
    assert sorted(_permission_ids(client)) == ["111", "222"]


async def test_failed_prefetch_falls_through_to_the_normal_fetch() -> None:
    client = _client([OWNED, ADMIN])
    real = client.get_permissions.side_effect
    calls: list[str] = []

    async def flaky(network_id: str) -> dict[str, Any]:
        calls.append(network_id)
        if network_id == "111" and calls.count("111") == 1:
            raise EeroTransportError("blip")
        return await real(network_id)

    client.get_permissions = AsyncMock(side_effect=flaky)

    _, ok = await _run(client)

    assert ok is True
    # 111 failed to classify -> kept (fail open); 222 is admin -> dropped.
    assert _collected_ids(client) == ["111"]
    assert calls.count("111") == 2


async def test_all_admin_networks_are_all_kept() -> None:
    client = _client([ADMIN, ADMIN_B])

    _, ok = await _run(client)

    assert ok is True
    assert _collected_ids(client) == ["222", "333"]
    assert ACCOUNT_NETWORKS_EXCLUDED_COUNT._value.get() == 0


async def test_unknown_role_counts_as_owned() -> None:
    client = _client([OWNED, ADMIN], roles={"111": None, "222": "standard-admin"})

    await _run(client)

    assert _collected_ids(client) == ["111"]


async def test_single_network_is_not_classified() -> None:
    client = _client([ADMIN])

    _, ok = await _run(client)

    assert ok is True
    assert _collected_ids(client) == ["222"]
    # The only permissions GET is the extended family's own.
    assert _permission_ids(client) == ["222"]
    assert ACCOUNT_NETWORKS_EXCLUDED_COUNT._value.get() == 0


async def test_option_on_collects_both_and_checks_account() -> None:
    client = _client([OWNED, ADMIN])

    _, ok = await _run(client, include_admin_networks=True)

    assert ok is True
    assert _collected_ids(client) == ["111", "222"]
    client.get_account.assert_awaited_once()
    assert ACCOUNT_NETWORKS_EXCLUDED_COUNT._value.get() == 0
    assert ACCOUNT_NETWORKS_COUNT._value.get() == 2
    # No classification prefetch: one permissions GET per network, from the family.
    assert sorted(_permission_ids(client)) == ["111", "222"]


async def test_option_on_account_failure_fails_the_cycle() -> None:
    client = _client([OWNED, ADMIN])
    client.get_account = AsyncMock(side_effect=EeroRateLimitError("slow down"))
    before = _errors("rate_limit")
    before_api = _counter("account", "rate_limited")

    _, ok = await _run(client, include_admin_networks=True)

    assert ok is False
    assert EERO_UP._value.get() == 0
    assert _errors("rate_limit") == before + 1
    assert _counter("account", "rate_limited") == before_api + 1
    assert _collected_ids(client) == []


async def test_option_on_account_auth_failure_propagates_as_auth() -> None:
    client = _client([OWNED, ADMIN])
    client.get_account = AsyncMock(side_effect=EeroAuthError("expired"))
    before = _errors("auth")

    collector, ok = await _run(client, include_admin_networks=True)

    assert ok is False
    assert collector.last_error_kind == "auth"
    assert _errors("auth") == before + 1


@pytest.mark.parametrize(
    ("exc", "status", "error_type"),
    [
        (EeroTransportError("down"), "transport", "network"),
        (EeroRateLimitError("slow"), "rate_limited", "rate_limit"),
        (EeroAuthError("expired"), "auth", "auth"),
    ],
)
async def test_get_networks_failure_is_recorded_with_its_status(
    exc: Exception, status: str, error_type: str
) -> None:
    client = _client([OWNED])
    client.get_networks = AsyncMock(side_effect=exc)
    before = _counter("networks", status)
    before_err = _errors(error_type)

    _, ok = await _run(client)

    assert ok is False
    assert EERO_UP._value.get() == 0
    assert _counter("networks", status) == before + 1
    assert _errors(error_type) == before_err + 1


async def test_excluded_count_change_is_logged_once(caplog: pytest.LogCaptureFixture) -> None:
    client = _client([OWNED, ADMIN])
    collector = EeroCollector(
        session_file="/tmp/session.json",  # nosec B108
        config=ExporterConfig(eeros_from_envelope=False),
    )
    with patch("eero_exporter.collector.EeroClient", return_value=client):
        with caplog.at_level("INFO", logger="eero_exporter.collector"):
            await collector.collect()
            await collector.collect()

    skipped = [r for r in caplog.records if "admin network(s)" in r.getMessage()]
    assert len(skipped) == 1
    assert "222" not in skipped[0].getMessage()
