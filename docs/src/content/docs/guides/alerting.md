---
title: Alerting and recording rules
description: Load a tested rule file with recording rules and alerts for the eero exporter, covering exporter and API failures, offline networks and eeros, rate limiting, stale collection, authentication, firmware, and weak signal.
---

Use the following complete Prometheus rule file, `alerts.yml`, as a starting point. It contains recording rules that pre-aggregate the per-device series, and alerting rules for the failures that matter on an eero network. The file passes `promtool check rules`, and every metric and label in it exists in the [metrics reference](/reference/metrics/).

## Load the rules

To load the rules, complete these steps:

1. Save the YAML from the next section as `alerts.yml` next to `prometheus.yml`.
1. Add the file to `rule_files` in `prometheus.yml`:

   ```yaml title="prometheus.yml"
   rule_files:
     - alerts.yml
   ```

1. Check the file:

   ```bash
   promtool check rules alerts.yml
   ```

1. Reload Prometheus.

If you run the Docker Compose setup from the repository, also mount the file into the Prometheus container, for example `./alerts.yml:/etc/prometheus/alerts.yml:ro`, and use `/etc/prometheus/alerts.yml` or the relative path `alerts.yml` in `rule_files`.

To receive notifications, connect Prometheus to Alertmanager. See the Prometheus documentation on [alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) and [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/).

The rules assume that the scrape job is named `eero`, as in [Scrape with Prometheus](/guides/prometheus/). If your job has another name, change `job="eero"` in the `EeroExporterDown` rule.

## The rule file

