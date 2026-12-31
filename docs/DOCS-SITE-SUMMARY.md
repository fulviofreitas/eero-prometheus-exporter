# Documentation site summary

This file records how the eero-prometheus-exporter documentation site was built, verified, and
deployed, and how it replaced the GitHub wiki. It lives outside `src/content/docs/`, so the
site doesn't publish it.

- Live site: <https://eero-exporter-docs.pages.dev/>
- Source: `docs/` (Astro 7, Starlight 0.43, static output)
- Deployment: `.github/workflows/deploy-docs.yml` to the Cloudflare Pages project
  `eero-exporter-docs`

## What changed

### Added

- A Starlight site in `docs/`, scaffolded from the official Starlight template and moved into
  `docs/` around the existing `docs/images/` folder, which stays where it was because the README
  and `scripts/render_dashboard_preview.py` use it.
- The eero-api documentation design system, ported with only names and copy changed:
  - `src/styles/theme.css`, `site.css`, and `reference.css`, with the same tokens: dark
    background `#0a0d12`, accent `#2ee59d` (dark) and `#047857` (light), cyan `#22c8ee`, and an
    opaque header (`--sl-color-bg-nav` at 0.98 alpha in both themes).
  - Space Grotesk, Inter, and JetBrains Mono, bundled through fontsource.
  - `Hero.astro`, which frames a crop of the Grafana dashboard preview
    (`src/assets/dashboard-overview.png`) in the terminal-window chrome.
  - `InstallStrip.astro` (pip, Docker, and Docker Compose, each with a copy button),
    `FeatureGrid.astro` (six exporter features), and `MarkdownContent.astro`.
  - The eero-api logo and favicon, relabeled `eero-exporter`.
  - New `api-tag` variants for the metrics reference: `gauge`, `counter`, `info`, `verified`,
    `documented`, `inferred`, and `burst`, plus the existing `deprecated`. No `histogram`
    variant exists, because the registry declares no histograms. Every variant has a text
    contrast ratio of at least 6.8:1 in both themes.
- 23 content pages (about 38,800 words, including the generated metrics reference).
- `starlight-llms-txt`, which publishes `/llms.txt`, `/llms-full.txt`, `/llms-small.txt`,
  `/_llms-txt/guides.txt`, and `/_llms-txt/reference.txt`.
- `.github/workflows/deploy-docs.yml`.
- `.dockerignore`, which keeps `docs/` (including `node_modules/`) out of the Docker build
  context.

### Structure

| Sidebar group | Pages |
|---|---|
| Start here | Introduction, Installation, Quick start |
| Configure | Authentication and sessions, Configuration (generated option tables), Docker, Security |
| Guides | Scrape with Prometheus, Import the Grafana dashboard, Alerting and recording rules, Reduce cardinality, Upgrade from 3.x, Recipes |
| Reference | Metrics (generated), CLI, HTTP endpoints |
| Help (collapsed) | FAQ, Troubleshooting |
| Project (collapsed) | Release and migration notes, Development, Contributing, Use with AI agents, Changelog (external link, opens in a new tab) |

### Changed

