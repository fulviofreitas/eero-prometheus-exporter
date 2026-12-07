---
title: Docker
description: Run eero-prometheus-exporter as a container with docker run or Docker Compose, sign in inside the container, keep the session volume writable, add Prometheus and Grafana with the monitoring profile, and configure health checks and Kubernetes probes.
---

The container image runs `eero-exporter serve` as a non-root user and keeps its session file on a volume. Sign in once into that volume, and the container collects on its own from then on.

## The image

| Property | Value |
|---|---|
| Registry | `ghcr.io/fulviofreitas/eero-prometheus-exporter` |
| Tags | `latest`, and one tag per release version. `latest` moves only when a release is published, never on an ordinary merge. |
| User | `eero`, a non-root system user |
| Entry point | `eero-exporter` |
| Default command | `serve --host 0.0.0.0 --port 10052` |
| Port | `10052` |
| Session directory | `/home/eero/.config/eero-exporter/` |
| Health check | `GET http://localhost:10052/ready` every 30 seconds |

The image installs its dependencies from the repository's `uv.lock`, so it always ships the eero-api version that its release was tested with. The release workflow builds it for more than one platform, including ARM64.

To control when a major upgrade arrives, pin a version tag or an image digest instead of `latest`.

Because the entry point is `eero-exporter`, the arguments after the image name are an `eero-exporter` command. For example, `docker run --rm IMAGE version` prints the version, and `docker run --rm -it IMAGE login you@example.com` signs in.

## Give the session a writable volume

Mount a volume on `/home/eero/.config/eero-exporter`, **read-write**. The eero-api SDK rewrites the session file in place: when it migrates a 3.x file, and when it refreshes the session. It writes a temporary file next to the session file and renames it, so the directory must be writable, not only the file.

