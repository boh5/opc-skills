# Site SEO Loop — Methodology, Config Schema & Report Contract

## 1. Statistical & Data Hygiene Rules

1. **Finalized explicit windows:** Always detect the newest date returned by GSC with `dataState: "final"` and compute exact inclusive dates:
   - `recent`: `[finalized - 27 days, finalized]` (28 days)
   - `previous`: `[finalized - 55 days, finalized - 28 days]` (non-overlapping 28 days)
   - `90d`: `[finalized - 89 days, finalized]` (90 days)
   Never rely on relative-day shortcuts that silently span 26 days.
2. **Dimensionless totals vs. anonymized queries:** Google Search Console drops rare/privacy-filtered queries from `query` and `query×page` exports. Always fetch un-dimensioned site totals and `page`-only exports separately; report the visible query share (`visible_query_clicks / total_clicks`) and never compute site or page traffic trends by summing `query×page` rows.
3. **Separate thresholds by search type:** Web Search and Image Search have completely different position and CTR curves (e.g., Image Search routinely averages position 25–45 and CTR 0.1–0.5%). Configure `posRange`, `minImpressions`, and `lowCtrRatio` per search type; never run Web `pos 5–20` rules on Image Search.
4. **Lifecycle-aware decay:** Classify URLs as `evergreen`, `dated` (time-bound events/releases), or `seasonal` (holidays/annual peaks). Flag `evergreen` drops (`> decayDropPct` with `previousImpressions >= minImpressions`) as decay anomalies; track `dated` pages by **time-to-index velocity** rather than flagging expired events as traffic decay.
5. **Graceful degradation:** If GA4, CrUX, Umami, or `cf sql` is unconfigured or lacks sufficient traffic (e.g., CrUX on a new domain), mark the source `skipped` or `unavailable` and continue without failing the run.

## 2. Per-Site Workspace Config Schema (`.local/site-seo-loop/config.json`)

Keep workspace config strictly inside the project's gitignored local folder (default `<workspace>/.local/site-seo-loop/config.json`). Never commit credentials or personal paths into shared Skill files.

Example synthetic configuration (`example.com`):

```json
{
  "siteName": "ExampleSite",
  "origin": "https://example.com",
  "gscProperty": "sc-domain:example.com",
  "ga4PropertyId": "properties/123456789",
  "umamiWebsiteId": "00000000-0000-4000-8000-000000000000",
  "cloudflareZone": "example.com",
  "cfLookbackDays": 7,
  "credentialsDir": "~/.config/site-seo-loop",
  "maturityStage": "growth",
  "locales": {
    "default": "en",
    "supported": ["en", "zh-CN", "ja"]
  },
  "sitemaps": {
    "indexUrl": "https://example.com/sitemap.xml"
  },
  "searchTypes": [
    {
      "type": "web",
      "posRange": [5, 20],
      "minImpressions": 100,
      "minClicks": 5,
      "decayDropPct": 20,
      "lowCtrMaxPos": 8,
      "lowCtrRatio": 0.6
    },
    {
      "type": "image",
      "posRange": [10, 45],
      "minImpressions": 200,
      "minClicks": 5,
      "decayDropPct": 25,
      "lowCtrMaxPos": 20,
      "lowCtrRatio": 0.5
    }
  ],
  "urlClassifiers": [
    {
      "name": "home",
      "match": "^/$",
      "lifecycle": "evergreen",
      "indexPolicy": "index"
    },
    {
      "name": "event",
      "match": "^/events/[^/]+$",
      "lifecycle": "dated",
      "indexPolicy": "index",
      "jsonLdTypes": ["Event", "MusicEvent", "SportsEvent"],
      "checkEventDates": true,
      "forbidJsonLdFields": ["offers"]
    },
    {
      "name": "category",
      "match": "^/categories/[^/]+$",
      "lifecycle": "evergreen",
      "indexPolicy": "conditional"
    }
  ],
  "driftRules": {
    "preserveTrailingSlash": true,
    "maskTitleRegex": "\\(\\d+[^)]*\\)"
  },
  "hygieneProbes": {
    "forbidSsrLinks": ["\\?(page|sort|filter)="],
    "forbidSsrPreloads": ["\\.glb$"],
    "llmsTxtPath": "/llms.txt"
  },
  "fixedCohortUrls": [
    "https://example.com/",
    "https://example.com/blog"
  ],
  "quotas": {
    "maxInspectionsPerRun": 60,
    "maxUiIndexSubmitsPerDay": 3,
    "maxHttpConcurrency": 3,
    "observationDays": 28,
    "retainRuns": 12
  }
}
```

