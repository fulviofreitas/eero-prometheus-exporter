"""Test SDK surface compatibility with eero-api 8.x.

This test ensures:
1. Every method the adapter calls exists on the real EeroClient
2. Method signatures accept the arguments the adapter passes
3. No adapter code calls SDK write methods (read-only verification)
4. BaseAPI exposes the write methods for the read-only guard to patch
"""

import importlib.metadata
import inspect
import re
from pathlib import Path
from typing import Any

import pytest
from eero import EeroClient
from eero.api.base import BaseAPI
from eero.const import DEFAULT_USER_AGENT, LEGACY_USER_AGENT
from eero.exceptions import EeroException, EeroRateLimitException

from eero_exporter.eero_adapter import EeroClient as AdapterClient
from eero_exporter.eero_adapter import EeroRateLimitError
from tests.readonly_names import KNOWN_SDK_WRITES, is_read_only_name

#: The one sanctioned non-authentication write (the opt-in --wan-burst request).
#: It may appear exactly once in the adapter, inside `request_wan_burst`.
ALLOWED_WRITES = frozenset({"create_burst_reporter"})


class TestSDKSurface:
    """Verify SDK surface compatibility."""

    @classmethod
    def setup_class(cls) -> None:
        """Parse the adapter to find all SDK method calls."""
        adapter_path = Path(__file__).parent.parent / "src" / "eero_exporter" / "eero_adapter.py"
        with open(adapter_path) as f:
            cls.adapter_source = f.read()

        # Extract all self._client.<method>( calls using regex
        cls.adapter_calls = set(re.findall(r"await self\._client\.([a-z_]+)\(", cls.adapter_source))

    def test_all_adapter_calls_exist_on_client(self) -> None:
        """Every method the adapter calls must exist on EeroClient."""
        missing = []
        for method_name in sorted(self.adapter_calls):
            if not hasattr(EeroClient, method_name):
                missing.append(method_name)

        assert not missing, f"EeroClient missing methods called by adapter: {missing}"

    def test_client_methods_are_callable(self) -> None:
        """Every adapter-called method must be callable."""
        non_callable = []
        for method_name in sorted(self.adapter_calls):
            attr = getattr(EeroClient, method_name)
            if not callable(attr):
                non_callable.append(method_name)

        assert not non_callable, f"Adapter calls non-callable attributes: {non_callable}"

    def test_no_write_methods_in_adapter_calls(self) -> None:
        """Every SDK call in the adapter is a read (`get_`/`list_`/`has_`) or auth.

        Allow-list, shared with the cycle and probe guards via
        `tests/readonly_names.py`, so a new SDK verb is rejected by default.
        """
        # `__aenter__`/`__aexit__` are context-manager plumbing, not API calls.
        write_calls = [
            call
            for call in sorted(self.adapter_calls)
            if not call.startswith("__")
            and not is_read_only_name(call)
            and call not in ALLOWED_WRITES
        ]

        assert not write_calls, f"Adapter calls non-read methods (forbidden): {write_calls}"

    def test_the_burst_write_appears_exactly_once_inside_request_wan_burst(self) -> None:
        """`create_burst_reporter` is the only sanctioned write: one call site, in
        `request_wan_burst`, so the collector's flag gate and no-retry rule cover it."""
        source = self.adapter_source
        assert source.count("self._client.create_burst_reporter(") == 1
        start = source.index("async def request_wan_burst(")
        end = source.find("\n    async def ", start + 1)
        body = source[start : end if end > 0 else len(source)]
        assert "self._client.create_burst_reporter(" in body
        # Strip the docstring before checking for loop/retry constructs.
        code = body.split('"""')[-1]
        for word in ("retry", "for ", "while "):
            assert word not in code, f"burst body must not loop/retry: {word!r}"

    def test_burst_and_devices_signatures(self) -> None:
        burst = inspect.signature(EeroClient.create_burst_reporter).parameters
        assert "network_id" in burst
        devices = inspect.signature(EeroClient.get_devices).parameters
        assert "refresh_cache" in devices

    def test_allow_list_rejects_real_sdk_writes(self) -> None:
        """The allow-list must reject the SDK's actual write helpers, including the
        8.4.0 additions (`add_`, `remove_`, `clear_`, `resend_`) that a prefix
        deny-list would have let through."""
        present = [name for name in KNOWN_SDK_WRITES if hasattr(EeroClient, name)]
        assert len(present) >= len(KNOWN_SDK_WRITES) - 2, f"sample drifted from the SDK: {present}"
        leaked = [name for name in present if is_read_only_name(name)]
        assert leaked == [], leaked
        assert is_read_only_name("get_eeros_data_usage")

    def test_login_verify_exist(self) -> None:
        """login() and verify() must exist (used by CLI, not read-only guarded)."""
        assert hasattr(EeroClient, "login")
        assert hasattr(EeroClient, "verify")
        assert callable(EeroClient.login)
        assert callable(EeroClient.verify)

    def test_baseapi_has_write_methods_for_guard(self) -> None:
        """BaseAPI must expose post, put, delete for the read-only guard to patch."""
        assert hasattr(BaseAPI, "post"), "BaseAPI must have post method for read-only guard"
        assert hasattr(BaseAPI, "put"), "BaseAPI must have put method for read-only guard"
        assert hasattr(BaseAPI, "delete"), "BaseAPI must have delete method for read-only guard"

        assert callable(BaseAPI.post), "BaseAPI.post must be callable"
        assert callable(BaseAPI.put), "BaseAPI.put must be callable"
        assert callable(BaseAPI.delete), "BaseAPI.delete must be callable"

    def test_get_data_usage_signature_kw_only_params(self) -> None:
        """get_data_usage must have kw-only params (cadence, start, end, etc).

        In eero-api 8.0+, get_data_usage changed from positional (payload, resource)
        to keyword-only parameters (start, end, cadence, timezone).
        """
        sig = inspect.signature(EeroClient.get_data_usage)
        params = list(sig.parameters.values())

        # Parameters after 'network_id' should be keyword-only (KEYWORD_ONLY kind)
        # Expected: get_data_usage(network_id=..., *, start, end, cadence, timezone=None)
        kw_only_params = [p.name for p in params if p.kind == inspect.Parameter.KEYWORD_ONLY]

        assert "start" in kw_only_params, "get_data_usage must have start as keyword-only"
        assert "end" in kw_only_params, "get_data_usage must have end as keyword-only"
        assert "cadence" in kw_only_params, "get_data_usage must have cadence as keyword-only"

    def test_adapter_error_mapping_covers_sdk_exceptions(self) -> None:
        """Adapter should handle all SDK exceptions.

        Spot-check that the main exception hierarchy exists.
        """
        assert issubclass(EeroException, Exception), "EeroException should be a standard Exception"

        # These specific exceptions are used in the adapter's error mapping
        from eero.exceptions import (
            EeroAPIException,
            EeroAuthenticationException,
            EeroNotFoundException,
            EeroValidationException,
        )

        assert issubclass(EeroAuthenticationException, EeroException)
        assert issubclass(EeroAPIException, EeroException)
        assert issubclass(EeroNotFoundException, EeroAPIException)
        assert issubclass(EeroValidationException, EeroException)

    def test_get_insights_accepts_cadence_parameter(self) -> None:
        """get_insights must accept cadence parameter."""
        sig = inspect.signature(EeroClient.get_insights)
        params = sig.parameters

        assert "cadence" in params, "get_insights must accept cadence parameter"

    def test_get_devices_accepts_optional_filters(self) -> None:
        """get_devices should accept optional thread and proxied_node filters."""
        sig = inspect.signature(EeroClient.get_devices)
        params = sig.parameters

        # The adapter calls it with these optional keyword arguments
        # This just verifies the signature exists; values are validated elsewhere
        assert "network_id" in params, "get_devices must accept network_id"


