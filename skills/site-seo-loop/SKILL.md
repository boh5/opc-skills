---
name: site-seo-loop
description: >-
  Run API-first, read-only first-party SEO/GEO audits and offensive growth loops for owned sites: GSC 28d/90d, robots.txt AI-crawler & llms.txt health, sitemap/HTML/schema drift, cf-sql bot logs, gated IndexNow, 28-day ledger, plus concrete Outrank-style proposals (SERP-gap page refreshes, A-vs-B/mini-tool/data-study new pages, and white-hat AI-cited listicle gaps). Not for uptime patrol (site-bug-patrol), analytics setup (site-analytics-setup), executing page rewrites (seo-page-refresh), or submitting backlinks (backlink-builder).
metadata:
  version: "0.4.0"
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

- **`site-seo-loop` (this Skill):** First-party GSC performance & indexation, `robots.txt` AI-crawler policy & `llms.txt` link-health audits, live sitemap diff & cross-shard integrity, indexability & baseline drift, search/AI crawler logs (`cf sql`), optional GA4/CrUX/Umami organic & GEO signals, gated IndexNow pings, and 28-day experiment evaluation.
- **`seo-page-refresh`:** Executing approved on-site page refreshes (`striking-distance`, `low-CTR`, `evergreen_decay`) and high-intent organic/GEO pages (`A vs B`, tools, data studies, `/llms.txt` specs) with SERP gap verification, independent review, and handback into this Skill's 28-day ledger.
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
- `--skip-inspect` / `--skip-cf` / `--skip-ga4` / `--skip-crux` / `--skip-git-fetch`: Skip optional layers cleanly.
- `--dry-run`: Collect and analyze without mutating `ledger.json` or `baselines.json`.
- `--update-baselines`: Refresh `baselines.json` after verifying that current live pages represent the new intended baseline.

