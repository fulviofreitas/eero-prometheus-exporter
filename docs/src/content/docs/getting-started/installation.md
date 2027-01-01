---
title: Installation
description: Install eero-prometheus-exporter from PyPI, from source, or as the ghcr.io container image, check the installed version, and find the upgrade path from 3.x.
---

Install the exporter with pip, from a clone of the repository, or as a container image. Every method installs the same `eero-exporter` command.

## Prerequisites

- Python 3.12 or later (`requires-python = ">=3.12"`). Releases are tested on Python 3.12, 3.13, 3.14, and 3.15. You don't need Python on the host if you use the container image.
- An eero account with at least one network, and access to the email inbox or phone that receives its verification codes.
- The [eero-api](https://eero-api-docs.pages.dev/) SDK, version `>=8.5.3,<9`. pip installs it automatically. The exporter doesn't work with eero-api 7.x or earlier.

## Install from PyPI

The package name on PyPI is `eero-prometheus-exporter`.

1. Create and activate a virtual environment, so that the exporter's dependencies don't mix with system packages:

   ```bash
   python3 -m venv ~/.venvs/eero-exporter
   source ~/.venvs/eero-exporter/bin/activate
   ```

2. Install the package:

   ```bash
   pip install eero-prometheus-exporter
   ```

3. Check the installation:

   ```bash
   eero-exporter version
   ```

   The command prints the installed version:

   ```text
   eero-prometheus-exporter v4.10.0
   ```

If you run the exporter as a service, point the service at the `eero-exporter` executable inside the virtual environment, for example `~/.venvs/eero-exporter/bin/eero-exporter`.

## Install from source

Install from a clone to run an unreleased commit or to work on the code.

1. Clone the repository:

   ```bash
   git clone https://github.com/fulviofreitas/eero-prometheus-exporter.git
   cd eero-prometheus-exporter
   ```

2. Install the package into a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```

   If you use [uv](https://docs.astral.sh/uv/), run `uv sync --frozen` instead. It installs the exact dependency versions from `uv.lock`, the same versions that the container image ships. Then prefix commands with `uv run`, for example `uv run eero-exporter version`.

3. Check the installation:

   ```bash
   eero-exporter version
   ```

For the development dependencies and the test suite, see [Development](/project/development/).

## Run the container image

The image `ghcr.io/fulviofreitas/eero-prometheus-exporter` runs `eero-exporter serve` as the non-root user `eero`. It installs its dependencies from `uv.lock`, so every image ships the eero-api version that its release was tested with.

1. Pull the image:

   ```bash
   docker pull ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
   ```

2. Check the version:

   ```bash
   docker run --rm ghcr.io/fulviofreitas/eero-prometheus-exporter:latest version
   ```

   The image's entry point is `eero-exporter`, so the arguments after the image name are an `eero-exporter` command.

The container keeps its session file in `/home/eero/.config/eero-exporter/`, which must be a writable volume. For volumes, the first sign-in inside a container, and health checks, see [Docker](/configure/docker/).

## Run with Docker Compose

The repository's `docker-compose.yml` runs the exporter with a named volume for its session file. An optional `monitoring` profile adds Prometheus and Grafana with the bundled dashboard already provisioned. For the full setup, see [Docker Compose](/configure/docker/#run-with-docker-compose).

## Upgrade

To upgrade a pip installation within 4.x, run:

```bash
pip install -U 'eero-prometheus-exporter>=4,<5'
```

Then restart `eero-exporter serve`. For container images, pull the new tag and recreate the container.

:::caution[Upgrading from 3.x]
4.0.0 is a breaking release. It rewrites the session file in a format that 3.x can't read, removes 36 metrics, and renames some flags. Back up your session file and follow [Upgrade from 3.x](/guides/upgrade-from-3x/) before you install 4.x.
:::

## Next steps

- [Quick start](/getting-started/quick-start/): sign in and see your first metrics.
- [Authentication and sessions](/configure/authentication/): how sign-in and the session file work.
- [Docker](/configure/docker/): run the exporter in a container or with Compose.