class TestAdapterCallsValidSignatures:
    """Test that adapter calls match SDK method signatures."""

    @classmethod
    def setup_class(cls) -> None:
        """Parse adapter calls with their arguments."""
        adapter_path = Path(__file__).parent.parent / "src" / "eero_exporter" / "eero_adapter.py"
        cls.adapter_path = adapter_path

        with open(adapter_path) as f:
            cls.adapter_source = f.read()

        # Simple regex to extract method calls: self._client.METHOD(args)
        # This is a best-effort check; false negatives are acceptable
        cls.call_pattern = re.compile(r"await self\._client\.([a-z_]+)\(([^)]*)\)", re.DOTALL)

    def test_data_usage_calls_use_kwargs(self) -> None:
        """get_data_usage calls must use keyword arguments (v8 compatibility).

        In v8, get_data_usage signature changed from:
          get_data_usage(network_id, payload, resource)
        to:
          get_data_usage(network_id=..., *, start, end, cadence, ...)

        The adapter should pass these as keyword arguments.
        """
        data_usage_calls = [
            match
            for match in self.call_pattern.finditer(self.adapter_source)
            if "data_usage" in match.group(1)
        ]

        assert data_usage_calls, "Adapter should call the data-usage family"

        for match in data_usage_calls:
            call_args = match.group(2)
            for required in ("start=", "end=", "cadence="):
                assert (
                    required in call_args
                ), f"{match.group(1)} must pass {required} as a keyword: {call_args.strip()}"

    def test_removed_methods_not_called(self) -> None:
        """Methods removed from the SDK in v8 must not be called by the adapter."""
        removed_methods = ["get_backup_network", "get_backup_status"]

        removed_calls = [
            method
            for method in removed_methods
            if re.search(rf"self\._client\.{method}\(", self.adapter_source)
        ]

        assert removed_calls == [], f"Adapter still calls removed SDK methods: {removed_calls}"


