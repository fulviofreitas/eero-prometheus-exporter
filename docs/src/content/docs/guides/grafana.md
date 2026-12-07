---
title: Import the Grafana dashboard
description: Import or provision the Eero Mesh Network Grafana dashboard, learn which rows it contains and which of them stay empty until you enable a tier, and regenerate it after a metrics change.
---

The repository ships a Grafana dashboard, `grafana/eero-dashboard.json`, titled **Eero Mesh Network**. It has one row of panels for each major metric family and reads only from Prometheus. Before you import it, [scrape the exporter with Prometheus](/guides/prometheus/).

![Grafana dashboard rendered from synthetic data, showing the Overview row with status tiles, a health timeline, and client and speed test graphs, followed by the Network & WAN and Eero mesh health rows](../../../../images/grafana-dashboard.png)

The image above is rendered from synthetic data, not from a real network.

## Requirements

- Grafana 11.5 or later. The dashboard JSON declares Grafana 11.5.0 as its minimum version.
- A Prometheus data source that scrapes the exporter.

The dashboard doesn't prompt for a data source when you import it. It defines a `datasource` variable of type Prometheus and uses it in every panel, and the `__inputs` list in the JSON is empty. After the import, choose your Prometheus data source in the **Data source** drop-down at the top of the dashboard.

## Import the dashboard in the Grafana UI

To import the dashboard into an existing Grafana instance:

