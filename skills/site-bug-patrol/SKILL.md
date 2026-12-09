---
name: site-bug-patrol
description: >-
  Run read-only multi-site production bug patrol across Dokploy + Cloudflare fleets: auto-discovers live apps/domains/zones, catches silent crashes/healthcheck timeouts and log error clusters, queries Cloudflare 5xx/real-404/cache/slow-origin regressions via cf sql, probes cache headers, deduplicates in a local ledger, and maps bugs to local repos. Not for analytics setup, competitor audits, or code/deploy edits.
metadata:
  version: "0.1.3"
---

# Site Bug Patrol

Discover real production bugs across all websites deployed on a shared **Dokploy + Cloudflare** stack—automatically covering newly launched sites without per-site wiring, noisy real-time paging, or heavy observability infrastructure.

## Core Boundaries

1. **Strictly read-only on production and source code:** Never modify application code, push commits, trigger Dokploy deployments, restart containers, purge Cloudflare caches, or mutate Cloudflare rules during a patrol run. If a bug is found, report evidence, suspected source location, and a concrete fix direction for the user to approve in a separate engineering workflow.
2. **Never hardcode private infrastructure or secrets:** Never embed specific host IPs, domains, Dokploy API keys, Cloudflare tokens, or user home paths inside reusable Skill files. Discover targets dynamically from Dokploy (`project.all` / `application.one` / `docker.getContainers`) and Cloudflare (`cf zones list`), and keep workspace-specific overrides and state under `<workspace>/.site-bug-patrol/`.
3. **Never leak secrets in output:** Do not print `DOKPLOY_API_KEY`, bearer tokens, database URLs, or raw `.env` values in reports, snapshots, or logs.
4. **Honest evidence separation:** Distinguish directly observed signals (exit codes, healthcheck logs, Cloudflare SQL metrics, HTTP headers) from inferred root causes in source code. Never claim a container crash was OOM unless `OOMKilled: true` or explicit OOM log evidence was observed; distinguish `ExitCode: 137` caused by healthcheck timeouts (`FailingStreak >= 3`) from OOM kills.
5. **Honor synthetic fixtures:** When invoked with a fixture or offline test input, analyze only the provided evidence without running live Dokploy, Cloudflare, or HTTP commands.

## How Auto-Discovery Scales to New Sites

Every site deployed through `GitHub Actions -> GHCR -> Dokploy -> Cloudflare` is picked up automatically on the next run:

1. **Dokploy control plane is the fleet source of truth:** `scripts/patrol.mjs` enumerates all non-excluded `done`/running applications, their Docker Swarm containers, sibling PostgreSQL/Redis containers in the same project/environment, recent deployments (`deployment.all`), and bound public domains.
2. **Cloudflare zone auto-matching:** Active zones from `cf -q zones list` are matched to discovered app domains by longest registrable suffix (`host === zone.name || host.endsWith("." + zone.name)`), automatically separating apex/web traffic from `assets.<domain>` R2/CDN hosts.
3. **Automatic local source-repo mapping:** Container images (`ghcr.io/<owner>/<repo>:<tag>`) map to local workspaces via `<workspace>/.site-bug-patrol/config.json` (`repoMap` or `repoSearchRoots`) so new bugs can be traced read-only to exact files and symbols.

## Patrol Workflow

### Step 1 — Run the Deterministic Collector

Always collect evidence first using the bundled zero-dependency Node script (requires Node `>= 20`):

```bash
node <skill-dir>/scripts/patrol.mjs collect --workspace <workspace> --hours 24
```

Useful flags:
- `--hours <n>`: Lookback window in hours (default `24`).
- `--site <substring>`: Filter to one site/domain during targeted debugging.
- `--dry-run`: Collect and diff against `state.json` without mutating the ledger.
- `--no-cf` / `--no-http`: Skip Cloudflare or live HTTP probes when diagnosing an isolated layer.

Credentials & optional overrides (never committed to Git):
- Dokploy credentials resolve from process env (`DOKPLOY_URL`, `DOKPLOY_API_KEY`), `<workspace>/.site-bug-patrol/.env`, `<workspace>/.env.local`, or `dokployEnvFiles` listed in `<workspace>/.site-bug-patrol/config.json`.
- Cloudflare uses the locally authenticated `cf` CLI (`PATH` or `CF_BIN` / `config.json` `cfBin`).
- Optional `<workspace>/.site-bug-patrol/config.json` supports `excludeProjects`, `excludeAppNames`, `includeComposeNames`, `extraProbes` (per-domain paths), `repoMap`, `repoSearchRoots`, `ignoreLogPatterns`, `scannerPathPatterns`, and custom `thresholds`. A missing `config.json` still works with safe defaults.

