---
title: Scrape with Prometheus
description: Configure Prometheus to scrape the eero exporter, choose a scrape interval and timeout, and keep the combined load on the eero API under its approximate rate limit.
---

The exporter serves metrics on port `10052` at `/metrics`. To collect them, add one scrape job to your Prometheus configuration. The repository ships a ready-to-use job; two variants cover other deployments. Scrape settings don't change the load that the exporter puts on the eero API.

## How scraping works

The exporter collects data from the eero API in a background loop that runs every `--interval` seconds (60 by default). It stores the results in memory. A scrape of `/metrics` reads that cache and returns in milliseconds, and it never calls the eero API.

This design has two consequences:

- The load on the eero API depends on `--interval` and on the [tiers](/reference/metrics/#collection-tiers) you enable. It doesn't depend on `scrape_interval`, and adding Prometheus servers or scraping more often doesn't add API requests.
- Scraping more often than `--interval` returns the same values again. It adds samples to your storage and no new information.

## Add the scrape job

The repository's `prometheus.yml` is the reference configuration for the [Docker Compose setup](/configure/docker/). It scrapes the exporter by its Compose service name.

```yaml title="prometheus.yml"
# Prometheus configuration for eero-exporter
global:
  scrape_interval: 60s
  evaluation_interval: 60s

scrape_configs:
  - job_name: "eero"
    static_configs:
      - targets: ["eero-exporter:10052"]
    scrape_interval: 60s
    scrape_timeout: 30s
    metrics_path: /metrics
```

The job name `eero` is the value that the [alerting rules](/guides/alerting/) and the `up{job="eero"}` expression expect. If you rename the job, update those expressions.

Choose the target that matches where the exporter runs:

- If Prometheus and the exporter share a Docker Compose project, use the service name, `eero-exporter:10052`, as in the file above. Compose resolves the name on the project network.
- If the exporter runs on the same host as Prometheus and publishes the port, use `localhost:10052`.
- If the exporter runs on another host, use that host name, for example `exporter.example.com:10052`.

To scrape an exporter on another host, replace the `scrape_configs` section with this job:

```yaml title="prometheus.yml (remote exporter)"
scrape_configs:
  - job_name: "eero"
    static_configs:
      - targets: ["exporter.example.com:10052"]
    scrape_interval: 60s
    scrape_timeout: 30s
    metrics_path: /metrics
```

To keep the target address out of the job definition, put it in a file that Prometheus watches. See the [`file_sd_config` reference](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#file_sd_config) for the format.

After you edit the file, reload Prometheus. The repository's Compose file starts Prometheus with `--web.enable-lifecycle`, so this command works there:

```bash
curl -X POST http://localhost:9090/-/reload
```

To confirm that the scrape works, open **Status > Targets** in the Prometheus UI and check that the `eero` target is `UP`. You can also run `eero_up` in the expression browser; the value is `1` when the last collection cycle succeeded.

## Choose a scrape interval and timeout

Set `scrape_interval` equal to the exporter's `--interval`. With the default of 60 seconds, a 60-second `scrape_interval` gives you one new sample for each collection cycle.

- If you raise `--interval`, for example to 120 seconds, raise `scrape_interval` to match. A shorter scrape interval returns repeated values, and a value that stays flat for long stretches can make rate-based panels misleading.
- If you set `scrape_interval` longer than `--interval`, you lose cycles that Prometheus never sees.

The `scrape_timeout` value rarely matters because a scrape reads from memory. Keep it less than or equal to `scrape_interval`, which Prometheus requires. The repository's file uses 30 seconds. Most deployments can use the Prometheus default of 10 seconds.

The metric `eero_exporter_collection_interval_seconds` reports the interval that the running exporter uses. It's useful for checking that the exporter and the scrape job agree.

:::caution[Watch the eero API request budget]
The eero API enforces an approximate, unpublished limit of roughly 100 requests per minute. The exporter sends its requests in one burst per collection cycle, and it makes the same requests whether or not Prometheus scrapes it.

The [tiers table](/reference/metrics/#collection-tiers) gives the cost on the reference network (4 eeros, 137 devices, 10 profiles): **29 GETs per network per cycle** with the defaults, and **66 GETs per network per cycle** with every tier on. At the default 60-second interval, one network with the defaults uses about 29 requests per minute. One network with every tier on uses about 66. Each additional network multiplies the cost, so two networks with every tier on can exceed the limit. The `per_profile` and `per_eero` tiers also grow with the number of profiles and eeros.

To watch the load, graph these metrics:

- `eero_exporter_api_requests_last_cycle`: the number of read calls in the last collection cycle, summed over all networks. This counts calls that the collector makes, not HTTP requests.
- `eero_exporter_api_requests_total{status="rate_limited"}`: a counter that increases each time the eero API rejects a request.

If `rate_limited` increases, raise `--interval` or turn off optional tiers. The [alerting guide](/guides/alerting/) includes an alert for each condition.
:::

## Scrape on Kubernetes

If you run the Prometheus Operator, a `ServiceMonitor` selects a Kubernetes Service and scrapes its named port. This example assumes that your exporter Service has the label `app: eero-exporter` and a port named `metrics` that targets `10052`. Adjust the label and namespace to match your deployment.

```yaml title="servicemonitor.yaml"
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: eero-exporter
spec:
  selector:
    matchLabels:
      app: eero-exporter
  endpoints:
    - port: metrics
      path: /metrics
      interval: 60s
      scrapeTimeout: 30s
```

The operator names the job after the Service by default. If you use the [alerting rules](/guides/alerting/) from this site, either name the Service `eero` or replace `job="eero"` in the rules with the job name that your Prometheus uses.

Run a single exporter replica per eero account. Two replicas each make the full set of API requests and count against the same rate limit.

:::danger[Don't expose /metrics to the internet]
The `/metrics` endpoint has no authentication. Its labels include device names, device MAC addresses, and eero names, and the info metrics add more detail such as device IP addresses. Anyone who can reach the port can read that inventory.

Keep the exporter on a private network, or put an authenticating reverse proxy in front of it. For the full list of protections, see [Security](/configure/security/).
:::

## Next steps

- [Import the Grafana dashboard](/guides/grafana/) to visualize the metrics.
- [Add alerting and recording rules](/guides/alerting/) for the conditions that matter to you.
- [Reduce cardinality](/guides/cardinality/) if you run a large network or a small Prometheus server.
- Read the Prometheus documentation on [scrape configuration](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config) for every available job setting.
