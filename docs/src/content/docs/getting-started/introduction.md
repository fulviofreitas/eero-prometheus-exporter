---
title: Introduction
description: What eero-prometheus-exporter collects, how its background collection loop and read-only design work, what it's built on, and what you need to run it.
---

eero-prometheus-exporter reads your eero mesh Wi-Fi network from the eero cloud API and serves the result as Prometheus metrics. You run one process, `eero-exporter serve`, next to your Prometheus server. Prometheus scrapes it on port `10052`, and you chart and alert on the data in Grafana or any other Prometheus client.

The exporter is unofficial. eero doesn't document the cloud API, and the API can change without notice.

## What it exports

The exporter declares **206 metrics** in 30 _families_. A family is a group of metrics that come from the same API resource, such as the network, the eeros, or the client devices. The main areas are:

- **Network:** status, ISP and internet health, the last speed test, DNS, DHCP, and WAN modes, feature flags, and the capability flags that the network reports.
- **eeros and radios:** status, uptime, model and firmware, connected clients, Ethernet ports, and channel, width, and transmit power per band.
- **Client devices:** connection state, signal strength, PHY rates, and data usage per device, eero, and profile.
- **Subscriptions:** eero Plus and eero Secure entitlements, insights, and DNS policies.
- **Self-observability:** `eero_up`, the duration and timestamp of each collection cycle, and `eero_exporter_api_requests_total`, which counts every API request by endpoint and outcome.

Every metric in the [metrics reference](/reference/metrics/) lists its type, labels, the API path it reads, and an _evidence level_ that says how well that path is verified.

### Collection tiers

Families are grouped into _tiers_ so that you can trade API requests and series count against coverage:

- `core`, `extended`, and `rf` are on by default. Together they cost about 29 GET requests per collection cycle for one network.
- `per_profile`, `per_device`, `per_eero`, and `unverified` are off by default. Turning on every tier raises the cost to about 66 GET requests per cycle on the reference network.

For the cost of each tier and the flag that turns it on, see [Collection tiers](/reference/metrics/#collection-tiers).

## How it works

- **A background collection loop.** When you start `serve`, the exporter runs one _collection cycle_ right away and then one every `--interval` seconds (60 by default). Each cycle signs in with the saved session, reads the API, and updates the metrics in memory. The next cycle starts `--interval` seconds after the previous one finishes, so cycles never overlap.
- **Cached scrapes.** A Prometheus scrape returns the values from the last completed cycle and never calls the eero API. Scraping more often than `--interval` returns the same values. Only collection cycles count against the API rate limit.
- **One network envelope per cycle.** The exporter reads each network once per cycle with a single request and takes dozens of settings (DNS, DHCP, updates, health, speed test, capabilities, guest network, and premium status) from that one response.
- **Read-only by default.** Every data request is a GET, so the exporter can't change your network. The only POST requests it sends are for sign-in: `login` and `verify`, and the session refresh that the SDK performs on its own. One opt-in flag, `--wan-burst`, adds a single POST per network per cycle to sample live WAN throughput. It changes no setting and is off by default. For how the test suite enforces this, see [Security](/configure/security/#read-only-guarantee).

:::note[API rate limit]
eero doesn't publish the API rate limit; it's roughly 100 requests per minute per account. The default settings use about 29 requests per 60-second cycle. Before you turn on optional tiers or lower `--interval`, read [Collection tiers](/reference/metrics/#collection-tiers).
:::

## What it's built on

The exporter uses the [eero-api](https://eero-api-docs.pages.dev/) Python SDK for sign-in, session storage, and every API request. The SDK returns raw JSON responses, and the exporter parses every field defensively, so an unexpected or missing field costs one metric, not the whole cycle.

The HTTP server, the `/health` and `/ready` endpoints, and the optional `/auth` sign-in page are part of the exporter itself. See [HTTP endpoints](/reference/endpoints/).

## Requirements

- Python 3.12 or later, or a container runtime for the Docker image.
- An eero account that owns or administers at least one network, and access to the email inbox or phone that receives its verification codes.
- Network access from the exporter to the eero cloud API over HTTPS, and from your Prometheus server to the exporter on port `10052`.

## Next steps

- [Installation](/getting-started/installation/): install from PyPI, from source, or as a container.
- [Quick start](/getting-started/quick-start/): sign in and see your first metrics.
- [Configuration](/configure/configuration/): tiers, option precedence, and the YAML file.
- [Security](/configure/security/): what the exporter stores, sends, and exports.
