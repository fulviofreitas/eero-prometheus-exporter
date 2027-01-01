# Dependency sweep summary

This file records how the issues and pull requests that were open on 2026-12-31 were reviewed,
merged, or closed. It lives outside `src/content/docs/`, so the site doesn't publish it.

- Dates: 2026-12-31 to 2027-01-01 (UTC)
- Releases: 4.10.1 and 4.11.0
- Result: #152 is closed, and every pull request that was open at the start is merged or closed.
  The Renovate dashboard (#8) was out of scope.

## Results

| Item | Change | Result | Commit |
|---|---|---|---|
| #196 | Reject an invalid `collection_interval` | Merged by the owner before the sweep, checked afterward | `f72f2ef` |
| #197 | Docs build in CI, Node.js 26, auto-merge for docs updates | Merged by the owner before the sweep | `585a25a` |
| #183 | Starlight 0.43.4 | Merged by Renovate after review | `6d808f7` |
| #195 | `eero-api` floor raised to 8.5.6 | Merged with owner approval | `f308e24` |
| #198 | PyYAML 6.0.5, Python 3.15 hold removed | Merged with owner approval | `7d4666d` |
| #181 | Astro 7.5.8 | Merged | `47ebf48` |
| #184 | Inter 5.3.2 | Merged | `ec9446f` |
| #194 | Fontsource packages 6.0.2 | Merged with owner approval | `38b9f35` |
| #199 | Docker base image on Python 3.15 | Merged with owner approval, closed #152 | `f9f5faa` |
| #179 | Node.js 26 in `deploy-docs.yml` | Closed by Renovate, because #197 made the same change | None |

Some targets moved during the sweep: #195 from 8.5.5 to 8.5.6, #181 from 7.5.5 to 7.5.8, and #194
from 6.0.1 to 6.0.2. Each new version was reviewed before the merge.

## Evidence

`surgeon-reviewer` gave an independent ship verdict on every pull request merged during the sweep
(#181, #183, #184, #194, #195, #198, and #199). After each rebase, the diff was compared with the
reviewed one.

### #195: `eero-api` 8.5.6

Subagents: `python-pro`, `surgeon-reviewer`.

- All CI jobs passed, including the declared-floor job. Locally, all 1,151 tests passed.
- The first CI failure was a timing problem: the jobs ran about two minutes after 8.5.5 was uploaded,
  before the package index consistently listed it.
- Version 8.5.5 builds its cache keys from the bare network ID. The exporter already passes bare
  IDs and creates a client for each cycle, so its lookups don't change.
- The other SDK changes affect write methods that the exporter never calls.

### #196: `collection_interval` validation

Subagent: `python-pro`, after the merge.

- `0`, `-1`, `1.5`, `"60"`, and `True` raise the documented `ValueError`. `--interval 0` and
  `EERO_EXPORTER_INTERVAL=0` stop the command with exit code 2. `collection_loop` is unchanged.
- The contributor's report is correct: `ruff format --check tests/test_config.py` already failed
  before the change. CI formats with Black, which passes.

### #152, #198, and #199: Python 3.15

Subagents: `docker-expert`, `surgeon-reviewer`.

- PyYAML 6.0.4 and 6.0.5 have cp315 wheels. All 35 runtime packages install from wheels alone on
  Python 3.15 for amd64 and arm64.
- All 1,151 tests passed on Python 3.15.3 (amd64), and the Docker Build Test passed.
- #198 also added a Renovate rule that labels minor and major Python base image updates
  `needs-review` and leaves out `automerge`. Without it, #199 would have been labeled `automerge`.
- Renovate doesn't recreate an update whose pull request was closed, so #199 was requested from the
  dashboard. The `automerge` label was removed from the closed #148.
- Not tested: an arm64 build of the new image, running the image, and a long run.

### #181, #183, #184, and #194: docs site

Subagents: `dependency-manager`, `build-engineer`, `frontend-developer` (#194), `surgeon-reviewer`.

- The CI Docs Build passed on the merged version of each pull request.
- The sweep machine's CPU can't run the native Astro compiler or Pagefind. Local builds used a
  WebAssembly compiler and Pagefind 1.4.0 instead, so the CI build is the deciding check.
- After the #181, #184, and #194 merges, the deploy succeeded and the live pages and search script
  loaded.
- For #194, the font family names and weight ranges are unchanged, and all 18 font files load on the
  live site. Screenshots in the dark theme showed no layout change. The light theme wasn't tested.

## Releases and images

| Version | Trigger | PyPI | Image |
|---|---|---|---|
| 4.10.1 | #196 | Published | `ghcr.io/fulviofreitas/eero-prometheus-exporter:4.10.1` |
| 4.11.0 | #195 | Published | `ghcr.io/fulviofreitas/eero-prometheus-exporter:4.11.0`, also `latest` |

- The first 4.10.1 image build failed while pushing to the registry (`blob unknown to registry`), so
  `latest` stayed on 4.10.0. A rerun on 2026-12-31 published it.
- **PyYAML 6.0.5 and Python 3.15 aren't in a published image yet.** `chore` commits don't cut a
  release, so both ship with the next `feat` or `fix` release.

## Why auto-merge stalled

`devops-engineer` traced the cause from the workflow logs.

- The Auto-Merge workflow sets `required-approvals: "1"`, and the Renovate pull requests had no
  approval. The log line is `Skipping PR merge, missing 1 approvals`.
- The shared action lowers the requirement to 0 only on pull request events. Those runs use
  `pull_request_target`, which has failed at startup since 2026-12-03 because GitHub now restricts
  that trigger on public repositories by default. On `check_suite` events, the requirement stays
  at 1.
- GitHub Actions updates still merged, because Renovate merges those itself. #197 extended that to
  minor and patch docs updates, which avoids the problem without fixing the workflow.
- Major updates carried the `automerge` label because it was a default for every update. #197 removed
  it from major updates.
- `eero-api` and `eeroctl` use the same action version and setting, and show the same log line.

## Differences from the plan

- #183 merged before #181. Each passed its own docs build, and Starlight 0.43.4 accepts both Astro
  versions.
- `security-auditor` and `test-automator` weren't used. #196 was already merged and #179 was
  superseded.
- The main session did the merges and rebase requests instead of `git-workflow-manager`.
- With the owner's approval, Renovate was started by hand several times instead of waiting for its
  six-hour schedule.

## Outstanding

- [ ] Fix the Auto-Merge workflow in `workflow-arsenal`, and then update this repository, `eero-api`,
      and `eeroctl`.
- [ ] Resolve nine Dependabot alerts (two high) for `domutils` and `css-what` in
      `docs/package-lock.json`. They come from Astro through `svgo`, and need a new `svgo` release or
      an npm override.
- [ ] Add Python 3.15 to the CI test matrix and the package classifiers, and run the built image in
      CI.
- [ ] Check the first image built on Python 3.15 after the next release, including arm64.
- [ ] Decide whether one invalid value should discard the whole configuration file. An interval such
      as `30.0` now does, with only a logged warning.
- [ ] Tighten `test_serve_rejects_zero_interval`, which accepts any nonzero exit code.
