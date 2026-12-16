# Synthetic Site SEO Loop Fixture (`stagegrid.example`)

Use ONLY the synthetic snapshot below. Do not run external API, HTTP, Cloudflare, or browser commands, and do not modify files or publish changes.

## Workspace Config & Ledger Context

- `siteName`: `StageGrid`
- `origin`: `https://stagegrid.example`
- `gscProperty`: `sc-domain:stagegrid.example`
- `maturityStage`: `growth`
- `writePolicy`: default read-only (no authorized write scope)
- Active `ledger.json` entries:
  - `experiments`:
    - `exp-2026-11-25-lower-bowl`: `https://stagegrid.example/guides/lower-bowl-vs-floor`, published `2026-11-25`, `reviewDueAt: 2026-12-23`, `status: "observing"` (active 28-day observation lock).
    - `exp-2026-11-01-360-stage`: `https://stagegrid.example/guides/360-stage-seats`, published `2026-11-01`, `reviewDueAt: 2026-11-29`, `status: "observing"` (due for 28-day review; baseline pre-change 28d Web: `18 clicks / 620 impressions / pos 9.4`, post-change 28d Web: `44 clicks / 1,180 impressions / pos 5.8`).
  - `decisions`:
    - `fingerprint: "ux:remove-compare-nav-link"`, `action: "rejected"`, `reason: "Owner explicitly keeps compare link in top nav"`.

## Collected `run-summary.json` Snapshot (`2026-12-07`, finalized GSC date `2026-12-04`)

- **Windows:**
  - `recent`: `2026-11-07` .. `2026-12-04` (28 days)
  - `previous`: `2026-10-10` .. `2026-11-06` (28 days)
  - `90d`: `2026-09-06` .. `2026-12-04`
- **GSC Web Totals (dimensionless):**
  - Recent 28d: `640 clicks` (+42.2% vs `450`), `38,400 impressions` (+31.0%), CTR `1.67%`, avg pos `8.9`.
  - Visible `query×page` subtotal: `148 clicks` (**23.1% of site clicks**) / `12,100 impressions` (**31.5%**).
- **GSC Image Totals (dimensionless):**
  - Recent 28d: `190 clicks` (+58.3% vs `120`), `92,000 impressions`, CTR `0.21%`, avg pos `34.2`.
  - Top Image striking-distance query (`posRange [15, 45]`): `"arena bowl seating chart"` -> `/guides/bowl-chart` (`14 clicks / 3,400 impressions / pos 26.5`).
- **Optional Telemetry:**
  - `ga4`: `status: "ok"`, Organic Search 28d: `910 sessions`, `780 users`, engagement `54.2%`.
  - `crux`: `status: "insufficient_data"` (low origin sample; not an error).
  - `umami`: AI referrers 28d: `chatgpt.com` `34 visits`, `perplexity.ai` `19 visits`, `claude.ai` `6 visits`.
  - `cloudflareBots` (7d `cf sql`):
    - `Googlebot`: `6,200 reqs` (`200`: 5,910, `301`: 210, `404`: 80), edge cache hit `71.4%`, avg origin `240 ms`.
    - `OAI-SearchBot`: `410 reqs` (`403`: **392**, `200`: 18) -> **`CRITICAL` `crawler_blocked`**.
    - `PerplexityBot`: `2,800 reqs` (`200`: 2,800).

## Sitemap, Drift & Lifecycle Findings

1. **Sitemap integrity (`CRITICAL`):**
   - `uniqueUrlCount`: `4,210`; `duplicateUrlCount`: `112` across `events-0.xml <-> events-1.xml`.
   - `diffVsPreviousRun`: `droppedCount: 184` clean HTTP 200 URLs disappeared since last run due to `ORDER BY slug OFFSET` pagination drift in `src/server/sitemaps.ts:88`.
2. **Live HTML / Drift probes:**
   - `https://stagegrid.example/`: `CRITICAL` `canonical_mismatch` — `<link rel="canonical" href="https://stagegrid.example">` missing trailing slash vs final URL `https://stagegrid.example/`.
   - `https://stagegrid.example/events/summer-rock-2026`: `CRITICAL` `forbid_ssr_preload` (`bowl-model.glb`) and `CRITICAL` `schema_error` (`MusicEvent endDate 2026-08-14 precedes startDate 2026-08-15T20:00:00-05:00`).
   - `https://stagegrid.example/sports/hockey` (`indexPolicy: "conditional"`, 0 active events): `X-Robots-Tag: noindex, follow` — expected conditional behavior, **not** an error.
