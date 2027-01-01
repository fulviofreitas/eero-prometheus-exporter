"""Tests for `ExporterConfig`, env-var derivation, and the CLI option catalogue.

Covers: CLI > env > YAML > default precedence (§4.3), env-var parsing
(including boolean truthy/falsy strings), list parsing for
`data_usage_periods`, the Typer-tree envvar walk (D15), `--session-file`
plumbing (see test_cli.py for the per-command variant), and
`describe_options()`.
"""

from pathlib import Path

import click
import pytest
import typer
import yaml

from eero_exporter.cli import app, describe_options
from eero_exporter.config import (
    DEFAULT_PORT,
    ExporterConfig,
    envvar_name,
    parse_data_usage_periods,
)

# ---------------------------------------------------------------------------
# envvar_name
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        ("--session-file", "EERO_EXPORTER_SESSION_FILE"),
        ("--get-retries", "EERO_EXPORTER_GET_RETRIES"),
        ("--include-devices", "EERO_EXPORTER_INCLUDE_DEVICES"),
        ("--log-level", "EERO_EXPORTER_LOG_LEVEL"),
    ],
)
def test_envvar_name_derivation(flag: str, expected: str) -> None:
    assert envvar_name(flag) == expected


# ---------------------------------------------------------------------------
# parse_data_usage_periods
# ---------------------------------------------------------------------------


def test_parse_data_usage_periods_from_csv_string() -> None:
    assert parse_data_usage_periods("day,week,month") == ["day", "week", "month"]


def test_parse_data_usage_periods_strips_whitespace() -> None:
    assert parse_data_usage_periods("day, week , month") == ["day", "week", "month"]


def test_parse_data_usage_periods_from_list_passthrough() -> None:
    assert parse_data_usage_periods(["day", "week"]) == ["day", "week"]


def test_parse_data_usage_periods_rejects_unknown_value() -> None:
    with pytest.raises(ValueError, match="Invalid data_usage_periods"):
        parse_data_usage_periods("day,fortnight")


def test_parse_data_usage_periods_rejects_empty() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        parse_data_usage_periods("")


# ---------------------------------------------------------------------------
# ExporterConfig defaults / to_dict round-trip
# ---------------------------------------------------------------------------


def test_default_config_has_expected_new_fields() -> None:
    config = ExporterConfig()
    assert config.get_retries == 1
    assert config.send_legacy_cookie is True
    assert config.accept_language == "en-US"
    assert config.auth_failure_exit is False
    assert config.expose_public_ip is False
    assert config.wan_burst is False
    assert config.data_usage_periods == ["day", "week", "month"]
    assert config.eeros_from_envelope is False
    assert config.include_extended is True
    assert config.include_rf is True
    assert config.include_per_profile is False
    assert config.include_per_device is False
    assert config.include_per_eero is False
    assert config.include_unverified is False


def test_to_dict_yaml_round_trip_includes_tier_flags(tmp_path: Path) -> None:
    config = ExporterConfig(include_per_device=True, data_usage_periods=["day"])
    path = tmp_path / "config.yml"
    config.save(path)

    loaded = ExporterConfig.from_file(path)

    assert loaded.include_per_device is True
    assert loaded.data_usage_periods == ["day"]
    assert loaded.include_extended is True  # unchanged default preserved


def test_from_file_rejects_invalid_data_usage_periods_falls_back_to_defaults(
    tmp_path: Path,
) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"data_usage_periods": ["not-a-period"]}))

    # An invalid value falls back to that setting's default rather than raising.
    loaded = ExporterConfig.from_file(path)
    assert loaded.data_usage_periods == ["day", "week", "month"]


# ---------------------------------------------------------------------------
# merge_overrides precedence: CLI > env > YAML > default
# ---------------------------------------------------------------------------


def test_merge_overrides_none_values_do_not_override_yaml() -> None:
    """A `None` sentinel (option not provided) leaves the YAML/default value alone."""
    base = ExporterConfig(port=9999, log_level="DEBUG")
    merged = base.merge_overrides(port=None, log_level=None)
    assert merged.port == 9999
    assert merged.log_level == "DEBUG"


