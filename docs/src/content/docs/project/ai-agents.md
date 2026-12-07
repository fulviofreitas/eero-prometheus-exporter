---
title: Use these docs with AI agents
description: Give an AI assistant the eero-prometheus-exporter documentation as plain text through llms.txt and its companion files, and a prompt with the rules that keep generated PromQL, alerts, and configuration correct and safe.
---

Give an AI assistant the exporter's documentation in a form it can read, plus a short set of rules, so that the PromQL, alerts, and configuration it writes use real metric names and don't overload the eero API.

This site publishes the documentation as plain-text files that follow the [llms.txt convention](https://llmstxt.org/). Large language models (LLMs) and the agents built on them read these files more reliably than HTML pages. The files are generated from the same pages that you're reading, so they describe the same release: eero-prometheus-exporter 4.10.0.

## The files

| File | Contents | Use it when |
|---|---|---|
| [`/llms.txt`](/llms.txt) | A short index: what the exporter is, four key rules, and links to the other files. It doesn't contain the pages. | An agent supports llms.txt discovery, or you want it to choose which file to load. |
| [`/llms-full.txt`](/llms-full.txt) | Every page on the site, in full. | The agent has a large context window, or you need complete detail, such as every metric with its labels. |
| [`/llms-small.txt`](/llms-small.txt) | Every page, shortened. | The context window is limited, but the agent needs the whole site. |
| [`/_llms-txt/guides.txt`](/_llms-txt/guides.txt) | The **Guides** set: getting started, configuration, authentication, Docker, security, and the task guides, shortened. | The agent deploys or configures the exporter, or writes Prometheus and Grafana configuration. |
| [`/_llms-txt/reference.txt`](/_llms-txt/reference.txt) | The **Reference** set: every metric, the CLI, and the HTTP endpoints, shortened. | The agent writes PromQL or alerts and needs exact metric names, labels, flags, or status values. |

The full URL of each file starts with `https://eero-exporter-docs.pages.dev`, for example `https://eero-exporter-docs.pages.dev/llms-full.txt`.

### What the shortened files leave out

`llms-small.txt` and the two files under `/_llms-txt/` are shortened in the same way:

- Note and tip asides are removed. Caution and danger asides, including the warnings about the rate limit and about exposing `/metrics`, are kept.
- Collapsible `<details>` sections are removed.
- Whitespace in prose is collapsed. Code blocks are kept unchanged.

In every file, each page starts with its title as a heading and its one-line description. `llms-full.txt` and `llms-small.txt` list the home page and the getting-started pages first, and the project pages, such as this one, last. The Guides set covers the pages under getting started, configure, and guides; the Reference set covers the reference pages. The FAQ, the troubleshooting page, and the project pages appear only in `llms-full.txt` and `llms-small.txt`.

## Choose a file

- **Writing PromQL, recording rules, or alerts:** load `/_llms-txt/reference.txt`. Add `/_llms-txt/guides.txt` for the alerting and cardinality guides.
- **Deploying or configuring the exporter:** load `/_llms-txt/guides.txt`, and add `/_llms-txt/reference.txt` if the agent invents flags or environment variables.
- **Upgrading from 3.x or debugging a problem:** load `llms-full.txt` or `llms-small.txt`. Only these two files contain the release notes, the FAQ, and the troubleshooting page.
- **Not sure:** load `llms-small.txt` if it fits in the agent's context. If it doesn't, load the set that matches the task.

## Give an agent the documentation

1. Choose a file from the table.
2. Give the agent the file. Depending on the tool, do one of the following:
   - Paste the file's URL and ask the agent to read it.
   - Download the file and add it to the project or the conversation as context.
   - Add the URL to the tool's list of documentation sources, if the tool has one.
3. Add the rules in [Prompt snippet](#prompt-snippet) to your prompt or to your project's instructions for the agent.
4. Review the output before you use it. Check every metric and label name against the [metrics reference](/reference/metrics/).

## Prompt snippet

Copy the following rules into your prompt, or into the instructions file that your agent reads for every request:

```text
You are writing PromQL, alerting rules, Grafana panels, or configuration for
eero-prometheus-exporter 4.10.0 (PyPI "eero-prometheus-exporter", command "eero-exporter",
image ghcr.io/fulviofreitas/eero-prometheus-exporter, default port 10052).
Documentation: https://eero-exporter-docs.pages.dev/llms-full.txt

Rules:
1. Use only metric names and label names that appear in the metrics reference
   (https://eero-exporter-docs.pages.dev/reference/metrics/). Never invent or guess one.
   Every metric starts with "eero_". Info metrics are exposed with an "_info" suffix.
2. The "status" label of eero_exporter_api_requests_total is a closed set: success,
   premium_required, feature_unavailable, not_found, access_denied, rate_limited,
   transport, validation, auth, error. premium_required, feature_unavailable, and
   not_found are expected states, not failures. Failure alerts must use
   status!~"success|premium_required|feature_unavailable|not_found".
3. eero_up is 1 when the last collection cycle succeeded and 0 when it failed.
   Alert on eero_up == 0 with a "for" duration of a few collection intervals.
4. Scrapes return cached values; only collection cycles call the eero API. The API
   allows roughly 100 requests per minute per account, and the defaults use about
   29 requests per cycle. Never lower --interval below 60 seconds or turn on the
   per_eero, per_device, per_profile, or unverified tiers without computing the
   requests per minute first.
5. Use only CLI flags, EERO_EXPORTER_* environment variables, and YAML keys from the
   configuration reference. Precedence is CLI flag, then environment variable, then
   YAML file, then default. An unknown YAML key makes the exporter ignore the whole file.
6. /metrics has no authentication and lists devices by name and MAC address. Never
   expose port 10052 to the internet; keep it on a trusted network or behind an
   authenticating reverse proxy. Pass --auth-ui-token through the environment, never argv.
7. Keep the exporter read-only: don't turn on --wan-burst unless the user asks for live
   WAN throughput, and explain that it sends one POST per network per cycle.
8. Use placeholders in examples: you@example.com, +15555550100, YOUR-NETWORK-ID,
   MAC 00:00:5e:00:53:01, IP addresses 192.0.2.x and 2001:db8::, host exporter.example.com.
```

Rules 2 and 4 matter most. An alert on `status="error"` misses most failures, and an alert on every non-success status pages you for features that your network doesn't have. An agent that shortens the interval or turns on every tier can push the account past the rate limit, and then every collection cycle fails.

## Keep the agent on the right version

The files always describe the latest release on this site. If you run an older version, tell the agent which version you use, and ask it to check the [release and migration notes](/project/migration/) for differences. To confirm your installed version, run `eero-exporter version`.

## Related pages

- [Metrics reference](/reference/metrics/): every metric and label that rule 1 refers to.
- [Alerting and recording rules](/guides/alerting/): alert and recording rules to start from.
- [Configuration](/configure/configuration/): every option that rule 5 refers to.
- [Security](/configure/security/#exposing-metrics): why rule 6 matters.
