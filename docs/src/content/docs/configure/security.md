---
title: Security
description: What eero-prometheus-exporter stores, sends, logs, and exports; how its read-only guarantee is tested; the one opt-in write; the threat model of the /auth sign-in page; and how to place /metrics on your network.
---

The exporter holds a credential that can read and change your eero network, and it publishes details about the devices in your home. Learn what it stores, what it sends to eero, what it exports, and how to deploy it safely.

## Summary

| Aspect | Behavior |
|---|---|
| API access | Read-only by default. Every data request is a GET. The only POST requests are sign-in (`login` and `verify`), the SDK's session refresh, and, only with `--wan-burst`, one burst-reporter request per network per cycle. |
| Authentication to eero | The session token travels in the `X-User-Token` header, and also as the legacy session cookie while `--send-legacy-cookie` is on (the default). |
| Credential storage | The session file, mode `0600`, written atomically. |
| Logs | Tokens, sign-in identifiers, verification codes, the `/auth` access token, and raw API responses are never logged. |
| `/metrics` | Unauthenticated. It lists devices by name and MAC address. |
| `/auth` sign-in page | Off by default. Protected by a shared secret, a CSRF token, and a rate limit. |

## The session file

The session file holds the session token for your eero account: `{"session_id": "<token>", "schema_version": 2}`.

- The eero-api SDK writes it with mode `0600` through a temporary file in the same directory and an atomic rename. A crash never leaves a half-written file, and the directory must be writable.
- The exporter itself never parses the token. Before it starts, `serve` only checks that the file exists.
- When the API rejects the session and the SDK can't refresh it, the SDK deletes the file. See [When the session ends](/configure/authentication/#when-the-session-ends).
- `logout` deletes the file locally. It doesn't revoke the token on the server.
- `eero-exporter session-info` is the supported way to inspect the file. It prints the path, mode, owner, schema version, and whether a token is present, never the token itself.

## What /metrics contains

`/metrics` is meant for a monitoring system on your own network, and it carries identifying details about your home. With the default settings, these labels appear on it:

