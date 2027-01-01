---
title: Upgrade from 3.x
description: Upgrade eero-prometheus-exporter from 3.x to 4.x. Lists the breaking changes in 4.0.0, the steps for pip, Docker, Compose, Kubernetes, and systemd deployments, how to verify the upgrade, and how to roll back to 3.19.2.
---

4.0.0 moved the exporter to the eero-api 8.x SDK. 3.x releases before 3.19.2 don't cap the eero-api version, so a new 3.x installation pulls an eero-api release that it can't use. Upgrade every 3.x installation to 4.x. Read the breaking changes, back up your session file, and then follow the steps for your deployment.

## Breaking changes

:::danger[4.0.0 is a breaking release]
- **eero-api 8.x is required.** 4.0.0 required `>=8.0.2,<9`; the current release requires `>=8.5.3,<9`. 4.x doesn't work with eero-api 7.x or earlier, and 3.x doesn't work with 8.x.
- **The session file is rewritten.** On first use, 4.x converts the session file to the credential schema 2 format. **3.x can't read a schema-2 file:** it overwrites the token with a null value. Back up the file before you upgrade.
- **The session directory must be writable.** The SDK saves the converted file through a temporary file and a rename in the same directory. In containers, mount the directory read-write, not the file.
- **36 metrics are removed.** None of them had a source in the API, and most never produced a sample. `eero_account_premium_expiration_timestamp_seconds` is renamed `eero_account_premium_next_renewal_timestamp_seconds`. For the full list and the replacements, see [Removed in 4.0.0](/reference/metrics/#removed-in-400).
- **`status` is a closed set.** The `status` label of `eero_exporter_api_requests_total` now takes only the values listed in [New status values](#new-status-values). Alerts on `status="error"` no longer catch every failure.
- **Flags changed.** `--data-usage` is now `--include-data-usage`. `--include-diagnostics` and `--no-diagnostics` are removed, along with the YAML key `include_diagnostics`. `--config` still works as an alias of `--config-file`.
- **The public IP is opt-in.** `eero_network_info` carries the `public_ip` label only with `--expose-public-ip`.
- **The HTTP server doesn't answer `HEAD`.** It returns `501`. Only `GET` on `/metrics`, `/health`, `/healthz`, `/ready`, `/readyz`, `/`, and `/auth`, and `POST` on the `/auth` routes, exist. Repoint any probe that uses `HEAD` to `GET /ready`.
:::

The exporter no longer knows the YAML key `include_diagnostics`. It skips the key with a warning; versions before 4.11.1 ignore the whole file instead. Remove the key before you upgrade. See [YAML config file](/configure/configuration/#yaml-config-file).

If you use the module `eero_exporter.eero_adapter` as a library, also note that `EeroAuthError` is no longer a subclass of `EeroAPIError`, that `get_backup_network`, `get_backup_status`, and `is_using_backup` are gone, and that the client constructor no longer accepts `session_id`, `user_token`, or `timeout`.

### New status values

`eero_exporter_api_requests_total{endpoint,status}` uses exactly these `status` values:

| `status` | Kind |
|---|---|
| `success` | Success |
| `premium_required` | Expected state: the feature needs eero Plus or eero Secure |
| `feature_unavailable` | Expected state: the eero is offline or lacks the feature |
| `not_found` | Expected state: the resource doesn't exist on this network |
| `access_denied` | Failure: the account role lacks the permission |
| `rate_limited` | Failure: the API rate limit was hit |
| `transport` | Failure: DNS, connection, or timeout error |
| `validation` | Failure: the request was rejected as malformed |
| `auth` | Failure: terminal authentication failure |
| `error` | Failure: any other API error |

Rewrite failure alerts to exclude the expected states:

```promql
sum by (endpoint, status) (
  rate(eero_exporter_api_requests_total{status!~"success|premium_required|feature_unavailable|not_found"}[10m])
)
```

For what each value means, see [API request status values](/reference/metrics/#api-request-status-values). For ready-made rules, see [Alerting and recording rules](/guides/alerting/).

## Before you upgrade

1. Back up the session file, and keep the backup outside any repository:

   ```bash
   cp ~/.config/eero-exporter/session.json ~/session.json.schema1.bak
   chmod 600 ~/session.json.schema1.bak
   ```

   For a container, copy it out with `docker cp`:

   ```bash
   docker cp eero-exporter:/home/eero/.config/eero-exporter/session.json ./session.json.schema1.bak
   chmod 600 ./session.json.schema1.bak
   ```

   On Kubernetes, use `kubectl cp`. Without a backup, a rollback to 3.x needs a new sign-in.

2. Search your dashboards, alerts, and recording rules for the [removed metrics](/reference/metrics/#removed-in-400) and for `status="error"`, and list the changes that you need.

3. Search your scripts, unit files, and YAML for `--data-usage`, `--include-diagnostics`, `--no-diagnostics`, and `include_diagnostics`.

## Upgrade

Follow the steps for your deployment type.

### pip or a virtual environment

1. Stop `eero-exporter serve`.
2. Install 4.x:

   ```bash
   pip install -U 'eero-prometheus-exporter>=4,<5'
   ```

3. Make sure that the user that runs the exporter can write to `~/.config/eero-exporter/`.
4. Start `eero-exporter serve` again.

### Docker

1. Stop and remove the 3.x container.
2. If you mounted the session **file**, switch to a read-write volume or bind mount on the **directory** `/home/eero/.config/eero-exporter`. See [Give the session a writable volume](/configure/docker/#give-the-session-a-writable-volume).
3. Start a container from the 4.x image, for example `ghcr.io/fulviofreitas/eero-prometheus-exporter:latest`, or a pinned 4.x version tag.

If your platform can only mount the file read-only, convert it once before you start the container; see [Keep the session file read-only](/configure/docker/#keep-the-session-file-read-only).

### Docker Compose

1. Update `docker-compose.yml` to match the repository's file: the volume must mount the directory read-write.
2. Pull and recreate the services:

   ```bash
   docker compose pull
   docker compose up -d
   ```

### Kubernetes

1. Change the image tag to a 4.x version.
2. Back the session directory with a writable volume: a PersistentVolumeClaim, or an `emptyDir` that an init container seeds from your Secret.
3. Set `runAsUser`, `runAsGroup`, and `fsGroup` to the image user's IDs.
4. Use `GET /health` for the readiness probe and `GET /ready` for the liveness probe.

### systemd

1. Run `pip install -U 'eero-prometheus-exporter>=4,<5'` in the service's environment.
2. Make sure that the service user owns `~/.config/eero-exporter`.
3. If you turn on `--auth-failure-exit`, add `RestartPreventExitStatus=2` to the unit, so that an expired session doesn't cause a restart loop.
4. Run `systemctl restart` on the unit.

## Verify the upgrade

1. Run `eero-exporter session-info`, in the container if you use one. It reports `Schema version: 2`.
2. Check that `/health` returns `200`, and that `eero_up` is `1`:

   ```bash
   curl -s http://localhost:10052/health
   curl -s http://localhost:10052/metrics | grep '^eero_up '
   ```

3. Check the request outcomes. Only the expected states, `premium_required`, `feature_unavailable`, and `not_found`, appear for features that your network lacks:

   ```promql
   sum by (endpoint, status) (eero_exporter_api_requests_total{status!="success"})
   ```

4. Apply the dashboard and alert changes that you listed. To replace the dashboard with the 4.x version, see [Import the Grafana dashboard](/guides/grafana/).

## Roll back to 3.19.2

1. Stop the 4.x process or container.
2. Before you start the old version, restore the backup over the session file, with mode `0600` and owned by the service user. If you have no backup, plan to run `eero-exporter login` right after the rollback.
3. Install the last 3.x release. Its own metadata keeps eero-api below 7:

   ```bash
   pip install 'eero-prometheus-exporter==3.19.2'
   ```

   For containers, use the `3.19.2` image tag.

4. Check that `eero_up` is `1`, and restore the 3.x dashboards and alerts.

## Related pages

- [Release and migration notes](/project/migration/): what changed in each 4.x release.
- [Authentication and sessions](/configure/authentication/): the session file format and location.
- [Docker](/configure/docker/): volumes and health checks for 4.x.
- [Metrics reference](/reference/metrics/): every 4.x metric.
