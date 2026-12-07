---
title: CLI reference
description: Reference for the eero-exporter command line in 4.10.0. Lists every command with its arguments, options, short forms, environment variables, defaults, exit codes, and examples.
---

The package installs one command, `eero-exporter`, with nine subcommands:

```text
eero-exporter [OPTIONS] COMMAND [ARGS]...
```

| Command | What it does |
|---|---|
| [`login`](#login) | Sends a verification code, prompts for it, and saves the session. |
| [`logout`](#logout) | Deletes the local session file. |
| [`validate`](#validate) | Tests the session against the API, for scripts and health checks. |
| [`status`](#status) | Shows the authentication state and your networks. |
| [`test`](#test) | Runs one collection cycle with debug logging, without serving. |
| [`session-info`](#session-info) | Prints session file diagnostics, never the token. |
| [`serve`](#serve) | Starts the HTTP server and the background collection loop. |
| [`probe`](#probe) | Runs the read-only API probe and writes a redacted report. |
| [`version`](#version) | Prints the exporter version. |

Every command accepts `--help`. Every option of every command also has an environment variable, which `--help` shows. For `serve`, every option except `--config-file` also has a YAML key. The [option tables](/configure/configuration/#options-by-command) list all three for each option, and [Precedence](/configure/configuration/#precedence) explains which one wins.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. |
| `1` | Invalid or expired session, API error, missing session file (except for `validate` and `logout`), refused startup, or failed collection. `logout` exits `0` when no session file exists. |
| `2` | `validate`: no session file. `serve`: terminal authentication failure with `--auth-failure-exit`. `probe`: the write guard blocked a non-GET request, which is a bug in the probe. |

## login

```text
eero-exporter login [OPTIONS] IDENTIFIER
```

Asks eero to send a verification code to `IDENTIFIER`, prompts for the code, and saves the session file with mode `0600`.

| Argument or option | Short | Environment variable | Default | Description |
|---|---|---|---|---|
| `IDENTIFIER` | | | required | The email address or phone number of your eero account. Write phone numbers in E.164 form. |
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` | Where to save the session. |

Exit codes: `0` after a successful sign-in. `1` when eero rejects the identifier or the code, or the API returns an error. The command prints a one-line reason, such as `Login failed:` or `Verification failed:`, and never the API response.

```bash
eero-exporter login you@example.com
eero-exporter login +15555550100 --session-file /srv/eero/session.json
```

## logout

```text
eero-exporter logout [OPTIONS]
```

Deletes the session file. It doesn't contact the API, so the token isn't revoked on the server.

| Option | Short | Environment variable | Default |
|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` |

Exit code: `0`, also when no session file exists. The command prints `No session file found.` in that case.

## validate

```text
eero-exporter validate [OPTIONS]
```

Loads the session and lists your networks. Use it in scripts, CI pipelines, and health checks. The first time 4.x uses a 3.x session file, the SDK converts it to schema 2, so `validate` is also how you convert a file before you mount it read-only.

| Option | Short | Environment variable | Default | Description |
|---|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` | The session file to test. |
| `--quiet` | `-q` | `EERO_EXPORTER_QUIET` | `false` | Prints only errors and makes one network-list read (two GET requests). Without it, the command also reads each network once to print its status. |

Exit codes: `0` when the session is valid. `1` when it's invalid or expired, or the API returns an error. `2` when the session file doesn't exist.

```bash
eero-exporter validate
eero-exporter validate -q && echo valid || echo invalid
```

## status

```text
eero-exporter status [OPTIONS]
```

Prints a table of your networks with their name, status, and network ID.

| Option | Short | Environment variable | Default |
|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` |

Exit codes: `0`, also when the account has no networks. `1` when the session file doesn't exist, the session has expired, or the API returns an error.

## test

```text
eero-exporter test [OPTIONS]
```

Runs one full collection cycle with `DEBUG` logging and exits, without starting the HTTP server. The cycle uses the built-in defaults for every collection option; it doesn't read the YAML file or the `serve` environment variables. Use it to check that collection works and to see what the API returns.

| Option | Short | Environment variable | Default |
|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` |

Exit codes: `0` when the cycle succeeds. `1` when the session file doesn't exist or the cycle fails.

## session-info

```text
eero-exporter session-info [OPTIONS]
```

Reads the session file without calling the API, and prints its path, whether it exists, its permission mode, whether the current user owns it, whether its directory is writable, its credential schema version, and whether it contains a token. It never prints the token.

| Option | Short | Environment variable | Default |
|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` |

Exit codes: `0` when the file exists and is a JSON object. `1` when the file is missing, can't be read, isn't valid JSON, or isn't a JSON object.

```text
Session file: /home/you/.config/eero-exporter/session.json
Exists: True
Mode: -rw------- (0o600)
Owned by current user: True
Directory writable: True
Schema version: 2
Token present: True
```

`Schema version: 1 (legacy)` means that 4.x hasn't used the file yet.

## serve

```text
eero-exporter serve [OPTIONS]
```

Starts the HTTP server and the background collection loop. It runs the first collection cycle right away and then one every `--interval` seconds, and serves the cached results on `/metrics`. For the routes, see [HTTP endpoints](/reference/endpoints/).

`-h` is the short form of `--host`, not of `--help`. To see the help text, use `eero-exporter serve --help`.

### Server and collection options

| Option | Short | Environment variable | Default |
|---|---|---|---|
| `--port` | `-p` | `EERO_EXPORTER_PORT` | `10052` |
| `--host` | `-h` | `EERO_EXPORTER_HOST` | `0.0.0.0` |
| `--interval` | `-i` | `EERO_EXPORTER_INTERVAL` | `60` (seconds) |
| `--session-file` | `-s` | `EERO_EXPORTER_SESSION_FILE` | `~/.config/eero-exporter/session.json` |
| `--config-file`, alias `--config` | `-c` | `EERO_EXPORTER_CONFIG_FILE` | `~/.config/eero-exporter/config.yml` |
| `--log-level` | `-l` | `EERO_EXPORTER_LOG_LEVEL` | `INFO` (`DEBUG`, `INFO`, `WARNING`, or `ERROR`) |

### Family and tier options

Each of these is an on and off pair. The environment variable takes `true` or `false`.

| Option pair | Environment variable | Default |
|---|---|---|
| `--include-devices` / `--no-devices` | `EERO_EXPORTER_INCLUDE_DEVICES` | on |
| `--include-profiles` / `--no-profiles` | `EERO_EXPORTER_INCLUDE_PROFILES` | on |
| `--include-data-usage` / `--no-data-usage` | `EERO_EXPORTER_INCLUDE_DATA_USAGE` | on |
| `--include-ethernet` / `--no-ethernet` | `EERO_EXPORTER_INCLUDE_ETHERNET` | on |
| `--include-thread` / `--no-thread` | `EERO_EXPORTER_INCLUDE_THREAD` | on (no metric depends on it) |
| `--include-port-forwards` / `--no-port-forwards` | `EERO_EXPORTER_INCLUDE_PORT_FORWARDS` | on |
| `--include-reservations` / `--no-reservations` | `EERO_EXPORTER_INCLUDE_RESERVATIONS` | on |
| `--include-blacklist` / `--no-blacklist` | `EERO_EXPORTER_INCLUDE_BLACKLIST` | on |
| `--include-insights` / `--no-insights` | `EERO_EXPORTER_INCLUDE_INSIGHTS` | on |
| `--include-extended` / `--no-extended` | `EERO_EXPORTER_INCLUDE_EXTENDED` | on |
| `--include-rf` / `--no-rf` | `EERO_EXPORTER_INCLUDE_RF` | on |
| `--include-per-profile` / `--no-per-profile` | `EERO_EXPORTER_INCLUDE_PER_PROFILE` | off |
| `--include-per-device` / `--no-per-device` | `EERO_EXPORTER_INCLUDE_PER_DEVICE` | off |
| `--include-per-eero` / `--no-per-eero` | `EERO_EXPORTER_INCLUDE_PER_EERO` | off |
| `--include-unverified` / `--no-unverified` | `EERO_EXPORTER_INCLUDE_UNVERIFIED` | off |

For what each tier adds and costs, see [Collection tiers](/reference/metrics/#collection-tiers).

### Premium options

| Option | Environment variable | Default |
|---|---|---|
| `--include-premium` / `--no-premium` | `EERO_EXPORTER_INCLUDE_PREMIUM` | on |
| `--include-premium-insights` / `--no-premium-insights` | `EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS` | on |
| `--include-premium-channel-utilization` / `--no-premium-channel-utilization` | `EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION` | on |
| `--premium-backoff-max` | `EERO_EXPORTER_PREMIUM_BACKOFF_MAX` | `86400` (seconds; `0` turns the backoff off; must be `0` or more) |

See [Premium features](/configure/configuration/#premium-features).

### API client and behavior options

| Option | Environment variable | Default |
|---|---|---|
| `--get-retries` | `EERO_EXPORTER_GET_RETRIES` | `1` |
| `--send-legacy-cookie` / `--no-legacy-cookie` | `EERO_EXPORTER_SEND_LEGACY_COOKIE` | on |
| `--accept-language` | `EERO_EXPORTER_ACCEPT_LANGUAGE` | `en-US` |
| `--data-usage-periods` | `EERO_EXPORTER_DATA_USAGE_PERIODS` | `day,week,month` |
| `--eeros-from-envelope` / `--no-eeros-from-envelope` | `EERO_EXPORTER_EEROS_FROM_ENVELOPE` | off |
| `--auth-failure-exit` / `--no-auth-failure-exit` | `EERO_EXPORTER_AUTH_FAILURE_EXIT` | off |
| `--expose-public-ip` / `--no-expose-public-ip` | `EERO_EXPORTER_EXPOSE_PUBLIC_IP` | off |
| `--wan-burst` / `--no-wan-burst` | `EERO_EXPORTER_WAN_BURST` | off |
| `--include-admin-networks` / `--no-include-admin-networks` | `EERO_EXPORTER_INCLUDE_ADMIN_NETWORKS` | off |

See [Option notes](/configure/configuration/#option-notes).

### Browser sign-in options

| Option | Environment variable | Default |
|---|---|---|
| `--auth-ui` / `--no-auth-ui` | `EERO_EXPORTER_AUTH_UI` | off |
| `--auth-ui-token` | `EERO_EXPORTER_AUTH_UI_TOKEN` | none (at least 16 characters when `--auth-ui` is on) |
| `--auth-ui-pending-ttl` | `EERO_EXPORTER_AUTH_UI_PENDING_TTL` | `600` (seconds) |

Set `--auth-ui-token` through the environment variable or the YAML key `auth_ui_token`, never on the command line. See [Browser sign-in options](/configure/configuration/#browser-sign-in-options).

### Startup rules and exit codes

- Without `--auth-ui`, a missing session file stops `serve` with `Not authenticated.` and exit code `1`.
- With `--auth-ui`, `serve` starts without a session file and prints the `/auth` address. `/health` reports `"auth": "required"` until you sign in.
- With `--auth-ui` and no `--auth-ui-token` of at least 16 characters, `serve` exits with `1`.
- With `--auth-failure-exit`, `serve` exits with `2` after a terminal authentication failure. A missing session file at startup doesn't trigger it, so you can combine it with `--auth-ui`.
- On `SIGINT` or `SIGTERM`, `serve` stops the collection loop and the HTTP server and exits with `0`.

```bash
eero-exporter serve --port 9200 --interval 120
eero-exporter serve --no-devices --no-data-usage
eero-exporter serve --include-per-profile --include-per-device --include-per-eero --include-unverified
EERO_EXPORTER_AUTH_UI=true EERO_EXPORTER_AUTH_UI_TOKEN="$(cat /run/secrets/eero-auth-ui)" eero-exporter serve
```

## probe

```text
eero-exporter probe [OPTIONS]
```

Runs a fixed list of documented read requests against your live network and writes a redacted report: `<date>-eero-api-<sdk version>.json` and a Markdown summary with the same name. Use it to attach response shapes to a bug report or a request for a new metric. The probe sends GET requests only, works on a `0600` copy of the session file, and replaces every value that could identify you with its type or length. See [Probe report redaction](/configure/security/#probe-report-redaction).

`probe` options use the prefix `EERO_EXPORTER_PROBE_`.

| Option | Short | Environment variable | Default | Description |
|---|---|---|---|---|
| `--session-file` | `-s` | `EERO_EXPORTER_PROBE_SESSION_FILE` | `~/.config/eero-exporter/session.json` | The session file to copy. The original is never written to. |
| `--out` | `-o` | `EERO_EXPORTER_PROBE_OUT` | `probes` | The directory for the report and its summary. |
| `--budget` | `-b` | `EERO_EXPORTER_PROBE_BUDGET` | `80` | The maximum number of GET requests for the whole run. |
| `--rate` | `-r` | `EERO_EXPORTER_PROBE_RATE` | `1.0` | The maximum number of requests per second. |
| `--only` | | `EERO_EXPORTER_PROBE_ONLY` | none | Runs a single step, by label. |
| `--dry-run` | | `EERO_EXPORTER_PROBE_DRY_RUN` | `false` | Lists the planned steps and makes no request. |
| `--keep-copy` | | `EERO_EXPORTER_PROBE_KEEP_COPY` | `false` | Keeps the temporary session copy instead of deleting it at exit. |
| `--log-level` | `-l` | `EERO_EXPORTER_PROBE_LOG_LEVEL` | `INFO` | The logging level. |

The probe stops early when it runs out of budget, on the first rate-limit response, and on any authentication failure.

Exit codes: `0` on success, and after `--dry-run`. `1` when the session file doesn't exist or `--only` names an unknown step; the command then lists the known step labels. `2` when the write guard blocks a non-GET request, which is a bug in the probe.

```bash
eero-exporter probe --dry-run
eero-exporter probe --out ./probes --budget 80 --rate 1.0
eero-exporter probe --only network
```

## version

```text
eero-exporter version
```

Prints the installed version, for example `eero-prometheus-exporter v4.10.0`. Exit code: `0`.

## Related pages

- [Configuration](/configure/configuration/): precedence, the YAML file, and the generated option tables.
- [Authentication and sessions](/configure/authentication/): what `login`, `validate`, and `logout` do to the session file.
- [HTTP endpoints](/reference/endpoints/): what `serve` exposes.
- [Troubleshooting](/help/troubleshooting/): use `validate`, `test`, and `probe` to diagnose problems.