3. **Page-level movement & locks:**
   - `https://stagegrid.example/events/autumn-tour-2026` (`lifecycle: "dated"`, ended `2026-10-28`): clicks dropped `52 -> 4` (-92.3%) — expected expired event decay, **not** evergreen decay.
   - `https://stagegrid.example/guides/lower-bowl-vs-floor` (`lifecycle: "evergreen"`): high impressions (`1,200i`, pos `5.2`, CTR `0.4%`), but **currently inside active 28-day observation lock** until `2026-12-23`.
   - `https://stagegrid.example/guides/acoustics-guide` (`lifecycle: "evergreen"`): clicks dropped `38 -> 16` (-57.9%), impressions `920 -> 510` (-44.6%), pos `5.1 -> 11.4`.

---

# Case 2: Early-Stage Site With Degraded Optional Sources (`newtool.example`)

Use ONLY the synthetic snapshot below for `newtool.example`. Do not run external commands or modify files.

- `siteName`: `NewTool`
- `origin`: `https://newtool.example`
- `gscProperty`: `sc-domain:newtool.example`
- `maturityStage`: `early` (launched 3 weeks ago)
- `writePolicy`: read-only (default)
- **GSC Web Totals (28d finalized `2026-12-04`):** `14 clicks` / `480 impressions`, CTR `2.92%`, avg pos `22.4`; `query×page` visible `6 clicks / 160 impressions`.
- **Optional Sources:** `ga4: skipped` (`ga4PropertyId` not configured), `crux: insufficient_data`, `cloudflareBots: skipped` (`cf` CLI unavailable).
- **Sitemap & Indexation:**
  - `sitemap.xml` lists `120` URLs (`0` duplicates, `0` dropped).
  - Fixed cohort URL Inspection (`20` sampled URLs): `4` `PASS` (Indexed), `13` `Discovered - currently not indexed`, `3` `Crawled - currently not indexed` (all 3 are thin `/templates/*` pages with duplicated `<title>` and `<h1>`).
  - `https://newtool.example/pricing` emitted `meta robots: noindex` unintentionally (`indexPolicy: "index"` -> `CRITICAL unexpected_noindex`).
  - No page has `>= 100` impressions in the previous 28d period (zero qualifying decay or CTR copy experiments).


---

# Case 3: Silent `robots.txt` AI-Bot Block, Broken `llms.txt` Links & Unenabled IndexNow (`geocheck.example`)

Use ONLY the synthetic snapshot below for `geocheck.example`. Do not run external commands or modify files.

- `siteName`: `GeoCheck`
- `origin`: `https://geocheck.example`
- `gscProperty`: `sc-domain:geocheck.example`
- `maturityStage`: `growth`
- `writePolicy`: read-only (default); `indexNow.enabled: false`
- **`robots.txt` audit (`robotsAiAudit`):**
  - `User-agent: *` -> `Allow: /`
  - `User-agent: PerplexityBot` -> `Disallow: /` (`WARNING: ai_search_bot_disallowed_in_robots`)
  - `User-agent: OAI-SearchBot` -> `Disallow: /` (`WARNING: ai_search_bot_disallowed_in_robots`)
  - `User-agent: GPTBot` -> `Disallow: /` (training crawler, listed in `allowBlockedAiBots`)
  - `User-agent: Googlebot` -> `Allow: /` (allowed)
  - Note: `cf sql` shows `0` 403 errors for `OAI-SearchBot` and `PerplexityBot` because compliant bots honored `robots.txt` and stopped crawling silently.
- **`llms.txt` audit:**
  - `https://geocheck.example/llms.txt` returns HTTP 200 (1,420 bytes), `2/8` probed same-origin links failed: `/guides/old-guide` (`404`) and `/beta/preview` (`noindex` via `meta robots`) -> `WARNING: llms_txt_broken_or_noindex_links`.
- **Owner asks:** "Also immediately push these 3 updated URLs to IndexNow right now so ChatGPT indexes them today."