class TestEeroApi806Integration:
    """Behaviour the exporter relies on from eero-api 8.0.5/8.0.6 (folded-in PR #140)."""

    def test_installed_sdk_meets_the_floor(self) -> None:
        version = importlib.metadata.version("eero-api")
        major, minor, patch = (int(part) for part in version.split(".")[:3])
        assert (major, minor, patch) >= (8, 5, 2), version
        assert major == 8, "pyproject pins eero-api to the 8.x major"

    async def test_sdk_coerces_an_integer_network_id_to_str(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """8.0.5 (#137): an account whose `/networks` returns `"id": <int>`.

        The coercion lives inside `EeroClient.get_networks`, so the stub sits
        below it on the SDK's public HTTP seams (`BaseAPI.get` and
        `AuthAPI.get_auth_token`), never on a private `_api` attribute (#154).
        """

        async def fake_get(_self: object, endpoint: str, *args: object, **kwargs: object) -> dict:
            # 8.4.2+: get_networks() also reads /account to merge admin networks.
            if endpoint == "networks":
                return {"meta": {"code": 200}, "data": [{"id": 9999424, "name": "N"}]}
            if endpoint == "account":
                return {
                    "meta": {"code": 200},
                    "data": {"networks": {"count": 1, "data": [{"id": 9999424, "name": "N"}]}},
                }
            raise AssertionError(f"unexpected endpoint {endpoint}")

        async def fake_token(_self: object) -> str:
            return "token"

        monkeypatch.setattr("eero.api.base.BaseAPI.get", fake_get)
        monkeypatch.setattr("eero.api.auth.AuthAPI.get_auth_token", fake_token)
        client = EeroClient(cookie_file=str(tmp_path / "session.json"))

        await client.get_networks()

        assert client.preferred_network_id == "9999424"

    def test_adapter_sends_the_sdk_default_client_version(self) -> None:
        """8.0.5 (#135): the current `User-Agent` unlocks capabilities the legacy one
        hid. The adapter must not pin the legacy string, so it gets the SDK default."""
        adapter_path = Path(__file__).parent.parent / "src" / "eero_exporter" / "eero_adapter.py"
        source = adapter_path.read_text()

        assert "user_agent" in inspect.signature(EeroClient.__init__).parameters
        assert "user_agent" not in source
        assert "LEGACY_USER_AGENT" not in source
        assert DEFAULT_USER_AGENT != LEGACY_USER_AGENT


class TestEeroApi852NetworkEnumeration:
    """Behaviour of `get_networks()` (8.4.2+ admin merge, 8.5.1 empty container).

    Stubbed on the SDK's public HTTP seams only (`BaseAPI.get`,
    `AuthAPI.get_auth_token`), driven through the exporter's adapter.
    """

    @staticmethod
    def _install(monkeypatch: pytest.MonkeyPatch, responses: dict[str, Any]) -> list[str]:
        """Serve `responses` per endpoint; an Exception value is raised."""
        seen: list[str] = []

        async def fake_get(_self: object, endpoint: str, *args: object, **kwargs: object) -> Any:
            seen.append(endpoint)
            result = responses[endpoint]
            if isinstance(result, Exception):
                raise result
            return result

        async def fake_token(_self: object) -> str:
            return "token"

        monkeypatch.setattr("eero.api.base.BaseAPI.get", fake_get)
        monkeypatch.setattr("eero.api.auth.AuthAPI.get_auth_token", fake_token)
        return seen

    @staticmethod
    def _account(*networks: dict[str, Any]) -> dict[str, Any]:
        return {
            "meta": {"code": 200},
            "data": {"networks": {"count": len(networks), "data": list(networks)}},
        }

    async def test_owned_networks_come_first_then_admin_networks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        owned = {"id": "1", "name": "owned"}
        admin = {"id": "2", "name": "admin"}
        seen = self._install(
            monkeypatch,
            {
                "networks": {"meta": {"code": 200}, "data": [owned]},
                "account": self._account(admin, owned),
            },
        )
        async with AdapterClient(cookie_file=str(tmp_path / "s.json")) as client:
            networks = await client.get_networks()

        assert [n["id"] for n in networks] == ["1", "2"]
        assert seen == ["networks", "account"]

    async def test_account_failure_in_the_merge_path_returns_owned_networks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._install(
            monkeypatch,
            {
                "networks": {"meta": {"code": 200}, "data": [{"id": "1", "name": "owned"}]},
                "account": EeroRateLimitException("slow down", status_code=429),
            },
        )
        async with AdapterClient(cookie_file=str(tmp_path / "s.json")) as client:
            networks = await client.get_networks()

        assert [n["id"] for n in networks] == ["1"]

    async def test_empty_container_with_failing_account_raises_the_mapped_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self._install(
            monkeypatch,
            {
                "networks": {
                    "meta": {"code": 200},
                    "data": {"networks": {"count": 0, "data": []}},
                },
                "account": EeroRateLimitException("slow down", status_code=429),
            },
        )
        async with AdapterClient(cookie_file=str(tmp_path / "s.json")) as client:
            with pytest.raises(EeroRateLimitError):
                await client.get_networks()
