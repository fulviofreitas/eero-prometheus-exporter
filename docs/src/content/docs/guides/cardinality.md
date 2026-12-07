---
title: Reduce cardinality
description: Estimate how many time series the eero exporter creates per device, eero, and network, measure the real count in Prometheus, and reduce it with exporter flags, relabeling, and recording rules.
---

Cardinality is the number of distinct time series that Prometheus stores. For the eero exporter, client devices dominate the count, because the `devices` family declares one set of series for each device. You can estimate the count from the metrics registry, measure it on your own network, and reduce it with exporter options and Prometheus relabeling.

## Where the series come from

Every metric in the registry declares its labels. The labels tell you the multiplier: a metric labeled with `device_id` has one series per device, a metric labeled with `eero_id` has one series per eero, and so on. Of the 206 declared metrics:

- 35 carry `device_id`.
- 56 carry `eero_id`.
- 11 carry `profile_id`.
- 104 carry none of the three, so they are network-level metrics.

The registry shows the upper bound, and the exporter creates a series only when the eero API returns the field. Fields such as signal strength, bitrate, and packet statistics exist only for connected wireless devices, so a real network usually produces fewer series than the bound.

### Series per device

The 35 metrics with `device_id` break down by family and tier:

| Family and tier | Metrics | Series per device |
|---|---:|---|
| `devices`, `core` | 31 | Up to 31. Six are always present for every listed device: `eero_device_info`, `eero_device_connected`, `eero_device_wireless`, `eero_device_blocked`, `eero_device_paused`, and `eero_device_is_guest`. The other 25 depend on fields in the API response: 18 need the device's connectivity block (signal, score, frequency, bitrate, MCS, NSS, and the eight `eero_device_packet_stats_*` metrics) and 7 depend on individual fields. |
| `data_usage`, `core` | 3 | 4: `eero_device_data_usage_bytes` has one series for each `direction` (download and upload), and `eero_device_data_usage_download_bytes` and `eero_device_data_usage_upload_bytes` have one each. |
| `device_insights`, `per_device` (off by default) | 1 | Up to 3: `eero_device_insights_total` has one series for each `type` (`adblock`, `blocked`, and `inspected`). |

With the default tiers, the upper bound is **35 series per device**: 31 plus 4. The lower bound for a device that the API lists but that reports no connectivity and no usage is 6. If you turn on `--include-per-device`, add up to 3.

Several labels don't multiply the count, because a device has one value of each at a time:

