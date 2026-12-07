---
title: Quick start
description: Install eero-prometheus-exporter, sign in to your eero account with a verification code, start the exporter, and read your first metrics from http://localhost:10052/metrics.
---

Install the exporter, sign in once, and read your first metrics. These steps take a few minutes and need the email inbox or phone that receives your eero verification codes.

## Before you begin

- Install Python 3.12 or later. To use the container image instead, follow [Docker](/configure/docker/) and come back for the Prometheus and Grafana steps.
- Have the email address or phone number of an eero account that owns or administers your network.

## Start the exporter

1. Install the package:

   ```bash
   pip install eero-prometheus-exporter
   ```

   For virtual environments and source installs, see [Installation](/getting-started/installation/).

2. Start the sign-in with your account's email address, or a phone number in E.164 form such as `+15555550100`:

   ```bash
   eero-exporter login you@example.com
   ```

   eero sends a verification code to that address or phone number, and the command waits for it.

3. Enter the code when the prompt appears:

   ```text
   ✓ Verification code sent!

   Check your email for the code.

   Enter verification code: 000000

   ✓ Login successful!
   Session saved to: /home/you/.config/eero-exporter/session.json
   ```

   The exporter saves the session token in the _session file_, with mode `0600`. Every later command reads it, so you don't sign in again until eero ends the session. For other locations and for expiry, see [Authentication and sessions](/configure/authentication/).

4. Check that the session works:

   ```bash
   eero-exporter validate
   ```

   The command lists your networks and their status, and exits with `0` when the session is valid:

   ```text
   ✓ Session is valid!
   ✓ Found 1 network(s)
       • Home: connected
   ```

5. Start the exporter:

   ```bash
   eero-exporter serve
   ```

   The exporter listens on port `10052` on every IPv4 interface and runs its first collection cycle right away. After that, it collects every 60 seconds. Leave it running, and open a second terminal for the next step.

6. Read the metrics:

   ```bash
   curl -s http://localhost:10052/metrics | grep -E '^eero_(up|network_status|eero_status|device_connected)[ {]'
   ```

   The output looks like the following, with one `eero_eero_status` line per eero and one `eero_device_connected` line per client device:

   ```text
   eero_up 1.0
   eero_network_status{network_id="YOUR-NETWORK-ID",name="Home"} 1.0
   eero_eero_status{network_id="YOUR-NETWORK-ID",eero_id="YOUR-EERO-ID",location="Kitchen",model="eero Pro 6E"} 1.0
   eero_device_connected{network_id="YOUR-NETWORK-ID",device_id="YOUR-DEVICE-ID",name="Living Room TV",mac="00:00:5e:00:53:01",manufacturer="unknown",device_type="unknown",connection_type="wireless",source_eero="Kitchen"} 1.0
   ```

   `eero_up` is `1` when the last collection cycle succeeded. If it's `0`, or the endpoint returns no `eero_` metrics, see [Troubleshooting](/help/troubleshooting/).

:::caution[Keep /metrics private]
`/metrics` has no authentication, and device metrics carry each device's name and MAC address. Keep port `10052` on a trusted network, or put it behind an authenticating reverse proxy. See [Security](/configure/security/#exposing-metrics).
:::

## What the defaults give you

With no options, the exporter collects the `core`, `extended`, and `rf` tiers: about 181 of the 206 declared metrics, for about 29 API requests per cycle for one network. Disabled families don't appear on `/metrics` at all. To change the interval, the tiers, or the families, see [Configuration](/configure/configuration/).

## Next steps

1. [Scrape with Prometheus](/guides/prometheus/): add the exporter as a scrape target.
2. [Import the Grafana dashboard](/guides/grafana/): chart the network, eeros, radios, and devices.
3. [Alerting and recording rules](/guides/alerting/): get notified when an eero goes offline or the exporter stops collecting.
4. [Docker](/configure/docker/): run the exporter as a long-lived container.
