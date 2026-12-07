---
title: Metrics reference
description: "Reference for all 206 Prometheus metrics that the eero exporter declares. Each entry gives the metric type, labels, unit, help text, collection tier, source path, and evidence level."
tableOfContents:
  minHeadingLevel: 2
  maxHeadingLevel: 2
---

<!-- GENERATED FILE: do not edit by hand. Regenerate with `uv run python scripts/gen_metrics_doc.py`; tests/test_metrics_doc.py fails when this page and src/eero_exporter/metrics.py drift. -->

The exporter declares **206 metrics** in 30 families. It reads network data from the eero cloud API with GET requests and never changes anything on your network. The one exception is the opt-in `--wan-burst` family: its burst-reporter POST asks the cloud to refresh live per-device usage and changes no setting.

Each entry lists the metric type, labels, unit, help text, collection tier, API source path, and evidence level. If a family is disabled, its metrics don't appear on `/metrics`, not even as empty `# HELP` lines.

The tags next to each metric name show its type and evidence level. Metrics tagged <span class="api-tag api-tag--burst">burst</span> depend on the opt-in burst-reporter request that the exporter sends when you set `--wan-burst`.

Each heading is the name declared in the metrics registry. For info metrics, `/metrics` appends `_info` to that name, so each info entry also shows the name to use in PromQL on its **Query as** line.

## Evidence levels

