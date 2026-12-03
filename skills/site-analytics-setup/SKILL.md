---
name: site-analytics-setup
description: Audit, standardize, and verify Google Analytics 4 (GA4) and self-hosted Umami (v3+) setups for existing or newly launched websites, plus diagnose cross-tool traffic discrepancies. Use for GA4 retention, timezone, Search Console linkage, key events, library cleanup, and chart-first report snapshots; Umami funnels, goals, segments, scalable multi-site Dashboards, and single-site Boards; or reconciling GA4 vs. Umami metrics (ChatGPT/AI referral attribution, timezone offsets, intraday lag, SPA pageviews, and Core Web Vitals). Do not use for competitor site reverse-engineering, SEO idea discovery, or social promotion.
metadata:
  version: "0.1.0"
---

# Site Analytics Setup

Standardize GA4 and self-hosted Umami (v3+) for one-person-company websites so every launched site shares the same clean, chart-first, verifiable analytics baseline without manual dashboard sprawl.

## Honor explicit invocation and boundaries

If this Skill was explicitly invoked, keep it active for the task. When an input is explicitly synthetic or a fixture, stay strictly within that fixture and do not invent external observations or live configuration changes.

Never hardcode or copy one project's domains, GA4 property IDs, Umami website IDs, self-hosted analytics hostnames, email addresses, or credentials into another project or into reusable Skill files. Discover target domains, IDs, and analytics URLs from the current brief, workspace code/config, authorized MCP tools, or the user's already signed-in browser session.

## Choose the operating mode

Match the user's requested mode before taking action:

- **Audit / Plan (default when writes are not explicitly authorized):** Inspect current GA4 and/or Umami configurations and recent real traffic/events read-only. Present a concise, evidence-backed plan and ask only for owner decisions that materially change the outcome (for example: unifying a legacy reporting timezone, confirming which low-frequency events count as conversions, or whether to add per-site Umami Boards). Do not mutate settings in plan mode.
- **Setup / Configure (when explicitly authorized):** Execute the approved GA4 and/or Umami setup using authorized APIs, MCP tools, or an already signed-in browser session. Never bypass logins, 2FA, or CAPTCHAs; hand interactive authentication to the user. Preserve existing custom reports unless removal was approved, and close temporary browser tabs when done.
- **Check / Diagnose:** Reconcile traffic or attribution across GA4 and Umami over strictly matched calendar and timezone windows, diagnose metric discrepancies, and report observed numbers separately from inferred causes.

This Skill works for dual-stack **GA4 + Umami** setups as well as **GA4-only** or **Umami-only** sites.

## Dual-stack division of labor

When both platforms are active, keep each tool focused on what it does best instead of duplicating every widget twice:

- **Umami (self-hosted + optional MCP):** Real-time monitoring, rolling 24-hour swings, ad-blocker-resilient pageviews/visitors, product funnels and goals, audience segments, heatmaps, session replays, Core Web Vitals, and direct agent/MCP queries.
- **GA4:** AI-assistant attribution (such as `chatgpt.com / ai-assistant` even when HTTP `Referer` is stripped), native Google Search Console query and landing-page integration, long-term cohort retention, and future ad/monetization ecosystem integrations.

## Pre-flight audit (never guess)

Before recommending or creating Key Events, Goals, Funnels, Segments, or Boards, inspect actual live configuration and recent traffic (typically the past 7–28 days):

1. **Observed custom events & volumes:** Check which events actually arrive in GA4 and Umami and how often they fire. Never mark high-frequency navigation or micro-click events (hundreds or thousands of triggers per week) as conversion Key Events when rare value-capture events (download, export, save, share, signup, purchase) exist.
2. **Timezone & retention hygiene:** Check each GA4 property's reporting timezone and event data retention. Flag default `2 months` event retention for upgrade to `14 months`. Check whether multiple properties use inconsistent timezones before comparing "Today" or "Yesterday".
3. **Low-DAU signal & thresholding risk:** On low-traffic sites (roughly `< 1,000` daily active users), do **not** blindly turn on Google Signals—it can trigger GA4 data thresholding that hides long-tail pages, cities, and queries.
4. **Product links & navigation clutter:** Check whether Search Console is actually linked and published in GA4's Library, and identify empty default e-commerce/lead-gen/ad-import collections or cards.
5. **Existing Umami assets & tags:** List production vs. local/dev websites, existing funnels, goals, segments, and tracked tags (such as `new_browser` / `returning_browser`) plus UTM parameters (`utm_source`) and Core Web Vitals (`get_performance` when available).

## Execute the platform playbooks

Load the relevant reference file on demand:

- For GA4 retention, timezone tradeoffs, Search Console linking, Key Events, Library cleanup, and the chart-first 11-card Reports Snapshot layout (avoiding the chart-less "User behavior" template), read [references/ga4-playbook.md](references/ga4-playbook.md).
- For Umami v3+ Funnels, Goals, Segments (`ChatGPT Visitors`, `Google Search`, `Mobile`, browser tags), scalable vertical per-site `Dashboard` design, single-site `Boards`, exact same-origin API/component schemas, and GA4-vs-Umami discrepancy diagnosis, read [references/umami-playbook.md](references/umami-playbook.md).

## Mandatory verification before reporting done

A button click, toast, or HTTP `200` response is **not** completion proof:

1. **Data verification:** Re-read saved settings and run at least one live query (via Umami MCP, API, or fresh page reload) confirming that newly created segments, goals, and funnels match real traffic—or explicitly report when a newly linked Search Console integration or newly starred GA4 Key Event needs 24–48 hours to accumulate data.
2. **Visual verification:** Open every modified GA4 Reports Snapshot, Umami `Dashboard`, and Umami `Board` in view mode and inspect screenshots (both above the fold and scrolled lower sections). Confirm that:
   - Trend charts render above the fold (no flat-number-only overview).
   - No card shows `"unavailable"`, `"no longer available"`, or unintended empty `$0.00` / `"No data available"` placeholders.
   - Card titles do not collide with website badges or table headers (shorten long titles or widen narrow cards if needed).
   - Every row is cleanly balanced without awkward orphan cards.
3. **Cleanup:** Close temporary browser tabs opened during setup or inspection unless the user asked to keep them open.

## Deliver concisely

Lead with a compact summary table comparing before vs. after (or proposed actions in plan mode), direct links to configured dashboards/boards when authorized, verified data hits, and explicit caveats:

- State timezone transition effects (history is not retroactively recalculated; the switch day has a shortened/shifted window; GSC daily reports remain on Pacific Time).
- Separate incidental health observations (such as Core Web Vitals `CLS` or `LCP` regressions) from completed configuration work.
- Never claim ranking, traffic, or conversion improvements from analytics configuration.