- `scripts/gen_metrics_doc.py` and `scripts/gen_config_doc.py` now write site pages. For
  details, see [Generator retargeting](#generator-retargeting).
- `tests/test_metrics_doc.py` checks the new paths and adds checks for frontmatter, help text,
  units, the `burst` tag, info-metric exposed names, and the banned phrase list.
- `README.md`: the header links, the 3.x upgrade callout, its removed-metrics link, and the
  Documentation section point at the site.
- `pyproject.toml`: `[project.urls] Documentation` points at the site, and ruff, black, isort,
  and mypy exclude `docs/`.
- `.codacy.yaml`: `docs/**` is excluded, which covers `docs/package-lock.json`.
- `.github/workflows/ci.yml`: the docs-only filter is `^docs/` instead of `^(docs|wiki)/`, and
  a new `GENERATED` pattern makes a change to either generated page run the full pipeline.
- `.github/renovate.json5`: the dead eero-api wiki link now points at
  <https://eero-api-docs.pages.dev/project/deprecations/>, which returned HTTP 200. It was the
  only eero-api wiki link in the file.
- `.gitignore`: a local tool-output folder that must never be committed is ignored explicitly.
- `src/eero_exporter/`: comment, docstring, and help-text changes only, with no behavior
  change:
  - Wiki links in `cli.py`, `config.py`, `metrics.py`, `probe.py`, and `server.py` (the index
    page's Documentation link) point at the site or at the eero-api documentation.
  - Help text that the generated pages publish was corrected: internal document references
    (two section numbers, one decision ID, and a section reference in one metric's HELP) were
    removed; the
    `--include-data-usage` cost now says "per collection cycle" instead of "~9 API calls per
    scrape"; `eero_exporter_last_collection_timestamp_seconds` now says it updates after every
    cycle, whether or not it succeeded; and the `eero_ethernet_port_neighbor` HELP uses US
    spelling.

### Removed

- `wiki/` (nine pages) and `.github/workflows/sync-wiki.yml`.

## Wiki retirement

| Wiki page | Where the content went |
|---|---|
| Home | `index.mdx`, `getting-started/introduction`; the Grafana import section went to `guides/grafana` and `help/faq` |
| Installation | `getting-started/installation`, `getting-started/quick-start`, `configure/authentication`, `reference/endpoints`, `guides/upgrade-from-3x` |
| Docker | `configure/docker`, `configure/authentication`, `guides/upgrade-from-3x` |
| CLI-Reference | `reference/cli`, `configure/authentication`, `configure/security` |
| Configuration | `configure/configuration` (prose plus generated tables), `guides/prometheus`, `guides/cardinality`, `guides/alerting` |
| Security | `configure/security`, `configure/authentication` (multi-admin networks) |
| Troubleshooting | `help/troubleshooting`, `help/faq`, `guides/upgrade-from-3x` (rollback) |
| Development | `project/development`, `project/contributing`, `configure/security`, `guides/alerting` |
| Metrics | `reference/metrics` (generated) |

The GitHub wiki itself is still enabled. A maintainer turns it off in the repository settings
(**Settings** > **General** > **Features** > **Wikis**).

## Generator retargeting

| Generator | Old output | New output |
|---|---|---|
| `scripts/gen_metrics_doc.py` | `wiki/Metrics.md` | `docs/src/content/docs/reference/metrics.md` (whole page) |
| `scripts/gen_config_doc.py` | `wiki/Configuration.md` | the block between `<!-- BEGIN GENERATED: options -->` and `<!-- END GENERATED: options -->` in `docs/src/content/docs/configure/configuration.md` |

Changes to `gen_metrics_doc.py`:

- It emits Starlight frontmatter (`title`, `description`, and a table of contents limited to
  level-2 headings).
- Each of the 206 metrics has its own `###` entry with type and evidence tags, help text,
  labels, unit, tier, and source path. Info entries add a **Query as** line with the exposed
  `_info` name, because `prometheus_client` appends `_info` on exposition.
- It reads help text from a private `CollectorRegistry` with every family registered, so
  `src/` needed no API change, and it exits if a metric has no help text.
- It derives units from name suffixes with an explicit table.
- Static text follows Google developer documentation style. The `documented` evidence level
  points at the eero-api documentation site instead of "the eero-api SDK or its wiki".
- The PromQL example that filtered device usage on `period="day"` now uses
  `period="current"`, the only value the collector sets for that metric.

`gen_config_doc.py` changed only its target and docstring; the marker-based replacement is
unchanged, so the hand-written prose around the tables survives regeneration.

### Regenerate the generated pages

1. Install the development environment:

   ```bash
   uv sync --frozen --extra dev
   ```

2. After you change `src/eero_exporter/metrics.py`, regenerate the metrics reference:

   ```bash
   uv run python scripts/gen_metrics_doc.py
   ```

3. After you change a CLI option, an environment variable, or a default, regenerate the option
   tables:

   ```bash
   uv run python scripts/gen_config_doc.py
   ```

4. Run the drift tests:

   ```bash
   uv run pytest tests/test_metrics_doc.py tests/test_dashboard.py
   ```

5. Commit the regenerated pages with the code change. CI fails if the committed pages differ
   from the generator output.

## Verification

| Check | Result |
|---|---|
| `npm run build` | 24 pages; Pagefind index built; `llms.txt`, `llms-full.txt`, `llms-small.txt`, and two `/_llms-txt/` files present |
| Internal links and anchors in `dist/` (custom HTML parser) | 2,143 links and 1,179 anchors checked, 0 errors |
| Sidebar entries served from the root of `dist/` | 22 of 22 return HTTP 200, plus the home page, the five `llms` files, and Pagefind |
| `npm ci` from a clean copy of `package.json` and `package-lock.json` | Succeeds |
| Generators run twice | Second run changes nothing |
| `uv run pytest` (Python 3.14 and 3.12) | 1,142 passed on each |
| `tests/test_metrics_doc.py` and `tests/test_dashboard.py` | 15 and 226 passed |
| ruff check, black, isort, mypy | Clean |
| PromQL (`promtool check rules`) | Alert file: 21 rules; guide expressions: 25 rules; independent review of every page: 48 query expressions; all succeed |
| YAML | 11 blocks parse; four Prometheus configs pass `promtool check config` |
| Metric and label names (independent reviewer) | Every `eero_*` name and label on the site exists in the registry; PromQL uses the exposed `_info` and `_total` forms |
| `actionlint` and `zizmor --offline` | Clean on `deploy-docs.yml`; no new findings on `ci.yml` |
| Hard-constraint grep (docs source, `dist/`, `llms` files, generators, README diff, workflows) | 0 hits |
| PII grep | Only placeholders: `you@example.com`, `+15555550100`, `00:00:5e:00:53:01`, `192.0.2.10`, `2001:db8::`, and `YOUR-*-ID` values |
| Screenshots (home, a guide, the metrics reference; light and dark; home at 375 px) | No horizontal scroll (`scrollWidth` equals the viewport width); header stays opaque after scrolling; no third-party requests |

The independent accuracy review reported 8 factual errors, 2 internal-reference hits, 8 style
issues, and 17 minor items. All errors and internal-reference hits are fixed; see
[Exporter findings not fixed](#exporter-findings-not-fixed) for the items left in the code.

### Images

`docs/images/grafana-dashboard.png` passed the visual check: `render_dashboard_preview.py`
renders it from a fictional network (eeros named Bedroom, Garage, Living Room, and Office; ISP
"Example ISP"; IP addresses in `192.0.2.0/24`). The hero uses a crop of its overview section.
No image was rejected.

## Deployment decisions

- **Static output only.** No `@astrojs/cloudflare` adapter, no server rendering, and no
  committed Wrangler configuration.
- **Direct Upload project.** The Pages project `eero-exporter-docs` was created through the
  Cloudflare API with production branch `master` and no Git integration. Its subdomain is
  `eero-exporter-docs.pages.dev`, and `site` in `astro.config.mjs` has no `base`.
- **Credentials.** The repository secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`
  were set from standard input. No `CLOUDFLARE_*` secret existed before.
- **Workflow.** `deploy-docs.yml` is adapted from the eero-api `deploy.yml` with the same
  pinned action SHAs. It runs on pushes to `master` that change `docs/**` or the workflow
  file, and on manual dispatch. It uses a non-cancelling `-production` concurrency group,
  `permissions: {}` at the top level, `contents: read` and `deployments: write` on the job,
  checkout without persisted credentials, Node 26 without a dependency cache, and a pinned
  Wrangler version.
- **Releases and the image.** `release.yml` and `docker-publish.yml` run through
  `workflow_run` chains, which don't support path filters. A `docs:` commit (without the
  `README` scope) matches no release rule in `.releaserc.json`, so semantic-release publishes
  nothing, no `release-published` artifact exists, and the Docker job skips. A
  `docs(README):` commit would cut a patch release.
- **Local builds only.** This container's CPU lacks AVX, so local builds used the WASI Astro
  compiler binding and a Pagefind 1.5.2 binary. CI needs neither.

## Exporter findings not fixed

The writers and the reviewer found these differences between the old wiki and the code, or
problems in the code itself. The site documents what the code does; the code is unchanged.

- **Exported identifiers.** The wiki said that serial numbers, MAC addresses, gateway IP
  addresses, and free-text fields never reach `/metrics`. In the code, `eero_eero_info` carries
  `serial`, `mac_address`, and `ip_address`; `eero_device_info` carries `ip` and `hostname`;
  `eero_network_info` carries `gateway_ip`; and the guest network name and port-forward
  descriptions are exported. The label denylist test checks declared label names only, not
  info-metric fields.
- **`eero_exporter_last_collection_timestamp_seconds`** advances after failed cycles too. Its
  help text is corrected, but alerts that assume "last success" need
  `eero_up` instead. No metric records the time of the last successful cycle.
- **`eero_exporter_scrape_errors_total`** series aren't initialized at 0, so `increase()` misses
  the first error of each type.
- **YAML config file.** `metrics_path` and `timeout` are accepted but never read; `~` in
  `session_file` isn't expanded; and one unknown key or bad value discards the whole file with a
  warning.
- **Docker image.** The default command passes `--host` and `--port`, so
  `EERO_EXPORTER_HOST`, `EERO_EXPORTER_PORT`, and the YAML `host` and `port` keys have no effect
  unless you replace the command.
- **IPv4 only.** The HTTP server can't bind `::`.
- **`test` command.** It ignores the YAML file and the `serve` environment variables.
- **Premium gating.** The `per_profile` tier's DNS policy read isn't covered by the entitlement
  gate, backoff, or `--no-premium`.
- **Code-derived text.** Some metric help strings start with "Eero" and use "WiFi"; dashboard
  panel titles use "utilisation" and "neighbours"; some `source` strings say "on the probed
  mesh". The site quotes them unchanged.
- **Issue template.** `.github/ISSUE_TEMPLATE/issue_report.yml` uses port 9099 and
  `LOG_LEVEL=DEBUG` instead of 10052 and `EERO_EXPORTER_LOG_LEVEL`.
- **Image tags.** The repository doesn't show the exact version-tag format that the reusable
  publish workflow writes to GHCR, so the site says "one tag per release" without a format.

### Other wiki and code differences

- The required eero-api range is `>=8.5.3,<9`; the wiki said 8.0.2 and 8.4.1.
- The wiki's development page used `ruff format`; the project formats with Black and isort.
- `--wan-burst` is off by default; the wiki's metrics page said it was on.
- `--include-thread` gates nothing, and `eero_network_thread_enabled` is a core metric; the wiki
  placed the Thread read in the `unverified` tier.
- The wiki's cardinality figures (about 25 series per device, and a size table) don't match
  the registry, which gives 6 to 35 series per device with the default tiers.
- The `/auth` Content Security Policy also has `style-src 'unsafe-inline'`, and the page also
  returns HTTP 400 and 303.
- `validate -q` makes two GET requests, not one.
- No exit code 130 exists; `serve` exits 0 on SIGINT or SIGTERM, and `probe` can exit 2.
- `/health` returns 503 until the first successful collection cycle.
- The repository's `docker-compose.yml` builds the image locally instead of pulling it.