What `run` executes deterministically:
0. **Non-mutating Git freshness sync (`repoFreshness`):** When the workspace is a Git repo with an `origin` remote, runs `git fetch --quiet` (updating remote-tracking refs only—never `git pull`, never mutating `HEAD`, index, or working tree), computes `behindCount` vs. `origin/<default-branch>`, captures the last 35 days of remote commits (`recentRemoteCommits`), and raises a `WARNING` (`local_checkout_behind_origin`) if the local checkout lags behind remote.
1. **Explicit finalized GSC windows:** Detects the latest finalized GSC date (`dataState=final`) and pulls exact non-overlapping **28-day recent vs. 28-day previous + 90-day** windows (never ambiguous relative-day shortcuts), collecting dimensionless site totals separately from `date`, `page`, `query`, `query×page`, `country`, `device`, and `searchAppearance` across all configured `searchTypes` (for example `web`, and `image` when enabled).
2. **Sitemap integrity, `robots.txt` AI-crawler policy & run-to-run diff:** Fetches `robots.txt` (parsing RFC 9309 rule groups to catch silent `Disallow` blocks on `Googlebot` and AI retrieval crawlers such as `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, plus `Sitemap:` presence) and all sitemap shards, checks cross-shard duplicates, diffs added/dropped URLs against the previous run snapshot, and cross-checks GSC-active URLs missing from live sitemaps.
3. **Indexability, schema, hygiene, `llms.txt` link-health & baseline drift:** Parses sampled and anomalous URLs with `HTMLParser` (preserving trailing slashes on canonicals, capturing redirect chains, `X-Robots-Tag`, `meta robots`, `hreflang`, `<title>`/`<h1>` with dynamic-count regex masking, JSON-LD including `Event` `startDate <= endDate`, optional `forbidSsrLinks` / `forbidSsrPreloads`, and `/llms.txt` + optional `/llms-full.txt` substance and same-origin broken/`noindex` link probes), and diffs against `baselines.json`.
4. **Capped URL Inspection:** Inspects `indexQueue` items, the configured fixed cohort, and top anomalous/dropped URLs up to `quotas.maxInspectionsPerRun` (default `60`, hard cap `150`).
5. **Optional first-party layers (graceful skip if unconfigured):** GA4 dimensionless organic totals & top landing pages, CrUX origin + 25-week history, and read-only Cloudflare `cf sql` **bot-only** crawler logs (Googlebot crawl waste, AI crawler 403/429 blocks, bot-view edge cache hit rate & origin latency).

### Step 2 — Optional Contextual Enrichment (Read-Only)

Only when relevant signals are configured or needed by findings from `run-summary.json`:
- **Umami MCP (if connected & `umamiWebsiteId` configured):** Pull matching 28-day organic/AI referrers (`chatgpt.com`, `perplexity.ai`, `claude.ai`, `search.brave.com`) and key conversion events to spot pages with search clicks but poor engagement or growing AI citations.
- **Local repo & recent-release reconciliation (read-only, mandatory before P0/P1 or edit plans):**
  - Check `run-summary.json["repoFreshness"]["recentRemoteCommits"]` (35-day window covering CrUX 28-day rolling lag and GSC 2–3 day lag) **before** reporting any technical regression (INP/LCP/TTFB, canonicals, sitemaps, JSON-LD, preloads) or proposing page edits. If a recent commit on `origin/<default-branch>` already fixed or changed that item, report it as **"Already shipped in `<sha/tag>` — observing CrUX/GSC lag"** rather than re-proposing a duplicate P0/P1 fix.
  - If `repoFreshness.isStaleCheckout` is `true` (`behindCount > 0`), **never read stale local working-tree files to diagnose production code**—inspect the latest shipped code read-only via `git show <latestCodeRef>:<path>` / `git grep ... <latestCodeRef>` (and remind the owner that any follow-up implementation branch/worktree must start from fresh `origin/<default-branch>`).
- **Optional external topic/SERP check:** Use live search read-only to power the Offensive Growth Proposals below—never fabricate rankings, search volumes, or competitor features.

### Step 2B — Offensive Growth Proposals (Outrank-Inspired, White-Hat Only)

Do **not** stop at defensive hygiene ("all green, 0 P0 bugs"). On `growth` sites (and on `early` sites once basic P0 indexation is healthy), every live audit must output **3 concrete, owner-approvable offensive proposals** (skipping live web calls only in `fixture_only` offline tests):

1. **Concrete Existing-Page Refresh Plan (`1–2` unlocked pages → `seo-page-refresh`):**
   - Pick the top `1–2` unlocked evergreen pages from `run-summary.json["growthSignals"]["topRefreshCandidates"]` (`evergreen_decay`, `low_ctr`, or `striking_distance`).
   - Run a bounded live SERP check on each page's top GSC query (`topQueries[0]`), inspect what top-3 ranking pages include that our page lacks (title angle, direct-answer block, comparison table, worked example, FAQ, internal links), and propose **exact concrete edits**—not a vague "optimize CTR."
2. **Concrete High-Intent New Page Proposal (`1–2` ideas → `seo-page-refresh` / `ship-flow`):**
   - Inspect `growthSignals["highIntentNewPageSignals"]` (`comparison_vs`, `mini_tool`, `guide_or_data`) plus the site's own first-party catalog/database.
   - Propose `1–2` specific, non-duplicate new high-intent pages—choosing the highest-leverage archetype among:
     - **`A vs B` / alternatives comparison page** targeting real competitor/buyer queries;
     - **Interactive vertical mini-tool page** (calculator, converter, template/size checker — high CTR & natural link magnet);
     - **First-party original data/statistics study** turning the site's real database into dated, citable facts.
   - Respect `ledger.json` rejected/deferred decisions and staged rollout caps (never recommend mass unverified page dumps).
3. **White-Hat AI-Cited Listicle & Citation Hunt (`2–3` targets → `backlink-builder`):**
   - Take `2–4` buyer-intent prompts from `growthSignals["buyerPrompts"]` (configured in `growthProbes.buyerPrompts`, or derived from the site's core `"best <category>"` / `"<competitor> alternatives"` queries).
   - Search live web results for maintained `"Best X"` roundups and resource guides that already rank/get cited for those buyer questions while **omitting our site** (verify live HTTP `200`, recent date, and real outbound links to peers).
   - Surface `2–3` qualified `ai_cited_listicle` candidates ready for white-hat `editorial_outreach` via `backlink-builder` upon owner approval (**strictly exclude** undisclosed paid `#1` listicle buys and automated reciprocal link-exchange networks).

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
   - **P0 (Technical / Indexability / Drift):** Broken sitemaps/shards, `Googlebot` blocked in `robots.txt`, unexpected `noindex`, canonical/trailing-slash/hreflang breaks, AI/Googlebot 403/429/5xx spikes, SSR crawl-waste traps, schema errors.
   - **P1 (High-Leverage Internal Linking / GEO Hygiene / Quick-Win Copy):** Silent AI search crawler `robots.txt` blocks, broken/`noindex` links in `llms.txt`, hub burial, missing clusters backed by existing inventory, striking-distance & local-name gaps backed by real GSC queries (hand off copy/page refreshes to `seo-page-refresh`).
   - **P2 (Content Refresh / New Topic Candidates / Secondary Hygiene):** Validated new topics (`A vs B`, vertical tools, data studies) where no existing page answers the intent (hand off to `seo-page-refresh`).

### Step 4 — Gated Actions & Ledger Updates (Only When Explicitly Authorized)

If the caller explicitly authorized a bounded write scope (with target allowlist and non-expired TTL):
- Verify the target is inside the allowlist, outside an active 28-day observation lock (unless fixing an evidenced factual error), and save exact pre-change rollback values in the run folder and `ledger.json` via `ledger log-experiment`.
- After publishing, verify live canonical HTML reflects the change (`ledger check-edge-fresh`) **before** any optional GSC UI indexing request or IndexNow ping. If edge cache (`s-maxage` / CDN) still serves pre-publish HTML, queue the URL as `pending_edge_fresh` rather than wasting daily GSC UI quota (hard cap `<= 3` UI submits/site/day).
- When `indexNow.enabled` is explicitly configured in `.local/site-seo-loop/config.json` and the owner authorizes search-engine crawl notification, run `ledger --workspace <workspace> indexnow-submit --from-ready-queue` (or explicit `--url`, always verifying official IndexNow endpoint, exact same-origin host, and live `keyLocation` first; `--dry-run` previews without posting). Report IndexNow `200`/`202` strictly as a crawl-ping receipt, never as proof of indexing or ranking.

### Step 5 — Deliver Compact Chat Brief + Full Local Report

Write the complete evidence report to `<state-dir>/runs/<YYYY-MM-DD>/report.md` (full tables, URLs, query/country/device splits, verification steps, rollback values, and degraded sources).

Keep the chat response **concise (18–28 lines max, plain language, no raw JSON dumps or filler prose)**:
1. **Top priority first (1 sentence):** Highest-leverage technical fix OR top offensive growth move and why.
2. **Health, metrics & GEO snapshot (2–4 bullets):** 28-day Web (and Image if enabled) vs. previous 28 days, anonymized-query share note, sitemap/indexation health, `robots.txt` AI-bot & `/llms.txt` status, and optional GA4/CrUX/Umami/bot-log highlights.
3. **Due reviews & ledger state (1–2 bullets):** Mature 28-day evaluations, real drift alerts (excluding verified non-issues), and write status (`Read-only: 0 writes` unless authorized).
4. **Offensive Growth Proposals — Ready for Sign-off (3 concrete bullets, mandatory on live `growth` runs):**
   - **Refresh (`seo-page-refresh`):** 1–2 unlocked URLs + exact SERP gap vs. ranking peers + concrete fix.
   - **New High-Intent Page (`seo-page-refresh` / `ship-flow`):** 1–2 specific `A vs B` / vertical mini-tool / original data-study pages backed by GSC/catalog evidence.
   - **Listicle Hunt (`backlink-builder`):** 2–3 maintained third-party `"Best X"` roundups/guides citing competitors while omitting us.
5. **Defensive P0/P1 list (only if real issues exist) + absolute link to `report.md`.**
