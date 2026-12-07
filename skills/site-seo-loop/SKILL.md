---
name: site-seo-loop
description: >-
  Run API-first, evidence-grounded first-party SEO audits and recurring
  optimization loops for owned websites using Google Search Console, live
  sitemap/HTML/schema/drift inspection, and optional GA4, CrUX, Umami, and
  read-only Cloudflare `cf sql` crawler logs. Cadence-agnostic (works on-demand
  or under any external schedule) and strictly read-only by default, with a
  local JSON ledger for 28-day experiment tracking, baseline drift detection,
  and rejected-proposal deduplication. Do not use for Dokploy/container/5xx
  uptime patrol (use site-bug-patrol), GA4/Umami dashboard setup (use
  site-analytics-setup), off-site backlink outreach (use backlink-builder),
  new-market SEO idea discovery (use seo-idea-finder), or standalone SERP
  competitor audits (use serp-competition-auditor).
metadata:
  version: "0.1.0"
---

# Site SEO Loop

Run a disciplined, repeatable, API-first search optimization loop for any owned website using first-party telemetry, live crawlability/drift checks, and a persistent workspace ledger—without rewriting ad-hoc collection scripts every run or hardcoding site specifics into the Skill.

## Core Boundaries

1. **Cadence-agnostic:** Never assume or hardcode a run schedule (weekly, biweekly, or ad-hoc) inside this Skill. Cadence belongs strictly to the caller or host scheduler.
2. **Read-only by default:** Never edit application code, publish CMS/MCP updates, modify Cloudflare rules, purge caches, or click GSC UI write actions during a run unless the caller explicitly authorizes a bounded write scope (including target allowlist and expiration date). Code changes always output a prioritized PR-ready plan for an engineering workflow (such as `ship-flow`).
3. **API-first, browser optional:** Collect primary data via first-party APIs and direct HTTP/XML probes first. Use browser automation or sibling Skills only on demand for signals APIs do not expose (for example, optional GSC UI index-exclusion totals, user-approved URL indexing requests after edge freshness is verified, or deeper SERP/backlink handoffs).
4. **Strict site isolation & zero hardcoded secrets:** Never embed specific domains, property IDs, tokens, or personal paths inside reusable Skill files. Require explicit `gscProperty` (and optional `ga4PropertyId`, `umamiWebsiteId`, `cloudflareZone`) in the workspace config; never fall back to global credential defaults. Redact secrets in all logs and outputs.
5. **Honest evidence separation:** Never promise ranking or traffic lifts, never extrapolate from anonymized `query×page` subsets as site totals, and clearly mark unavailable or degraded sources (`unavailable` / `skipped`) rather than guessing.
6. **Honor synthetic fixtures:** When invoked with a fixture or offline test input, analyze only the provided evidence without running live API, Cloudflare, HTTP, or browser commands.

## Sibling Division of Labor

- **`site-seo-loop` (this Skill):** First-party GSC performance & indexation, live sitemap diff & cross-shard integrity, indexability & baseline drift, search/AI crawler logs (`cf sql`), optional GA4/CrUX/Umami organic & GEO signals, and 28-day experiment evaluation.
- **`site-bug-patrol`:** Fleet-wide container crashes/OOM, application log clustering, and full-site uptime/5xx/404/cache ops.
- **`site-analytics-setup`:** Configuring GA4/Umami properties, funnels, goals, retention, and cross-tool attribution discrepancies.
- **`serp-competition-auditor` / `backlink-builder`:** Deep external SERP competition audits and off-site backlink acquisition.

## Workflow

Load [methodology-and-config.md](references/methodology-and-config.md) when initializing a site's `.local/site-seo-loop/config.json`, tuning maturity-stage thresholds, or checking the full report schema.

### Step 1 — Pre-Flight & Deterministic Collection

Run the bundled zero-dependency Python 3 stdlib engine (`scripts/seo_loop.py`) against the caller's workspace (default state directory: `<workspace>/.local/site-seo-loop`, which must be gitignored):

```bash
python3 <skill-dir>/scripts/seo_loop.py auth-check --workspace <workspace>
python3 <skill-dir>/scripts/seo_loop.py run --workspace <workspace>
```

Useful flags:
- `--config <path>`: Override config file path (default `<workspace>/.local/site-seo-loop/config.json`).
- `--state-dir <path>`: Override state directory (default `<workspace>/.local/site-seo-loop`).
- `--credentials-dir <path>`: Override Google OAuth/API key directory (or set `SITE_SEO_CREDENTIALS_DIR`).
- `--skip-inspect` / `--skip-cf` / `--skip-ga4` / `--skip-crux`: Skip optional layers cleanly.
- `--dry-run`: Collect and analyze without mutating `ledger.json` or `baselines.json`.
- `--update-baselines`: Refresh `baselines.json` after verifying that current live pages represent the new intended baseline.

