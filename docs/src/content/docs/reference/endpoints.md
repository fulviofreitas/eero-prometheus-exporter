---
title: HTTP endpoints
description: Reference for the HTTP server of eero-prometheus-exporter. Covers /metrics, /health, /ready, the index page, and the opt-in /auth routes, with methods, status codes, response bodies, and the exporter's self-observability metrics.
---

`eero-exporter serve` runs a small HTTP server on port `10052` (`--port`), bound to `0.0.0.0` (`--host`). It serves a fixed set of routes and nothing else.

## Routes

| Method | Path | Response |
|---|---|---|
| `GET` | `/metrics` | Prometheus text exposition of the last completed collection cycle. A query string, such as `/metrics?x=1`, is accepted and ignored. |
| `GET` | `/health`, `/healthz` | JSON status. `200` when healthy, `503` when not. |
| `GET` | `/ready`, `/readyz` | `200` with `{"status": "ready"}` whenever the server runs. |
| `GET` | `/` | An HTML index page with links, the exporter version, and the session state. |
| `GET` | `/auth` | The browser sign-in page. Only with `--auth-ui`. |
| `POST` | `/auth/login`, `/auth/verify`, `/auth/reset` | The sign-in form submissions. Only with `--auth-ui`. |

Every other path returns `404`. Every other method, including `HEAD`, `PUT`, and `OPTIONS`, returns `501`. Point health checks and probes at `GET /ready` or `GET /health`, never at `HEAD`.

The metrics path is always `/metrics`. The YAML key `metrics_path` is accepted but has no effect.

## /metrics

Returns every registered metric in the Prometheus text format, with the content type that `prometheus_client` uses for that format. The response comes from memory: a scrape never calls the eero API, so it returns in milliseconds, whatever the size of your network.

The values change only when a collection cycle completes, every `--interval` seconds. Scraping more often returns the same values. To check that cycles still run, compare `eero_exporter_last_collection_timestamp_seconds` with the current time; to check that they succeed, read `eero_up`.

Families that you turned off aren't registered, so their metrics don't appear at all, not even as `# HELP` lines. For every metric, see the [metrics reference](/reference/metrics/). For scrape settings, see [Scrape with Prometheus](/guides/prometheus/).