def test_merge_overrides_non_none_values_win_over_yaml() -> None:
    base = ExporterConfig(port=9999)
    merged = base.merge_overrides(port=8080)
    assert merged.port == 8080


def test_merge_overrides_bool_field_false_is_still_applied() -> None:
    """False is a legitimate override, not a sentinel -- only None is skipped."""
    base = ExporterConfig(include_devices=True)
    merged = base.merge_overrides(include_devices=False)
    assert merged.include_devices is False


def test_merge_overrides_string_field() -> None:
    base = ExporterConfig(accept_language="en-US")
    merged = base.merge_overrides(accept_language="fr-FR")
    assert merged.accept_language == "fr-FR"


def test_merge_overrides_list_field_parses_csv_string() -> None:
    base = ExporterConfig()
    merged = base.merge_overrides(data_usage_periods="day,month")
    assert merged.data_usage_periods == ["day", "month"]


def test_merge_overrides_unknown_field_raises() -> None:
    base = ExporterConfig()
    with pytest.raises(TypeError):
        base.merge_overrides(not_a_real_field=True)


def test_precedence_four_levels_port(tmp_path: Path) -> None:
    """default < YAML < env < CLI, verified independently at each level."""
    # 1. default
    assert ExporterConfig().port == DEFAULT_PORT

    # 2. YAML overrides default
    path = tmp_path / "config.yml"
    ExporterConfig(port=7000).save(path)
    from_yaml = ExporterConfig.from_file(path)
    assert from_yaml.port == 7000

    # 3. "env"-resolved value overrides YAML (simulated: Typer/Click already
    # resolved env -> the value passed to merge_overrides)
    from_env = from_yaml.merge_overrides(port=7100)
    assert from_env.port == 7100

    # 4. CLI-resolved value overrides the env-resolved value
    from_cli = from_env.merge_overrides(port=7200)
    assert from_cli.port == 7200


# ---------------------------------------------------------------------------
# CLI env-var walk (D15)
# ---------------------------------------------------------------------------


def _iter_click_options() -> list[tuple[str, click.Option]]:
    click_app = typer.main.get_command(app)
    assert isinstance(click_app, click.Group)
    results = []
    for command_name, command in click_app.commands.items():
        for param in command.params:
            if isinstance(param, click.Option):
                results.append((command_name, param))
    return results


def test_every_option_of_every_command_has_an_envvar() -> None:
    for command_name, option in _iter_click_options():
        assert option.envvar, f"{command_name} option {option.opts} has no envvar"


def test_every_option_envvar_matches_the_derived_name() -> None:
    """The declared envvar must equal envvar_name(<primary long flag>).

    A `probe` command (owned by a sibling agent) is allowed to use its own
    `EERO_EXPORTER_PROBE_*` prefix when present.
    """
    for command_name, option in _iter_click_options():
        long_opt = next((o for o in option.opts if o.startswith("--")), option.opts[0])
        expected = envvar_name(long_opt)
        actual = option.envvar
        if command_name == "probe" and isinstance(actual, str):
            if actual.startswith("EERO_EXPORTER_PROBE_"):
                continue
        assert (
            actual == expected
        ), f"{command_name} {long_opt}: envvar {actual!r} != expected {expected!r}"


def test_every_option_shows_envvar_in_help() -> None:
    for _command_name, option in _iter_click_options():
        assert option.show_envvar is True


# ---------------------------------------------------------------------------
# boolean env-var string parsing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("env_value", "expected"),
    [
        ("true", True),
        ("True", True),
        ("1", True),
        ("false", False),
        ("False", False),
        ("0", False),
    ],
)
def test_boolean_flag_parses_common_truthy_falsy_env_strings(
    monkeypatch: pytest.MonkeyPatch, env_value: str, expected: bool
) -> None:
    from typer.testing import CliRunner

    from eero_exporter.config import envvar_name as _env

    monkeypatch.setenv(_env("--include-devices"), env_value)
    # Use `serve --help`'s underlying param resolution indirectly via a
    # minimal click Context to avoid needing a full session/server setup:
    click_app = typer.main.get_command(app)
    assert isinstance(click_app, click.Group)
    serve_cmd = click_app.commands["serve"]
    ctx = serve_cmd.make_context("serve", [], resilient_parsing=True)
    assert ctx.params["include_devices"] is expected

    # CliRunner import kept to ensure this module's fixture style matches
    # the rest of the suite (str usage below silences an unused-import
    # warning if the direct check above is ever removed).
    assert CliRunner is not None


