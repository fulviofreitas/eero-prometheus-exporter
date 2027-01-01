# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).


## [4.11.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.11.0...v4.11.1) (2027-01-01)

### 🐛 Bug Fixes

* **config:** keep valid settings when one in the file is invalid ([#202](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/202)) ([becb0a3](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/becb0a3d05dc8c3284a42a8fad4d4b1eb8db75c9))

### 📚 Documentation

* add dependency sweep summary ([#200](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/200)) ([7f3c366](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/7f3c3661b861b4e99ab918dbdcd2e730e3ff6f74))

## [4.11.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.10.1...v4.11.0) (2026-12-31)

### ✨ Features

* **deps:** update eero-api to 8.5.6 ([#195](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/195)) ([f308e24](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f308e243f599c02bb4576fa4eaeea01c31602a28))

## [4.10.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.10.0...v4.10.1) (2026-12-31)

### 🐛 Bug Fixes

* reject non-positive or non-integer collection_interval ([#196](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/196)) ([f72f2ef](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f72f2ef37a28a1e87b465dbefd4cb65e195a7c2b))

### 📚 Documentation

* add documentation site and retire the wiki ([33c651f](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/33c651f34a9fabaac806242a6be8e6deefe4cde3))

## [4.10.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.9.0...v4.10.0) (2026-12-04)

### ✨ Features

* premium gating (--no-premium, per-product flags, entitlement gate, backoff) ([#177](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/177)) ([fc51a49](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/fc51a49209160d530866164e0f144ebc79307f1b))

## [4.9.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.8.0...v4.9.0) (2026-12-03)

### ✨ Features

* adopt eero-api 8.5.2 (admin networks opt-in, DNS-policy gauges) ([#175](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/175)) ([0074c20](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/0074c20eaa0fe5cdcdd2c5c24435b567a001a089))

## [4.8.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.7.0...v4.8.0) (2026-10-20)

### ✨ Features

* **collector:** optional WAN throughput gauges via burst reporter ([#157](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/157)) ([da23f88](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/da23f8863e1e40bbf6794b8bd500b6cdfef1e40a)), closes [#154](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/154)

## [4.7.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.6.0...v4.7.0) (2026-10-20)

### ✨ Features

* **deps:** update eero-api to 8.4.1 ([#156](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/156)) ([9c9886e](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9c9886e85eba31a09fc77f84da1e3544ca86e7aa))

## [4.6.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.5.0...v4.6.0) (2026-10-19)

### ✨ Features

* **deps:** update eero-api to 8.4.0 ([#153](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/153)) ([0ebe549](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/0ebe549dc67c57aa6197ddb7e8de3217822da53b))

## [4.5.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.4.0...v4.5.0) (2026-10-12)

### ✨ Features

* **deps:** update eero-api to 8.3.0 ([#147](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/147)) ([9ed7a23](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9ed7a23973d178ef6e618fd2117e99caf22e250f))

## [4.4.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.3.0...v4.4.0) (2026-10-11)

### ✨ Features

* **deps:** update eero-api to 8.2.0 ([#144](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/144)) ([a625acf](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a625acfd197ad4d6206c9e63280f4f72628419ac))

## [4.3.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.2.0...v4.3.0) (2026-10-07)

### ✨ Features

* **deps:** update eero-api to 8.0.6 and fix the collection abort from [#139](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/139) ([#141](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/141)) ([e2d1e27](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/e2d1e270fdcd387947b201413721c667f90e4921)), closes [#140](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/140)

## [4.2.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.1.1...v4.2.0) (2026-09-24)

### ✨ Features

* Codacy remediation, CI hardening and eero-api 8.0.4 ([#138](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/138)) ([f781126](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f781126ac6fc83e82f8e3375f6fb23deff1ca882))

## [4.1.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.1.0...v4.1.1) (2026-09-24)

### 🐛 Bug Fixes

* **renovate:** split rangeStrategy out of update-type-scoped eero-api rules ([a189f42](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a189f42aad432389ceffa2a3ffe11914c284efe0)), closes [#130](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/130)

## [4.1.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.0.1...v4.1.0) (2026-09-24)

### ✨ Features

* **grafana:** graph-first dashboard redesign with consistent grid ([#134](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/134)) ([4cfbb70](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/4cfbb708b58b6821c687633493772fc38b385ece))

## [4.0.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v4.0.0...v4.0.1) (2026-09-23)

### 🐛 Bug Fixes

* **collector:** prune stale per-item metric series after each cycle ([#133](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/133)) ([98c26f7](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/98c26f76cfc45629b2f9f6c133b29121d6eebc1a))

## [4.0.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.19.2...v4.0.0) (2026-09-22)

### ⚠ BREAKING CHANGES

* requires eero-api >=8.0.2,<9.

- 36 metrics are removed because nothing in the API backs them; most never produced a
  sample. The full table with replacements is in wiki/Metrics.md under "Removed in
  4.0.0". It covers every eero_backup_*, every eero_diagnostics_*, the eero/device
  gauges with no source (memory, temperature, prioritized, signal_strength_avg, rx/tx
  bandwidth, adblock), the SQM bandwidth pair, the never-set *_bytes_total counters,
  eero_thread_device_count/border_router, eero_exporter_scrape_success and
  eero_data_usage_active_clients. eero_account_premium_expiration_timestamp_seconds is
  renamed eero_account_premium_next_renewal_timestamp_seconds.
- eero_exporter_api_requests_total{status} is now a closed enum: success, error, auth,
  not_found, access_denied, premium_required, feature_unavailable, rate_limited,
  validation, transport. premium_required, feature_unavailable and not_found are
  expected states, so alerts on status="error" must become
  status!~"success|premium_required|feature_unavailable|not_found".
- The session file is rewritten to credential schema 2 on first use and 3.x cannot read
  it back. Back it up before upgrading, keep the session directory writable, and restore
  that backup before rolling back to 3.19.2.
- public_ip is no longer exported unless --expose-public-ip is set.
- include_diagnostics and --include-diagnostics are removed; --data-usage is renamed
  --include-data-usage. --config remains an alias of --config-file.
- The HTTP server no longer answers HEAD; it returns 501. Only GET on /metrics, /health,
  /healthz, /ready, /readyz, / and /auth, plus POST on /auth/*, exist. Health checks
  already use GET /ready; repoint any probe that used HEAD.
- For users of eero_exporter.eero_adapter as a library: EeroAuthError is no longer an
  EeroAPIError subclass, get_backup_network/get_backup_status/is_using_backup are gone,
  and the client constructor no longer accepts session_id/user_token/timeout.
- Docker images are built from uv.lock and latest moves only on a published release. The
  compose file mounts the config directory read-write.

### ✨ Features

* revamp exporter for eero-api 8.0.2 ([903d53d](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/903d53d588d0307d518fc88a0b4d00d603c75618))

## [3.19.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.19.1...v3.19.2) (2026-09-21)

### 🐛 Bug Fixes

* **deps:** cap eero-api below v7 to prevent breaking auto-upgrade ([#128](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/128)) ([2f592f0](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/2f592f0ebba8695bca9455baa1a2446ea099b7d6))

## [3.19.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.19.0...v3.19.1) (2026-09-03)

### 🐛 Bug Fixes

* **cli:** resolve network status from detail endpoint ([#123](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/123)) ([94e1ef6](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/94e1ef6af73ab91ba07ecaec7acc7947699ae37c))

## [3.19.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.9...v3.19.0) (2026-09-02)

### ✨ Features

* **deps:** update eero-api to 6.2.0 ([#121](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/121)) ([2677369](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/2677369033e1865b5d8c864a0362965ab8b9321a))

## [3.18.9](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.8...v3.18.9) (2026-08-06)

### 🐛 Bug Fixes

* **deps:** bump cryptography from 48.0.1 to 50.0.0 ([#119](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/119)) ([f185ae9](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f185ae9ff070d740c9185718be401fe95d3ed95e))

## [3.18.8](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.7...v3.18.8) (2026-08-05)

### 🐛 Bug Fixes

* **deps:** bump aiohttp from 3.14.1 to 3.14.3 ([#118](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/118)) ([16e8216](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/16e821601378a8f29dbcc098b211e7edc55dc5ff))

## [3.18.7](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.6...v3.18.7) (2026-07-23)

### ♻️ Refactoring

* **ci:** migrate issue-triage and draft-fix to workflow-arsenal reusables ([0946ba0](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/0946ba0ce1ef280338723aa780c87983725b25f8))

## [3.18.6](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.5...v3.18.6) (2026-07-22)

### 🐛 Bug Fixes

* **collector:** migrate off removed activity endpoints, fix insights (closes [#112](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/112)) ([#114](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/114)) ([bf4945c](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bf4945ca498669c585c90f612ab9e168aed4b731))

## [3.18.5](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.4...v3.18.5) (2026-07-21)

### 🐛 Bug Fixes

* **ci:** suppress '[aw] No-Op Runs' tracker issue ([15498ba](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/15498ba72160edf7f61eab43e25f4231322c87b9))

## [3.18.4](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.3...v3.18.4) (2026-07-21)

### 🐛 Bug Fixes

* **ci:** update triage to gpt-4o-mini + gh-aw v0.80.9 + App token for try-fix chain ([2130034](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/213003428d6432a30fac56d95a4b41ab36a9ff62))

## [3.18.3](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.2...v3.18.3) (2026-06-22)

### 🐛 Bug Fixes

* **deps:** bump cryptography from 46.0.7 to 48.0.1 ([6d80ace](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/6d80aced79d70227df5fcc135135a823a09adbae))

## [3.18.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.1...v3.18.2) (2026-06-22)

### 🐛 Bug Fixes

* **deps:** bump aiohttp from 3.13.5 to 3.14.1 ([ab06281](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/ab06281999d3cd9b2ea5773a07fd2a898959d415))

## [3.18.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.18.0...v3.18.1) (2026-06-22)

### 🐛 Bug Fixes

* **deps:** bump idna from 3.11 to 3.15 ([4525528](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/45255288fdf745aab2696a83d1111e85743779eb))

## [3.18.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.17.0...v3.18.0) (2026-06-12)

### ✨ Features

* **deps:** update eero-api to 5.0.0 ([dfe6b85](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/dfe6b85be68335a18a8f18921c0e38d8276f70ff))

## [3.17.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.16.2...v3.17.0) (2026-06-08)

### ✨ Features

* **deps:** pin eero-api ~=4.6.0 + bump strategy in renovate ([1e52e3a](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1e52e3a58e6969056a935a0e22d38300ce238941))

## [3.16.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.16.1...v3.16.2) (2026-05-21)

### 🐛 Bug Fixes

* coerce numeric fields from dict shapes in collector ([#61](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/61)) ([#62](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/62)) ([bba454e](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bba454ea8aa0fde539a693d3530375e3139e941d))

## [3.16.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.16.0...v3.16.1) (2026-05-19)

### 🐛 Bug Fixes

* sync __version__ in __init__.py during semantic-release ([53418ed](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/53418edf0b79864a5be0c9053b9fefd7ddb55b02))

## [3.16.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.15.0...v3.16.0) (2026-05-19)

### ✨ Features

* **dashboard:** add Data Usage row to the Grafana dashboard ([bc84118](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bc84118d9403ca7516d299492048de57095df7a6))

## [3.15.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.14.0...v3.15.0) (2026-05-18)

### ✨ Features

* add network, device, and eero data usage metrics ([ba88632](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/ba88632a330ba719258904c3cacfe0a143f2d138))

## [3.14.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.13.1...v3.14.0) (2026-05-11)

### ✨ Features

* **deps:** update eero-api to 4.1.2 ([e7f6d43](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/e7f6d43ddace2cbee300638609bf9db6c450d8c2))

## [3.13.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.13.0...v3.13.1) (2026-04-21)

### 🐛 Bug Fixes

* **deps:** replace deprecated app-id with client-id in create-github-app-token ([500e4bc](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/500e4bc10a79e9e68ce1e5010763bcdbd53dc689))

## [3.13.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.12.1...v3.13.0) (2026-04-11)

### ✨ Features

* **deps:** update eero-api to 4.0.4 ([a00c6ee](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a00c6eee5ef3131512cb9838f11245a4542c21e2))

### 🐛 Bug Fixes

* **deps:** loosen eero-api pin from exact to compatible range ([5131589](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/5131589183b58c702ac2d36bdf09cbc614151e90))

## [3.12.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.12.0...v3.12.1) (2026-04-10)

### 🐛 Bug Fixes

* remove deprecated matchPackageNames and invalid matchDepTypes from renovate config ([413e5d3](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/413e5d35cb1a5e836f1f452b91a340ee5bb7538d))

## [3.12.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.11.4...v3.12.0) (2026-04-10)

### ✨ Features

* **deps:** update eero-api to 4.0.3 ([0f072d9](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/0f072d91e1d2516f7d4df27f908b02e903892b0a))

## [3.11.4](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.11.3...v3.11.4) (2026-04-10)

### 🐛 Bug Fixes

* **deps:** bump cryptography from 46.0.6 to 46.0.7 ([bf769e8](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bf769e874b045276758f8cc2a8b570ac39ac1fd3))

## [3.11.3](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.11.2...v3.11.3) (2026-04-10)

### 🐛 Bug Fixes

* **ci:** use GitHub App token for semantic-release ([d9442e6](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d9442e6913961e2364552b5b8b9ee32b32d32f33))

## [3.11.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.11.1...v3.11.2) (2026-04-02)

### 🐛 Bug Fixes

* **deps:** consolidate all dependency updates ([#34](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/34), [#35](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/35), [#36](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/36), [#37](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/37), [#38](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/38), [#39](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/39), [#40](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/40)) ([08301c9](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/08301c918f7e01268ad43a271688de95518c4b9c))

## [3.11.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.11.0...v3.11.1) (2026-02-27)

### 🐛 Bug Fixes

* improve network ID extraction to use direct id field with URL fallback ([5d07eb4](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/5d07eb459adde6659372a5f71923161e90d38715)), closes [#33](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/33) [#32](https://github.com/fulviofreitas/eero-prometheus-exporter/issues/32)
* wrap long warning line to satisfy black/ruff line-length limit ([764d8d8](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/764d8d843be2217608fe9193ceaaf9c199ead3be))

## [3.11.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.10.0...v3.11.0) (2026-01-26)

### ✨ Features

* **deps:** update eero-api to 4.0.1 ([af2df7f](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/af2df7f919993be44d133ec0ca94235bd8d54f82))

### 📚 Documentation

* **wiki:** update setup script to auto-download dashboard ([0897351](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/089735114a7506471bad2744461bd7ff2529c63a))

## [3.10.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.9.0...v3.10.0) (2026-01-26)

### ✨ Features

* **dashboard:** reorganize Grafana dashboard and add screenshot ([44b8ce6](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/44b8ce69cc691c8dab5aa8541ac78d6e2e3a242f))

### 📚 Documentation

* add Grafana dashboard import instructions to wiki ([1d45555](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1d45555d540cd4823656c15d0a17325b5acd0da5))
* **wiki:** improve Docker deployment section title and formatting ([ab4b49d](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/ab4b49d15c8b93c14894845657f4fe340acf01be))

## [3.9.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.8.0...v3.9.0) (2026-01-24)

### ✨ Features

* **grafana:** update exporter health panels for new metrics ([89c1cd1](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/89c1cd13229b9e25005b54601fa4bbbf1d68a7fe))

### 📚 Documentation

* **metrics:** add missing metrics and availability notes ([a8b15cf](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a8b15cfdb19498316d0b178da5fb66c74117a7a5))

## [3.8.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.7.0...v3.8.0) (2026-01-24)

### ✨ Features

* **metrics:** add collection timestamp metrics for cache monitoring ([9dd18eb](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9dd18ebd7cbe73d125df2b8f6538595ef421c18f))
* **metrics:** add standard eero_up metric for failed scrape signaling ([1287aab](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1287aab6131207eac14e8c87e006042a233c0411))
* **port:** change default port from 9118 to 10052 ([57f5ded](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/57f5ded214bc0b87d7b182e839bd31ce5be2d179))
* **server:** enhance landing page with version and status info ([b978a42](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/b978a427a7e087cf4483b0fc11dda43bb2e77b76))

### 📚 Documentation

* **config:** add cardinality considerations and tuning guidance ([31b13b3](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/31b13b3ce4f03120623ee6562c93779a37883f2e))
* **metrics:** add source context to HELP strings ([438cd11](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/438cd1125b26bd358145e89a53becf5bbcafe3c3))
* **metrics:** enhance HELP strings with unit clarifications ([bb98a8b](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bb98a8bd45221921c7b470a707da4ebf5095e260))
* **wiki:** add Prometheus compliance documentation ([7c9c420](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/7c9c42061d78840cfea3452d2224e8d6fc6e45d7))

## [3.7.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.6.0...v3.7.0) (2026-01-23)

### ✨ Features

* **grafana:** add visualization panels for new metrics ([c180233](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/c180233f257e0a7bf032519bd14e30520528a130))

## [3.6.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.5.0...v3.6.0) (2026-01-23)

### ✨ Features

* add 28 new metrics across 8 categories ([fb77e76](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/fb77e76c659612d6144dda22ef61a1c083d95ff4))

### 🐛 Bug Fixes

* **adapter:** use existing eero-api methods for premium and backup status ([cbd5189](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/cbd5189a3ebdedd9f5b290d83b2a3e00f2deb6c6))

## [3.5.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.4.0...v3.5.0) (2026-01-23)

### ✨ Features

* **deps:** update eero-api to 4.0.0 ([e3e527d](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/e3e527dc85cae4793c02055f095b185a82b7ddb6))

## [3.4.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.3.0...v3.4.0) (2026-01-23)

### ✨ Features

* **deps:** update eero-api to 3.0.1 ([d2f3fae](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d2f3fae6f21dd49613a4121a9f524b8d887045ed))

## [3.3.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.2.0...v3.3.0) (2026-01-23)

### ✨ Features

* **deps:** update eero-api to 3.0.0 ([f03347d](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f03347d10fb411ffec51669a19a4f49139292702))

## [3.2.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.1.1...v3.2.0) (2026-01-23)

### ✨ Features

* **deps:** update eero-api to 2.1.3 ([c9cc778](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/c9cc778e9dc37bb0f39ab1e012d377f1c7307178))

## [3.1.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.1.0...v3.1.1) (2026-01-23)

### 🐛 Bug Fixes

* **renovate:** migrate from deprecated prTitle to commitMessage ([5fc06aa](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/5fc06aabc6342b95c163fbf0321d58457992658c))

## [3.1.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.0.1...v3.1.0) (2026-01-23)

### ✨ Features

* **deps:** update eero-api to 2.1.1 ([c12b7a7](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/c12b7a7ec3ca33ad39e2977f87c38125f0544121))

### 🐛 Bug Fixes

* **renovate:** move eero-api rule to end for precedence ([8b5e6d0](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/8b5e6d0981735f9c196131accc002b485b8c078e))

## [3.0.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v3.0.0...v3.0.1) (2026-01-23)

### 🐛 Bug Fixes

* **renovate:** disable automerge for eero-api, require review ([3a262cd](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/3a262cdee84bc1cefeaf85bb0293807266f643a5))

## [3.0.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.5.0...v3.0.0) (2026-01-23)

### ⚠ BREAKING CHANGES

* migrate to eero-api v2.0.0 raw response architecture

### ✨ Features

* **ci:** standardize workflows with reusable actions from eero-api ([1c37c64](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1c37c6429027d76351392071e031219fa267cca2))
* migrate to eero-api v2.0.0 raw response architecture ([9df8294](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9df8294c24d9312b3c48082d9b0ed705652e0102))
* **renovate:** treat eero-api as feature release for minor version bumps ([a2b8e52](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a2b8e522bf4d8994b9db0e543e744d9825c55002))

### 🐛 Bug Fixes

* **renovate:** ensure consistent config matching all Python managers ([a17f403](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a17f403596d093fbeff705e5355046f4b16a4fad))
* **renovate:** restore critical and needs-review labels for eero packages ([ae9ca82](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/ae9ca82dd8bc206e69620da8f5fbc6c450255f52))

## [2.5.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.4.2...v2.5.0) (2026-01-22)

### ✨ Features

* **ci:** add notification to eero-ui on release ([d320b92](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d320b921e0defd67136af245f0088701564aaf79))

## [2.4.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.4.1...v2.4.2) (2026-01-22)

### 🐛 Bug Fixes

* **ci:** simplify metrics workflow for reliability ([f9ac59b](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f9ac59bdd24f90c6154b218fb4493827b87e2ed9))
* **ci:** use conventional commit message for metrics ([8eec1b6](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/8eec1b6022523b39b1ef3f598ccfb8568774b86e))

## [2.4.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.4.0...v2.4.1) (2026-01-22)

### 🐛 Bug Fixes

* **ci:** use GitHub App token for metrics workflow ([1508fff](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1508ffffecc48b5cd34c01735fbe1ef1f68906ff))

## [2.4.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.3.1...v2.4.0) (2026-01-22)

### ✨ Features

* **ci:** add repository metrics workflow ([515d32e](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/515d32ef95a94c55fb8e48c896b22569ba4388e1))

## [2.3.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.3.0...v2.3.1) (2026-01-22)

### 🐛 Bug Fixes

* pass session_file to collector and fix speedtest field name ([01c4d54](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/01c4d5489403b5178c86bbff80707df12555eebd))

## [2.3.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.2.3...v2.3.0) (2026-01-21)

### ✨ Features

* **ci:** add PyPI publishing to release workflow ([6ff1f2c](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/6ff1f2cb2131632dc80cdf1a8243a380b47682af))

### 🐛 Bug Fixes

* **deps:** pin eero-api to exact version ([b773b54](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/b773b54072e24ca7c65a4418da5fb96bc0fd82dd))

## [2.2.3](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.2.2...v2.2.3) (2026-01-20)

### 🐛 Bug Fixes

* **ci:** add prTitle config for squash merge commitlint compliance ([f148e73](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f148e7336efa3cd7935b4caf5fe1235f9d2d38ac))

## [2.2.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.2.1...v2.2.2) (2026-01-20)

### 🐛 Bug Fixes

* **ci:** prevent commitlint body-max-line-length failures on Renovate PRs ([583e451](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/583e451aff7ef72741262b65012c051309816eba))

## [2.2.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.2.0...v2.2.1) (2026-01-20)

### 🐛 Bug Fixes

* **adapter:** convert upstream exceptions to local ones ([d0637bb](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d0637bb76bac2b0f23da2b1951140febe6979876))

## [2.2.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.1.4...v2.2.0) (2026-01-19)

### ✨ Features

* trigger minor release ([1333ae5](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/1333ae5906d3a0daf99a07afb04ca13255a8d870))

## [2.1.4](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.1.3...v2.1.4) (2026-01-19)

### 🐛 Bug Fixes

* **ci:** remove invalid workflows permission from auto-merge ([5154bc8](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/5154bc814921b0a207e7ec24a8ba7502fe6d96dc))

## [2.1.3](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.1.2...v2.1.3) (2026-01-18)

### 🐛 Bug Fixes

* **ci:** use GitHub App for auto-merge to support workflow file changes ([bf1fe85](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/bf1fe851de6e7729e93f16b41693dcd180973887))

## [2.1.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.1.1...v2.1.2) (2026-01-18)

### 🐛 Bug Fixes

* **ci:** fix Renovate config validation errors ([a4fdc24](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a4fdc240ab70b6b9486bbe3e4c4e1959e3fecfb8))

## [2.1.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.1.0...v2.1.1) (2026-01-18)

### 🐛 Bug Fixes

* **ci:** use head_ref for PR concurrency grouping ([7752ed5](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/7752ed53b373a1e30426da49c3fa6ecaa2c215f0))

## [2.1.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v2.0.0...v2.1.0) (2026-01-17)

### ✨ Features

* **security:** migrate from Bandit to Semgrep ([7ea08a6](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/7ea08a672ec65184f69319f2c49116a6c59482d2))

## [2.0.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v1.1.2...v2.0.0) (2026-01-17)

### ⚠ BREAKING CHANGES

* Python 3.10 and 3.11 are no longer supported

- Update requires-python to >=3.12
- Update classifiers to 3.12, 3.13, 3.14
- Update mypy python_version to 3.12
- Update ruff target-version to py312
- Update CI test matrix to 3.12, 3.13, 3.14
- Update README badge and requirements

### ✨ Features

* require Python 3.12 minimum ([736e07b](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/736e07bd6b0beadaa463a9d2ef59240f2b0274f8))

### 🐛 Bug Fixes

* **ci:** require ALL jobs to pass for CI Success ([b7a7d07](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/b7a7d07412c44aa36ebf0e603bf18fe569bf0a8a))
* replace asyncio.TimeoutError with built-in TimeoutError ([88ee0f1](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/88ee0f1b923cc3927f62d63619d92e7ae4e3fda2))
* resolve lint, format, and type-check CI failures ([7f1b68a](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/7f1b68afc8c61b1d83c399614d6b0c5edfa3e7aa))
* suppress bandit B104 security warnings for intentional 0.0.0.0 binding ([18504de](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/18504de9b43c3266d357b2fed82186cb63f16a9a))

### ♻️ Refactoring

* update repository_dispatch event type name ([d74fe03](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d74fe0372d2d8886359fd5afc1255df5ad09073f))

## [1.1.2](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v1.1.1...v1.1.2) (2026-01-17)

### 🐛 Bug Fixes

* **ci:** properly report type-check and security job status ([8c7f34c](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/8c7f34cbb2a26a8467345301b1edc1d80495c350))

## [1.1.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v1.1.0...v1.1.1) (2026-01-17)

### 🐛 Bug Fixes

* **ci:** remove dead repository_dispatch code from CI workflow ([f1cb82d](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f1cb82dff31f5f9d770ad3971fca648b798aadb2))

## [1.1.0](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v1.0.1...v1.1.0) (2026-01-17)

### ✨ Features

* **ci:** migrate workflows to use reusable actions from eero-client ([9b19b33](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9b19b33b27bf77305e8e74175334bc037273c9f8))

### 🐛 Bug Fixes

* **ci:** use master branch consistently in all workflows ([0167833](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/016783363160d4286957b0978728bca8d78ee428))
* **ci:** use master branch only in triggers ([f152d71](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/f152d71f788539e49fc0abc78396c1a20b64a6e0))

### ♻️ Refactoring

* **ci:** standardize pipeline chain format ([ab4d473](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/ab4d4737dfc240232ac570e5747c1584b43aaa82))

## [1.0.1](https://github.com/fulviofreitas/eero-prometheus-exporter/compare/v1.0.0...v1.0.1) (2026-01-16)

### 🐛 Bug Fixes

* **release:** prevent sed from modifying tool config versions ([e13afce](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/e13afced29b6b5bce6a91292afc13861a339c579))

## 1.0.0 (2026-01-16)

### ✨ Features

* add comprehensive wireless and hardware metrics ([90a4c0b](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/90a4c0bbe51065bfd65b97670dbf8c368295c0b9))
* **ci:** add Renovate for eero-client dependency tracking ([3196156](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/3196156db828a8793ad700646fdc9dbfdb3f7704))
* **grafana:** add auto-provisioning for datasource and dashboard ([d28f792](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/d28f792766f4cd45ff6894ef717a9c942f367c30))
* **grafana:** improve dashboard panels and fix data issues ([103e77c](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/103e77ccaf5297efc1b13078eb049bfa9d92527b))
* **metrics:** enrich device metrics with additional labels ([cec58a7](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/cec58a7daec6e58a7e6b3fa042e452ddd9ff0d1a))

### 🐛 Bug Fixes

* **ci:** resolve lint errors and handle missing tests ([2c3a6d2](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/2c3a6d2f375fe9be6a831c9d4b0e6fefd94e520f))
* correct eero-client exception names and auth flow ([a9380f5](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/a9380f54517cdf05f30d34caef2dca4ad296940d))
* **grafana:** filter out wired devices (0 dBm) from signal strength graph ([dca7d0b](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/dca7d0b2dcc6e54505b52e4e0063911a7756f09c))
* install git in Docker for eero-client dependency ([72f656a](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/72f656a4b50094105fd20bab40454801417664de))
* properly serialize Pydantic enums to string values ([6631d53](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/6631d537be9edcfcbf90efcd6bdd925af0b4231f))

### ♻️ Refactoring

* use eero-client library as official API client ([c562b8f](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/c562b8f2fc08b6a2deed79405e24312f6f4b95f2))

### 📚 Documentation

* add Docker setup instructions ([2c01e34](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/2c01e34147910c3d31a6e516a78c73d322c32b26))
* clarify eero-client is unofficial API client ([9bb9f9e](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/9bb9f9eed3dc7c5326f255f25ddc69dd98a1de78))
* update documentation with 90+ metrics reference ([6618fe7](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/6618fe73858ad4f328915bbdeb3e4f1619bf6d4d))
* update README and simplify session file usage ([c0c8438](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/c0c8438a15f6e454bfdda765f4a4723f1b4fef77))
* update README for eero-client integration ([4215e11](https://github.com/fulviofreitas/eero-prometheus-exporter/commit/4215e118c955977a9a6431c8a361fc8c771957e2))