A read-only mount, or a directory that another user owns, makes the SDK log a credential-storage error on every save. If your platform can only mount the file read-only, see [Keep the session file read-only](#keep-the-session-file-read-only).

## Run with docker run

1. Create a volume for the session:

   ```bash
   docker volume create eero-config
   ```

2. Create the session in the volume. Enter the verification code when the prompt appears:

   ```bash
   docker run --rm -it \
     -v eero-config:/home/eero/.config/eero-exporter \
     ghcr.io/fulviofreitas/eero-prometheus-exporter:latest \
     login you@example.com
   ```

3. Start the exporter:

   ```bash
   docker run -d --name eero-exporter --restart unless-stopped \
     -p 10052:10052 \
     -v eero-config:/home/eero/.config/eero-exporter \
     ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
   ```

4. Check that it's collecting:

   ```bash
   curl -s http://localhost:10052/health
   ```

   After the first collection cycle, the response contains `"status": "healthy"`.

## Run with Docker Compose

The repository's `docker-compose.yml` defines the exporter and two optional services, Prometheus and Grafana, in a `monitoring` profile. As committed, the exporter service builds the image from your clone of the repository. To run the published image instead, replace its `build` and `image` keys with the registry image:

```yaml title="docker-compose.yml"
services:
  eero-exporter:
    image: ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
    container_name: eero-exporter
    hostname: eero-exporter
    restart: unless-stopped
    ports:
      - "10052:10052"
    volumes:
      # Read-write: the SDK migrates and refreshes the session file in place.
      - eero-config:/home/eero/.config/eero-exporter
    environment:
      - TZ=UTC
      # Every option has an EERO_EXPORTER_* variable, for example:
      # - EERO_EXPORTER_INTERVAL=120
      # - EERO_EXPORTER_INCLUDE_PER_EERO=true
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:10052/ready')"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s

volumes:
  eero-config:
```

1. Create the session in the volume, and enter the verification code when the prompt appears:

   ```bash
   docker compose run --rm eero-exporter login you@example.com
   ```

2. Start the exporter:

   ```bash
   docker compose up -d
   ```

3. Check the session file and the exporter's health:

   ```bash
   docker compose exec eero-exporter eero-exporter session-info
   curl -s http://localhost:10052/health
   ```

   `session-info` reports `Schema version: 2`, mode `0600`, and `Directory writable: True`.

### Add Prometheus and Grafana

The `monitoring` profile starts Prometheus and Grafana next to the exporter, from a clone of the repository:

```bash
docker compose --profile monitoring up -d
```

| Service | Port | What the repository provisions |
|---|---|---|
| `prometheus` | `9090` | `prometheus.yml`, which scrapes `eero-exporter:10052` every 60 seconds with a 30-second timeout |
| `grafana` | `3000` | A default Prometheus data source at `http://prometheus:9090`, and `grafana/eero-dashboard.json` loaded from `/var/lib/grafana/dashboards` |

The Compose file sets the Grafana administrator password to `admin` with `GF_SECURITY_ADMIN_PASSWORD`. Change it before you expose port `3000` to anyone else. For the dashboard itself, see [Import the Grafana dashboard](/guides/grafana/). For scrape settings, see [Scrape with Prometheus](/guides/prometheus/).

## Sign in inside the container

You can create or replace the session in four ways:

- **A one-off container:** `docker compose run --rm eero-exporter login you@example.com`, or the `docker run --rm -it ... login` command in [Run with docker run](#run-with-docker-run).
- **The running container:** `docker exec -it eero-exporter eero-exporter login you@example.com`. The running exporter reads the new session on its next collection cycle.
- **The browser:** turn on the `/auth` page, described next.
- **A copy of an existing session:** pipe a session file that you created elsewhere into the volume. The SDK migrates it to schema 2 on first use.

  ```bash
  docker compose run --rm -T --entrypoint sh eero-exporter -c \
    'cat > /home/eero/.config/eero-exporter/session.json && chmod 600 /home/eero/.config/eero-exporter/session.json' \
    < session.json
  ```

### Sign in from the browser

To sign in without running commands in the container, turn on the `/auth` page. Pass the shared secret through the environment, never as a command-line flag:

```yaml title="docker-compose.yml"
    environment:
      - EERO_EXPORTER_AUTH_UI=true
      - EERO_EXPORTER_AUTH_UI_TOKEN=replace-with-a-long-random-secret
```

`serve` then starts without a session file, and `http://exporter.example.com:10052/auth` walks you through the sign-in. Put the page behind TLS or on a trusted network, and see [Security](/configure/security/#browser-sign-in-page-auth) before you turn it on.

## Set options

Set any option with its `EERO_EXPORTER_*` environment variable, or mount a YAML file and point `EERO_EXPORTER_CONFIG_FILE` at it. For every variable, see [Configuration](/configure/configuration/#options-by-command).

```bash
docker run -d --name eero-exporter -p 10052:10052 \
  -v eero-config:/home/eero/.config/eero-exporter \
  -e EERO_EXPORTER_INTERVAL=120 \
  -e EERO_EXPORTER_INCLUDE_PREMIUM=false \
  ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
```

:::note[Port and host come from the default command]
The image's default command passes `--host 0.0.0.0 --port 10052` as flags, and flags take precedence over environment variables and YAML. `EERO_EXPORTER_PORT`, `EERO_EXPORTER_HOST`, and the YAML keys `port` and `host` therefore have no effect unless you replace the command. To publish the exporter on another host port, change the port mapping instead, for example `-p 9200:10052`.
:::

## Health checks

| Endpoint | Returns | Use it for |
|---|---|---|
| `/ready` | `200` whenever the HTTP server runs | Container health checks and Kubernetes liveness probes |
| `/health` | `200` when the session is valid and the last collection succeeded, `503` otherwise | Monitoring, alerting, and Kubernetes readiness probes |

Don't use `/health` as a liveness check. It returns `503` while the session is invalid, and a liveness check that fails makes the container restart in a loop without fixing the session.

The server doesn't answer `HEAD` requests; it returns `501`. Point every probe at `GET /ready` or `GET /health`. For the response bodies, see [HTTP endpoints](/reference/endpoints/).

## Use a bind mount

A bind mount works the same way as a volume, but the host directory must be writable by the container's `eero` user. The image creates that user as a system user, so look up its UID and GID first:

```bash
docker run --rm --entrypoint id ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
```

Then run `chown` on the host directory with those IDs, and mount it:

```bash
docker run -d --name eero-exporter -p 10052:10052 \
  -v /srv/eero/exporter-config:/home/eero/.config/eero-exporter \
  ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
```

## Keep the session file read-only

If your platform can't give the container a writable directory, migrate the session file to schema 2 once, on any machine with exporter 4.x, and mount only the migrated file read-only:

```bash
pip install 'eero-prometheus-exporter>=4'
eero-exporter validate --session-file ./session.json       # migrates the file to schema 2
eero-exporter session-info --session-file ./session.json   # confirms "Schema version: 2"
docker run -d -p 10052:10052 \
  -v "$PWD/session.json:/home/eero/.config/eero-exporter/session.json:ro" \
  ghcr.io/fulviofreitas/eero-prometheus-exporter:latest
```

Collection works with a read-only file. The cost is that any later save that the SDK attempts, such as a refreshed session, fails and is logged as an error, so you might need to sign in again sooner. Don't mount an empty `{}` placeholder file: it isn't a valid session, and the exporter treats it as not signed in.

## Kubernetes

The same rules apply in a pod:

- Back `/home/eero/.config/eero-exporter` with a writable volume: a PersistentVolumeClaim, or an `emptyDir` that an init container seeds from a Secret.
- Set `runAsUser`, `runAsGroup`, and `fsGroup` in the pod's security context to the image user's IDs, so that the volume is writable.
- Use `GET /ready` for the liveness probe and `GET /health` for the readiness probe.
- If you set `EERO_EXPORTER_AUTH_FAILURE_EXIT=true`, a terminal authentication failure ends the container with exit code `2`. Kubernetes restarts it, and the restarted container exits with `1` until you provide a new session.

## Common issues

| Symptom | Fix |
|---|---|
| A credential-storage error, "read-only file system", or "permission denied" in every cycle | The session directory is read-only or owned by another user. Mount it read-write and owned by the `eero` user, or [keep the session file read-only](#keep-the-session-file-read-only) and accept the limitation. |
| `eero_up` is `0` and `/health` reports `"session_valid": false` | Sign in again in the container or through `/auth`. A terminal authentication failure deletes the session file. |
| The container keeps restarting | A health check uses `/health` or `HEAD`. Use `GET /ready` for container health checks. |
| Prometheus doesn't start | Its data directory isn't writable. On a bind mount, run `chown -R 65534:65534` on the directory. |
| Grafana reports "permission denied" | On a bind mount, run `chown -R 472:472` on Grafana's data directory. |
| The dashboard is missing in Grafana | The dashboard JSON isn't mounted at `/var/lib/grafana/dashboards/eero-dashboard.json`, the path that the provisioning file reads. |

## Related pages

- [Authentication and sessions](/configure/authentication/): the session file, expiry, and multi-admin networks.
- [Security](/configure/security/): what to expose and what to keep private.
- [Troubleshooting](/help/troubleshooting/#container-restarts): more container symptoms.
- [Upgrade from 3.x](/guides/upgrade-from-3x/): switch a 3.x container to the writable directory mount.