- `band` and `source_eero` on the signal, bitrate, and frequency metrics hold the current radio band and the eero the device is connected to. They multiply the series count only over time (see [Churn](#churn)).
- `period` on `eero_device_data_usage_bytes` is always `current` for devices. The `--data-usage-periods` option doesn't change the per-device count.

### Series per eero

The metrics with `eero_id` and the `core` tier are:

- 28 metrics in the `eeros` family and one more, `eero_eero_band_supported`, that has a `band` label.
- 5 `radio` metrics, each with a `band` label.
- 6 `ethernet` metrics, each with a `port_number` label.
- `eero_eero_data_usage_bytes`, with one series for each `direction`.

If an eero has B radio bands and P Ethernet ports, the upper bound for the `core` tier is **30 + 6B + 6P series per eero**: 28 single series, 2 usage series, 6 band-labeled metrics, and 6 port-labeled metrics. The registry can't tell you B and P, because they depend on your hardware. For a tri-band eero (B = 3) with two ports (P = 2), the bound is 60.

The default-on `rf` tier adds 10 metrics with a `band` label for each eero (10B series) and `eero_eero_role_info`, which Prometheus exposes as `eero_eero_role_info_info` (1 series). The off-by-default `per_eero` tier adds 3 series for each eero. The `extended` tier's `eero_network_per_eero_permission` has an `eero_id` and a `verb` label, and the number of `verb` values isn't determinable from the registry.

### Series per profile and per network

Each profile has 6 `profiles` metrics plus `eero_profile_data_usage_bytes` with two directions, which is 8 series. The `extended` tier adds `eero_profile_insights_devices` and `eero_profile_insights_total`, each labeled with `type`. The collector sets `type` to one of three values (`adblock`, `blocked`, or `inspected`), so the `extended` tier adds up to 6 series per profile.

The 104 network-level metrics add a fixed base for each network, and a few have a multiplier of their own. For example, `eero_network_data_usage_bytes` has a series for each `period` (up to three, set with `--data-usage-periods`) and each `direction`, so six with the defaults. Labels such as `capability`, `event`, `feature`, `category`, and `verb` multiply other metrics by a count that the API decides.

### Estimate your total

Add the parts for your network, using the bounds above:

```text
devices      x 35        (default tiers; 6 to 35 per device)
eeros        x (30 + 6B + 6P)    plus 10B + 1 for the rf tier
profiles     x 14        (8 without the extended tier)
network base   104 metrics, with the multipliers above
```

For example, a network with 30 devices has between 180 and 1,050 device series. Compare this with the measured count in the next section. The numbers are bounds derived from label sets, not measurements.

## Measure the real series count

To see the effect of your configuration, measure it. Run these queries in the Prometheus expression browser.

The scrape metrics that Prometheus records for every job give you the cheapest check. This query returns the number of samples that the last scrape of the exporter returned:

```promql
scrape_samples_scraped{job="eero"}
```

To count every `eero_` series that Prometheus currently holds:

```promql
count({__name__=~"eero_.*"})
```

To see which metrics contribute the most series, rank them. This query lists the 20 largest:

```promql
topk(20, count by (__name__) ({__name__=~"eero_.*"}))
```

To compute the average number of series for each device, divide the device series by the number of devices:

```promql
count({__name__=~"eero_device_.*"}) / count(count by (device_id) (eero_device_connected))
```

To see series per network when you scrape more than one:

```promql
count by (network_id) ({__name__=~"eero_.*", network_id!=""})
```

Queries with a `__name__` matcher read many series, so run them occasionally and not in a dashboard. For more on these metrics, see the Prometheus documentation on [automatically generated labels and time series](https://prometheus.io/docs/concepts/jobs_instances/#automatically-generated-labels-and-time-series).

:::caution[Device labels are high-cardinality]
The `name` and `mac` labels identify individual devices. When a device is renamed, its `name` label changes, which creates new series and leaves the old ones in storage until they age out.

Don't add `name` or `mac` to the `by (...)` clause of a recording rule when you only need totals. Aggregate those labels away, as the [recipes](/guides/recipes/) and the [recording rules](/guides/alerting/) do, and keep the per-device series for drill-down queries.
:::

## Reduce the series count

The most effective way to reduce the count is to stop the exporter from collecting the series. Exporter flags also reduce the API requests for each collection cycle, which helps with the [rate limit](/guides/prometheus/). To set an option, use the flag, the environment variable, or the YAML key. See [Configuration](/configure/configuration/) for all three forms.

### Turn off what you don't use

| Goal | Flag | Environment variable |
|---|---|---|
| Remove all per-device series and the per-eero and per-profile usage breakdown | `--no-devices` | `EERO_EXPORTER_INCLUDE_DEVICES=false` |
| Remove every data-usage series | `--no-data-usage` | `EERO_EXPORTER_INCLUDE_DATA_USAGE=false` |
| Keep fewer periods on `eero_network_data_usage_bytes` | `--data-usage-periods day` | `EERO_EXPORTER_DATA_USAGE_PERIODS=day` |
| Skip profile series | `--no-profiles` | `EERO_EXPORTER_INCLUDE_PROFILES=false` |
| Skip the `extended` tier | `--no-extended` | `EERO_EXPORTER_INCLUDE_EXTENDED=false` |
| Skip the `rf` tier | `--no-rf` | `EERO_EXPORTER_INCLUDE_RF=false` |
| Skip every subscription-gated read | `--no-premium` | `EERO_EXPORTER_INCLUDE_PREMIUM=false` |
| Skip only insights | `--no-premium-insights` | `EERO_EXPORTER_INCLUDE_PREMIUM_INSIGHTS=false` |
| Skip only channel utilization | `--no-premium-channel-utilization` | `EERO_EXPORTER_INCLUDE_PREMIUM_CHANNEL_UTILIZATION=false` |

`--no-devices` also removes the per-eero and per-profile usage series, because the exporter reads them from the same breakdown request as the device usage.

`--data-usage-periods` accepts a comma-separated list of `day`, `week`, and `month`. Each period you remove saves at least 2 series for each network, and it doesn't reduce the per-device count. To reduce per-device series, use `--no-devices` or `--no-data-usage`.

Keep the opt-in tiers off unless you chart them: `--include-per-device`, `--include-per-eero`, `--include-per-profile`, and `--include-unverified`. They are off by default, and each adds API requests as well as series. See the [tiers table](/reference/metrics/#collection-tiers) for their costs.

If you set options through the environment in Docker Compose, add them to the exporter's `environment` section:

```yaml title="docker-compose.yml"
services:
  eero-exporter:
    environment:
      - EERO_EXPORTER_INCLUDE_DATA_USAGE=false
      - EERO_EXPORTER_INCLUDE_RF=false
```

### Drop series in Prometheus

If you can't change the exporter's flags, or you want to drop individual metrics, add `metric_relabel_configs` to the scrape job. Prometheus applies these rules after the scrape and before storage, so the dropped series never reach the TSDB.

This example drops the packet-statistics and MCS metrics for devices, and all RF channel metrics:

```yaml title="prometheus.yml"
scrape_configs:
  - job_name: "eero"
    static_configs:
      - targets: ["eero-exporter:10052"]
    metric_relabel_configs:
      - source_labels: [__name__]
        regex: "eero_device_(packet_stats_.*|rx_mcs|tx_mcs|rx_nss|tx_nss)"
        action: drop
      - source_labels: [__name__]
        regex: "eero_channel_.*"
        action: drop
```

Prometheus anchors the `regex` value, so it must match the whole metric name. See the Prometheus documentation on [`metric_relabel_configs`](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#metric_relabel_configs) and [`relabel_config`](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config) for the available actions.

:::note
Dropping a label with `labeldrop` doesn't reduce the series count. It only removes the label, and it can cause a collision if two series become identical. Use `drop` to remove metrics instead.
:::

### Pre-aggregate with recording rules

A [recording rule](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) stores the result of an aggregation as a new series. Recording rules make queries and alerts cheaper, because they read a handful of series instead of one for each device. They don't reduce ingestion: Prometheus evaluates rules against data that it already stored, so a rule can't use a series that a `drop` rule removed.

The [alerting guide](/guides/alerting/) includes recording rules that aggregate the device series by network, band, and eero. Use them for dashboards and alerts that cover the whole network, and keep the per-device series for drill-down.

### Churn

Series churn happens when a label value changes and Prometheus starts a new series. The exporter removes series for devices and eeros that no longer appear, but a device that roams between bands or eeros changes its `band` and `source_eero` labels, and a renamed device changes `name`. The old series stops receiving samples and stays in storage for a while. If your series count is much higher than the per-device bounds suggest, churn is a likely reason. The metric `scrape_series_added{job="eero"}`, which Prometheus records for every scrape, shows the approximate number of new series in each scrape. A value that stays above zero means that series are being replaced regularly.

## Next steps

- [Scrape with Prometheus](/guides/prometheus/) explains how the collection interval controls the API load.
- [Metrics reference](/reference/metrics/) lists the labels and tier of every metric.
- The Prometheus documentation on [instrumentation practices](https://prometheus.io/docs/practices/instrumentation/#do-not-overuse-labels) explains why high-cardinality labels cost more than they appear to.
