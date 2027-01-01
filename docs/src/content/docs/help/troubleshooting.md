---
title: Troubleshooting
description: Diagnose and fix eero-prometheus-exporter problems, including expired sessions, missing series, rate limits, scrape timeouts, an ignored YAML file, /auth responses, restarting containers, and Prometheus targets that are down.
---

## Start with three commands

These commands answer most questions without reading logs. Run them as the user, or in the container, that runs the exporter, with the same `--session-file`:

```bash
eero-exporter session-info   # Does the file exist? Mode 0600? Directory writable? Schema 2?
eero-exporter validate       # Does eero accept the session? Exit code 0, 1, or 2.
eero-exporter test           # One full collection cycle with DEBUG logging.
```

Then read `/health`:

```bash
curl -s http://localhost:10052/health
```

After the first successful collection cycle, `session_valid: false` points to authentication, and `last_collection_success: false` with `session_valid: true` points to the API or the network. Both fields start as `false`, so before that first cycle they don't tell you anything.

## Authentication

| Symptom | Cause | Fix |
|---|---|---|
| `serve` prints `Not authenticated.` and exits with `1` | No session file at the configured path. | Run `eero-exporter login`. Check that `login` and `serve` use the same `--session-file`, `EERO_EXPORTER_SESSION_FILE`, or YAML `session_file`. |
| `eero_up` is `0`, `eero_exporter_scrape_errors_total{error_type="auth"}` rises, and `/health` returns `503` with `"session_valid": false` | eero rejected the session, and the SDK couldn't refresh it. The SDK has deleted the session file. | Sign in again with `login`, or through `/auth` if it's on. Under a supervisor, consider `--auth-failure-exit`. See [When the session ends](/configure/authentication/#when-the-session-ends). |
| `session-info` prints `Could not read session file as JSON` | The file is empty or corrupt. | Delete the file and sign in again. |
| `session-info` prints `Token present: False` | The file holds a placeholder such as `{}` instead of a session. | Delete the file and sign in again. |
| `session-info` prints `Session file does not contain a JSON object` | The file holds valid JSON that isn't an object, such as a list. | Delete the file and sign in again. |
| `Login failed:` followed by a reason | eero rejected the identifier. | Check the email address, or write the phone number in E.164 form, such as `+15555550100`. |
| `Verification failed:` | The code was wrong or expired. | Run `login` again and use the newest code. |
| A credential-storage error in every cycle, or "read-only file system", or "permission denied" | The session directory is read-only or owned by another user, so the SDK can't save the session. | Make the directory writable by the exporter's user. In containers, mount the directory read-write. See [Docker](/configure/docker/#give-the-session-a-writable-volume). |
| The email or phone sign-in doesn't work for an account created through Amazon | The account doesn't accept that sign-in method. | Sign in with a second account that administers the network. See [Accounts that sign in with Amazon](/configure/authentication/#accounts-that-sign-in-with-amazon). |

## API request status values

`eero_exporter_api_requests_total{endpoint,status}` classifies every API request by the exception that the SDK raised. Look at it before you read logs:

```promql
sum by (endpoint, status) (increase(eero_exporter_api_requests_total{status!="success"}[1h]))
```

| `status` | Meaning | Action |
|---|---|---|
| `premium_required` | The endpoint needs eero Plus or eero Secure. | None. It's an expected state. To skip the request, use `--no-premium`. |
| `feature_unavailable` | The eero is offline, or the hardware doesn't have the feature, such as nightlight on an eero that isn't a Beacon. | None. It's an expected state. |
| `not_found` | The resource doesn't exist on this network. | None. It's an expected state. |
| `access_denied` | Your account's role lacks the permission. `eero_network_permission` shows what your account can read. | Use an account that owns the network, or turn off the family. |
| `rate_limited` | The API answered HTTP 429 or returned the `error.rate.limit` code. | See [Rate limits](#rate-limits). |
| `transport` | DNS failure, connection error, or timeout. | Usually transient. `--get-retries` (default `1`) already retries a failed GET once. Check the exporter host's DNS and internet access if it persists. |
| `validation` | The SDK rejected an argument, or the API returned HTTP 400. | Report it as a bug, with `--log-level DEBUG` output. |
| `auth` | Terminal authentication failure. | See [Authentication](#authentication). |
| `error` | Any other API error, such as a blocked client version. | Read the logs. The exporter logs the error code, never the API response. |

## A metric or family has no samples

If a group of metrics is missing from `/metrics`, check these causes in order:

1. **The tier or family is off.** A family that's off isn't registered, so it has no `# HELP` line. Look up the metric's tier in the [metrics reference](/reference/metrics/) and check your flags, environment variables, and YAML file.
2. **The YAML file was ignored.** See [The YAML file has no effect](#the-yaml-file-has-no-effect).
3. **The feature isn't on your network.** Check `eero_exporter_api_requests_total{endpoint="<endpoint>"}`: `premium_required`, `feature_unavailable`, or `not_found` means that the API has nothing to give.
4. **The response was empty.** Families in the `unverified` tier log, at `DEBUG` level, the top-level keys that they receive, never the values. Run `serve --log-level DEBUG --include-unverified`, and share the list of keys in an issue.
5. **A family failed to parse.** `eero_exporter_scrape_errors_total{error_type="collector"}` rises, and the log contains a traceback at `ERROR` level. The rest of the cycle still completes. Report it as a bug.
6. **The metric was removed in 4.0.0.** See [Removed in 4.0.0](/reference/metrics/#removed-in-400).

## Rate limits

eero doesn't publish the rate limit of its cloud API; it's roughly 100 requests per minute per account. Collection cycles call the API, and scrapes don't. The default tiers use about 29 requests per cycle for one network, which is 29 per minute at the default interval of 60 seconds.

If `status="rate_limited"` appears, or `eero_exporter_scrape_errors_total{error_type="rate_limit"}` rises:

1. Check `eero_exporter_api_requests_last_cycle` to see how many requests a cycle makes.
2. Turn off the opt-in tiers that you turned on: `--include-per-eero`, `--include-per-device`, `--include-per-profile`, or `--include-unverified`.
3. Raise `--interval`, for example to `120`.
4. Check for other clients of the same account: a second exporter or your own scripts share the same limit.

:::caution
Lowering `--interval` increases the request rate in direct proportion. Don't set it below the default without first checking the requests per cycle.
:::

## Scrape timeouts

A scrape returns cached values, so it takes milliseconds and doesn't depend on the eero API. If Prometheus reports a timeout for the target, the cause is between Prometheus and the exporter: a wrong address, a firewall, or a proxy. A long collection cycle doesn't slow down scrapes.

`scrape_timeout` in Prometheus and `--interval` in the exporter are unrelated. A `scrape_interval` shorter than `--interval` returns the same values more than once; a longer one skips cycles. Match the two, for example both at 60 seconds. See [Scrape with Prometheus](/guides/prometheus/).

If `eero_exporter_scrape_duration_seconds` approaches `--interval`, cycles still don't overlap: the next cycle starts `--interval` seconds after the previous one ends.

## Values stop changing

When a collection cycle fails, `/metrics` keeps serving the values from the last successful cycle, and `eero_up` drops to `0`. Alert on `eero_up == 0` to catch it. If `eero_exporter_last_collection_timestamp_seconds` itself stops advancing, the collection loop isn't running; check that the process is alive and read its log.

## The YAML file has no effect

- The file isn't at the path that `serve` reads. The default is `~/.config/eero-exporter/config.yml` for the user that runs `serve`; in the container, `/home/eero/.config/eero-exporter/config.yml`. If the file doesn't exist, `serve` uses the defaults without a message.
- The file contains an unknown key or an invalid value. The exporter logs `Ignoring unknown setting` or `Ignoring invalid setting` with the key, and uses the default for that setting. Fix or remove the key.
- The file isn't valid YAML. The exporter logs `Error loading config from <path>: <reason>, using defaults` and ignores the whole file. Fix the syntax error named in the reason.
- A flag or environment variable sets the same option. Flags and environment variables take precedence over YAML. In the container image, the default command sets `--host` and `--port`.
- `session_file` starts with `~`. The exporter doesn't expand `~` in YAML; use an absolute path.

## Debug logging

To see what the exporter reads in each cycle, raise the log level:

```bash
eero-exporter serve --log-level DEBUG
```

or set `EERO_EXPORTER_LOG_LEVEL=DEBUG` in a container. To run a single cycle with `DEBUG` logging and exit, use `eero-exporter test`. Debug logs never contain the session token or the verification code, but they can contain network and device names; review them before you post them.

## /auth responses

| Response | Meaning |
|---|---|
| `404` | `--auth-ui` isn't on. |
| `403` with the body `Forbidden.` | Wrong access token, wrong CSRF token, wrong or empty verification code, empty identifier, or a verification after the sign-in expired. These cases are deliberately indistinguishable. Reload `/auth` for a fresh form and start again. |
| `400` with `Login failed (<class>)` or `Verification failed (<class>)` | eero rejected the request for a reason other than a wrong code. The class name, such as `EeroRateLimitError`, says why. |
| `429` with `Retry-After` | 5 failed attempts within 15 minutes. Wait the number of seconds in `Retry-After`. |
| `serve` exits with `1` and mentions `--auth-ui-token` | The token is missing or shorter than 16 characters. |

## Container restarts

If the container keeps restarting, its health check probably uses `/health`, which returns `503` while the session is invalid, or uses `HEAD`, which returns `501`. Use `GET /ready` for container health checks and Kubernetes liveness probes, and keep `/health` for monitoring:

```yaml title="docker-compose.yml"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:10052/ready')"]
```

If the container exits with code `2`, `--auth-failure-exit` is on and the session ended. Sign in again before you restart it. For more container problems, see [Docker](/configure/docker/#common-issues).

## Prometheus doesn't scrape the exporter

1. From the Prometheus host, run `curl http://exporter.example.com:10052/metrics`. If it fails, check the address, the port, and the firewall.
2. Check that the scrape target uses port `10052`, or the port that you mapped in Docker.
3. Open the **Status > Targets** page of Prometheus, for example `http://prometheus.example.com:9090/targets`, and read the error for the target.

For the scrape configuration, see [Scrape with Prometheus](/guides/prometheus/).

## Report a bug

1. Collect the exporter version with `eero-exporter version`, and the output of `eero-exporter session-info`.
2. Collect the log of a failing cycle, for example with `eero-exporter test`, and remove network names, device names, and addresses from it.
3. If the problem is a missing or wrong metric, run the read-only probe and attach the Markdown summary:

   ```bash
   eero-exporter probe --out ./probes
   ```

   The probe sends GET requests only, works on a copy of your session file, and writes response shapes, lengths, and enumeration values, not your data. See [Probe report redaction](/configure/security/#probe-report-redaction).

4. Open an issue in the [GitHub repository](https://github.com/fulviofreitas/eero-prometheus-exporter/issues).

:::caution
Never post your session file, a token, a verification code, or real values from `/metrics` such as device names, MAC addresses, serial numbers, or IP addresses. Replace them with placeholders.
:::

## Related pages

- [FAQ](/help/faq/): short answers to common questions.
- [Authentication and sessions](/configure/authentication/): the session lifecycle.
- [HTTP endpoints](/reference/endpoints/): `/health` fields and status codes.
- [Contributing](/project/contributing/): how to open a useful issue.