| Metric | Identifying labels |
|---|---|
| Device metrics, such as `eero_device_connected` | `name` (the device's display name, hostname, or nickname, or its MAC address when it has none), `mac`, `manufacturer` |
| `eero_device_info` | `ip`, `hostname`, `profile`, in addition to the device labels |
| `eero_eero_info` | `location`, `serial`, `mac_address`, `ip_address` |
| `eero_network_info` | the network `name`, `isp`, `gateway_ip` |
| `eero_guest_network_info` | the guest network `name` |
| `eero_port_forward_info` | the port numbers, protocol, and the free-text `description` |
| Profile metrics | the profile names that you gave in the eero app |

An info metric appears on `/metrics` with the suffix `_info`. For example, the metric listed as [`eero_eero`](/reference/metrics/#eero_eero) in the metrics reference appears as `eero_eero_info`.

To drop the device metrics and their names and MAC addresses, run `serve --no-devices`. To reduce the number of series instead, see [Reduce cardinality](/guides/cardinality/).

### Values that the exporter doesn't export

- Wi-Fi and guest network passwords.
- The dynamic DNS subdomain. Only whether dynamic DNS is on is exported.
- DNS resolver addresses. Only their count is exported.
- Email addresses and phone numbers of the account and its members.
- The network's public IP address, unless you set `--expose-public-ip`.

### Label name denylist

The registry test `tests/test_metrics_registry.py` rejects any metric that declares a label named `ip`, `public_ip`, `password`, `ssid`, `email`, `phone`, `bssid`, `subdomain`, `serial`, `url`, or `mac_address`. The test covers the label names that a metric declares. It doesn't cover the fields of info metrics, which is why `eero_eero_info` can carry `serial` and `mac_address`, and `eero_device_info` can carry `ip`.

## Read-only guarantee

With the default settings, the exporter can't change anything on your network. Three layers enforce that:

1. **A read-only adapter.** `src/eero_exporter/eero_adapter.py` is the only module that imports the eero-api SDK, and it wraps read methods only. The test `tests/test_sdk_surface.py` imports the real SDK client and checks that every method the adapter calls exists, has a compatible signature, and is on the read allow-list in `tests/readonly_names.py` (`get_`, `list_`, and `has_` methods, plus `login` and `verify`). The single sanctioned write, `create_burst_reporter`, must appear exactly once.
2. **A write guard.** `tests/test_collector_readonly.py` runs a full collection cycle with every tier on while the SDK's `post`, `put`, and `delete` methods are replaced with functions that raise. `eero-exporter probe` installs the same guard for real runs.
3. **Errors classified by class.** The exporter classifies API failures by exception class, never by matching message text, and never copies the raw API response, which can contain account data, into an exception message or a log line.

## WAN throughput sampling (opt-in write)

`--wan-burst` (`EERO_EXPORTER_WAN_BURST=true`, or `wan_burst: true` in YAML) is off by default. It's the only setting that makes the collector send a POST request other than sign-in.

When it's on, the exporter asks the eero cloud for a _burst reporter_ once per network per cycle. The cloud then refreshes the live usage of each device for a few seconds. The exporter waits about 12 seconds, reads the device list again, and sums the usage into `eero_network_wan_download_mbps` and `eero_network_wan_upload_mbps`. The request has an empty body, runs no speed test, and changes no setting.

The collector limits the request:

- At most one burst per network per cycle, and never within 60 seconds of the previous one for that network. The 60-second window starts even when the request fails, so a failed request is never retried inside it.
- Networks in bridge mode are skipped.
- After three consecutive definitive failures (access denied, feature unavailable, or validation), the exporter stops sending bursts until it restarts, and `eero_exporter_wan_burst_enabled` drops to `0`. Transport errors and rate limits don't count toward the three.
- When there's no fresh sample, the two throughput gauges are absent, not `0`. `eero_network_wan_burst_sample_timestamp_seconds` dates the sample that's present.

If a strictly GET-only exporter matters more to you than the two gauges, leave the flag off.

## Browser sign-in page (/auth)

`serve --auth-ui` turns on a page that runs the identifier-then-code sign-in from a browser and writes the same session file that the collector reads. It's off by default.

| Control | Detail |
|---|---|
| Opt-in | Every `/auth` route returns `404` unless `--auth-ui` is set. |
| Access token | Every form submission must include the `--auth-ui-token` shared secret. It must have at least 16 characters, or `serve` exits with `1`. The exporter compares it in constant time with `hmac.compare_digest`, as bytes, so a non-ASCII value is denied like any other wrong value. |
| Token handling | Set it with `EERO_EXPORTER_AUTH_UI_TOKEN` or the YAML key `auth_ui_token`, not on the command line, where other local users can read it. The exporter masks it in configuration dumps and never logs it. |
| CSRF | Each form carries a CSRF token that the exporter generates when it starts. Every POST must include it. |
| No oracle | A wrong access token, a wrong CSRF token, a missing identifier or code, a wrong verification code, and a verification with no sign-in in progress all return the same `403` response with the body `Forbidden.`, and all count as a failed attempt. |
| Rate limit | 5 failed attempts within 15 minutes return `429` with a `Retry-After` header. A successful step clears the count. |
| Request size | Form bodies larger than 8 KiB are read as empty, and denied. |
| One sign-in at a time | The exporter keeps one sign-in in progress. It discards it after `--auth-ui-pending-ttl` seconds (default `600`) or when you select **Start over**. |
| Response headers | `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer` |
| Page content | Plain HTML forms with no JavaScript, marked `noindex, nofollow`. The page shows whether a session file exists and its schema version, never a token or an identifier. |
| Logs | Only `auth ui: login started`, `auth ui: verify ok`, and `auth ui: verify failed (<class>)`. |

:::danger[The page uses plain HTTP]
The access token, your email address or phone number, and the verification code travel in plain HTTP form bodies. Before you turn on the page, terminate TLS in front of the exporter with a reverse proxy, or restrict port `10052` to a trusted network. Turn the page off again once you have a session.
:::

## Exposing /metrics

:::danger[/metrics has no authentication]
Anyone who can reach port `10052` can read every device's name and MAC address, your eeros' serial numbers and locations, and the rest of the labels in [What /metrics contains](#what-metrics-contains). Never publish the port to the internet.
:::

- Keep the exporter on the same trusted network as Prometheus, and don't forward port `10052` on your router.
- If Prometheus must reach the exporter across an untrusted network, put an authenticating reverse proxy with TLS in front of it, and configure the scrape job with the matching credentials.
- To listen on one interface only, set `--host` to that interface's address, for example `--host 192.0.2.10`. The default `0.0.0.0` listens on every IPv4 interface.
- Leave `--expose-public-ip` off unless the endpoint is private.
- If you share dashboards, remember that Grafana shows the same device names and MAC addresses.

## Probe report redaction

`eero-exporter probe` captures the shape of the API's responses for bug reports. It's built to keep your data out of the report:

- It sends GET requests only, under the same write guard as the test suite, from a fixed list of read steps.
- It works on a `0600` copy of your session file in a private temporary directory, never writes to the original, and deletes the copy when it exits unless you pass `--keep-copy`.
- It stops on its request budget (`--budget`, default 80), on the first rate-limit response, and on any authentication failure.
- It writes a key tree, not values. Booleans, numbers, and timestamps are kept. Short strings are kept only under an explicit allowlist of enumeration keys. Every other string is replaced by its length. Under a key on the never-export list, only booleans survive, and every other value is reduced to its type. A unit test plants secret-shaped values in a synthetic response and checks that none of them reaches the report.

Even so, review a report before you share it: it still describes the layout of one household's network.

## Best practices

1. Never share the session file; it grants access to your eero account.
2. In containers, mount the session **directory** read-write. If you must mount the file read-only, migrate it first; see [Keep the session file read-only](/configure/docker/#keep-the-session-file-read-only).
3. To rotate the session, run `eero-exporter logout` and then `eero-exporter login`.
4. Keep `/metrics` on a private network or behind an authenticating reverse proxy.
5. Leave `--expose-public-ip`, `--wan-burst`, `--include-admin-networks`, and `--auth-ui` off unless you need them.
6. Pass the `/auth` token through an environment variable or the YAML file, never as a flag.

## Related pages

- [Authentication and sessions](/configure/authentication/): sign-in, the session file, and expiry.
- [Docker](/configure/docker/): volumes, health checks, and the browser sign-in in containers.
- [HTTP endpoints](/reference/endpoints/): every route, method, and response.
- [Reduce cardinality](/guides/cardinality/): drop device labels and series.