```yaml title="alerts.yml"
groups:
  - name: eero-recording
    interval: 1m
    rules:
      # Per-eero client counts, summed from the per-device series.
      - record: network_id_source_eero:eero_device_connected:sum
        expr: sum by (network_id, source_eero) (eero_device_connected)

      # Signal strength per network and band.
      - record: network_id_band:eero_device_signal_strength_dbm:avg
        expr: avg by (network_id, band) (eero_device_signal_strength_dbm)

      - record: network_id_band:eero_device_signal_strength_dbm:min
        expr: min by (network_id, band) (eero_device_signal_strength_dbm)

      # Current-window usage per network, summed from the per-device series.
      - record: network_id_direction:eero_device_data_usage_bytes:sum
        expr: >-
          sum by (network_id, direction) (
            eero_device_data_usage_bytes{period="current"}
          )

      # API requests per second, by status.
      - record: status:eero_exporter_api_requests:rate5m
        expr: sum by (status) (rate(eero_exporter_api_requests_total[5m]))

      # Requests per minute that the last collection cycle issued, all networks.
      - record: eero_exporter:api_requests_per_minute
        expr: >-
          eero_exporter_api_requests_last_cycle * 60
          / eero_exporter_collection_interval_seconds

  - name: eero-alerts
    rules:
      - alert: EeroExporterDown
        expr: up{job="eero"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "The eero exporter {{ $labels.instance }} is down"
          description: >-
            Prometheus could not scrape {{ $labels.instance }} (job
            {{ $labels.job }}) for 5 minutes.

      - alert: EeroAPIUnreachable
        expr: eero_up == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "The exporter {{ $labels.instance }} cannot collect from the eero API"
          description: >-
            The last collection cycle on {{ $labels.instance }} failed, so the
            values it serves are stale. Check the exporter log and
            eero_exporter_scrape_errors_total.

      - alert: EeroNetworkOffline
        expr: eero_network_status == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Network {{ $labels.name }} is offline"
          description: >-
            The eero cloud reports network {{ $labels.name }}
            ({{ $labels.network_id }}) as offline.

      - alert: EeroInternetUnhealthy
        expr: eero_health_status{source="internet"} == 0
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Internet health check failing on network {{ $labels.network_id }}"
          description: >-
            The eero cloud reports the internet component of network
            {{ $labels.network_id }} as unhealthy.

      - alert: EeroNodeOffline
        expr: eero_eero_status == 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "The eero {{ $labels.location }} is offline"
          description: >-
            The {{ $labels.model }} named {{ $labels.location }} on network
            {{ $labels.network_id }} has reported offline for 5 minutes.

      - alert: EeroAPIErrors
        expr: >-
          sum by (endpoint, status) (
            rate(eero_exporter_api_requests_total{status!~"success|premium_required|feature_unavailable|not_found|rate_limited"}[10m])
          ) > 0
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "eero API requests to {{ $labels.endpoint }} fail with {{ $labels.status }}"
          description: >-
            Requests to the {{ $labels.endpoint }} endpoint have returned
            {{ $labels.status }} for 15 minutes. The expected states
            premium_required, feature_unavailable, and not_found are excluded.

      - alert: EeroAPIRateLimited
        expr: sum(increase(eero_exporter_api_requests_total{status="rate_limited"}[15m])) > 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "The eero API is rate limiting the exporter"
          description: >-
            The eero API rejected requests with rate_limited in the last 15
            minutes. Raise --interval or turn off optional tiers.

      - alert: EeroAPIRequestBudgetHigh
        expr: eero_exporter:api_requests_per_minute > 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "The exporter {{ $labels.instance }} issues about {{ $value | humanize }} API requests per minute"
          description: >-
            The eero API allows roughly 100 requests per minute (approximate and
            unpublished). Raise --interval or turn off optional tiers.

      - alert: EeroCollectionStale
        expr: >-
          time() - eero_exporter_last_collection_timestamp_seconds
          > 3 * eero_exporter_collection_interval_seconds
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "The exporter {{ $labels.instance }} stopped running collection cycles"
          description: >-
            No collection cycle finished on {{ $labels.instance }} within three
            collection intervals, so every eero_ value it serves is frozen.

      - alert: EeroCollectionSlow
        expr: >-
          eero_exporter_scrape_duration_seconds
          > eero_exporter_collection_interval_seconds
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Collection cycles on {{ $labels.instance }} take longer than the interval"
          description: >-
            A cycle takes {{ $value | humanizeDuration }}, longer than the
            collection interval. Turn off optional tiers or raise --interval.

      - alert: EeroAuthFailure
        expr: increase(eero_exporter_scrape_errors_total{error_type="auth"}[15m]) > 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "The eero session on {{ $labels.instance }} is no longer valid"
          description: >-
            The exporter received an authentication error from the eero API.
            Run eero-exporter login again to create a new session file.

      - alert: EeroCollectorFamilyError
        expr: increase(eero_exporter_scrape_errors_total{error_type="collector"}[1h]) > 0
        for: 1h
        labels:
          severity: info
        annotations:
          summary: "A metric family on {{ $labels.instance }} failed on an unexpected payload"
          description: >-
            The exporter skipped a family and finished the cycle. Read the ERROR
            traceback in the exporter log and report it as a bug.

      - alert: EeroFirmwareUpdateAvailable
        expr: eero_eero_update_available == 1
        for: 24h
        labels:
          severity: info
        annotations:
          summary: "A firmware update is pending for the eero {{ $labels.location }}"
          description: >-
            The eero named {{ $labels.location }} has had a
            firmware update available for 24 hours.

      - alert: EeroDeviceWeakSignal
        expr: >-
          eero_device_signal_strength_dbm < -75
          and on (network_id, device_id) eero_device_connected == 1
        for: 30m
        labels:
          severity: info
        annotations:
          summary: "Weak Wi-Fi signal for {{ $labels.name }}"
          description: >-
            {{ $labels.name }} has been below -75 dBm on {{ $labels.band }}
            through {{ $labels.source_eero }} for 30 minutes (now
            {{ $value }} dBm).

      - alert: EeroPremiumReadParked
        expr: >-
          eero_exporter_premium_backoff_seconds > 0
          and on (network_id) eero_network_premium_enabled == 1
        for: 2h
        labels:
          severity: info
        annotations:
          summary: "The exporter parked the premium read {{ $labels.product }}"
          description: >-
            The eero API rejected {{ $labels.product }} on network
            {{ $labels.network_id }} with premium_required, although the network
            reports an active subscription. The next retry is in
            {{ $value | humanizeDuration }}.
```

## Recording rules

The `eero-recording` group evaluates every minute and stores these aggregates:

- `network_id_source_eero:eero_device_connected:sum` counts connected devices for each eero. `source_eero` is the name of the eero that a device uses.
- `network_id_band:eero_device_signal_strength_dbm:avg` and `network_id_band:eero_device_signal_strength_dbm:min` summarize signal strength for each band. Use them for graphs that cover many devices and don't need a series for each one.
- `network_id_direction:eero_device_data_usage_bytes:sum` totals the current-window usage for each direction.
- `status:eero_exporter_api_requests:rate5m` is the rate of API requests by status.
- `eero_exporter:api_requests_per_minute` estimates the requests per minute that the exporter sends. It multiplies `eero_exporter_api_requests_last_cycle` by the cycles per minute. The `EeroAPIRequestBudgetHigh` alert uses it.

Recording rules make queries cheaper. They don't reduce the series that Prometheus stores. See [Reduce cardinality](/guides/cardinality/).

## Alerting rules

Each alert has a `for` duration, a `severity` label, and a summary and description. The descriptions use only labels that the underlying metric carries.

| Alert | Fires when |
|---|---|
| `EeroExporterDown` | Prometheus can't scrape the exporter. The `up` metric is a Prometheus built-in, not an exporter metric. |
| `EeroAPIUnreachable` | `eero_up` is `0`: the last collection cycle failed. The exporter keeps serving its cached values, so they are stale. |
| `EeroNetworkOffline` | `eero_network_status` is `0` for a network. |
| `EeroInternetUnhealthy` | `eero_health_status` for the `internet` source is `0`. |
| `EeroNodeOffline` | `eero_eero_status` is `0` for an eero. |
| `EeroAPIErrors` | Requests fail with a status other than `success`, `premium_required`, `feature_unavailable`, `not_found`, or `rate_limited`. The excluded states are expected, and `rate_limited` has its own alert. |
| `EeroAPIRateLimited` | The eero API returned `rate_limited` in the last 15 minutes. |
| `EeroAPIRequestBudgetHigh` | The exporter sends more than 80 requests per minute, close to the approximate limit of 100. |
| `EeroCollectionStale` | No collection cycle finished within three collection intervals. |
| `EeroCollectionSlow` | A cycle takes longer than the collection interval. |
| `EeroAuthFailure` | The exporter counted an `auth` scrape error. |
| `EeroCollectorFamilyError` | One metric family failed on an unexpected payload (`error_type="collector"`). |
| `EeroFirmwareUpdateAvailable` | An update has been pending for an eero for 24 hours. |
| `EeroDeviceWeakSignal` | A connected device stays below -75 dBm for 30 minutes. |
| `EeroPremiumReadParked` | The exporter parked a subscription-gated read on a network that reports an active subscription. |

### Notes on specific rules

- **Stale collection.** `eero_exporter_last_collection_timestamp_seconds` updates when a cycle ends, whether it succeeded or failed. `EeroCollectionStale` therefore detects a stalled collection loop. To detect failed cycles, use `EeroAPIUnreachable`.
- **Authentication.** When the eero API rejects the session, the exporter increments `eero_exporter_scrape_errors_total{error_type="auth"}`, sets `eero_up` to `0`, and the SDK deletes the session file. Run `eero-exporter login` to create a new session. A counter series first appears with its first error, so `increase()` can miss that first event. `EeroAPIUnreachable` covers the gap. If you start the exporter with `--auth-failure-exit`, it exits on this error, and `EeroExporterDown` fires.
- **Rate limiting.** If `EeroAPIRateLimited` or `EeroAPIRequestBudgetHigh` fires, raise `--interval` or turn off optional tiers. See [Scrape with Prometheus](/guides/prometheus/).
- **Weak signal.** The `-75 dBm` threshold is an example. Adjust it for your home, and keep the `for` duration long enough that a device that moves doesn't trigger it.
- **Premium.** If you don't have an eero Plus or Secure subscription, `eero_network_premium_enabled` is `0` and `EeroPremiumReadParked` never fires. The alert is for networks that report an active subscription yet receive `premium_required`.
- **Expected states.** `premium_required`, `feature_unavailable`, and `not_found` appear on most networks, so the error alert excludes them. For the meaning of every status, see the [status values](/reference/metrics/#api-request-status-values).

## Next steps

- [Copy PromQL recipes](/guides/recipes/) for queries you can turn into more alerts.
- [Import the Grafana dashboard](/guides/grafana/) to look at the data behind an alert.
- Read the Prometheus documentation on [recording rules](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/) and on [alerting best practices](https://prometheus.io/docs/practices/alerting/).