### Field Notes

- **`gscProperty` (required):** Must be declared explicitly (e.g., `sc-domain:example.com` or `https://example.com/`). The CLI refuses to fall back to global defaults in credential files.
- **`maturityStage`:** `"early"` prioritizes crawl/indexation/sitemap/template parity; `"growth"` adds striking-distance, CTR gaps, evergreen decay, and cannibalization.
- **`urlClassifiers`:** Evaluated against the locale-stripped path (`en` default prefixless or `/{locale}/...`). Setting `indexPolicy: "conditional"` suppresses false `CRITICAL` alerts when an intentionally empty hub or untranslated page emits `noindex`.
- **`driftRules.preserveTrailingSlash`:** Keep `true` so homepage canonical regressions (`https://example.com` vs. `https://example.com/`) are caught instead of normalized away.
- **`driftRules.maskTitleRegex`:** Strips volatile numeric counts (e.g. `(153 items)`) before diffing `<title>` against `baselines.json`.
- **`hygieneProbes`:** Checks raw SSR HTML for crawl-trap `<a href>` links, wasteful `<link rel="preload">` assets, and `/llms.txt` availability.

## 3. Baseline Drift Severity Rules

| Severity | Triggers |
|---|---|
| **CRITICAL** | HTTP 4xx/5xx on an indexable page; unexpected `noindex` (`meta robots` or `X-Robots-Tag`) when `indexPolicy == "index"`; canonical changed (including trailing-slash drift) or pointing off-target; broken `hreflang` self-reference; forbidden SSR preload or crawl-trap link matched; invalid JSON-LD or `Event` `endDate < startDate`; sitemap cross-shard duplicates or mass URL drop (`> 5%` or `>= 50` URLs); AI or search bot `403`/`429` spike in `cf sql`. |
| **WARNING** | Masked `<title>` or `<h1>` drifted unexpectedly; JSON-LD `@type` or hash changed; new redirect hop introduced; `Set-Cookie` or `private, no-store` on a public indexable page; expected `llms.txt` missing/non-200; GSC-active clean URLs missing from live sitemap. |
| **INFO** | Meta description or non-critical content hash change; minor sitemap count growth; degraded optional source (`ga4`/`crux`/`cf`). |

## 4. Ledger Contract (`.local/site-seo-loop/ledger.json`)

- **`runs`:** Compact summary of each run (`runId`, `runDate`, `finalizedGscDate`, totals by search type, sitemap URL count, issue counts).
- **`experiments`:** Tracked changes (`id`, `urls`, `summary`, `publishedAt`, `revision`, `beforeSnapshot`, `reviewDueAt`, `status`: `observing` | `ready_for_review` | `evaluated` | `rolled_back`). Pages in `observing` are locked against conflicting copy experiments until `reviewDueAt` (`+28d`).
- **`decisions`:** Recorded owner choices (`fingerprint`, `action`: `rejected` | `deferred` | `accepted` | `resolved`, `reason`, `decidedAt`, `reopenAfter`) to stop repeating dismissed suggestions.
- **`indexQueue`:** Pending indexation follow-ups (`url`, `expectedTitleContains`, `status`: `pending_edge_fresh` | `ready_for_submit` | `submitted` | `indexed`). Run `ledger check-edge-fresh` before any GSC UI submission so stale CDN cache never burns daily quota, and record completed submissions with `ledger mark-submitted`.

## 5. Standard Report & Chat Brief Contract

- **Full local report (`<state-dir>/runs/<YYYY-MM-DD>/report.md`):**
  1. Run metadata, finalized data windows, anonymized-query share, and degraded/skipped sources.
  2. Core metrics table (GSC Web + optional Image, GA4 organic, CrUX/PSI, Umami AI referrers, `cf sql` search & AI bot log table).
  3. Sitemap diff, shard integrity, baseline drift alerts, hygiene checks, and URL Inspection cohort results.
  4. Due 28-day experiment reviews & ledger status.
  5. Prioritized action plan (`P0` / `P1` / `P2`) with target URLs/files, observed evidence, exact proposed change, verification criteria, and rollback values.
- **Chat brief (strictly 15–25 lines max):**
  1. One-sentence #1 priority + why.
  2. 2–4 bullets for key metrics, indexation/sitemap health, and bot/GEO signals.
  3. 1–3 bullets for due reviews, drift alerts, and write status (`Read-only: 0 writes` unless authorized).
  4. Compact `P0/P1/P2` checklist (1–2 lines each) + absolute link to `report.md`.