What `run` executes deterministically:
1. **Explicit finalized GSC windows:** Detects the latest finalized GSC date (`dataState=final`) and pulls exact non-overlapping **28-day recent vs. 28-day previous + 90-day** windows (never ambiguous relative-day shortcuts), collecting dimensionless site totals separately from `date`, `page`, `query`, `query×page`, `country`, `device`, and `searchAppearance` across all configured `searchTypes` (for example `web`, and `image` when enabled).
2. **Sitemap integrity & run-to-run diff:** Fetches `robots.txt` and all sitemap shards, checks cross-shard duplicates, diffs added/dropped URLs against the previous run snapshot, and cross-checks GSC-active URLs missing from live sitemaps.
3. **Indexability, schema, hygiene & baseline drift:** Parses sampled and anomalous URLs with `HTMLParser` (preserving trailing slashes on canonicals, capturing redirect chains, `X-Robots-Tag`, `meta robots`, `hreflang`, `<title>`/`<h1>` with dynamic-count regex masking, JSON-LD including `Event` `startDate <= endDate`, optional `forbidSsrLinks` / `forbidSsrPreloads` / `llms.txt` parity), and diffs against `baselines.json`.
4. **Capped URL Inspection:** Inspects `indexQueue` items, the configured fixed cohort, and top anomalous/dropped URLs up to `quotas.maxInspectionsPerRun` (default `60`, hard cap `150`).
5. **Optional first-party layers (graceful skip if unconfigured):** GA4 dimensionless organic totals & top landing pages, CrUX origin + 25-week history, and read-only Cloudflare `cf sql` **bot-only** crawler logs (Googlebot crawl waste, AI crawler 403/429 blocks, bot-view edge cache hit rate & origin latency).

### Step 2 — Optional Contextual Enrichment (Read-Only)

Only when relevant signals are configured or needed by findings from `run-summary.json`:
- **Umami MCP (if connected & `umamiWebsiteId` configured):** Pull matching 28-day organic/AI referrers (`chatgpt.com`, `perplexity.ai`, `claude.ai`, `search.brave.com`) and key conversion events to spot pages with search clicks but poor engagement or growing AI citations.
- **Local repo & catalog cross-check (read-only):** For concrete technical regressions (canonical, sitemap ordering, robots, SSR preloads, JSON-LD, internal-link pagination burial) or large un-hubbed supply clusters, inspect the workspace source code read-only to cite exact files and symbols.
- **Optional external topic/SERP check:** For shortlisted query gaps only, validate local phrasing or search intent before proposing a new page vs. expanding an existing page.

### Step 3 — Prioritize by Maturity Stage & Ledger Discipline

Read `<state-dir>/ledger.json` alongside `run-summary.json` before forming recommendations:
1. **Respect locks and past decisions:**
   - Do not propose ranking/CTR copy experiments on URLs currently inside an active **28-day observation lock** (`experiments` with `status: "observing"`). Reproducible factual errors may still be flagged, noting the observation window overlap.
   - Surface experiments whose `reviewDueAt` has passed (`ready_for_review`) and evaluate them on the **same query group, country/device, and search type**.
   - Do not re-propose items marked `rejected` or `deferred` (until `reopenAfter`) in `ledger.json` unless materially new evidence appears.
2. **Apply maturity-stage focus:**
   - **`early` (new / ramping indexation):** Prioritize crawl budget, sitemap integrity, template canonicals/`X-Robots-Tag`, indexation velocity (especially for time-sensitive `dated` pages), and core internal linking before micro-CTR copy tests.
   - **`growth` (established traffic):** Add striking-distance queries (using per-search-type position ranges and minimum impression floors, never applying Web pos 5–20 rules to Image Search), high-impression low-CTR pages, **evergreen-only** decay (separating `dated`/`seasonal` pages), keyword cannibalization, and supply-backed hub/cluster pages.
3. **Separate P0/P1/P2 by evidence and blast radius:**
   - **P0 (Technical / Indexability / Drift):** Broken sitemaps/shards, unexpected `noindex`, canonical/trailing-slash/hreflang breaks, AI/Googlebot 403/429/5xx spikes, SSR crawl-waste traps, schema errors.
   - **P1 (High-Leverage Internal Linking / Clusters / Quick-Win Copy):** Hub burial, missing clusters backed by existing inventory, striking-distance & local-name gaps backed by real GSC queries.
   - **P2 (Content Refresh / New Topic Candidates / Secondary Hygiene):** Validated new topics where no existing page answers the intent.

### Step 4 — Gated Actions & Ledger Updates (Only When Explicitly Authorized)

If the caller explicitly authorized a bounded write scope (with target allowlist and non-expired TTL):
- Verify the target is inside the allowlist, outside an active 28-day observation lock (unless fixing an evidenced factual error), and save exact pre-change rollback values in the run folder and `ledger.json` via `ledger log-experiment`.
- After publishing, verify live canonical HTML reflects the change (`ledger check-edge-fresh`) **before** any optional GSC UI indexing request. If edge cache (`s-maxage` / CDN) still serves pre-publish HTML, queue the URL as `pending_edge_fresh` rather than wasting daily GSC UI quota (hard cap `<= 3` UI submits/site/day).

### Step 5 — Deliver Compact Chat Brief + Full Local Report

Write the complete evidence report to `<state-dir>/runs/<YYYY-MM-DD>/report.md` (full tables, URLs, query/country/device splits, verification steps, rollback values, and degraded sources).

Keep the chat response **concise (15–25 lines max, no raw JSON dumps or filler prose)**:
1. **Top priority first (1 sentence):** What to do first and why.
2. **Core metrics & indexation snapshot (2–4 bullets):** 28-day Web (and Image if enabled) vs. previous 28 days, anonymized-query share note, sitemap/indexation health, and optional GA4/CrUX/Umami/bot-log highlights.
3. **Due reviews & ledger state (1–3 bullets):** Mature 28-day evaluations, drift alerts, and any authorized actions taken (or "Read-only run: 0 writes").
4. **Prioritized action list (P0/P1/P2, 1–2 lines each):** Exact scope, expected effect, and confirmation needed, followed by the absolute link to `report.md`.
