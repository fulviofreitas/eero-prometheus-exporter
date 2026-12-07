---
title: Contributing
description: How to report a problem with eero-prometheus-exporter, propose a change, write commit messages that pass commitlint, sign off commits, run the checks, change the documentation, and how releases are cut from commit types.
---

Bug reports, metric requests, documentation fixes, and code changes are welcome. Report a problem with an issue, and propose a change with a pull request.

## Report a problem

Open an issue in the [GitHub repository](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/new/choose). The issue form asks for:

- The kind of issue: a bug, a missing or wrong metric value, an authentication problem, performance, Docker or Kubernetes, a question, or a feature or metric request.
- What happened and what you expected.
- The affected metric, if any, and its output from `curl -s http://localhost:10052/metrics | grep <metric_name>`.
- The exporter's logs. For more detail, set `EERO_EXPORTER_LOG_LEVEL=DEBUG` and restart.
- The exporter version (`eero-exporter version`, or the image tag) and how you run it.

For a missing or wrong metric, attach the Markdown summary of the read-only probe; see [Report a bug](/help/troubleshooting/#report-a-bug).

:::caution[Remove your data first]
Before you post, replace session tokens, cookies, verification codes, IP addresses, MAC addresses, serial numbers, network and device names, and hostnames with placeholders. Never attach your session file.
:::

## Propose a change

1. Fork the repository and create a branch from `master`.
2. Set up the development environment and make your change; see [Development](/project/development/).
3. Run the checks in [Run the checks](#run-the-checks).
4. Commit with a [Conventional Commits](https://www.conventionalcommits.org/) message, signed off.
5. Open a pull request against `master`. Describe what changes and why, and link the issue, for example `Closes #123`.

### Sign off every commit

The pull request template asks that every commit carry a `Signed-off-by` line, per the [Developer Certificate of Origin](https://developercertificate.org/). Let Git add it from your configured identity:

```bash
git commit -s -m "fix(collector): skip eeros without an id"
```

## Write commit messages

Commit messages follow Conventional Commits, and `commitlint` checks every commit in a pull request. The rules in `commitlint.config.js` are:

- The header is `type(scope): subject`. The scope is optional.
- The type is lowercase and one of `feat`, `fix`, `perf`, `refactor`, `docs`, `style`, `test`, `chore`, `ci`, `build`, or `revert`.
- The subject isn't empty and doesn't end with a period.
- The header is at most 100 characters.
- Each line of the body and the footer is at most 200 characters.

For a breaking change, add `!` after the type, as in `feat!: ...`, or add a `BREAKING CHANGE:` footer.

## Run the checks

Run the same checks as CI before you push:

```bash
uv run ruff check src/ tests/ scripts/
uvx black --check src/ tests/
uvx isort --check-only src/ tests/
uv run mypy src/
uv run pytest -q
```

Format with Black and isort, not with `ruff format`. If you changed a metric, an option, or the dashboard generator, regenerate the generated files first; see [Generated files](/project/development/#generated-files).

## Documentation changes

The documentation site lives in `docs/`, and its pages are Markdown and MDX files under `docs/src/content/docs/`. To change a page, edit its file and preview the site locally:

```bash
cd docs
npm ci
npm run dev
```

Two pages are generated from the code. Don't edit them by hand; change the code and regenerate them:

- `reference/metrics.md` comes from the metrics registry. Run `uv run python scripts/gen_metrics_doc.py`.
- The option tables between the markers in `configure/configuration.md` come from the CLI. Run `uv run python scripts/gen_config_doc.py`. The prose outside the markers is hand-written, and you can edit it.

Follow the writing style of the existing pages: second person, present tense, active voice, and sentence-case headings. In every example, use placeholders such as `you@example.com`, `YOUR-NETWORK-ID`, and MAC addresses in `00:00:5e:00:53:xx`, never real values.

After a pull request merges, every push to `master` that changes `docs/` deploys the site to Cloudflare Pages.

## How releases are cut

semantic-release cuts a release from `master` after CI passes. It reads the commit types since the last release to choose the next version:

| Commit | Release |
|---|---|
| `feat` | Minor |
| `fix`, `perf`, `refactor` | Patch |
| `docs(README)` | Patch |
| Any other `docs`, and `style`, `chore`, `test`, `ci` | None |
| `!` after the type, or a `BREAKING CHANGE` footer | Major |

A release updates `CHANGELOG.md`, tags the version as `v<version>`, publishes the package to PyPI, and publishes a container image. A documentation-only change doesn't cut a release, unless its scope is `README`.

## Related pages

- [Development](/project/development/): set up, test, and generate.
- [Release and migration notes](/project/migration/): what past releases changed.
- [Troubleshooting](/help/troubleshooting/): check whether your problem has a known fix before you open an issue.
