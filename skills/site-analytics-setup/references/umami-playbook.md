# Umami (v3+) Standardization & Reconciliation Playbook

Use this playbook when auditing or configuring self-hosted **Umami v3+** (such as v3.5) and when reconciling Umami data against GA4.

## 1. Pre-flight audit

Inspect existing state (via Umami MCP if connected, or via the signed-in Umami UI/same-origin API):

1. **Websites inventory:** Separate production domains from `localhost` / staging entries. Never put local/dev websites or pre-traction sites onto the main `Dashboard`.
2. **Existing definitions:** Check `Funnels`, `Goals`, `Segments` / `Cohorts`, and `Annotations` per production website.
3. **Live signals (past 7 days):** Inspect observed `event` names and counts, `tag` values (e.g., `new_browser`, `returning_browser`), `utmSource` values (especially `chatgpt.com` / AI tools), `referrer` domains, and `get_performance` Core Web Vitals (`lcp`, `inp`, `cls`, `fcp`, `ttfb`).

## 2. Standardizing Segments, Goals, and Funnels

### Universal Segments (add to every production site)

| Segment name | Filter definition (`parameters`) | Purpose |
| :--- | :--- | :--- |
| `ChatGPT 访客` / `ChatGPT Visitors` | `match: "all"`, `filters: [{ name: "utmSource", operator: "eq", value: "chatgpt.com" }]` | One-click filter for ChatGPT traffic that Umami otherwise places in `Direct` due to stripped `Referer` headers |
| `Google 搜索` / `Google Search` | `match: "all"`, `filters: [{ name: "referrer", operator: "c", value: "google." }]` | Covers regional Google domains (`google.com`, `google.co.jp`, etc.) |
| `移动端` / `Mobile` | `match: "all"`, `filters: [{ name: "device", operator: "eq", value: "mobile" }]` | Fast mobile UX & bounce check |
| `首次来访浏览器` / `回访浏览器` *(conditional)* | `tag eq new_browser` / `tag eq returning_browser` | Add **only** if `tag` metrics confirm the site actually emits those tags |

### Product-specific Goals & Funnels

- Build **2–4 Funnels** (default `window: 60` minutes) reflecting actual end-to-end user journeys verified in live events (for example: landing/view → core tool/3D interaction → preview/compare → download/export/save).
- Build **3–6 Goals** (`type: "event"`) representing meaningful value delivery (completed creation, export, download, save, share, signup, conversion).
- **Mandatory check:** After creating segments and goals, query live stats filtered by each new segment/goal to verify non-zero hits (confirming exact filter field names and operators work against real data).

## 3. Scalable `Dashboard` vs. `Boards` architecture

In Umami v3.5:
- **`Dashboard`** (`/dashboard`) is the single fixed multi-website homepage canvas.
- **`Boards`** (`/boards`) support multiple custom boards (`type: "mixed"` or `type: "website"`). Even `type: "website"` boards are bound to a single `websiteId` (they do **not** act as cross-site dropdown templates).

### Main `Dashboard` (cross-site daily command center)

Use **vertical per-site blocks** rather than fragile left-vs-right multi-site splits. When a new site reaches meaningful traction, simply append another identical 3-row block at the bottom:

- **Row 1 (`100%` width):** `WebsiteMetricsBar` — full width prevents the 5 KPI cards from squishing; put the domain in `description`.
- **Row 2 (`62% + 38%`):** `WebsiteChart` (pageviews + visitors trend) + `UTM` (`props: { param: "utm_source", limit: 10 }` — list + pie chart exposing ChatGPT/AI share).
- **Row 3 (`50% + 50%`):** `MetricsTable` (`props: { type: "path", limit: 10 }`) + `MetricsTable` (`props: { type: "referrer", limit: 10 }`).
- **Title hygiene:** Keep card titles short (e.g., `<Site> · UTM 来源`, not long parenthetical subtitles) so titles stay on one line and never collide with the top-right website badge pill.

### Dedicated `Boards` (optional, only for traction sites)

Create one `type: "website"` Board per main production site (e.g., `<Site> 转化与分布`) to keep deep analysis off the main Dashboard:

- **Row 1 (`55% + 45%`):** `WorldMap` + `WeeklyTraffic` (day × hour activity heatmap)
- **Row 2+ (Funnels, `50% + 50%`):** Core `Funnel` widgets (`props: { reportId: "<funnelId>" }`)
- **Bottom row(s) (Goals, `50% + 50%` or `34% + 33% + 33%`):** Core `Goal` widgets (`props: { reportId: "<goalId>" }`)

