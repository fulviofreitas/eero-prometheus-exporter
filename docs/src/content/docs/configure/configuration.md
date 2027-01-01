---
title: Configuration
description: Configure eero-prometheus-exporter with CLI flags, EERO_EXPORTER_* environment variables, or a YAML file. Covers precedence, collection tiers and their API cost, premium gating, the browser sign-in options, and every option by command.
---

You can set every exporter option in three ways: as a command-line flag, as an `EERO_EXPORTER_*` environment variable, or, for `serve`, as a key in a YAML file. The [option tables](#options-by-command) at the end of this page are generated from the CLI, so they list every option with its environment variable, YAML key, and default.

## Precedence

When the same option is set in more than one place, the exporter uses the first of these that's set:

1. The command-line flag.
2. The environment variable.
3. The YAML config file.
4. The built-in default.

A flag that you don't pass never overrides the YAML file. For example, if `config.yml` sets `collection_interval: 120` and you run `eero-exporter serve --port 9200`, the interval stays at 120 seconds.

Only `serve` reads the YAML file. The other commands, such as `login` and `validate`, take their options from flags and environment variables only. If you move the session file with the YAML key `session_file`, pass the same path to `login` with `--session-file` or `EERO_EXPORTER_SESSION_FILE`.

## Environment variables

Each option's environment variable is `EERO_EXPORTER_` followed by the long flag name in upper snake case. For example, `--include-per-eero` becomes `EERO_EXPORTER_INCLUDE_PER_EERO`. For the paired on and off flags, the variable takes the name of the "on" flag. `probe` options use the prefix `EERO_EXPORTER_PROBE_` instead.

Values follow these formats:

- **Booleans:** `true` or `false`, `1` or `0`, `yes` or `no`, `on` or `off`. For example, `EERO_EXPORTER_INCLUDE_DEVICES=false` has the same effect as `--no-devices`.
- **Lists:** comma-separated, without spaces around the commas. For example, `EERO_EXPORTER_DATA_USAGE_PERIODS=day,month`.
- **Paths:** absolute paths. A container doesn't expand `~` in an environment variable.

```bash
EERO_EXPORTER_INTERVAL=120 EERO_EXPORTER_INCLUDE_PER_EERO=true eero-exporter serve
```

## YAML config file

`serve` reads `~/.config/eero-exporter/config.yml` if it exists. To use another file, pass `--config-file` (or its alias `--config`, short form `-c`) or set `EERO_EXPORTER_CONFIG_FILE`. If the file doesn't exist, `serve` uses the defaults without an error.

The following file sets every YAML key to its default value, except `session_file`, which shows an absolute path in place of the default. Copy only the keys that you want to change:

```yaml title="config.yml"
# Server
port: 10052
host: "0.0.0.0"

# Collection
collection_interval: 60          # seconds between collection cycles
session_file: "/home/you/.config/eero-exporter/session.json"   # use an absolute path
log_level: INFO                  # DEBUG, INFO, WARNING, or ERROR

# Core families
include_devices: true
include_profiles: true
include_data_usage: true
include_ethernet: true
include_thread: true             # accepted; no metric depends on it
include_port_forwards: true
include_reservations: true
include_blacklist: true
include_insights: true

# Tiers
include_extended: true
include_rf: true
include_per_profile: false
include_per_device: false
include_per_eero: false
include_unverified: false

# Premium (eero Plus and eero Secure) gating
include_premium: true
include_premium_insights: true
include_premium_channel_utilization: true
premium_backoff_max: 86400       # seconds; 0 turns the backoff off

# eero API client
get_retries: 1
send_legacy_cookie: true
accept_language: "en-US"
data_usage_periods: [day, week, month]
eeros_from_envelope: false

# Behavior
auth_failure_exit: false
expose_public_ip: false
wan_burst: false                 # the one opt-in POST; see Security
include_admin_networks: false

# Browser sign-in page
auth_ui: false
# auth_ui_token: "a-long-random-secret-of-16-plus-characters"
auth_ui_pending_ttl: 600
```

Keep these points in mind when you write the file:

- The exporter doesn't expand `~` in YAML values. Write `session_file` as an absolute path.
- `data_usage_periods` accepts a YAML list or a comma-separated string.
- `--config-file` names the file itself, so it has no YAML key.
- The file also accepts the keys `metrics_path` and `timeout`, which have no effect: the server always serves metrics at `/metrics`.

:::caution[Invalid settings are skipped]
The exporter skips an unknown or misspelled key and logs `Ignoring unknown setting <key> in <path>`. If it rejects a value, such as a period other than `day`, `week`, or `month`, it logs `Ignoring invalid setting <key> in <path>: <reason>, using its default`. The rest of the file still applies. If the file isn't valid YAML, the exporter logs `Error loading config from <path>: <reason>, using defaults` and ignores the whole file. Check the log after you change the file.

A skipped setting uses its default, which can be less strict than the value you meant. For example, if you misspell `host: 127.0.0.1`, the server listens on all interfaces. Versions before 4.11.1 ignored the whole file if any setting was invalid.
:::

## Collection tiers

The exporter groups its API reads into tiers so that you can trade the number of requests and series against coverage. `core`, `extended`, and `rf` are on by default and cost about 29 GET requests per cycle for one network. The opt-in tiers `per_profile`, `per_device`, `per_eero`, and `unverified` raise that to about 66 on a network with 4 eeros and 10 profiles.

| Tier | Flag | Default |
|---|---|---|
| `core` | One `--include-*` flag per family | on |
| `extended` | `--include-extended` | on |
| `rf` | `--include-rf` | on |
| `per_profile` | `--include-per-profile` | off |
| `per_device` | `--include-per-device` | off |
| `per_eero` | `--include-per-eero` | off |
| `unverified` | `--include-unverified` | off |

For the requests that each tier adds and the metrics in it, see [Collection tiers](/reference/metrics/#collection-tiers) in the metrics reference. A family that's off isn't registered, so its metrics don't appear on `/metrics` at all.

:::caution[API rate limit]
eero doesn't publish the rate limit of its cloud API; it's roughly 100 requests per minute per account. Collection cycles call the API, and scrapes don't. Before you turn on an opt-in tier or lower `--interval`, multiply the requests per cycle by the number of cycles per minute, and keep the result well below that limit. Watch `eero_exporter_api_requests_last_cycle` and `eero_exporter_api_requests_total{status="rate_limited"}` after the change.
:::

To reduce the cost or the number of series, see [Reduce cardinality](/guides/cardinality/).

## Option notes

These options change how the exporter talks to the API or what it exports. Each one is also listed in the [option tables](#eero-exporter-serve).

- **`--interval`:** seconds between collection cycles (YAML key `collection_interval`, default `60`). The next cycle starts `--interval` seconds after the previous one finishes.
- **`--get-retries`:** how many more times the eero-api client tries a GET request that fails with a transport error or an HTTP 5xx response. Default `1`. Retries never apply to POST requests.
- **`--send-legacy-cookie`:** the client authenticates with the `X-User-Token` header. By default, it also sends the session token as the legacy session cookie. Turn it off with `--no-legacy-cookie` only if your account works with the header alone.
- **`--accept-language`:** the value of the `X-Accept-Language` header that the client sends with every request. Default `en-US`.
- **`--data-usage-periods`:** the data-usage windows to read: any of `day`, `week`, and `month`, comma-separated. Each window costs one GET request per cycle, and one more request reads the usage breakdown. Drop the windows that you don't chart.
- **`--eeros-from-envelope`:** read the eero list from the network response that the exporter already fetched, instead of a separate eeros request. Saves one request per cycle. Off by default, because the separate request is the documented shape.
- **`--auth-failure-exit`:** exit with status `2` after a terminal authentication failure instead of retrying every cycle. Use it under a supervisor that can provide a new session. See [When the session ends](/configure/authentication/#when-the-session-ends).
- **`--expose-public-ip`:** add the network's public IP address as the `public_ip` label of `eero_network_info`. Off by default because `/metrics` is unauthenticated.
- **`--include-thread`:** accepted for compatibility. No metric depends on it; `eero_network_thread_enabled` is always collected.
- **`--wan-burst`:** sample live WAN throughput into `eero_network_wan_download_mbps` and `eero_network_wan_upload_mbps` by sending one burst-reporter POST per network per cycle. This is the only non-authentication write the exporter can make, and it's off by default. Each burst adds a wait of about 12 seconds to the cycle. See [Security](/configure/security/#wan-throughput-sampling-opt-in-write).
- **`--include-admin-networks`:** also scrape networks that your account administers through eero Multi-Admin but doesn't own. See [Networks that you administer but don't own](/configure/authentication/#networks-that-you-administer-but-dont-own).

## Premium features

Some reads need an active eero Plus or eero Secure subscription. Without one, the API rejects them with HTTP 403, the exporter counts them as `status="premium_required"`, and the SDK logs an error line for each. The exporter avoids those requests in three ways.

### Entitlement gate

When the `extended` tier is on, the exporter reads each network's entitlements before any subscription-gated read. If the list of entitlements is empty, the network has no subscription, and the exporter skips its subscription-gated reads. Any other answer, including a failed read, lets the reads run.

### Rejection backoff

When the API rejects a subscription-gated product with `premium_required`, the exporter stops calling that product on that network for one hour. Each further rejection doubles the wait, up to `--premium-backoff-max` seconds (default `86400`, one day). A successful read clears the wait. `0` turns the backoff off. The backoff lives in memory, so a restart clears it.

`eero_exporter_premium_backoff_seconds{network_id,product}` shows the time left for each product. It's absent when `--premium-backoff-max` is `0`.

### Flags

| Flag | Environment variable | Skips |
|---|---|---|
| `--no-premium` | `EERO_EXPORTER_INCLUDE_PREMIUM=false` | Every subscription-gated read: insights, channel utilization, the advanced content filter, and the trailing-hour usage read |
| `--no-premium-insights` | `EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS=false` | Network, profile, and device insights |
| `--no-premium-channel-utilization` | `EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION=false` | Channel utilization; the free per-eero radio statistics stay |

`--no-premium` overrides the two per-product flags. These flags only ever turn reads off: the family and tier flags, such as `--include-insights` and `--include-rf`, keep their meaning.

A skipped read doesn't count as a request, and the exporter removes its series instead of leaving the last values in place. `eero_network_premium_enabled` is exported even with `--no-premium`. When the entitlements are available, it reports whether a subscription is active (`1`) or not (`0`); otherwise it uses the premium status from the network response.

## Browser sign-in options

`serve --auth-ui` turns on a sign-in page at `/auth`. Three options control it:

| Flag | Environment variable | Default | Purpose |
|---|---|---|---|
| `--auth-ui` | `EERO_EXPORTER_AUTH_UI` | `false` | Turns the page on. Without it, every `/auth` route returns `404`. |
| `--auth-ui-token` | `EERO_EXPORTER_AUTH_UI_TOKEN` | none | The shared secret that every form submission must include. At least 16 characters, or `serve` exits with `1`. |
| `--auth-ui-pending-ttl` | `EERO_EXPORTER_AUTH_UI_PENDING_TTL` | `600` | Seconds that a started sign-in waits for its verification code. |

Pass the token through the environment variable or the YAML key `auth_ui_token`, not on the command line: every local user can read a process's arguments. The exporter masks the token when it dumps its configuration and never logs it. For the threat model, see [Security](/configure/security/#browser-sign-in-page-auth).

## Options by command

The tables in this section are generated from the CLI by `scripts/gen_config_doc.py`. Don't edit them by hand.

<!-- BEGIN GENERATED: options -->

### `eero-exporter serve`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--port` | `EERO_EXPORTER_PORT` | `port` | `10052` | Port to listen on (default: 10052, registered in Prometheus wiki) |
| `--host` | `EERO_EXPORTER_HOST` | `host` | `0.0.0.0` | Host to bind to |
| `--interval` | `EERO_EXPORTER_INTERVAL` | `collection_interval` | `60` | Collection interval in seconds |
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | `session_file` | `~/.config/eero-exporter/session.json` | Path to session file |
| `--config-file` | `EERO_EXPORTER_CONFIG_FILE` | - | `~/.config/eero-exporter/config.yml` | Path to config file (--config is kept as an alias) |
| `--log-level` | `EERO_EXPORTER_LOG_LEVEL` | `log_level` | `INFO` | Log level (DEBUG, INFO, WARNING, ERROR) |
| `--include-devices` | `EERO_EXPORTER_INCLUDE_DEVICES` | `include_devices` | `true` | Include device metrics |
| `--include-profiles` | `EERO_EXPORTER_INCLUDE_PROFILES` | `include_profiles` | `true` | Include profile metrics |
| `--include-data-usage` | `EERO_EXPORTER_INCLUDE_DATA_USAGE` | `include_data_usage` | `true` | Include data usage metrics (one API call per usage period, plus one breakdown call per collection cycle) |
| `--include-premium` | `EERO_EXPORTER_INCLUDE_PREMIUM` | `include_premium` | `true` | Master switch for every subscription-gated read (insights, channel utilization, advanced content filter, current usage); --no-premium overrides the per-product flags |
| `--include-premium-insights` | `EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS` | `include_premium_insights` | `true` | Read the subscription-gated insights (network, profile, device); --no-premium overrides this |
| `--include-premium-channel-utilization` | `EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION` | `include_premium_channel_utilization` | `true` | Read the subscription-gated channel utilization; --no-premium overrides this (the free radio channel stats are unaffected) |
| `--premium-backoff-max` | `EERO_EXPORTER_PREMIUM_BACKOFF_MAX` | `premium_backoff_max` | `86400` | Cap in seconds on the retry backoff after a subscription rejection; 0 disables it |
| `--include-ethernet` | `EERO_EXPORTER_INCLUDE_ETHERNET` | `include_ethernet` | `true` | Include ethernet port metrics |
| `--include-thread` | `EERO_EXPORTER_INCLUDE_THREAD` | `include_thread` | `true` | Include Thread network metrics |
| `--include-port-forwards` | `EERO_EXPORTER_INCLUDE_PORT_FORWARDS` | `include_port_forwards` | `true` | Include port-forward metrics |
| `--include-reservations` | `EERO_EXPORTER_INCLUDE_RESERVATIONS` | `include_reservations` | `true` | Include DHCP reservation metrics |
| `--include-blacklist` | `EERO_EXPORTER_INCLUDE_BLACKLIST` | `include_blacklist` | `true` | Include blacklist metrics |
| `--include-insights` | `EERO_EXPORTER_INCLUDE_INSIGHTS` | `include_insights` | `true` | Include insights metrics |
| `--include-extended` | `EERO_EXPORTER_INCLUDE_EXTENDED` | `include_extended` | `true` | Include the extended tier (entitlements, wpa3, permissions, ...) |
| `--include-rf` | `EERO_EXPORTER_INCLUDE_RF` | `include_rf` | `true` | Include the RF tier (channel utilization per band) |
| `--include-per-profile` | `EERO_EXPORTER_INCLUDE_PER_PROFILE` | `include_per_profile` | `false` | Include the per-profile tier (off by default, extra GETs per profile) |
| `--include-per-device` | `EERO_EXPORTER_INCLUDE_PER_DEVICE` | `include_per_device` | `false` | Include the per-device tier (off by default, high cardinality) |
| `--include-per-eero` | `EERO_EXPORTER_INCLUDE_PER_EERO` | `include_per_eero` | `false` | Include the per-eero tier (nightlight, connections, ...) |
| `--include-unverified` | `EERO_EXPORTER_INCLUDE_UNVERIFIED` | `include_unverified` | `false` | Include unverified-shape families (off until a shape is captured) |
| `--get-retries` | `EERO_EXPORTER_GET_RETRIES` | `get_retries` | `1` | Bounded SDK GET retry count on transport/5xx errors (never writes) |
| `--send-legacy-cookie` | `EERO_EXPORTER_SEND_LEGACY_COOKIE` | `send_legacy_cookie` | `true` | Also send the legacy session cookie alongside X-User-Token |
| `--accept-language` | `EERO_EXPORTER_ACCEPT_LANGUAGE` | `accept_language` | `en-US` | Value sent as the X-Accept-Language header |
| `--data-usage-periods` | `EERO_EXPORTER_DATA_USAGE_PERIODS` | `data_usage_periods` | `day,week,month` | Comma-separated data-usage windows to collect (day,week,month) |
| `--eeros-from-envelope` | `EERO_EXPORTER_EEROS_FROM_ENVELOPE` | `eeros_from_envelope` | `false` | Read eeros from the cached network envelope instead of a separate GET |
| `--auth-failure-exit` | `EERO_EXPORTER_AUTH_FAILURE_EXIT` | `auth_failure_exit` | `false` | Exit non-zero on a terminal authentication failure instead of retrying forever |
| `--expose-public-ip` | `EERO_EXPORTER_EXPOSE_PUBLIC_IP` | `expose_public_ip` | `false` | Add public_ip back onto eero_network_info (off by default) |
| `--wan-burst` | `EERO_EXPORTER_WAN_BURST` | `wan_burst` | `false` | Sample live WAN throughput (eero_network_wan_download_mbps/upload) by POSTing one burst-reporter request per network per cycle. The only non-auth write the exporter can make; off by default |
| `--include-admin-networks` | `EERO_EXPORTER_INCLUDE_ADMIN_NETWORKS` | `include_admin_networks` | `false` | Also scrape eero Multi-Admin networks you administer but do not own. Off by default: every extra network adds a full set of GETs per cycle against the shared rate limit and exports another household's device names |
| `--auth-ui` | `EERO_EXPORTER_AUTH_UI` | `auth_ui` | `false` | Enable the opt-in /auth web login page. Put it behind TLS or a trusted network -- it accepts a shared secret over plain HTTP otherwise |
| `--auth-ui-token` | `EERO_EXPORTER_AUTH_UI_TOKEN` | `auth_ui_token` | - | Shared secret required by /auth (min 16 chars, never logged) |
| `--auth-ui-pending-ttl` | `EERO_EXPORTER_AUTH_UI_PENDING_TTL` | `auth_ui_pending_ttl` | `600` | Seconds a pending /auth login->verify flow stays valid before expiring |

### `eero-exporter login`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |

### `eero-exporter logout`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |

### `eero-exporter validate`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |
| `--quiet` | `EERO_EXPORTER_QUIET` | - | `false` | Only output errors, exit 0 if valid, 1 if invalid |

### `eero-exporter status`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |

### `eero-exporter test`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |

### `eero-exporter session-info`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Path to session file |

### `eero-exporter probe`

| Flag | Environment variable | YAML key | Default | Description |
|---|---|---|---|---|
| `--session-file` | `EERO_EXPORTER_PROBE_SESSION_FILE` | - | `~/.config/eero-exporter/session.json` | Session file to copy for the run (the original is never written to) |
| `--out` | `EERO_EXPORTER_PROBE_OUT` | - | `probes` | Directory for the redacted JSON report and its Markdown summary |
| `--budget` | `EERO_EXPORTER_PROBE_BUDGET` | - | `80` | Maximum number of GET requests for the whole run |
| `--rate` | `EERO_EXPORTER_PROBE_RATE` | - | `1.0` | Maximum requests per second |
| `--only` | `EERO_EXPORTER_PROBE_ONLY` | - | - | Run a single step by label |
| `--dry-run` | `EERO_EXPORTER_PROBE_DRY_RUN` | - | `false` | List the planned steps and make no request |
| `--keep-copy` | `EERO_EXPORTER_PROBE_KEEP_COPY` | - | `false` | Keep the temporary session copy instead of deleting it at exit |
| `--log-level` | `EERO_EXPORTER_PROBE_LOG_LEVEL` | - | `INFO` | Logging level |

<!-- END GENERATED: options -->

## Related pages

- [CLI reference](/reference/cli/): every command, its arguments, and its exit codes.
- [Authentication and sessions](/configure/authentication/): the session file and the sign-in flow.
- [Docker](/configure/docker/): set options in a container.
- [Metrics reference](/reference/metrics/): the metrics that each tier and family adds.