# ---------------------------------------------------------------------------
# describe_options()
# ---------------------------------------------------------------------------


def test_describe_options_lists_every_typer_option() -> None:
    described = list(describe_options())
    expected_count = len(_iter_click_options())
    assert len(described) == expected_count


def test_describe_options_includes_session_file_for_every_relevant_command() -> None:
    described = list(describe_options())
    commands_with_session_file = {row.command for row in described if row.flag == "--session-file"}
    assert commands_with_session_file >= {
        "login",
        "logout",
        "validate",
        "status",
        "test",
        "serve",
        "session-info",
    }


def test_describe_options_env_var_matches_helper() -> None:
    for row in describe_options():
        assert row.env_var == envvar_name(row.flag) or row.env_var.startswith(
            "EERO_EXPORTER_PROBE_"
        )


# ---------------------------------------------------------------------------
# include_admin_networks
# ---------------------------------------------------------------------------


def test_include_admin_networks_defaults_to_false() -> None:
    assert ExporterConfig().include_admin_networks is False
    assert ExporterConfig().to_dict()["include_admin_networks"] is False


def test_include_admin_networks_env_var_name() -> None:
    assert envvar_name("--include-admin-networks") == "EERO_EXPORTER_INCLUDE_ADMIN_NETWORKS"


def test_include_admin_networks_yaml_and_cli_precedence(tmp_path: Path) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"include_admin_networks": True}))

    from_yaml = ExporterConfig.from_file(path)
    assert from_yaml.include_admin_networks is True
    # Not provided on the CLI/env -> YAML stays; an explicit --no-... wins.
    assert from_yaml.merge_overrides(include_admin_networks=None).include_admin_networks is True
    assert from_yaml.merge_overrides(include_admin_networks=False).include_admin_networks is False


def test_include_admin_networks_cli_flag_is_declared() -> None:
    options = {o.flag: o for o in describe_options() if o.command == "serve"}
    option = options["--include-admin-networks"]
    assert option.env_var == "EERO_EXPORTER_INCLUDE_ADMIN_NETWORKS"
    assert option.yaml_key == "include_admin_networks"


# ---------------------------------------------------------------------------
# Premium gating options
# ---------------------------------------------------------------------------

_PREMIUM_FLAGS = {
    "--include-premium-insights": "EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS",
    "--include-premium-channel-utilization": "EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION",
    "--premium-backoff-max": "EERO_EXPORTER_PREMIUM_BACKOFF_MAX",
}


def test_premium_gating_defaults() -> None:
    config = ExporterConfig()
    assert config.include_premium is True
    assert config.include_premium_insights is True
    assert config.include_premium_channel_utilization is True
    assert config.premium_backoff_max == 86400


@pytest.mark.parametrize(("flag", "expected"), sorted(_PREMIUM_FLAGS.items()))
def test_premium_gating_env_var_names(flag: str, expected: str) -> None:
    assert envvar_name(flag) == expected


def test_premium_gating_options_are_declared_with_derived_envvars() -> None:
    described = {row.flag: row for row in describe_options() if row.command == "serve"}
    for flag, env_var in _PREMIUM_FLAGS.items():
        assert described[flag].env_var == env_var
        assert described[flag].yaml_key == flag.removeprefix("--").replace("-", "_")
        assert described[flag].help
    # No alias such as EERO_EXPORTER_NO_PREMIUM: one env var per option.
    assert not any(row.env_var.endswith("NO_PREMIUM") for row in described.values())


def test_premium_gating_to_dict_and_yaml_round_trip(tmp_path: Path) -> None:
    config = ExporterConfig(
        include_premium_insights=False,
        include_premium_channel_utilization=False,
        premium_backoff_max=0,
    )
    as_dict = config.to_dict()
    assert as_dict["include_premium_insights"] is False
    assert as_dict["include_premium_channel_utilization"] is False
    assert as_dict["premium_backoff_max"] == 0

    path = tmp_path / "config.yml"
    config.save(path)
    loaded = ExporterConfig.from_file(path)
    assert loaded.include_premium_insights is False
    assert loaded.include_premium_channel_utilization is False
    assert loaded.premium_backoff_max == 0