### Step 2 — Evaluate the 5 Bug Signals

Read [references/signals-and-thresholds.md](references/signals-and-thresholds.md) when interpreting borderline signals or tuning thresholds. Focus on actionable bugs rather than vanity metrics:

1. **Silent Crashes, OOMs, and Healthcheck Timeouts:** Compare exited/unhealthy/restarting containers against `deployment.all`. Ignore exits tightly aligned with an intentional release rollout (`±10 min` with version change); flag unexpected `ExitCode != 0`, `OOMKilled: true`, or `Health: unhealthy` streaks—and inspect the automatically correlated **crash-window Cloudflare SQL** (`FinishedAt - 5 min .. + 1 min`) to identify what traffic or route triggered the freeze/crash.
2. **Runtime Application Log Clusters:** Inspect clustered errors from `application.readLogs` (uncaught exceptions, Next.js RSC/SSR 5xx digests, DB/Redis errors, external API timeouts, swallowed errors). Ignore benign info logs and one-off external bot noise.
3. **Cloudflare Cache Regressions, 5xx, Real 404s, and Slow Origins:** From `events.httpRequests` (`requestSource = 'eyeball'`):
   - Any `5xx` (edge or origin) grouped by host + path.
   - Non-scanner `404` / unexpected `403` / `429` clusters (broken links like `/null`, missing hashed R2 assets, missing redirects), keeping internet vulnerability scanners (`/wp-login.php`, `/.env`, `/.git`, etc.) counted separately.
   - Cache hit rate drop (`edgeServed2xx / total2xx`) vs. site baseline, top origin-bandwidth paths with low cache hit rate, and slowest origin routes (`avgOriginMs`).
4. **Public HTTP & Cache-Header Regressions:** Double-GET probes on each discovered domain (plus configured `extraProbes`) catching unexpected `Set-Cookie` on public pages, accidental `private, no-store` / `DYNAMIC` drift on cacheable routes, non-200 status, or high TTFB.
5. **Ledger Deduplication (`new` / `worsened` / `ongoing` / `resolved`):**
   - Prioritize **`new`** and **`worsened`** findings.
   - Keep **`ongoing`** (previously reported, stable) issues to a single compact line unless the user asks for the full backlog.
   - Report **`resolved`** issues briefly so fixed bugs close the loop.
   - When the user confirms an issue is intentional/benign, mute it with `node <skill-dir>/scripts/patrol.mjs ack --workspace <workspace> --fingerprint <fp> --suppress-days 14 --note "..."`.

### Step 3 — Read-Only Root-Cause Localization (Only for New/Worsened Bugs)

For every **`new`** or **`worsened`** bug where a local repository was mapped:
1. Inspect the relevant route handler, middleware, Dockerfile healthcheck, cache headers, or error-logging call site **read-only** (`read_file` / `grep`).
2. Verify whether the suspected code path genuinely explains the observed signal (for example: synchronous heavy work blocking the Node event loop, `cookies()`/`headers()` forcing dynamic SSR on a public page, wrong relative asset URL producing `/null`, or an uncaught `fetch` timeout).
3. Cite exact local file paths and line numbers when confirmed; mark uncertain hypotheses explicitly as `suspected`.

## Reporting Contract (Plain-Language & 10-Second Scan)

Write for a busy site owner in **plain, everyday language**—never dump raw ops jargon, long essays, hex fingerprints, `originStatus=0` / weighted-sampling math, or multi-paragraph logs into the default report (keep full technical evidence in `snapshot.json` and expand only when asked):

1. **Overall status first (1–3 short bullets):** Sites scanned (call out any newly auto-discovered site), whether everything is healthy or how many **real actionable bugs** need attention, plus 1 line on resolved/improved items from yesterday (and any degraded data source if one failed).
2. **Actionable bugs to fix (omit section if 0):** Numbered `1 / 2 / 3`, **1–2 plain sentences per item**:
   - State the site, what broke in plain user/business terms + approximate count, and a 1-sentence fix direction.
   - Skip raw 16-char fingerprint hashes, stack traces, and low-level query mechanics unless the user asks for technical details.
3. **No action needed / watch list (optional, 1–3 short bullets max):** Briefly group benign crawler 404s, legacy cached asset URLs, or single-UA noise so the owner knows nothing was ignored—never dedicate full paragraphs to non-bugs.
4. **Clean-run rule:** When all sites are healthy with 0 actionable bugs, stop after 2–3 short lines (verdict + per-site 1-line status). Never pad clean runs into tables or essays.