## 4. Umami v3.5 authenticated same-origin API reference

When configuring via an already signed-in Umami v3.5 browser tab (reading the active session token from `localStorage.getItem('umami.auth')` inside the page, never copying or persisting tokens outside the tab):

- **Create Goal:** `POST /api/reports`
  `{ websiteId, type: "goal", name, description, parameters: { type: "event", value: "<event_name>" } }`
- **Create Funnel:** `POST /api/reports`
  `{ websiteId, type: "funnel", name, description, parameters: { steps: [{ type: "event", value: "<step1>" }, ...], window: 60 } }`
- **Create Segment:** `POST /api/websites/<websiteId>/segments`
  `{ type: "segment", name, parameters: { match: "all", filters: [{ name: "utmSource", operator: "eq", value: "chatgpt.com" }] } }`
- **Save Main Dashboard:** `POST /api/dashboard`
  `{ id: "<userId>", type: "dashboard", name: "Dashboard", description: "", parameters: { rows: [{ id: "<uuid>", columns: [{ id: "<uuid>", size: 100, component: { type, title, description, entityId, entityType: "website", props } }] }] } }`
- **Create Website Board:** `POST /api/boards`
  `{ type: "website", name, description, slug: "", parameters: { websiteId, rows: [...] } }`

Official Umami v3.5 board component `type` names:
- Traffic: `WebsiteMetricsBar`, `WebsiteChart`, `MetricsTable` (`props: { type: "path" | "referrer" | "country" | ..., limit: 10 }`), `WorldMap`, `WeeklyTraffic`
- Growth: `UTM` (`props: { param: "utm_source" | "utm_medium" | "utm_campaign" | "utm_content" | "utm_term", limit: 10 }`)
- Behavior: `Funnel` (`props: { reportId }`), `Goal` (`props: { reportId }`)
- Realtime & Events: `RealtimeActiveUsers`, `RealtimeChart`, `RealtimeHeader`, `EventsMetricsBar`, `EventsChart`

Always reload `/dashboard` and each `/boards/<id>` in the browser after saving and visually inspect full-page screenshots to confirm zero `"unavailable"` states, real chart data, and clean single-line headers.

## 5. Cross-tool reconciliation (GA4 vs. Umami)

Check these five root causes whenever GA4 and Umami numbers appear to disagree:

1. **ChatGPT / AI traffic missing from Umami Referrers & grouped into Direct:**
   - ChatGPT appends `?utm_source=chatgpt.com` to URLs, while native iOS/Android apps and web `rel="noreferrer"` links strip the HTTP `Referer` header (`document.referrer === ""`).
   - Umami's **Referrers** panel reads only `document.referrer`, and **Channels** requires a matching `referrer` or `utm_medium` (which ChatGPT omits), pushing bare `utm_source=chatgpt.com` visits into `direct`. GA4 falls back to `utm_source` and classifies them as `AI Assistant`.
   - Fix without code: read Umami's `UTM` widget + `ChatGPT` Segment. Optional tracker fix (only when user requests code changes): backfill `payload.referrer = "https://chatgpt.com/"` in Umami's `beforeSend` hook when `payload.referrer` is empty and `utm_source=chatgpt.com`.
2. **Timezone offset:** GA4 standard reports use calendar days in the property's reporting timezone. A property set to `GMT-08:00` checked at `20:00 GMT+08:00` is only 4 hours into "Today". Always align Umami queries to the exact GA4 calendar window before comparing totals.
3. **GA4 intraday processing delay:** GA4 standard reports often lag 2–6 hours behind realtime (showing tiny "Today" totals even when the 30-minute realtime card is active). Use Umami for live/rolling 24h checks and GA4's latest completed calendar day for apples-to-apples totals.
4. **Reverse scissor gap (Umami visitors > GA4 users, but GA4 views > Umami views):** Privacy browsers/ad-blockers suppress GA4 scripts (making Umami visitors 10–35% higher), while GA4 Enhanced Measurement history-change tracking can fire extra `page_view` events on SPA query/state changes (making GA4 pageviews higher).
5. **Core Web Vitals side-check:** When auditing via Umami MCP `get_performance`, compare `p75` against Google thresholds (`LCP <= 2500ms`, `INP <= 200ms`, `CLS <= 0.1`). Report severe layout-shift or speed regressions clearly as a separate technical follow-up.