def test_premium_gating_yaml_keys_load(tmp_path: Path) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"include_premium_insights": False, "premium_backoff_max": 600}))
    loaded = ExporterConfig.from_file(path)
    assert loaded.include_premium_insights is False
    assert loaded.include_premium_channel_utilization is True
    assert loaded.premium_backoff_max == 600


def test_premium_gating_precedence_yaml_then_override() -> None:
    base = ExporterConfig(include_premium_insights=False, premium_backoff_max=600)
    assert base.merge_overrides(include_premium_insights=None).include_premium_insights is False
    assert base.merge_overrides(include_premium_insights=True).include_premium_insights is True
    assert base.merge_overrides(premium_backoff_max=0).premium_backoff_max == 0


@pytest.mark.parametrize("bad", [-1, -86400, 1.5, "10", True])
def test_negative_or_non_int_backoff_is_rejected(bad: object) -> None:
    with pytest.raises(ValueError, match="premium_backoff_max"):
        ExporterConfig(premium_backoff_max=bad)  # type: ignore[arg-type]


def test_negative_backoff_in_yaml_falls_back_to_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"premium_backoff_max": -5}))
    assert ExporterConfig.from_file(path).premium_backoff_max == 86400


def _serve_config(
    tmp_path: Path,
    args: list[str] | None = None,
    env: dict[str, str] | None = None,
    yaml_data: dict[str, object] | None = None,
) -> ExporterConfig:
    """Run the real `serve` command with `run_server` stubbed; return its config."""
    from unittest.mock import patch

    from typer.testing import CliRunner

    session = tmp_path / "session.json"
    session.write_text("{}")
    argv = ["serve", "--session-file", str(session)]
    if yaml_data is not None:
        config_path = tmp_path / "config.yml"
        config_path.write_text(yaml.dump(yaml_data))
        argv += ["--config-file", str(config_path)]
    captured: list[ExporterConfig] = []
    with patch("eero_exporter.cli.run_server", side_effect=captured.append):
        result = CliRunner().invoke(app, argv + (args or []), env=env)
    assert result.exit_code == 0, result.output
    return captured[0]


def test_serve_reads_include_premium_false_from_the_env_var(tmp_path: Path) -> None:
    config = _serve_config(tmp_path, env={"EERO_EXPORTER_INCLUDE_PREMIUM": "false"})
    assert config.include_premium is False
    assert config.include_premium_insights is True


def test_serve_reads_product_flags_and_backoff_from_env(tmp_path: Path) -> None:
    config = _serve_config(
        tmp_path,
        env={
            "EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS": "false",
            "EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION": "0",
            "EERO_EXPORTER_PREMIUM_BACKOFF_MAX": "0",
        },
    )
    assert config.include_premium_insights is False
    assert config.include_premium_channel_utilization is False
    assert config.premium_backoff_max == 0


def test_serve_cli_flags_beat_env_and_yaml(tmp_path: Path) -> None:
    config = _serve_config(
        tmp_path,
        args=["--include-premium-insights", "--premium-backoff-max", "30", "--no-premium"],
        env={
            "EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS": "false",
            "EERO_EXPORTER_PREMIUM_BACKOFF_MAX": "99",
        },
        yaml_data={"include_premium_insights": False, "premium_backoff_max": 5},
    )
    assert config.include_premium_insights is True
    assert config.premium_backoff_max == 30
    assert config.include_premium is False


def test_serve_env_beats_yaml(tmp_path: Path) -> None:
    config = _serve_config(
        tmp_path,
        env={"EERO_EXPORTER_PREMIUM_BACKOFF_MAX": "99"},
        yaml_data={"premium_backoff_max": 5, "include_premium_channel_utilization": False},
    )
    assert config.premium_backoff_max == 99
    assert config.include_premium_channel_utilization is False  # YAML survives