1. Download [`eero-dashboard.json`](https://github.com/fulviofreitas/eero-prometheus-exporter/blob/master/grafana/eero-dashboard.json) from the repository.
1. In Grafana, go to **Dashboards > New > Import**.
1. Upload the JSON file, or paste its contents into the **Import via dashboard JSON model** box.
1. Click **Load**, and then click **Import**.
1. Open the dashboard and select your Prometheus data source in the **Data source** drop-down.

For more about importing, see the Grafana documentation on [importing dashboards](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/import-dashboards/).

## Provision the dashboard with Docker Compose

The repository's `docker-compose.yml` includes Prometheus and Grafana in a `monitoring` profile. The Grafana service mounts the provisioning files and the dashboard JSON, so the dashboard appears without any manual steps.

To start the exporter, Prometheus, and Grafana together:

1. Create a session for the exporter if you haven't already. See [Authentication](/configure/authentication/).
1. From the repository root, run:

   ```bash
   docker compose --profile monitoring up -d
   ```

1. Open Grafana at `http://localhost:3000`. The Compose file sets the initial administrator password to `admin`, so change it before you expose the port to anything but your own machine.
1. Open **Dashboards** and select **Eero Mesh Network**.

The Compose file wires these files into the Grafana container:

| File in the repository | Purpose |
|---|---|
| `grafana/provisioning/datasources/prometheus.yml` | Creates a default data source named `Prometheus` that points at `http://prometheus:9090`. |
| `grafana/provisioning/dashboards/dashboards.yml` | Registers a file provider that loads every dashboard from `/var/lib/grafana/dashboards` and re-reads it every 30 seconds. |
| `grafana/eero-dashboard.json` | The dashboard, mounted at `/var/lib/grafana/dashboards/eero-dashboard.json`. |

The dashboards provider sets `allowUiUpdates: true`, so you can edit the dashboard in the UI, but the file on disk replaces your changes the next time Grafana reloads it. To keep changes, use **Save as** to copy the dashboard.

To provision the dashboard on your own Grafana server, copy the same three files into your provisioning directory. See the Grafana documentation on [provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/) for the details.

## Use the dashboard variables

The dashboard defines four variables at the top of the page:

| Variable | Label | Values |
|---|---|---|
| `datasource` | Data source | Any Prometheus data source. |
| `network_id` | Network | Every `network_id` label value on `eero_network_status`. Multiple selection and **All** are on. |
| `eero_id` | Eero | Every `eero_id` label value on `eero_eero_status` for the selected networks. Multiple selection and **All** are on. |
| `period` | Usage period | `day`, `week`, or `month`. |

The **Data used** stat and the **Network usage** panel in the Data usage row use the `period` variable.

## Rows and panels

The first three rows are open when you load the dashboard. The other rows start collapsed. Panel titles below match the titles in the JSON.

### Rows that need no extra option

- **Overview**: Connected clients, Eeros online, Download (speed test), Upload (speed test), Data used for the selected period, API health (15m), a Health timeline, Clients split into wireless and wired, and Speed test.
- **Network & WAN**: Internet & LAN and Wi-Fi & firmware tables, Key dates, timelines for Security & filtering features and Connectivity features, Configuration counts, and a Port forwards table.
- **Eero mesh health**: Eero status and Heartbeat timelines, clients per eero (total, wireless, and wired), Uptime since last reboot, Mesh quality, Time since last heartbeat, LED & nightlight brightness, Ethernet link speed and state, and the Eero inventory and Ethernet ports & LLDP neighbours tables.
- **RF & radios** (collapsed): per-radio channel utilization, wireless clients, channel, channel width, and transmit power. Panels for the average and p99 channel utilization, busy airtime, own versus other-BSS airtime, noise floor, minutes over the busy threshold, ACS channel changes, and peak utilization come from the `rf` tier. A Channel plan table closes the row.
- **Devices** (collapsed): Wireless clients by band, Connected devices by link, Top manufacturers, Device flags, a Signal distribution histogram, and top-10 or bottom-10 panels for signal, connection score, bitrate, MCS index, spatial streams, packets, transmit retransmit rate, transmit failure rate, and receive drop rate. A Device inventory table closes the row.
- **Data usage** (collapsed): network usage for the selected period and for the trailing window, Download by calendar period, Unprofiled devices, and top-10 bar gauges for devices, eeros, and profiles.
- **Profiles & insights** (collapsed): Profile paused, Connected devices per profile, Devices per profile, Blocked apps & schedules, Content filters, Insight events (window), blocked, ad-blocked, and inspected counts by category, Profile insight events (top 10), and Devices with insights per profile.
- **Security & account** (collapsed): Subscription & alerts, a table of capabilities, entitlements, permissions and subnets, Members & networks, Guest network clients, and Open (unencrypted) subnets.
- **Exporter health** (collapsed): API requests by status, an API status legend, Collection duration vs interval, Time since last collection, API requests per cycle, Scrape errors by type, API requests by endpoint, and Premium reads parked (backoff).

### Rows that stay empty until you enable a tier

Five more rows are collapsed and named after the option that turns them on. Each row shows no data unless you enable that option, because the exporter doesn't register the metrics otherwise. See the [tiers table](/reference/metrics/#collection-tiers) for the cost of each tier before you enable one.

| Row title | Enable with | Panels |
|---|---|---|
| Per-profile (`--include-per-profile`) | `--include-per-profile` | DNS-policy applications per profile and over time, content filters per profile, and profiles per content filter. |
| Per-device (`--include-per-device`) | `--include-per-device` | Top 10 device insights and device insights by type. |
| Per-eero (`--include-per-eero`) | `--include-per-eero` | Wireless connections per eero and an OUI check timeline. |
| Unverified shapes (`--include-unverified`) | `--include-unverified` | Routing table sizes, backup, cellular and schedules, unverified flags, and backup access points. |
| WAN throughput (`--wan-burst`) | `--wan-burst` | WAN throughput from a burst sample, Sample age, Burst sampling, and Settle wait. |

:::note
Several panels also depend on an eero Plus or Secure subscription. Without one, the insights panels and the panels in the **RF & radios** row that read the `eero_channel_*` metrics stay empty, and the **Premium reads parked (backoff)** panel in **Exporter health** shows which products the exporter has paused. To skip these reads on purpose, see [Reduce cardinality](/guides/cardinality/).
:::

## Regenerate the dashboard

The dashboard is generated from the metrics registry, so the panels stay consistent with the exporter. After you change `src/eero_exporter/metrics.py`, regenerate the file from the repository root:

```bash
uv run python scripts/gen_dashboard.py
```

To check whether the committed file is up to date without writing it, add `--check`. The command exits with status 1 if the file would change:

```bash
uv run python scripts/gen_dashboard.py --check
```

Don't edit `grafana/eero-dashboard.json` by hand if you plan to contribute the change, because the next regeneration overwrites it. See [Development](/project/development/) for the full contributor workflow.

## Next steps

- [Add alerting and recording rules](/guides/alerting/) so that you hear about problems without watching the dashboard.
- [Copy PromQL recipes](/guides/recipes/) for queries that you can adapt to your own panels.
- Read the Grafana documentation on [building dashboards](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/) to customize a copy.
