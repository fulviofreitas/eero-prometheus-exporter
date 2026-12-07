---
title: Recipes
description: PromQL queries for the eero exporter, grouped by network health, eeros, radios, devices, data usage, speed tests, exporter health, and premium features, with the labels that each query returns.
---

These queries work in the Prometheus expression browser, in Grafana panels, and in rules. Each one uses only metrics and labels that the exporter declares. See the [metrics reference](/reference/metrics/) for every metric, and [Alerting and recording rules](/guides/alerting/) for rules that use similar expressions.

## Label conventions

Knowing which label carries a name saves time when you aggregate or join:

- Every metric that belongs to a network has `network_id`. The network name is the `name` label on network-level metrics such as `eero_network_status` and `eero_network_clients_count`.
- An eero metric identifies the eero by `eero_id` and names it in the `location` label. Device metrics that show which eero a device uses call it `source_eero`.
- A device metric identifies the device by `device_id` and names it in the `name` label. The MAC address is the `mac` label on `eero_device_info`, `eero_device_connected`, and `eero_device_blocked`.
- `band` holds the radio band, and `period`, `cadence`, and `direction` describe a data-usage series.
- A [metric of type info](/reference/metrics/) carries its data in labels, and the value is always `1`. The exposed name ends in `_info`: the registry's `eero_device` is `eero_device_info` on `/metrics`, and `eero_eero_os_version` is `eero_eero_os_version_info`.

To add a label from an info metric to another metric, multiply by the info metric with `on(...)` and `group_left(...)`. Because the info value is `1`, the result keeps the original value. The recipes below use this pattern.

:::note
Only two metrics are counters: `eero_exporter_api_requests_total` and `eero_exporter_scrape_errors_total`. Use `rate()` and `increase()` on those two. Every other metric is a gauge or an info metric, including gauges with `_total` in the name such as `eero_device_insights_total`, so don't apply `rate()` to them.
:::

## Network health

List networks that the eero cloud reports as offline. The result has the `network_id` and `name` labels.

```promql
eero_network_status == 0
```

List unhealthy network components. The `source` label is `internet` or `eero_network`.

```promql
eero_health_status == 0
```

Show how many clients are connected to each network. The result keeps the `name` label.

```promql
eero_network_clients_count
```

## Eeros and mesh

List eeros that are offline, with the `location`, `model`, and `network_id` labels for each one.

```promql
eero_eero_status == 0
```

Show the number of clients on each eero, together with the firmware version. The query borrows the `version` label from `eero_eero_os_version_info`.

```promql
eero_eero_connected_clients_count
  * on (network_id, eero_id) group_left (version)
    eero_eero_os_version_info
```

Show the three eeros with the lowest mesh quality, on a scale of 0 to 5 bars.

```promql
bottomk(3, eero_eero_mesh_quality_bars)
```

## Radios and RF

Show the five busiest radios, by eero and band. The `location` and `band` labels identify each radio.

```promql
topk(5, eero_eero_radio_channel_utilization_percent)
```

Show the 99th-percentile channel utilization for each radio, with the eero name. The `eero_channel_*` metrics belong to the `rf` tier and are empty without an eero Plus or Secure subscription. They carry `eero_id` but not `location`. The query borrows `location` from `eero_eero_os_version_info`.

```promql
eero_channel_utilization_p99_percent
  * on (network_id, eero_id) group_left (location)
    eero_eero_os_version_info
```

## Devices

Show the ten devices with the weakest signal. Each result has the `name`, `band`, and `source_eero` labels.

```promql
bottomk(10, eero_device_signal_strength_dbm)
```

Count the connected devices for each profile. The query borrows `profile` from `eero_device_info`.

```promql
count by (profile) (
  (eero_device_connected == 1)
  * on (network_id, device_id) group_left (profile)
    eero_device_info
)
```

Show the ten devices with the highest transmit retransmit rate, in parts per million. The packet-statistics metrics have only `network_id` and `device_id`, so the query borrows `name` from `eero_device_info`.

```promql
topk(10,
  eero_device_packet_stats_tx_retransmit_ppm
    * on (network_id, device_id) group_left (name)
      eero_device_info
)
```

## Data usage

Show the ten devices that downloaded the most in the current window. Device usage uses `period="current"` and an hourly `cadence`, and `direction` is `download` or `upload`.

```promql
topk(10, eero_device_data_usage_bytes{period="current", direction="download"})
```

Show the network's download volume for the current day, in gibibytes. Network usage is a gauge for a calendar period, so don't use `rate()` on it. The `--data-usage-periods` option controls which `period` values exist.

```promql
sum by (network_id) (
  eero_network_data_usage_bytes{period="day", direction="download"}
) / 2^30
```

## Speed test

Find a speed test that is more than 20 percent below the seven-day average download speed.

```promql
eero_speed_download_mbps < 0.8 * avg_over_time(eero_speed_download_mbps[7d])
```

Show the age of the latest speed test, in days. The timestamp comes from the eero cloud and doesn't change until the next test.

```promql
(time() - eero_speed_test_timestamp_seconds) / 86400
```

## Exporter health

Show the rate of eero API requests by status. The `status` label comes from a closed set that the [metrics reference](/reference/metrics/#api-request-status-values) lists.

```promql
sum by (status) (rate(eero_exporter_api_requests_total[5m]))
```

Estimate the requests per minute that the exporter sends, to compare with the eero API's approximate limit of 100. The expression multiplies the requests in the last cycle, summed over all networks, by the cycles per minute.

```promql
eero_exporter_api_requests_last_cycle * 60 / eero_exporter_collection_interval_seconds
```

Show the age of the data that the exporter serves, in seconds. The timestamp updates at the end of every collection cycle, including failed ones, so the value is small even when `eero_up` is `0`.

```promql
time() - eero_exporter_last_collection_timestamp_seconds
```

## Premium

Show the days until the next subscription renewal for each network.

```promql
(eero_account_premium_next_renewal_timestamp_seconds - time()) / 86400
```

List the subscription-gated reads that the exporter has parked after a `premium_required` response. The value is the number of seconds until the next retry.

```promql
eero_exporter_premium_backoff_seconds > 0
```

## Next steps

- Turn these queries into rules with [Alerting and recording rules](/guides/alerting/).
- Read the Prometheus documentation on [querying basics](https://prometheus.io/docs/prometheus/latest/querying/basics/) and [vector matching](https://prometheus.io/docs/prometheus/latest/querying/operators/#vector-matching) for the join syntax.
- Use the [Grafana dashboard](/guides/grafana/) when you want ready-made panels.
