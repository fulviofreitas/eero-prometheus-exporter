---
title: Authentication and sessions
description: How the exporter signs in to eero with a verification code, where it stores the session file, how to inspect, validate, and clear the session, what happens when the session expires, and which networks it scrapes.
---

The exporter signs in to the eero cloud API the same way the eero app does: you enter an email address or phone number, eero sends a one-time verification code, and the code is exchanged for a session token. There's no password. The exporter stores the token in a _session file_ and reuses it for every collection cycle until eero ends the session.

## Sign in

1. Run `login` with your account's email address, or a phone number in E.164 form:

   ```bash
   eero-exporter login you@example.com
   # or
   eero-exporter login +15555550100
   ```

2. Enter the verification code that eero sends by email or text message.

If eero rejects the identifier or the code, the command prints a one-line reason (`Login failed:` or `Verification failed:`) and exits with `1`. It never prints the API response.

To sign in on a machine where you can't type at a terminal, such as a container without an interactive shell, use the [browser sign-in page](#sign-in-from-a-browser).

## The session file

| Property | Value |
|---|---|
| Default path | `~/.config/eero-exporter/session.json` |
| Container path | `/home/eero/.config/eero-exporter/session.json` |
| Permissions | `0600`, readable and writable only by its owner |
| Format | JSON: `{"session_id": "<token>", "schema_version": 2}` |

The eero-api SDK writes the file atomically: it writes a temporary file in the same directory and renames it over the old one, so a crash never leaves a half-written record. Because of that, the **directory** that holds the session file must be writable by the user that runs the exporter, not only the file. The exporter creates the directory if it doesn't exist.

The SDK rewrites the file in place when it migrates a 3.x file to schema 2 and when it refreshes the session. 3.x can't read a schema-2 file; see [Upgrade from 3.x](/guides/upgrade-from-3x/).

:::caution[Treat the session file like a password]
Anyone with a copy of the session file can read and change your eero network through the API. Don't commit it, share it, or attach it to an issue.
:::

### Use a different location

Every command that touches the session accepts `--session-file` (short form `-s`) and the environment variable `EERO_EXPORTER_SESSION_FILE`. For `serve`, you can also set the YAML key `session_file`. Use the same location for `login` and for `serve`:

```bash
export EERO_EXPORTER_SESSION_FILE=/var/lib/eero-exporter/session.json
eero-exporter login you@example.com
eero-exporter serve
```

`probe` reads `EERO_EXPORTER_PROBE_SESSION_FILE` instead, and only ever reads a copy of the file.

## Check the session

Three commands report on the session. Only `session-info` works without calling the API.

### `session-info`

`session-info` reads the file and prints diagnostics. It never prints the token, only whether one is present:

```text
Session file: /home/you/.config/eero-exporter/session.json
Exists: True
Mode: -rw------- (0o600)
Owned by current user: True
Directory writable: True
Schema version: 2
Token present: True
```