def test_serve_rejects_negative_backoff(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    session = tmp_path / "session.json"
    session.write_text("{}")
    result = CliRunner().invoke(
        app, ["serve", "--session-file", str(session), "--premium-backoff-max", "-1"]
    )
    assert result.exit_code == 2  # a usage error from the option's own `min`


# ---------------------------------------------------------------------------
# collection_interval validation
#
# A zero/negative interval makes `collection_loop`'s wait expire
# immediately, so cycles run back-to-back and hammer the eero API; a
# non-int (e.g. a quoted YAML string) crashes the wait outright.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [0, -1, -60, 1.5, "60", True])
def test_non_positive_or_non_int_collection_interval_is_rejected(bad: object) -> None:
    with pytest.raises(ValueError, match="collection_interval"):
        ExporterConfig(collection_interval=bad)  # type: ignore[arg-type]


def test_collection_interval_override_is_validated() -> None:
    with pytest.raises(ValueError, match="collection_interval"):
        ExporterConfig().merge_overrides(collection_interval=0)


def test_zero_collection_interval_in_yaml_falls_back_to_defaults(tmp_path: Path) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"collection_interval": 0}))
    assert ExporterConfig.from_file(path).collection_interval == 60


def test_serve_rejects_zero_interval(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    session = tmp_path / "session.json"
    session.write_text("{}")
    result = CliRunner().invoke(app, ["serve", "--session-file", str(session), "--interval", "0"])
    assert result.exit_code == 2  # a usage error from the option's own `min`


def test_serve_rejects_zero_interval_from_env(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    session = tmp_path / "session.json"
    session.write_text("{}")
    result = CliRunner().invoke(
        app,
        ["serve", "--session-file", str(session)],
        env={"EERO_EXPORTER_INTERVAL": "0"},
    )
    assert result.exit_code == 2


# ---------------------------------------------------------------------------
# from_file: one bad setting must not discard the rest of the file
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "bad"),
    [
        ("collection_interval", 0),
        ("collection_interval", 1.5),
        ("collection_interval", float("inf")),
        ("collection_interval", "60"),
        ("collection_interval", None),
        ("premium_backoff_max", -5),
        ("data_usage_periods", ["not-a-period"]),
        ("data_usage_periods", 7),
        ("session_file", 7),
    ],
)
def test_invalid_yaml_value_only_resets_that_setting(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, key: str, bad: object
) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({"port": 9999, key: bad, "wan_burst": True}))

    with caplog.at_level("WARNING"):
        loaded = ExporterConfig.from_file(path)

    assert loaded == ExporterConfig(port=9999, wan_burst=True)
    assert f"Ignoring invalid setting '{key}'" in caplog.text


@pytest.mark.parametrize("unknown", ["colection_interval", 5])
def test_unknown_yaml_key_is_skipped(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, unknown: object
) -> None:
    path = tmp_path / "config.yml"
    path.write_text(yaml.dump({unknown: 30, "port": 9999}, sort_keys=False))

    with caplog.at_level("WARNING"):
        loaded = ExporterConfig.from_file(path)

    assert loaded == ExporterConfig(port=9999)
    assert f"Ignoring unknown setting {unknown!r}" in caplog.text
    assert "30" not in caplog.text.split(str(path))[-1]  # the value is never logged


def test_whole_number_floats_in_yaml_are_accepted(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "config.yml"
    path.write_text("collection_interval: 30.0\npremium_backoff_max: 600.0\n")

    with caplog.at_level("WARNING"):
        loaded = ExporterConfig.from_file(path)

    assert (loaded.collection_interval, loaded.premium_backoff_max) == (30, 600)
    assert isinstance(loaded.collection_interval, int)
    assert caplog.text == ""


@pytest.mark.parametrize("content", [b"port: [", b"- a\n- b\n", b"just text", b"port: \xff\xfe"])
def test_unparseable_file_falls_back_to_defaults(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, content: bytes
) -> None:
    path = tmp_path / "config.yml"
    path.write_bytes(content)

    with caplog.at_level("WARNING"):
        loaded = ExporterConfig.from_file(path)

    assert loaded == ExporterConfig()
    assert "using defaults" in caplog.text
