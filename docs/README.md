# eero-prometheus-exporter documentation site

This directory holds the source of the documentation site for eero-prometheus-exporter, published at <https://eero-exporter-docs.pages.dev/>. It's an [Astro](https://astro.build/) project with the [Starlight](https://starlight.astro.build/) documentation theme. This README isn't published.

## Requirements

Node.js 22.23.4 or later (see `engines` in `package.json`). CI builds with Node.js 24.

## Commands

Run these from the `docs/` directory:

| Command | What it does |
|---|---|
| `npm ci` | Installs the exact dependency versions from `package-lock.json`. |
| `npm run dev` | Starts a local preview with live reload at `http://localhost:4321`. |
| `npm run build` | Builds the production site into `docs/dist/`, including the search index and the `llms.txt` files. |
| `npm run preview` | Serves the production build locally. |

## Where things live

| Path | Contents |
|---|---|
| `src/content/docs/` | The pages, as Markdown (`.md`) and MDX (`.mdx`). Each file's path is its URL. |
| `astro.config.mjs` | Site settings, the sidebar, and the `starlight-llms-txt` plugin with its Guides and Reference sets. |
| `src/components/` | Custom components: the home page hero, install strip, and feature grid, and the Markdown wrapper. |
| `src/styles/` | The theme and the styles for the reference pages. |
| `public/` | Static files, such as the favicon. |
| `images/` | Images used outside the site, such as the dashboard screenshot in the repository README. |

## Generated pages

Two pages are generated from the exporter's code. Don't edit them by hand: tests fail when they drift from the code.

| Page | Regenerate with (from the repository root) |
|---|---|
| `src/content/docs/reference/metrics.md` | `uv run python scripts/gen_metrics_doc.py` |
| The option tables between the `BEGIN GENERATED: options` and `END GENERATED: options` markers in `src/content/docs/configure/configuration.md` | `uv run python scripts/gen_config_doc.py` |

`tests/test_metrics_doc.py` checks both. The prose outside the markers in `configuration.md` is hand-written.

## Deployment

`.github/workflows/deploy-docs.yml` builds the site and deploys `docs/dist/` to the Cloudflare Pages project `eero-exporter-docs` on every push to `master` that changes `docs/**` or the workflow file. It can also be started manually. A documentation-only change doesn't cut a release of the exporter.

## Writing guidelines

- Write in the second person, present tense, and active voice, with sentence-case headings.
- Use root-relative internal links with a trailing slash, such as `/configure/docker/`.
- Use only placeholder values in examples: `you@example.com`, `+15555550100`, `YOUR-NETWORK-ID`, MAC addresses `00:00:5e:00:53:xx`, IPv4 `192.0.2.x`, IPv6 `2001:db8::`, and the host `exporter.example.com`.
- Check every metric name, flag, environment variable, and default against the code; the code wins.