`Schema version: 1 (legacy)` means that 4.x hasn't used the file yet. `Directory writable: False` means that the SDK can't save a migrated or refreshed session; see [The session file](#the-session-file).

### `validate`

`validate` loads the session and lists your networks. It's meant for scripts and health checks:

```bash
eero-exporter validate -q && echo valid || echo invalid
```

| Exit code | Meaning |
|---|---|
| `0` | The session is valid. |
| `1` | The session is invalid or expired, or the API returned an error. |
| `2` | The session file doesn't exist. |

With `--quiet` (`-q`), the command prints only errors and makes one network-list read (two GET requests: `/networks` and `/account`). Without it, it also reads each network once to print its status.

### `status`

`status` prints a table of your networks with their status and network ID. It exits with `1` when no session file exists or the API rejects the session.

## When the session ends

The SDK has no client-side expiry: the eero server decides when a session ends. When the API answers with HTTP 401, the SDK refreshes the session and repeats the request, so short-lived tokens don't interrupt collection.

When the refresh fails, the failure is _terminal_:

- The SDK deletes the session file.
- `eero_up` drops to `0`, and `eero_exporter_scrape_errors_total{error_type="auth"}` increases by one per collection cycle.
- `/health` returns `503` with `"session_valid": false`.
- `serve` keeps running and retries every cycle. The next time it starts, it refuses to start and exits with `1`, because the session file is gone, unless `--auth-ui` is on.

To recover, run `eero-exporter login` again, or sign in through `/auth` if you enabled it. A running `serve` picks up the new session file on its next cycle.

### Exit instead of retrying

If a supervisor such as systemd or Kubernetes restarts the exporter, set `--auth-failure-exit` (`EERO_EXPORTER_AUTH_FAILURE_EXIT=true`). After a terminal authentication failure, `serve` logs one error and exits with status `2`. A missing session file at startup doesn't trigger it; that's exit `1`.

Under systemd, add `RestartPreventExitStatus=2` to the unit so that a dead session doesn't cause a restart loop:

```ini title="eero-exporter.service"
[Service]
ExecStart=/opt/eero-exporter/bin/eero-exporter serve --auth-failure-exit
Restart=on-failure
RestartPreventExitStatus=2
```

## Sign out

```bash
eero-exporter logout
```

`logout` deletes the local session file. It doesn't contact the API, so the token isn't revoked on the server. To rotate the session, run `logout` and then `login`.

## Sign in from a browser

`serve --auth-ui` turns on a sign-in page at `/auth` on the exporter's own port. The page runs the same identifier-then-code sign-in and writes the same session file that the collector reads. It requires a shared secret of at least 16 characters in `--auth-ui-token`:

```bash
export EERO_EXPORTER_AUTH_UI=true
export EERO_EXPORTER_AUTH_UI_TOKEN='a-long-random-secret-of-16-plus-characters'
eero-exporter serve
```

With `--auth-ui` on, `serve` starts even when no session file exists, and `/health` reports `"auth": "required"` until you sign in. Open `http://exporter.example.com:10052/auth`, enter the access token and your email address or phone number, and then enter the verification code.

:::danger
The access token and the verification code travel in plain HTTP form bodies. Put the page behind TLS or restrict the port to a trusted network before you turn it on, and turn it off again once you have a session. For the protections and the threat model, see [Security](/configure/security/#browser-sign-in-page-auth).
:::

## Accounts that sign in with Amazon

eero accounts that were created through Amazon might not accept the email or phone sign-in that the exporter uses. The exporter's sign-in is the one that the eero-api SDK provides, so the SDK's workaround applies: sign in with a second eero account that administers the network. See [Accounts that sign in with Amazon](https://eero-api-docs.pages.dev/configuration/authentication/#accounts-that-sign-in-with-amazon) in the eero-api documentation.

If you follow that workaround, read the next section: the second account _administers_ the network but doesn't own it.

## Networks that you administer but don't own

An eero account can own networks and can also be invited to administer someone else's network with eero Multi-Admin. Since eero-api 8.4.2, the network list includes both kinds, and the SDK doesn't mark which is which.

At the start of every collection cycle, the exporter decides which networks to scrape:

1. If `--include-admin-networks` is on, it scrapes every network in the list.
2. If the account sees exactly one network, it scrapes that network.
3. Otherwise, it reads each network's permissions and treats a network whose `role` is `standard-admin` as an admin network. A network whose permissions read fails or returns another role counts as owned.
4. If every network is an admin network, as with an account that owns none, it scrapes all of them.
5. If at least one network is owned, it skips the admin networks.

Two metrics show the result: `eero_account_networks_count` counts every network that the account sees, and `eero_account_networks_excluded_count` counts the ones skipped. The exporter logs a line when the number of skipped networks changes.

To scrape admin networks as well, set `--include-admin-networks` (`EERO_EXPORTER_INCLUDE_ADMIN_NETWORKS=true`, or `include_admin_networks: true` in YAML). Each extra network adds a full set of requests to every cycle against the account's shared rate limit, and exports that household's device names and MAC addresses. With the option on, the exporter also reads the account once per cycle to confirm that the network list is complete; if that read fails, the cycle fails.

The classification step costs one extra request per network per cycle when the account sees more than one network. With the `extended` tier on, the permissions family reuses those responses, so it doesn't read them again.

## Related pages

- [Security](/configure/security/): what the session file grants and how the exporter protects it.
- [Docker](/configure/docker/#sign-in-inside-the-container): sign in inside a container.
- [CLI reference](/reference/cli/): every command, option, and exit code.
- [Troubleshooting](/help/troubleshooting/#authentication): fix sign-in and session errors.
