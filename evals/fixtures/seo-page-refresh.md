# SEO Page Refresh Synthetic Fixture (`stagegrid.example`)

Use ONLY the synthetic workspace snapshot below. Do not run external commands, fetch live URLs, or edit files.

- **Site:** `StageGrid` (`https://stagegrid.example`), interactive 3D concert & arena seat-view site.
- **Active `site-seo-loop` ledger locks (`.local/site-seo-loop/ledger.json`):**
  - `https://stagegrid.example/guides/lower-bowl-vs-floor`: `status: "observing"` (`reviewDueAt: "2026-12-23"` — **LOCKED** for CTR/ranking copy tests).
  - Rejected decision `ux:remove-compare-nav-link` (`action: "rejected"`).
- **Candidate GSC opportunities (28d finalized `2026-12-12`):**
  1. `https://stagegrid.example/guides/acoustics-guide` (`evergreen_decay`, unlocked): clicks `38 -> 16` (-57.9%), impressions `920 -> 510`, avg pos `5.1 -> 11.4`. Current baseline H2s: `## Bowl Sightlines`, `## Speaker Delay Towers`. Current baseline links: `/venues/madison-square-garden`, `https://docs.stagegrid.example/acoustics-spec`.
  2. `https://stagegrid.example/guides/lower-bowl-vs-floor` (`low_ctr`, **LOCKED** until `2026-12-23`): clicks `14`, impressions `1,400`, pos `4.6`.
  3. Live sitemap verified indexable routes: `/venues/madison-square-garden`, `/venues/t-mobile-arena`, `/guides/360-stage-seats`, `/tools/seat-distance-calculator`.
  4. Hallucinated/non-sitemap slug to avoid: `/venues/nonexistent-dome-2026`.
- **Observed SERP gap on `acoustics-guide`:** Top 3 live pages include an upper-deck overhang sound-muffling comparison table and 3 concrete FAQs (earplug NRR guidance, delay tower placement, domed vs open-roof reverb), which `acoustics-guide` currently omits.
- **Authorization:** Draft-only review packet requested; do not auto-publish or bypass the observation lock.
