---
name: site-bug-patrol
description: Run read-only multi-site production bug discovery across a Dokploy + Cloudflare web fleet without setting up heavy monitoring servers or noisy uptime paging. Dynamically discovers live Dokploy applications, domains, and matching Cloudflare zones so newly launched sites are covered automatically; detects silent container crashes/OOM/healthcheck timeouts (distinguished from normal deploys), clusters runtime application log errors, queries Cloudflare HTTP/cache/5xx/404/slow-origin analytics via `cf sql`, probes public HTTP cache headers for regressions, deduplicates findings in a local ledger, and maps new bugs to local source repositories read-only for root-cause diagnosis. Do not use for GA4/Umami analytics setup, competitor site audits, or making code/deployment edits.
metadata:
  version: "0.1.0"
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

## Reporting Contract (Concise & High-Signal)

Lead with the verdict, followed by a compact fleet table, then only **new or worsened** bugs:

1. **Verdict line:** Window covered, sites scanned (including any newly auto-discovered site), count of `new` / `worsened` / `resolved` bugs, and any degraded data source (e.g., if `cf` auth expired or a container log was truncated by restart).
2. **Fleet summary table (1 row per site):** `Site | Version | Container/Restarts | 5xx | Cache Hit (Δ) | Real 404 | Log Errors | Status`.
3. **New / Worsened Bugs (omit section if 0):** Numbered `1 / 2 / 3`, each in 3–4 short lines:
   - **Symptom & volume** (observed numbers, timestamps, paths)
   - **Correlated evidence** (healthcheck log, crash-window CF route, or log sample)
   - **Suspected root cause & code location** (if localized read-only)
   - **Suggested fix direction** (1 sentence; do not edit code)
4. **Ongoing / Resolved footer (optional, 1 line each):** Only when non-empty.

Never pad clean runs into long essays—when all sites are healthy with 0 new bugs, the verdict + table is the entire report.
