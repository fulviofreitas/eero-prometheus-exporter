---
title: Release and migration notes
description: A summary of the notable eero-prometheus-exporter releases since 4.0.0, newest first, with the configuration and metric changes in each and links to the pages that describe them.
---

The following releases changed configuration, metrics, or deployment, newest first. For every release, including maintenance releases, see the [full changelog](https://github.com/fulviofreitas/eero-prometheus-exporter/blob/master/CHANGELOG.md).

The project follows [Semantic Versioning](https://semver.org/). Minor releases add options and metrics without breaking existing ones. Within 4.x, upgrade with `pip install -U 'eero-prometheus-exporter>=4,<5'` or by pulling a newer image tag.

## 4.10.0: premium gating

- Added `--no-premium` as the master switch for every subscription-gated read, and the per-product flags `--no-premium-insights` and `--no-premium-channel-utilization`.
- Added the entitlement gate: with the `extended` tier on, a network whose entitlement list is empty skips its subscription-gated reads.
- Added a backoff after `premium_required` rejections, capped by the new `--premium-backoff-max` option, and the metric `eero_exporter_premium_backoff_seconds`.
- `eero_network_premium_enabled` now comes from the entitlements when they're available.
- A skipped read no longer counts as a request, and its series are removed.

See [Premium features](/configure/configuration/#premium-features).

## 4.9.0: networks that you administer

- Adopted eero-api 8.5.2. Since eero-api 8.4.2, the network list also contains networks that your account administers through eero Multi-Admin.
- Added `--include-admin-networks`. By default, the exporter skips admin networks when the account also owns a network.
- Added `eero_account_networks_excluded_count`, which counts the skipped networks. `eero_account_networks_count` counts every visible network, skipped or not.
- Added DNS-policy gauges. See [DNS policy](/reference/metrics/#dns-policy-eero-secure).

See [Networks that you administer but don't own](/configure/authentication/#networks-that-you-administer-but-dont-own).

## 4.8.0: WAN throughput sampling

- Added the opt-in `--wan-burst` flag, which samples live WAN throughput into `eero_network_wan_download_mbps` and `eero_network_wan_upload_mbps`.
- Added `eero_exporter_wan_burst_enabled`, `eero_exporter_wan_burst_wait_seconds`, and `eero_network_wan_burst_sample_timestamp_seconds`.

This is the only option that makes the exporter send a POST request other than sign-in. See [WAN throughput sampling](/configure/security/#wan-throughput-sampling-opt-in-write) and the [metrics in the family](/reference/metrics/#wan-throughput-sampling-opt-in).

## 4.3.0 to 4.7.0: SDK updates

- 4.3.0 adopted eero-api 8.0.6 and isolated every family in the collection cycle: an unexpected payload in one family now costs only that family, and counts in `eero_exporter_scrape_errors_total{error_type="collector"}`.
- 4.4.0, 4.5.0, 4.6.0, and 4.7.0 moved to eero-api 8.2.0, 8.3.0, 8.4.0, and 8.4.1.

The current release requires eero-api `>=8.5.3,<9`.

## 4.1.0: dashboard redesign

The bundled Grafana dashboard became graph-first, with a consistent grid and collapsed rows for the opt-in tiers. Re-import `grafana/eero-dashboard.json` to get it. See [Import the Grafana dashboard](/guides/grafana/).

## 4.0.1: stale series removed

The exporter now removes the series of devices, eeros, and profiles that are no longer in the API's response, instead of serving their last values forever. A device that changes eero or name starts a new series.

## 4.0.0: eero-api 8.x

:::danger[Breaking release]
4.0.0 requires eero-api 8.x, rewrites the session file in a format that 3.x can't read, removes 36 metrics, turns the `status` label of `eero_exporter_api_requests_total` into a closed set, renames `--data-usage` to `--include-data-usage`, removes `--include-diagnostics`, makes the public IP opt-in, and stops answering `HEAD`. Follow [Upgrade from 3.x](/guides/upgrade-from-3x/) before you install it.
:::

Other changes in 4.0.0:

- Grouped the families into collection tiers with their own flags. See [Collection tiers](/reference/metrics/#collection-tiers).
- Fixed precedence so that a flag you don't pass no longer overrides the YAML file.
- Added the read-only `probe` command, which captures redacted API response shapes.
- Every metric documents its API source path and evidence level in the [metrics reference](/reference/metrics/).
- Container images are built from `uv.lock`, the `latest` tag moves only on a published release, and the Compose file mounts the session directory read-write.

## Related pages

- [Upgrade from 3.x](/guides/upgrade-from-3x/): the breaking changes and the upgrade and rollback steps.
- [Removed in 4.0.0](/reference/metrics/#removed-in-400): every removed metric and its replacement.
- [Contributing](/project/contributing/#how-releases-are-cut): how commit types decide the next version.
