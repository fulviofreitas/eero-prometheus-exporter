---
title: FAQ
description: Answers to common questions about eero-prometheus-exporter, including whether it changes your network, how often it calls the eero API, why some metrics are missing, eero Plus, multiple networks, IPv6, and the Grafana dashboard.
---

## Does the exporter change anything on my network?

No, not with the default settings. Every data request is a GET. The only POST requests are sign-in and the SDK's session refresh. One opt-in flag, `--wan-burst`, adds a request that asks the cloud to refresh live device usage for a few seconds; it changes no setting and is off by default. The test suite checks that the collector calls only read methods of the SDK. See [Read-only guarantee](/configure/security/#read-only-guarantee).

## How often does it call the eero API?

Once per collection cycle, every `--interval` seconds (60 by default). A cycle with the default tiers makes about 29 requests for one network. Prometheus scrapes never call the API: they return the values of the last cycle. eero doesn't publish its rate limit, which is roughly 100 requests per minute per account, so check the cost of a tier before you turn it on. See [Collection tiers](/configure/configuration/#collection-tiers).

## Should I lower --interval to get fresher data?

Only with care. Each cycle costs the same number of requests, so halving the interval doubles the requests per minute against the account's shared rate limit. Most of the data, such as settings, firmware, and daily usage, changes slowly. If you need more frequent samples, check `eero_exporter_api_requests_last_cycle` and keep the requests per minute well below the limit. Watch `eero_exporter_api_requests_total{status="rate_limited"}` after the change.

## Why is a metric missing from /metrics?

One of these is the cause, in order of likelihood:

1. Its tier or family is off. Families that are off aren't registered, so they don't even have a `# HELP` line. Check the tier of the metric in the [metrics reference](/reference/metrics/).
2. Your network doesn't have the feature. `eero_exporter_api_requests_total` shows `premium_required`, `feature_unavailable`, or `not_found` for that endpoint.
3. The API returned no data for it. Info metrics and per-item metrics appear only when the API returns items, and some fields exist only on some hardware.
4. The metric was removed in 4.0.0. See [Removed in 4.0.0](/reference/metrics/#removed-in-400).

For a step-by-step check, see [A metric or family has no samples](/help/troubleshooting/#a-metric-or-family-has-no-samples).

## Do I need eero Plus or eero Secure?

No. Most metrics come from reads that work without a subscription. Insights, channel utilization, and the DNS policy applications of the `per_profile` tier need one. For insights and channel utilization, the exporter detects the empty entitlement list and skips those reads, or backs off after the API rejects them. To turn them off explicitly, use `--no-premium`. The premium gating doesn't cover the `per_profile` tier, so leave `--include-per-profile` off if you don't have eero Secure. See [Premium features](/configure/configuration/#premium-features).

## What does status="premium_required" mean? Is it an error?

No. `premium_required`, `feature_unavailable`, and `not_found` are expected states: the API has nothing to give for that feature on your network. Exclude them from failure alerts with `status!~"success|premium_required|feature_unavailable|not_found"`. See [API request status values](/reference/metrics/#api-request-status-values).

## Can it monitor more than one network?

Yes. The exporter collects every network that your account owns, one after the other in the same cycle. Every metric that describes a network, an eero, a device, or a profile carries a `network_id` label. Each network adds a full set of requests to the cycle. Networks that you only administer through eero Multi-Admin are skipped unless you set `--include-admin-networks`. See [Networks that you administer but don't own](/configure/authentication/#networks-that-you-administer-but-dont-own).

## Can I run two exporters with the same session?

It works, but it isn't a good idea. Each exporter runs its own collection cycles, so two instances double the requests against the account's shared rate limit. Both also share one session file: if the session ends, the SDK deletes the file for both. To feed more than one Prometheus server, run one exporter and scrape it from each server.

## Does it support IPv6?

The HTTP server listens on IPv4 only. The default `--host 0.0.0.0` covers every IPv4 interface, and an IPv6 address such as `::` doesn't work as `--host`. To scrape over IPv6, put a reverse proxy in front of the exporter. For your network's IPv6 state, see `eero_network_ipv6_enabled` in the [metrics reference](/reference/metrics/#eero_network_ipv6_enabled).

## Why do device series disappear and reappear?

The exporter removes the series of a device, eero, or profile that's no longer in the API's response, for example when a device leaves the network. When a label value changes, such as the eero that a device is connected to or its name, the old series ends and a new one starts. To keep the number of series down, see [Reduce cardinality](/guides/cardinality/).

## Where is the Grafana dashboard?

In the repository at `grafana/eero-dashboard.json`. The Compose `monitoring` profile provisions it automatically. To import it into your own Grafana, see [Import the Grafana dashboard](/guides/grafana/).

## Does it work with an account that signs in with Amazon?

Possibly not directly. eero accounts created through Amazon might not accept the email or phone sign-in. The workaround is to sign in with a second eero account that administers the network. See [Accounts that sign in with Amazon](/configure/authentication/#accounts-that-sign-in-with-amazon).

## Related pages

- [Troubleshooting](/help/troubleshooting/): symptoms, causes, and fixes.
- [Introduction](/getting-started/introduction/): how the exporter works.
- [Configuration](/configure/configuration/): every option.
