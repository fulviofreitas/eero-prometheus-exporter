"""Generated documentation must match the code it is generated from.

``docs/src/content/docs/reference/metrics.md`` is rendered by
``scripts/gen_metrics_doc.py`` from the metrics registry, and the option tables
in ``docs/src/content/docs/configure/configuration.md`` are rendered by
``scripts/gen_config_doc.py`` from the Typer command tree. These tests fail
when either page drifts from the code, so CI forces a regeneration whenever a
metric, flag, env var, or default changes.
"""

from __future__ import annotations

import importlib.util
from dataclasses import fields
from pathlib import Path
from types import ModuleType

import pytest
from prometheus_client import CollectorRegistry

from eero_exporter import metrics as m
from eero_exporter.cli import describe_options
from eero_exporter.config import ExporterConfig

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
DOCS = REPO_ROOT / "docs" / "src" / "content" / "docs"
METRICS_PAGE = DOCS / "reference" / "metrics.md"
CONFIG_PAGE = DOCS / "configure" / "configuration.md"

REGENERATE_HINT = "regenerate with: uv run python scripts/{script}"


def _load_script(name: str) -> ModuleType:
    """Import a ``scripts/*.py`` file as a module without a package."""
    path = SCRIPTS / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None, path
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def gen_metrics_doc() -> ModuleType:
    return _load_script("gen_metrics_doc.py")


@pytest.fixture(scope="module")
def gen_config_doc() -> ModuleType:
    return _load_script("gen_config_doc.py")


class TestMetricsPage:
    def test_committed_page_matches_generator_output(self, gen_metrics_doc: ModuleType) -> None:
        expected = gen_metrics_doc.render()
        actual = METRICS_PAGE.read_text(encoding="utf-8")
        assert actual == expected, REGENERATE_HINT.format(script="gen_metrics_doc.py")

    def test_every_registry_metric_is_documented(self) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        missing = [p.name for p in m.describe_metrics() if f"\n### `{p.name}`\n" not in page]
        assert not missing, f"metrics missing from the metrics page: {missing}"

    def test_info_entries_show_the_exposed_sample_name(self, gen_metrics_doc: ModuleType) -> None:
        # prometheus_client appends `_info` to info metrics on exposition; the
        # page must give readers the name they can actually query.
        config = ExporterConfig()
        for field in fields(config):
            if field.name.startswith("include_") and isinstance(getattr(config, field.name), bool):
                setattr(config, field.name, True)
        config.wan_burst = True
        registry = CollectorRegistry()
        m.register_metrics(config, registry)
        exposed = {family.name + "_info" for family in registry.collect() if family.type == "info"}
        page = METRICS_PAGE.read_text(encoding="utf-8")
        for row in m.describe_metrics():
            if row.type != "info":
                continue
            name = gen_metrics_doc.exposed_name(row)
            assert name in exposed, (row.name, name)
            assert f"- **Query as:** `{name}`" in page, row.name

    def test_every_metric_entry_has_help_text_and_a_unit(self, gen_metrics_doc: ModuleType) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        rows = m.describe_metrics()
        help_texts = gen_metrics_doc.collect_help(rows)
        entries = {chunk.split("`", 1)[0]: chunk for chunk in page.split("\n### `")[1:]}
        assert set(entries) == {row.name for row in rows}
        for row in rows:
            help_text = help_texts[row.name]
            assert help_text.strip(), row.name
            entry = entries[row.name]
            assert gen_metrics_doc.help_sentence(help_text) in entry, row.name
            assert "\n- **Unit:** " in entry, row.name
            assert "\n- **Labels:** " in entry, row.name
            assert "\n- **Tier:** " in entry, row.name
            assert "\n- **Source:** " in entry, row.name

    def test_only_the_burst_family_carries_the_burst_tag(self) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        burst = {row.name for row in m.describe_metrics() if row.family == "wan_burst"}
        assert burst
        for chunk in page.split("\n### `")[1:]:
            name = chunk.split("`", 1)[0]
            tagged = "api-tag--burst" in chunk.split("\n- **Labels:**", 1)[0]
            assert tagged == (name in burst), name

    def test_page_never_says_observed_spec(self) -> None:
        for page in (METRICS_PAGE, CONFIG_PAGE):
            assert "observed spec" not in page.read_text(encoding="utf-8").lower()

    def test_pages_start_with_starlight_frontmatter(self) -> None:
        for page in (METRICS_PAGE, CONFIG_PAGE):
            text = page.read_text(encoding="utf-8")
            assert text.startswith("---\n"), page
            frontmatter = text.split("\n---\n", 1)[0]
            assert "\ntitle: " in frontmatter, page
            assert "\ndescription: " in frontmatter, page

    def test_every_removed_metric_is_in_the_appendix(self) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        appendix = page[page.index("## Removed in 4.0.0") :]
        missing = sorted(name for name in m.REMOVED_IN_4_0_0 if f"| `{name}` |" not in appendix)
        assert not missing, f"removed metrics missing from the appendix: {missing}"

    def test_every_status_value_is_documented(self) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        missing = sorted(status for status in m.API_STATUS_VALUES if f"| `{status}` |" not in page)
        assert not missing

    def test_declared_metric_count_is_stated(self) -> None:
        page = METRICS_PAGE.read_text(encoding="utf-8")
        assert f"**{len(m.describe_metrics())} metrics**" in page

    def test_generator_metadata_covers_the_registry(self, gen_metrics_doc: ModuleType) -> None:
        # render() raises SystemExit when a family/tier/status/removed name is
        # unmapped; calling it directly makes the failure mode explicit.
        gen_metrics_doc.render()
        assert set(m.FAMILY_TIER.values()) <= set(gen_metrics_doc.TIER_TABLE)
        assert {p.family for p in m.describe_metrics()} <= set(gen_metrics_doc.FAMILY_TITLES)


class TestConfigurationPage:
    def test_committed_block_matches_generator_output(self, gen_config_doc: ModuleType) -> None:
        text = CONFIG_PAGE.read_text(encoding="utf-8")
        actual = gen_config_doc.extract_block(text)
        expected = gen_config_doc.render_block()
        assert actual == expected, REGENERATE_HINT.format(script="gen_config_doc.py")

    def test_every_option_and_env_var_is_documented(self) -> None:
        page = CONFIG_PAGE.read_text(encoding="utf-8")
        for option in describe_options():
            assert f"`{option.flag}`" in page, option
            assert f"`{option.env_var}`" in page, option

    def test_no_home_directory_leaks_into_the_page(self) -> None:
        page = CONFIG_PAGE.read_text(encoding="utf-8")
        assert str(Path.home()) not in page

    def test_legacy_speed_test_options_are_gone(self) -> None:
        page = CONFIG_PAGE.read_text(encoding="utf-8")
        assert "include_speed_test" not in page
        assert "speed_test_interval" not in page