| Level | Meaning |
|---|---|
| `verified` | The read-only probe called the path on a live network, and the payload parses as declared. |
| `documented` | The [eero-api documentation](https://eero-api-docs.pages.dev/) names the path, but the probe found it empty or absent. |
| `inferred` | The path comes from a metric that existed before 4.0.0, and the probe didn't re-verify it. The exporter parses it defensively. |

## Collection tiers

The exporter groups families into tiers. To enable a tier, use one `serve` flag, its `EERO_EXPORTER_*` environment variable, or its YAML key (see [Configuration](/configure/configuration/)). The GET counts below are per network per collection cycle on the reference network (4 eeros, 137 devices, 10 profiles): **29 with the defaults** and **66 with every tier on**.

:::caution
The eero API allows about 100 requests per minute. Each tier adds GET requests to every collection cycle, so increase `--interval` before you enable more tiers.
:::

| Tier | Enable with | Default | Metrics | Cost per cycle |
|---|---|---|---:|---|
| `core` | Per-family `--include-*` flags | on | 153 | About 16 GETs: account and networks (2), network envelope, eeros, devices, profiles, data usage (one per period plus one breakdown), insights (3), port forwards, reservations, and blocked devices. |
| `extended` | `--include-extended` | on | 22 | +12 GETs, fixed cost: entitlements, WPA3 per band, fast transition, permissions, members, notification settings, unread flag, DNS content filter, subnets, and profile insights (3). |
| `rf` | `--include-rf` | on | 11 | +1 GET: one unparameterized channel-utilization call that covers every eero and band. |
| `per_profile` | `--include-per-profile` | off | 2 | +1 GET per profile (DNS policy applications; needs eero Secure). |
| `per_device` | `--include-per-device` | off | 1 | +3 GETs (list-level device insights, one per insight type). High series cardinality on large networks. |
| `per_eero` | `--include-per-eero` | off | 3 | +3 GETs per eero: nightlight (Beacon only), connections, and OUI check. |
| `unverified` | `--include-unverified` | off | 14 | +12 GETs for families whose payload was empty or absent on the probed network. The parsers are defensive and log the keys they see at DEBUG level. |

These core families have their own flag: `blacklist` (`--include-blacklist`), `data_usage` (`--include-data-usage`), `devices` (`--include-devices`), `ethernet` (`--include-ethernet`), `insights` (`--include-insights`), `port_forwards` (`--include-port-forwards`), `profiles` (`--include-profiles`), `reservations` (`--include-reservations`), `wan_burst` (`--wan-burst`). Every other core family is always on.

These flags gate reads inside other families, not a family of their own: `--include-premium`, `--include-thread`. `--include-premium` is the master switch for every subscription-gated read (insights, channel utilization, advanced content filter, and current usage); to turn it off, use `--no-premium`. The exporter accepts `--include-thread`, but no metric depends on it: `eero_network_thread_enabled` is always on.

## Table of contents

- [Exporter self-observability](#exporter-self-observability) (8)
- [Account](#account) (3)
- [Network identity, health, and speed test](#network-identity-health-and-speed-test) (8)
- [Network settings and feature flags](#network-settings-and-feature-flags) (32)
- [Network capabilities](#network-capabilities) (1)
- [Guest network](#guest-network) (2)
- [Eeros](#eeros) (29)
- [Eero radios (per band)](#eero-radios-per-band) (5)
- [Ethernet ports](#ethernet-ports) (6)
- [Client devices](#client-devices) (31)
- [Profiles](#profiles) (6)
- [Data usage](#data-usage) (9)
- [Insights (eero Secure)](#insights-eero-secure) (3)
- [WAN throughput sampling (opt-in)](#wan-throughput-sampling-opt-in) (5)
- [Port forwards](#port-forwards) (3)
- [DHCP reservations](#dhcp-reservations) (1)
- [Blocked devices](#blocked-devices) (1)
- [Entitlements and subscription](#entitlements-and-subscription) (4)
- [Wireless security](#wireless-security) (2)
- [Account permissions](#account-permissions) (3)
- [Network members](#network-members) (1)
- [Notification settings](#notification-settings) (2)
- [DNS policy (eero Secure)](#dns-policy-eero-secure) (2)
- [Subnets](#subnets) (6)
- [Profile insights](#profile-insights) (2)
- [RF channel utilization](#rf-channel-utilization) (11)
- [Per-profile reads](#per-profile-reads) (2)
- [Device insights](#device-insights) (1)
- [Per-eero reads](#per-eero-reads) (3)
- [Unverified-shape families](#unverified-shape-families) (14)
- [API request status values](#api-request-status-values)
- [PromQL examples](#promql-examples)
- [Removed in 4.0.0](#removed-in-400)

## Exporter self-observability

Family `exporter`, tier `core`: always on.

### `eero_exporter_api_requests_last_cycle`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Adapter read operations issued during the most recently completed collection cycle. Counts calls the collector makes, not HTTP requests: with get_retries &gt; 0 a retried call, or one the SDK replays after a transparent session refresh, still counts once.

- **Labels:** none
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `derived: EeroCollector._api_requests_this_cycle`

### `eero_exporter_api_requests_total`
<span class="api-tag api-tag--counter">counter</span> <span class="api-tag api-tag--verified">verified</span>

Total number of API requests made.

- **Labels:** `endpoint`, `status`
- **Unit:** none (cumulative count since the exporter started)
- **Tier:** `core` (always on)
- **Source:** `derived: _record_api_result()`

### `eero_exporter_collection_interval_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Configured collection interval in seconds. Prometheus scrapes may receive cached data.

- **Labels:** none
- **Unit:** seconds
- **Tier:** `core` (always on)
- **Source:** `derived: ExporterConfig.collection_interval`

### `eero_exporter_last_collection_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Unix timestamp of the end of the last collection cycle, whether or not it succeeded. Metrics are cached between collections per Prometheus guidelines for expensive APIs.

- **Labels:** none
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `derived: collect() wall-clock time`

### `eero_exporter_premium_backoff_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Seconds until the next retry of a subscription-gated product that the eero API rejected with premium_required; 0 when the product is not parked. Absent when premium_backoff_max is 0.

- **Labels:** `network_id`, `product`
- **Unit:** seconds
- **Tier:** `core` (always on)
- **Source:** `derived: seconds until the next retry of a product parked after premium_required`

### `eero_exporter_scrape_duration_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Time taken to collect metrics from eero API.

- **Labels:** none
- **Unit:** seconds
- **Tier:** `core` (always on)
- **Source:** `derived: collect() wall-clock duration`

### `eero_exporter_scrape_errors_total`
<span class="api-tag api-tag--counter">counter</span> <span class="api-tag api-tag--verified">verified</span>

Total number of scrape errors.

- **Labels:** `error_type`
- **Unit:** none (cumulative count since the exporter started)
- **Tier:** `core` (always on)
- **Source:** `derived: collect() exception classification`

### `eero_up`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero API is reachable and the last scrape was successful (1=up, 0=down).

- **Labels:** none
- **Unit:** none (1 = up, 0 = down)
- **Tier:** `core` (always on)
- **Source:** `derived: collect() outcome`

## Account

Family `account`, tier `core`: always on.

### `eero_account_networks_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total number of networks visible to the account (owned plus eero Multi-Admin), before any include_admin_networks filtering.

- **Labels:** none
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `len(get_networks()) (owned + eero Multi-Admin)`

### `eero_account_networks_excluded_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of visible admin networks skipped because include_admin_networks is off (0 when nothing was excluded or the option is on).

- **Labels:** none
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `derived: admin networks skipped while include_admin_networks is off`

### `eero_account_premium_next_renewal_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Next premium subscription billing/renewal event (Unix epoch). Renamed from `_expiration_` in 4.0.0 -- this field is a renewal date, not an expiry date.

- **Labels:** `network_id`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `network.data.premium_details.next_billing_event_date`

## Network identity, health, and speed test

Family `network`, tier `core`: always on.

### `eero_health_status`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Health status of network components (1=healthy, 0=unhealthy).

- **Labels:** `network_id`, `source`
- **Unit:** none (1 = healthy, 0 = unhealthy)
- **Tier:** `core` (always on)
- **Source:** `network.data.health.{internet,eero_network}.status`

### `eero_network`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Information about the eero network.

- **Query as:** `eero_network_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data (name, status, geo_ip.isp, ip_settings.public_ip, wan_type, gateway_ip)`

### `eero_network_clients_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total number of clients on the network.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `network.data.clients.count`

### `eero_network_eeros_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of eero devices in the network.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `network.data.eeros.count`

### `eero_network_status`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Network status (1=online, 0=offline).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = online, 0 = offline)
- **Tier:** `core` (always on)
- **Source:** `network.data.status`

### `eero_speed_download_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Latest speed test download result in megabits per second (Mbps). Note: Uses Mbps as industry-standard unit for network speeds.

- **Labels:** `network_id`
- **Unit:** megabits per second
- **Tier:** `core` (always on)
- **Source:** `network.data.speed.down.value`

### `eero_speed_test_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Timestamp of the last speed test (Unix epoch).

- **Labels:** `network_id`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `network.data.speed.date`

### `eero_speed_upload_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Latest speed test upload result in megabits per second (Mbps). Note: Uses Mbps as industry-standard unit for network speeds.

- **Labels:** `network_id`
- **Unit:** megabits per second
- **Tier:** `core` (always on)
- **Source:** `network.data.speed.up.value`

## Network settings and feature flags

Family `network_features`, tier `core`: always on.

### `eero_dns_config`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

DNS configuration information (mode only -- never the resolver IPs).

- **Query as:** `eero_dns_config_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.dns.mode`

### `eero_network_ad_block_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether ad blocking is enabled network-wide (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.premium_dns.dns_policies.ad_block`

### `eero_network_backup_internet_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether backup internet is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.backup_internet_enabled`

### `eero_network_band_steering_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether band steering is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.band_steering`

### `eero_network_connection_mode`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network connection mode (e.g. NAT, bridge).

- **Query as:** `eero_network_connection_mode_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.connection.mode (upper-cased)`

### `eero_network_custom_dns_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether custom DNS is configured (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `derived: network.data.dns.mode == 'custom'`

### `eero_network_ddns_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether Dynamic DNS is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.ddns.enabled`

### `eero_network_dhcp_mode`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network DHCP mode.

- **Query as:** `eero_network_dhcp_mode_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.dhcp.mode`

### `eero_network_dns_caching_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether DNS caching is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.dns.caching`

### `eero_network_dns_mode`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network DNS mode, by IP family.

- **Query as:** `eero_network_dns_mode_info`
- **Labels:** `network_id`, `family`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.dns.mode (ipv4); network.data.ipv6.name_servers.mode (ipv6, if observed)`

### `eero_network_dns_parent_server_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of parent (upstream/ISP) DNS servers configured.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `len(network.data.dns.parent.ips)`

### `eero_network_dns_policies_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the network's DNS-policy (content filtering) subsystem is enabled (1=yes, 0=no). Distinct from capabilities.&lt;name&gt;.capable.

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.premium_dns.dns_policies_enabled`

### `eero_network_dns_server_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of DNS servers configured.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `len(network.data.dns.custom.ips)`

### `eero_network_double_nat_detected`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether double NAT was detected on the network (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.ip_settings.double_nat`

### `eero_network_guest_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether guest network is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.guest_network.enabled`

### `eero_network_ipv6_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether IPv6 is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.ipv6_upstream`

### `eero_network_isp_up`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the ISP/internet connection is reported up (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.health.internet.isp_up`

### `eero_network_last_reboot_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Timestamp of the network's (gateway eero's) last reboot (Unix epoch).

- **Labels:** `network_id`, `name`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `network.data.last_reboot`

### `eero_network_malware_block_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether malware blocking is enabled network-wide (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.premium_dns.dns_policies.block_malware`

### `eero_network_mlo_mode`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network Multi-Link Operation (MLO) mode.

- **Query as:** `eero_network_mlo_mode_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.mlo_mode`

### `eero_network_power_saving_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether power saving is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.power_saving`

### `eero_network_premium_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether an Eero Plus/Secure subscription is active (1=yes, 0=no). Taken from the network's entitlements (1 = an Active entitlement, 0 = none) when the extended tier reads them; otherwise from the network envelope's premium status. Absent when the entitlements list a state this exporter has not seen.

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `entitlement-features.data.entitlements[].state (Active=1, empty=0); fallback network.data.{premium_status,premium_details} when the extended tier is off or the read fails`

### `eero_network_sqm_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether Smart Queue Management is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.sqm`

### `eero_network_thread_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether Thread is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.thread`

### `eero_network_timezone`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network configured timezone.

- **Query as:** `eero_network_timezone_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.timezone.value`

### `eero_network_update_available`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether a firmware update is available for the network (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.updates.has_update`

### `eero_network_update_target`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

The firmware version the network would update to, if an update is available.

- **Query as:** `eero_network_update_target_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.updates.target_firmware`

### `eero_network_updates_available`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of eeros with firmware updates available.

- **Labels:** `network_id`, `name`
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].update_available (count)`

### `eero_network_upnp_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether UPnP is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.upnp`

### `eero_network_wan_type`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network WAN type (e.g. DHCP, PPPoE, static).

- **Query as:** `eero_network_wan_type_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.wan_type`

### `eero_network_wireless_mode`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Network wireless mode.

- **Query as:** `eero_network_wireless_mode_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.wireless_mode`

### `eero_network_wpa3_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether WPA3 is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.wpa3`

## Network capabilities

Family `network_capabilities`, tier `core`: always on.

### `eero_network_capability`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether a named network capability/feature is available (1=yes, 0=no). Capability names are the eero API's own feature keys.

- **Labels:** `network_id`, `capability`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `network.data.capabilities.<name>.capable`

## Guest network

Family `guest`, tier `core`: always on.

### `eero_guest_network`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Guest network information.

- **Query as:** `eero_guest_network_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `network.data.guest_network`

### `eero_guest_network_connected_clients`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of clients connected to guest network.

- **Labels:** `network_id`, `name`
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `derived: count(devices.data[] where connected and is_guest)`

## Eeros

Family `eeros`, tier `core`: always on.

### `eero_eero`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Information about an eero device.

- **Query as:** `eero_eero_info`
- **Labels:** `network_id`, `eero_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[] (location, model, model_number, os_version, serial, mac_address, ip_address)`

### `eero_eero_band_supported`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether this eero supports a given radio band (1=supported). Only supported bands are exported, one series per band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** none (1 = supported)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].bands[]`

### `eero_eero_connected_clients_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of clients connected to this eero.

- **Labels:** `network_id`, `eero_id`, `location`, `model`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].connected_clients_count`

### `eero_eero_connected_wired_clients_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of wired clients connected to this eero.

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].connected_wired_clients_count`

### `eero_eero_connected_wireless_clients_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of wireless clients connected to this eero.

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].connected_wireless_clients_count`

### `eero_eero_connection_type`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

How this eero is connected to the mesh (wired/wireless).

- **Query as:** `eero_eero_connection_type_info`
- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].connection_type (upper-cased on this resource)`

### `eero_eero_heartbeat_ok`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero heartbeat is OK (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].heartbeat_ok`

### `eero_eero_is_gateway`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero is the gateway (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].gateway`

### `eero_eero_is_primary`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether this eero is the primary/gateway node of the mesh (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].is_primary_node`

### `eero_eero_joined_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Timestamp the eero joined the mesh (Unix epoch).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].joined`

### `eero_eero_last_heartbeat_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Timestamp of the eero's last heartbeat (Unix epoch).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].last_heartbeat`

### `eero_eero_last_reboot_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Timestamp of last eero reboot (Unix epoch).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].last_reboot`

### `eero_eero_led_brightness`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Eero LED brightness level (0-100).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].led_brightness`

### `eero_eero_led_on`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero LED is on (1=on, 0=off).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = on, 0 = off)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].led_on`

### `eero_eero_mesh_quality_bars`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Mesh quality indicator 0-5 bars.

- **Labels:** `network_id`, `eero_id`, `location`, `model`
- **Unit:** bars (0 to 5)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].mesh_quality_bars`

### `eero_eero_nightlight_brightness`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--inferred">inferred</span>

Nightlight brightness level (0-100).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].nightlight.brightness`

### `eero_eero_nightlight_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether nightlight is enabled (1=yes, 0=no). Null (unset) on non-Beacon nodes.

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].nightlight.enabled`

### `eero_eero_nightlight_schedule_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--inferred">inferred</span>

Whether nightlight schedule is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].nightlight.schedule.enabled`

### `eero_eero_os_version`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Eero firmware version information.

- **Query as:** `eero_eero_os_version_info`
- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].os_version`

### `eero_eero_power_saving_active`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether power saving is currently active on this eero (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].power_saving.schedule.active`

### `eero_eero_power_source`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

The eero's power source (e.g. USB, PoE).

- **Query as:** `eero_eero_power_source_info`
- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].power_info.power_source`

### `eero_eero_provides_wifi`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero provides WiFi (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].provides_wifi`

### `eero_eero_radio_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of radios (BSSID/band pairs) on this eero.

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `len(eeros.data[].bssids_with_bands)`

### `eero_eero_status`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Eero device status (1=online, 0=offline).

- **Labels:** `network_id`, `eero_id`, `location`, `model`
- **Unit:** none (1 = online, 0 = offline)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].status`

### `eero_eero_update_available`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether an update is available (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].update_available`

### `eero_eero_uptime_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Eero device uptime in seconds since last reboot.

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** seconds
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].uptime.since_last_reboot_s`

### `eero_eero_using_wan`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether this eero is actively using its WAN connection (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].using_wan`

### `eero_eero_wired`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero is wired (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].wired`

### `eero_eero_wired_internet`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the eero has wired internet connection (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].ethernet_status.wiredInternet`

## Eero radios (per band)

Family `radio`, tier `core`: always on.

### `eero_eero_radio_channel`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Current WiFi channel number for this eero's radio, by band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** none
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].radio_channel_stats[band].channel`

### `eero_eero_radio_channel_utilization_percent`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Current channel utilization percentage for this eero's radio, by band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** percent
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].radio_channel_stats[band].channel_utilization`

### `eero_eero_radio_channel_width_mhz`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Current WiFi channel width in MHz for this eero's radio, by band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** megahertz
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].radio_channel_stats[band].channel_width`

### `eero_eero_radio_client_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of clients currently connected to this eero's radio, by band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** none (a count)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].radio_channel_stats[band].client_count`

### `eero_eero_radio_tx_power_dbm`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Current transmit power in dBm for this eero's radio, by band.

- **Labels:** `network_id`, `eero_id`, `location`, `band`
- **Unit:** dBm (decibel-milliwatts)
- **Tier:** `core` (always on)
- **Source:** `eeros.data[].radio_channel_stats[band].tx_power`

## Ethernet ports

Family `ethernet`, tier `core`: toggled by `--include-ethernet` (default on).

### `eero_ethernet_port`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Information about an Ethernet port.

- **Query as:** `eero_ethernet_port_info`
- **Labels:** `network_id`, `eero_id`, `port_number`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].port_name`

### `eero_ethernet_port_carrier`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the Ethernet port has link (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`, `port_number`, `port_name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].hasCarrier`

### `eero_ethernet_port_is_lte`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the Ethernet port is an LTE backup connection (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`, `port_number`, `port_name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].isLte`

### `eero_ethernet_port_is_wan`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the Ethernet port is used for WAN (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `location`, `port_number`, `port_name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].isWanPort`

### `eero_ethernet_port_neighbor`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Neighbor device seen on this Ethernet port, if any. Labels carry only the bounded `type` enum and the numeric `port` on the neighbor side, never a location or URL.

- **Query as:** `eero_ethernet_port_neighbor_info`
- **Labels:** `network_id`, `eero_id`, `port_number`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].neighbor.{type,metadata.port}`

### `eero_ethernet_port_speed_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Ethernet port negotiated speed in megabits per second (Mbps). Common values: 100 (Fast Ethernet), 1000 (Gigabit), 2500 (2.5G).

- **Labels:** `network_id`, `eero_id`, `location`, `port_number`, `port_name`
- **Unit:** megabits per second
- **Tier:** `core` (toggled by `--include-ethernet` (default on))
- **Source:** `eeros.data[].ethernet_status.statuses[].speed (enum P10|P100|P1000|P10000)`

## Client devices

Family `devices`, tier `core`: toggled by `--include-devices` (default on).

### `eero_device`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Information about a connected device.

- **Query as:** `eero_device_info`
- **Labels:** `network_id`, `device_id`, `mac`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[] (nickname/hostname/display_name, manufacturer, ip, device_type, connection_type)`

### `eero_device_blocked`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is blocked (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `mac`, `manufacturer`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].blacklisted`

### `eero_device_channel`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device WiFi channel number.

- **Labels:** `network_id`, `device_id`, `name`, `band`, `source_eero`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].channel (top-level; falls back to connectivity.channel)`

### `eero_device_connected`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is connected (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `mac`, `manufacturer`, `device_type`, `connection_type`, `source_eero`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connected`

### `eero_device_connected_to_gateway`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is connected directly to gateway (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `connection_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].source.is_gateway`

### `eero_device_connection_score`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device connection quality score.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `connection_type`, `source_eero`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.score`

### `eero_device_connection_score_bars`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device connection quality score in bars (0-5).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `connection_type`, `source_eero`
- **Unit:** bars (0 to 5)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.score_bars`

### `eero_device_first_seen_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

When device was first seen on network (Unix epoch).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].first_active | first_seen`

### `eero_device_frequency_mhz`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device WiFi frequency in MHz.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `band`, `source_eero`
- **Unit:** megahertz
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.frequency`

### `eero_device_is_guest`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is on guest network (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].is_guest`

### `eero_device_last_active_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Last time device was active (Unix epoch).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].last_active`

### `eero_device_packet_stats_rx_drop_ppm`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Receive drop rate in parts-per-million for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** parts per million
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.rx_drop_ppm`

### `eero_device_packet_stats_rx_drops`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total dropped received packets reported for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** dropped packets
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.rx_drops`

### `eero_device_packet_stats_rx_packets`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total received packets reported for this device (lifetime counter reported as a gauge -- the API gives no reset semantics).

- **Labels:** `network_id`, `device_id`
- **Unit:** packets
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.rx_packets`

### `eero_device_packet_stats_total_packets`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total packets (rx+tx) reported for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** packets
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.total_packets`

### `eero_device_packet_stats_tx_fail_ppm`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Transmit failure rate in parts-per-million for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** parts per million
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.tx_fail_ppm`

### `eero_device_packet_stats_tx_packets`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total transmitted packets reported for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** packets
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.tx_packets`

### `eero_device_packet_stats_tx_retransmit_ppm`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Transmit retransmit rate in parts-per-million for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** parts per million
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.tx_retransmit_ppm`

### `eero_device_packet_stats_tx_retries`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total transmit retries reported for this device.

- **Labels:** `network_id`, `device_id`
- **Unit:** transmit retries
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.packet_stats.tx_retries`

### `eero_device_paused`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is paused (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `device_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].paused`

### `eero_device_private`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is marked as private (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].is_private`

### `eero_device_rx_bitrate_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device receive (download) bitrate in megabits per second (Mbps). PHY layer rate, actual throughput may be lower.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `band`, `source_eero`
- **Unit:** megabits per second
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.rx_rate_info.rate_bps / 1e6 (primary) | connectivity.rx_bitrate (string fallback)`

### `eero_device_rx_mcs`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device receive MCS index.

- **Labels:** `network_id`, `device_id`, `name`, `band`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.rx_rate_info.mcs`

### `eero_device_rx_nss`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device receive number of spatial streams.

- **Labels:** `network_id`, `device_id`, `name`, `band`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.rx_rate_info.nss`

### `eero_device_signal_strength_dbm`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device signal strength in dBm (decibels relative to 1 milliwatt). Range typically -30 (excellent) to -90 (poor).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `band`, `source_eero`
- **Unit:** dBm (decibel-milliwatts)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.signal`

### `eero_device_subnet_kind`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Which subnet kind (main/guest) this device is on.

- **Query as:** `eero_device_subnet_kind_info`
- **Labels:** `network_id`, `device_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].subnet_kind`

### `eero_device_tx_bitrate_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device transmit (upload) bitrate in megabits per second (Mbps). PHY layer rate, actual throughput may be lower.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `band`, `source_eero`
- **Unit:** megabits per second
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.tx_rate_info.rate_bps / 1e6`

### `eero_device_tx_mcs`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device transmit MCS index.

- **Labels:** `network_id`, `device_id`, `name`, `band`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.tx_rate_info.mcs`

### `eero_device_tx_nss`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device transmit number of spatial streams.

- **Labels:** `network_id`, `device_id`, `name`, `band`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].connectivity.tx_rate_info.nss`

### `eero_device_wifi_generation`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--inferred">inferred</span>

WiFi standard (4=WiFi 4, 5=WiFi 5, 6=WiFi 6, 7=WiFi 7).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`
- **Unit:** none
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `derived: devices.data[].connectivity.{frequency,rx_rate_info.mode}`

### `eero_device_wireless`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the device is wireless (1=yes, 0=no).

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `device_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-devices` (default on))
- **Source:** `devices.data[].wireless`

## Profiles

Family `profiles`, tier `core`: toggled by `--include-profiles` (default on).

### `eero_profile_blocked_applications_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of applications blocked on the profile.

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `len(profiles.data[].premium_dns.blocked_applications)`

### `eero_profile_connected_devices_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of currently-connected devices in the profile.

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `sum(profiles.data[].devices[].connected)`

### `eero_profile_content_filters_set`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether unified content filters are configured on the profile (1=yes, 0=no).

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `profiles.data[].unified_content_filters.is_content_filters_set`

### `eero_profile_devices_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of devices in the profile.

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `len(profiles.data[].devices)`

### `eero_profile_paused`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the profile is paused (1=yes, 0=no).

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `profiles.data[].paused`

### `eero_profile_schedules_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of schedules configured on the profile.

- **Labels:** `network_id`, `profile_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-profiles` (default on))
- **Source:** `len(profiles.data[].schedule)`

## Data usage

Family `data_usage`, tier `core`: toggled by `--include-data-usage` (default on).

### `eero_data_usage_download_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Network data usage download bytes for the trailing collection window.

- **Labels:** `network_id`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage().data.series[type=download].sum`

### `eero_data_usage_upload_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Network data usage upload bytes for the trailing collection window.

- **Labels:** `network_id`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage().data.series[type=upload].sum`

### `eero_device_data_usage_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device data usage in bytes from the eero data_usage endpoint for the current period.

- **Labels:** `network_id`, `device_id`, `name`, `period`, `cadence`, `direction`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage_breakdown().data.devices[].{upload,download}`

### `eero_device_data_usage_download_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device data usage download bytes for the trailing collection window.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `device_type`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage_breakdown().data.devices[].download`

### `eero_device_data_usage_upload_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Device data usage upload bytes for the trailing collection window.

- **Labels:** `network_id`, `device_id`, `name`, `manufacturer`, `device_type`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage_breakdown().data.devices[].upload`

### `eero_eero_data_usage_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Eero node data usage in bytes from the eero data_usage endpoint for the current period.

- **Labels:** `network_id`, `eero_id`, `location`, `period`, `cadence`, `direction`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage_breakdown().data.eeros[].{upload,download}`

### `eero_network_data_usage_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Network data usage in bytes from the eero data_usage endpoint for the current period.

- **Labels:** `network_id`, `period`, `cadence`, `direction`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage().data.series[].sum, keyed by .type`

### `eero_profile_data_usage_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Profile data usage in bytes from the data-usage breakdown for the current period.

- **Labels:** `network_id`, `profile_id`, `period`, `cadence`, `direction`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `get_data_usage_breakdown().data.profiles[].{upload,download}`

### `eero_unprofiled_data_usage_bytes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Data usage in bytes for devices that belong to no profile, for the current period.

- **Labels:** `network_id`, `period`, `cadence`, `direction`
- **Unit:** bytes
- **Tier:** `core` (toggled by `--include-data-usage` (default on))
- **Source:** `sum(get_data_usage_breakdown().data.unprofiled[].{upload,download})`

## Insights (eero Secure)

Family `insights`, tier `core`: toggled by `--include-insights` (default on).

### `eero_insights_adblock_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total ad-block events observed in the insights window, by category.

- **Labels:** `network_id`, `category`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-insights` (default on))
- **Source:** `get_insights(insight_type=adblock).data.series[].sum`

### `eero_insights_blocked_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total blocked-threat events observed in the insights window, by category.

- **Labels:** `network_id`, `category`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-insights` (default on))
- **Source:** `get_insights(insight_type=blocked).data.series[].sum`

### `eero_insights_inspected_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total inspected-traffic events observed in the insights window, by category.

- **Labels:** `network_id`, `category`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-insights` (default on))
- **Source:** `get_insights(insight_type=inspected).data.series[].sum`

## WAN throughput sampling (opt-in)

Family `wan_burst`, tier `core`: toggled by `--wan-burst` (default off).

### `eero_exporter_wan_burst_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span> <span class="api-tag api-tag--burst">burst</span>

1 while --wan-burst sampling is active; 0 once the collector has disabled it for the rest of the process after repeated definitive failures (restart to re-enable).

- **Labels:** none
- **Unit:** none
- **Tier:** `core` (toggled by `--wan-burst` (default off))
- **Source:** `derived: EeroCollector WAN burst circuit breaker`

### `eero_exporter_wan_burst_wait_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span> <span class="api-tag api-tag--burst">burst</span>

Seconds the last collection cycle spent waiting for burst samples to settle. Excluded from eero_exporter_scrape_duration_seconds.

- **Labels:** none
- **Unit:** seconds
- **Tier:** `core` (toggled by `--wan-burst` (default off))
- **Source:** `derived: EeroCollector wan burst settle wait`

### `eero_network_wan_burst_sample_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span> <span class="api-tag api-tag--burst">burst</span>

Unix timestamp of the device-list read behind the current eero_network_wan_download_mbps/upload_mbps values (sample age = time() - this).

- **Labels:** `network_id`, `name`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `core` (toggled by `--wan-burst` (default off))
- **Source:** `derived: wall-clock time of the post-burst GET devices`

### `eero_network_wan_download_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span> <span class="api-tag api-tag--burst">burst</span>

Approximate WAN download throughput in megabits per second (Mbps): the sum of usage.down_mbps over connected devices, sampled about 12 s after a burst-reporter request. Excludes traffic not attributed to a client device; not a speed test. Only with --wan-burst; absent when no fresh sample exists.

- **Labels:** `network_id`, `name`
- **Unit:** megabits per second
- **Tier:** `core` (toggled by `--wan-burst` (default off))
- **Source:** `POST networks/{id}/burst_reporters, then GET devices: sum(usage.down_mbps)`

### `eero_network_wan_upload_mbps`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span> <span class="api-tag api-tag--burst">burst</span>

Approximate WAN upload throughput in megabits per second (Mbps): the sum of usage.up_mbps over connected devices, sampled about 12 s after a burst-reporter request. Excludes traffic not attributed to a client device; not a speed test. Only with --wan-burst; absent when no fresh sample exists.

- **Labels:** `network_id`, `name`
- **Unit:** megabits per second
- **Tier:** `core` (toggled by `--wan-burst` (default off))
- **Source:** `POST networks/{id}/burst_reporters, then GET devices: sum(usage.up_mbps)`

## Port forwards

Family `port_forwards`, tier `core`: toggled by `--include-port-forwards` (default on).

### `eero_network_port_forwards_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total number of port forwarding rules.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-port-forwards` (default on))
- **Source:** `len(get_forwards())`

### `eero_port_forward`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--inferred">inferred</span>

Port forward rule information (never the forwarded IP address).

- **Query as:** `eero_port_forward_info`
- **Labels:** `network_id`, `forward_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `core` (toggled by `--include-port-forwards` (default on))
- **Source:** `get_forwards()[] (client_port, gateway_port, protocol, description; falls back to legacy port/external_port/internal_port/nickname). routing.data.forwards.data was empty (len 0) on the probed mesh -- the remapped keys are unverified.`

### `eero_port_forward_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--inferred">inferred</span>

Whether the port forward is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `forward_id`, `gateway_port`, `protocol`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `core` (toggled by `--include-port-forwards` (default on))
- **Source:** `get_forwards()[].enabled`

## DHCP reservations

Family `reservations`, tier `core`: toggled by `--include-reservations` (default on).

### `eero_network_dhcp_reservations_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of DHCP reservations configured.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-reservations` (default on))
- **Source:** `len(get_reservations())`

## Blocked devices

Family `blacklist`, tier `core`: toggled by `--include-blacklist` (default on).

### `eero_network_blacklisted_devices_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of blacklisted/blocked devices.

- **Labels:** `network_id`, `name`
- **Unit:** none (a count)
- **Tier:** `core` (toggled by `--include-blacklist` (default on))
- **Source:** `len(get_blacklist())`

## Entitlements and subscription

Family `entitlements`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_account_entitlement_created_timestamp_seconds`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

When the account's premium entitlement was created (Unix epoch).

- **Labels:** `network_id`
- **Unit:** seconds (Unix time: seconds since 1970-01-01 00:00:00 UTC)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_entitlement_features().data.entitlements[].created_at`

### `eero_account_entitlement_product_info`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

The account's premium entitlement product type (1=observed for this type label).

- **Labels:** `network_id`, `type`
- **Unit:** none (1 = observed for this type label)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_entitlement_features().data.entitlements[].product.type`

### `eero_account_entitlement_state`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

The account's premium entitlement state (1=observed for this state label).

- **Labels:** `network_id`, `state`
- **Unit:** none (1 = observed for this state label)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_entitlement_features().data.entitlements[].state`

### `eero_network_feature_entitled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether a named premium feature is entitled on this network (1=yes, 0=no). `multi_ssid` and `one_password` have no `capability` key and are skipped.

- **Labels:** `network_id`, `feature`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_entitlement_features().data.features.<name>.capability.capable`

## Wireless security

Family `security`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_network_fast_transition_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether 802.11r fast transition is enabled (1=yes, 0=no).

- **Labels:** `network_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_fast_transition().data.fast_transition`

### `eero_network_wpa3_band_mode`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

WPA3 mode configured per radio band (state-set: 1 for the observed mode, 0 for the others in the closed set WPA2|WPA2_WPA3|WPA3).

- **Labels:** `network_id`, `band`, `mode`
- **Unit:** none
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_wpa3_per_band().data.{band_2_4_ghz,band_5_ghz,band_6_ghz}`

## Account permissions

Family `permissions`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_network_per_eero_permission`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the account may perform a CRUD verb on an individual eero (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`, `verb`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_permissions().data.permissions["per_eero"][].eero.{create,read,update,delete}`

### `eero_network_permission`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the current user can read a named capability (1=yes, 0=no). `*.password`, `*.multi_ssid`, `network.multistatic_ip`, `user.conversations_token`, and `per_eero` are never exported here.

- **Labels:** `network_id`, `capability`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_permissions().data.permissions[<dotted key>].read`

### `eero_network_role`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

The current user's role on the network.

- **Query as:** `eero_network_role_info`
- **Labels:** `network_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_permissions().data.role`

## Network members

Family `members`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_network_members_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of members on the network account.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `len(get_members().data.members)`

## Notification settings

Family `notifications`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_network_notification_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether a named notification event is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `event`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_notification_settings().data[<dotted key>]`

### `eero_network_notifications_unread`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether there are unread notifications (1=yes, 0=no). The API returns a bool, not a count.

- **Labels:** `network_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `has_unread_notifications().data.has_unread`

## DNS policy (eero Secure)

Family `dns_policy`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_dns_policy_allowed_domains_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of domains on the advanced content filter's allow list.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `len(get_advanced_content_filter().data.allowed_list)`

### `eero_dns_policy_blocked_domains_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of domains on the advanced content filter's block list.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `len(get_advanced_content_filter().data.blocked_list)`

## Subnets

Family `subnets`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_subnet_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the subnet is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].enabled`

### `eero_subnet_igmp_snooping_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether IGMP snooping is enabled on the subnet (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].igmp_snooping_enable`

### `eero_subnet_lan_access`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the subnet has LAN access (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].lan_access`

### `eero_subnet_nat_port_randomization`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether NAT port randomization is enabled on the subnet (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].nat_port_randomization`

### `eero_subnet_open_network`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the subnet is an open (unencrypted) network (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].open_network`

### `eero_subnet_wan_access`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the subnet has WAN access (1=yes, 0=no).

- **Labels:** `network_id`, `subnet_kind`, `subnet_type`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_subnets_config().data[].wan_access`

## Profile insights

Family `profile_insights`, tier `extended`: toggled by `--include-extended` (default on).

### `eero_profile_insights_devices`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Devices contributing to a profile's insight totals in the insights window.

- **Labels:** `network_id`, `profile_id`, `type`
- **Unit:** none
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_profiles_insights().data.insights[].num_devices`

### `eero_profile_insights_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total insight events observed for a profile in the insights window, by type.

- **Labels:** `network_id`, `profile_id`, `type`
- **Unit:** none (a count)
- **Tier:** `extended` (toggled by `--include-extended` (default on))
- **Source:** `get_profiles_insights().data.insights[].sum (id from .insights_url)`

## RF channel utilization

Family `rf`, tier `rf`: toggled by `--include-rf` (default on).

### `eero_channel_acs_events_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of automatic channel selection events recorded for the band in the window.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none (a count)
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].len(acs_events)`

### `eero_channel_busy_last`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Most recent 'busy' sample from the channel time-series for the band.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].time_series_data[-1].busy`

### `eero_channel_busy_minutes`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Minutes an eero's radio band spent over the busy-channel threshold in the window.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** minutes
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].minutes_over_busy_threshold`

### `eero_channel_info`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

Static channel configuration for an eero's radio band.

- **Query as:** `eero_channel_info_info`
- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].{channel,center_channel,channel_bandwidth,frequency}`

### `eero_channel_noise_last`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Most recent 'noise' sample from the channel time-series for the band.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].time_series_data[-1].noise`

### `eero_channel_rx_other_last`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Most recent 'rx_other' sample from the channel time-series for the band.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].time_series_data[-1].rx_other`

### `eero_channel_rx_tx_last`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Most recent 'rx_tx' sample from the channel time-series for the band.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** none
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].time_series_data[-1].rx_tx`

### `eero_channel_utilization_avg_percent`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Average channel utilization percentage for an eero's radio band in the reporting window.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** percent
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].average_utilization`

### `eero_channel_utilization_max_percent`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Maximum channel utilization percentage for an eero's radio band in the reporting window.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** percent
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].max_utilization`

### `eero_channel_utilization_p99_percent`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

99th percentile channel utilization percentage for an eero's radio band.

- **Labels:** `network_id`, `eero_id`, `band`
- **Unit:** percent
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.utilization[].p99_utilization`

### `eero_eero_role_info`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--verified">verified</span>

The eero's mesh role as reported by the channel-utilization endpoint.

- **Query as:** `eero_eero_role_info_info`
- **Labels:** `network_id`, `eero_id`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `rf` (toggled by `--include-rf` (default on))
- **Source:** `get_channel_utilization().data.eeros[].role`

## Per-profile reads

Family `per_profile`, tier `per_profile`: toggled by `--include-per-profile` (default off).

### `eero_profile_content_filter_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether a content-filter flag is on for a profile (1=yes, 0=no). Inert while eero_network_dns_policies_enabled is 0.

- **Labels:** `network_id`, `profile_id`, `filter`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `per_profile` (toggled by `--include-per-profile` (default off))
- **Source:** `profiles.data[].unified_content_filters.dns_policies.<filter>`

### `eero_profile_dns_policy_applications_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of DNS-policy application entries configured for a profile.

- **Labels:** `network_id`, `profile_id`
- **Unit:** none (a count)
- **Tier:** `per_profile` (toggled by `--include-per-profile` (default off))
- **Source:** `get_dns_policy_applications().data (list length)`

## Device insights

Family `device_insights`, tier `per_device`: toggled by `--include-per-device` (default off).

### `eero_device_insights_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Total insight events observed for a device in the insights window, by type.

- **Labels:** `network_id`, `device_id`, `type`
- **Unit:** none (a count)
- **Tier:** `per_device` (toggled by `--include-per-device` (default off))
- **Source:** `get_devices_insights().data.insights[].sum (id from .insights_url)`

## Per-eero reads

Family `per_eero`, tier `per_eero`: toggled by `--include-per-eero` (default off).

### `eero_eero_connections_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of wireless client connections reported by an eero's connections endpoint.

- **Labels:** `network_id`, `eero_id`
- **Unit:** none (a count)
- **Tier:** `per_eero` (toggled by `--include-per-eero` (default off))
- **Source:** `get_connections().data.len(wireless_devices)`

### `eero_eero_ouicheck_can_add`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the OUI check reports this eero can be added to the network (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `per_eero` (toggled by `--include-per-eero` (default off))
- **Source:** `get_ouicheck().data.can_add`

### `eero_eero_ouicheck_must_update`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Whether the OUI check reports this eero must update before being added (1=yes, 0=no).

- **Labels:** `network_id`, `eero_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `per_eero` (toggled by `--include-per-eero` (default off))
- **Source:** `get_ouicheck().data.must_update`

## Unverified-shape families

Family `unverified`, tier `unverified`: toggled by `--include-unverified` (default off).

### `eero_backup_access_point_connectivity_info`
<span class="api-tag api-tag--info">info</span> <span class="api-tag api-tag--documented">documented</span>

Connectivity status of a configured Wi-Fi backup access point. Never carries ssid/password.

- **Query as:** `eero_backup_access_point_connectivity_info_info`
- **Labels:** `network_id`, `index`, `status`
- **Unit:** none (info metric: value is 1, labels carry the data)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `list_backup_access_points().data[].connectivity.status`

### `eero_backup_access_point_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Whether a configured Wi-Fi backup access point is enabled (1=yes, 0=no).

- **Labels:** `network_id`, `index`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `list_backup_access_points().data[].enabled`

### `eero_backup_access_points_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Number of configured Wi-Fi backup access points.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `list_backup_access_points().data (list length)`

### `eero_cellular_backup_outages_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of cellular backup outage events recorded (element shape unobserved).

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_cellular_backup_events().data.outages (list length)`

### `eero_cellular_backup_usage_items_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of cellular backup usage items recorded (element shape unobserved).

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_cellular_backup_usage().data.backup_usage_items (list length)`

### `eero_network_ac_compat`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

The network's AC-compatibility flag (1=yes, 0=no).

- **Labels:** `network_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_ac_compat().data.enabled`

### `eero_network_multistaticip_enabled`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether multi-static-IP is configured on the network (1=yes, 0=no). 0 when the feature is not provisioned (EeroNotFoundError, an expected state).

- **Labels:** `network_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_multistaticip().data.enabled (404 -> 0)`

### `eero_network_power_saving_schedules_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of configured power-saving schedules (element shape unobserved).

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_power_saving_schedules().data.schedules (list length)`

### `eero_network_routing_devices_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Number of devices listed on the network's routing resource.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_routing().data.devices.data (list length)`

### `eero_network_routing_forwards_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Number of port forwards listed on the network's routing resource.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_routing().data.forwards.data (list length)`

### `eero_network_routing_pinholes_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Number of pinholes listed on the network's routing resource.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_routing().data.pinholes.data (list length)`

### `eero_network_routing_reservations_count`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--documented">documented</span>

Number of DHCP reservations listed on the network's routing resource.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_routing().data.reservations.data (list length)`

### `eero_network_scan_conflicting_ssid`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Whether the network scan detected a conflicting SSID nearby (1=yes, 0=no).

- **Labels:** `network_id`
- **Unit:** none (1 = yes, 0 = no)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_network_scan().data.conflicting_ssid`

### `eero_speed_tests_total`
<span class="api-tag api-tag--gauge">gauge</span> <span class="api-tag api-tag--verified">verified</span>

Number of speed test history records returned within the requested window.

- **Labels:** `network_id`
- **Unit:** none (a count)
- **Tier:** `unverified` (toggled by `--include-unverified` (default off))
- **Source:** `get_speed_tests(limit=...).data (list length)`

## API request status values

`eero_exporter_api_requests_total{endpoint,status}` uses a closed `status` vocabulary. The adapter derives the value from the exception class it raised, never from message text and never from the raw API `error_code`. To count failures, sum `status!="success"`. The three expected states (`premium_required`, `feature_unavailable`, and `not_found`) aren't failures.

| `status` | Meaning |
|---|---|
| `access_denied` | HTTP 403: the account role lacks the permission (see `eero_network_permission`). |
| `auth` | HTTP 401 that the SDK couldn't refresh. The exporter aborts the collection cycle, `eero_up` drops to 0, and the SDK deletes the session file. Run `eero-exporter login` again. |
| `error` | A generic API error that no more specific status covers, for example a blocked client version or an unrecognized domain error. |
| `feature_unavailable` | The eero is offline, or the feature doesn't exist on this hardware (for example nightlight on an eero that isn't a Beacon). This is an expected state. |
| `not_found` | HTTP 404: the resource or feature doesn't exist on this network. This is an expected state, not an error (for example `multistaticip` on most networks). |
| `premium_required` | The endpoint needs an eero Plus or Secure subscription. This is an expected state. |
| `rate_limited` | HTTP 429 or `error.rate.limit`. Increase `--interval` or disable optional tiers. |
| `success` | The request completed and the exporter parsed its payload. |
| `transport` | DNS failure, connection error, or timeout. This is transient; the bounded `--get-retries` setting applies. |
| `validation` | The SDK rejected an argument before sending it, or the API returned a 400 form error. This usually means a malformed identifier. Report it as a bug. |

`eero_exporter_scrape_errors_total{error_type}` counts whole-cycle failures. `error_type` is one of `auth`, `api`, `network`, `rate_limit`, or `unknown`, plus `collector`: one family failed on an unexpected payload shape, and the exporter skipped it while the rest of the cycle completed. The exporter logs the traceback at ERROR level. Report it as a bug.

## PromQL examples

```promql
# Is the exporter collecting successfully?
eero_up == 1

# API calls that did not succeed, by endpoint and status (5-minute rate)
sum by (endpoint, status) (rate(eero_exporter_api_requests_total{status!="success"}[5m]))

# Expected non-success states that you can ignore on most networks
eero_exporter_api_requests_total{status=~"premium_required|feature_unavailable|not_found"}

# Requests issued per collection cycle (the API allows about 100 per minute)
eero_exporter_api_requests_last_cycle

# Eeros with a firmware update pending
eero_eero_update_available == 1

# Devices with a weak signal (below -70 dBm)
eero_device_signal_strength_dbm < -70

# Busiest radios in the network (per eero and band)
topk(5, eero_eero_radio_channel_utilization_percent)

# Top 10 devices by download in the current data-usage period
topk(10, eero_device_data_usage_bytes{period="current", direction="download"})

# Premium features that the network is entitled to
eero_network_feature_entitled == 1
```

## Removed in 4.0.0

These 36 metric names no longer exist. Each had no source in the eero API (most never produced a sample) or was renamed. Update the dashboards and alerts that reference them.

| Removed metric | Replacement | Reason |
|---|---|---|
| `eero_account_premium_expiration_timestamp_seconds` | `eero_account_premium_next_renewal_timestamp_seconds` | Renamed: the field is the next billing/renewal date, not an expiry. |
| `eero_backup_active` | none | The backup endpoints were removed from the SDK and never returned data. |
| `eero_backup_connected` | `eero_backup_access_point_connectivity_info` (unverified tier) | The backup endpoints were removed from the SDK and never returned data. |
| `eero_backup_data_used_bytes_total` | `eero_cellular_backup_usage_items_count` (unverified tier) | The backup endpoints were removed from the SDK and never returned data. |
| `eero_backup_enabled` | `eero_network_backup_internet_enabled` | The backup endpoints were removed from the SDK and never returned data. |
| `eero_backup_signal_strength` | none | The backup endpoints were removed from the SDK and never returned data. |
| `eero_data_usage_active_clients` | `eero_network_clients_count` | `get_data_usage` has no `totals` object; the value never populated. |
| `eero_device_adblock_enabled` | `eero_network_ad_block_enabled` | Ad blocking is a network-level setting; no per-device field exists. |
| `eero_device_download_bytes_total` | `eero_device_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_device_prioritized` | none | The API has no `prioritized` field. |
| `eero_device_rx_bandwidth_mhz` | none | No such field on the device resource. |
| `eero_device_signal_strength_avg_dbm` | none | `connectivity.signal_avg` is null on every device. |
| `eero_device_tx_bandwidth_mhz` | none | No such field on the device resource. |
| `eero_device_upload_bytes_total` | `eero_device_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_diagnostics_dns_latency_ms` | none | `get_diagnostics` returns `{status}` only; results need a write-triggered run. |
| `eero_diagnostics_gateway_latency_ms` | none | `get_diagnostics` returns `{status}` only; results need a write-triggered run. |
| `eero_diagnostics_internet_latency_ms` | none | `get_diagnostics` returns `{status}` only; results need a write-triggered run. |
| `eero_diagnostics_last_run_timestamp_seconds` | none | `get_diagnostics` returns `{status}` only; results need a write-triggered run. |
| `eero_eero_backup_connection` | none | No such field on the eero resource. |
| `eero_eero_memory_usage_percent` | none | No such field on the eero resource. |
| `eero_eero_nightlight_ambient_enabled` | none | `ambient_light_enabled` is a pre-v8 key that no longer exists. |
| `eero_eero_rx_bytes_total` | `eero_eero_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_eero_temperature_celsius` | none | No such field on the eero resource. |
| `eero_eero_tx_bytes_total` | `eero_eero_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_ethernet_port_power_saving` | none | Never populated by the 3.x parser and dropped with the Ethernet family rewrite. |
| `eero_exporter_scrape_success` | `eero_up` | Deprecated since 3.x; `eero_up` and `eero_exporter_scrape_errors_total` cover it. |
| `eero_guest_network_access_duration_enabled` | none | The guest network object has only `enabled`, `name` and `password`. |
| `eero_network_auto_update_enabled` | `eero_network_update_available` | No `auto_update` field; the updates object carries `has_update`. |
| `eero_network_download_bytes_total` | `eero_network_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_network_upload_bytes_total` | `eero_network_data_usage_bytes` | Transfer statistics are inaccessible (403/404); use the data-usage family. |
| `eero_security_scans_blocked_total` | `eero_insights_blocked_total` | Never populated; insights cover blocked threats by category. |
| `eero_security_threats_blocked_total` | `eero_insights_blocked_total` | Never populated; insights cover blocked threats by category. |
| `eero_sqm_download_bandwidth_mbps` | `eero_network_sqm_enabled` | SQM is a single boolean in the API. |
| `eero_sqm_upload_bandwidth_mbps` | `eero_network_sqm_enabled` | SQM is a single boolean in the API. |
| `eero_thread_border_router` | `eero_network_thread_enabled` | `get_thread` carries no border-router field. |
| `eero_thread_device_count` | `eero_network_thread_enabled` | `get_thread` carries no device count (mostly key material). |

This release also removed the `original_speed` and `derated_reason` fields of `eero_ethernet_port_info` (they were always null), the `endpoint` values `backup`, `backup_status`, `premium`, and `sqm` on `eero_exporter_api_requests_total` (the network envelope now covers those reads), and the catch-all meaning of `status="error"` (see the status table above).