:::danger[No authentication]
`/metrics` lists devices by name and MAC address and has no authentication. Keep it on a trusted network or behind an authenticating reverse proxy. See [Exposing /metrics](/configure/security/#exposing-metrics).
:::

## /health

Returns a JSON object that describes the state of the collector:

```json
{
  "status": "healthy",
  "session_valid": true,
  "last_collection_success": true,
  "collections_total": 42,
  "collections_failed": 0
}
```

| Field | Meaning |
|---|---|
| `status` | `healthy` when `session_valid` and `last_collection_success` are both `true`; otherwise `unhealthy`. |
| `session_valid` | `true` after a successful collection cycle. It turns `false` only after a terminal authentication failure. A transport error or a parsing problem doesn't change it. |
| `last_collection_success` | Whether the most recent collection cycle succeeded. |
| `collections_total` | Collection cycles started since the exporter started. |
| `collections_failed` | Collection cycles that failed since the exporter started. |
| `last_error` | Present only after a failed cycle: `Collection failed - check logs for details`, or the message of an unexpected exception. |
| `auth` | Present only when `--auth-ui` is on and the session isn't valid: `required`. |
| `hint` | Present together with `auth`: `Visit /auth to sign in`. |

The status code is `200` when `status` is `healthy` and `503` otherwise. Both flags start as `false`, so `/health` returns `503` until the first collection cycle succeeds.

Use `/health` for monitoring and for Kubernetes readiness probes. Don't use it for liveness checks: a container that restarts can't fix an expired session.

## /ready

Returns `200` with the body `{"status": "ready"}` as long as the HTTP server runs, whatever the state of the session or the last cycle. The container image's `HEALTHCHECK` uses it. Use it for container health checks and Kubernetes liveness probes.

## /

Returns an HTML page with the exporter version, a healthy or unhealthy badge, the session state, the number of collection cycles, and links to `/metrics`, `/health`, `/ready`, and, with `--auth-ui`, `/auth`.

## /auth routes

These routes exist only when `serve` runs with `--auth-ui` and an `--auth-ui-token` of at least 16 characters. Without `--auth-ui`, `GET /auth` and every `POST` return `404`.

| Request | Form fields | Responses |
|---|---|---|
| `GET /auth` | none | `200` with the sign-in page: the identifier form, or the code form while a sign-in is in progress. |
| `POST /auth/login` | `token`, `identifier`, `csrf` | `303` to `/auth` after eero sends the code. `400` when eero rejects the request. `403` when the token or CSRF token is wrong or the identifier is empty. |
| `POST /auth/verify` | `token`, `code`, `csrf` | `303` to `/auth` after the session is saved. `403` when the token, CSRF token, or code is wrong, the code is empty, or no sign-in is in progress. `400` on another API error. |
| `POST /auth/reset` | `token`, `csrf` | `303` to `/auth` after the sign-in in progress is discarded. `403` when the token or CSRF token is wrong. |

Every `POST` returns `429` with a `Retry-After` header after 5 failed attempts within 15 minutes. Every `/auth` response carries the headers `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, and `Referrer-Policy: no-referrer`. For the threat model, see [Browser sign-in page](/configure/security/#browser-sign-in-page-auth).

## Self-observability metrics

These metrics describe the exporter itself. They belong to the `exporter` family, which is always on.

| Metric | Type | Labels | Meaning |
|---|---|---|---|
| [`eero_up`](/reference/metrics/#eero_up) | gauge | none | `1` when the last collection cycle succeeded, `0` when it failed. |
| [`eero_exporter_scrape_duration_seconds`](/reference/metrics/#eero_exporter_scrape_duration_seconds) | gauge | none | Duration of the last collection cycle, without the `--wan-burst` wait. |
| [`eero_exporter_last_collection_timestamp_seconds`](/reference/metrics/#eero_exporter_last_collection_timestamp_seconds) | gauge | none | Unix time at which the last collection cycle ended, whether it succeeded or not. Combine it with `eero_up` to tell stale data from failed cycles. |
| [`eero_exporter_collection_interval_seconds`](/reference/metrics/#eero_exporter_collection_interval_seconds) | gauge | none | The configured `--interval`. |
| [`eero_exporter_api_requests_total`](/reference/metrics/#eero_exporter_api_requests_total) | counter | `endpoint`, `status` | API requests by endpoint and outcome. `status` is a [closed set](/reference/metrics/#api-request-status-values). |
| [`eero_exporter_api_requests_last_cycle`](/reference/metrics/#eero_exporter_api_requests_last_cycle) | gauge | none | API calls in the last completed collection cycle. Compare it with the rate limit. |
| [`eero_exporter_scrape_errors_total`](/reference/metrics/#eero_exporter_scrape_errors_total) | counter | `error_type` | Failed collection cycles, and families skipped because of an unexpected payload, by error type. |
| [`eero_exporter_premium_backoff_seconds`](/reference/metrics/#eero_exporter_premium_backoff_seconds) | gauge | `network_id`, `product` | Seconds until the exporter retries a subscription-gated product that the API rejected. |

With `--wan-burst` on, two more metrics from the `wan_burst` family describe the burst requests: [`eero_exporter_wan_burst_enabled`](/reference/metrics/#eero_exporter_wan_burst_enabled) drops to `0` after the circuit breaker trips, and [`eero_exporter_wan_burst_wait_seconds`](/reference/metrics/#eero_exporter_wan_burst_wait_seconds) reports the wait that the last cycle spent on bursts.

Despite their names, `eero_exporter_scrape_duration_seconds` and `eero_exporter_scrape_errors_total` measure collection cycles, not Prometheus scrapes.

## Related pages

- [Docker](/configure/docker/#health-checks): health checks for containers.
- [Security](/configure/security/): what `/metrics` exposes and how `/auth` is protected.
- [Alerting and recording rules](/guides/alerting/): alerts on `eero_up`, staleness, and API failures.
- [Troubleshooting](/help/troubleshooting/): read `/health` and the status values when something fails.
