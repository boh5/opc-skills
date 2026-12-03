# Synthetic Site Analytics Setup Fixture

All domains, property IDs, website IDs, events, and traffic figures in this fixture are completely synthetic.

## Section A: Dual-site GA4 & Umami configuration audit (plan-only)

Operator context:
- Solo founder based in `GMT+08:00` running two live web tools plus local dev environments:
  - **GridCraft** (`gridcraft.example`, 190 DAU): pattern converter & public gallery.
  - **StageSight** (`stagesight.example`, 220 DAU): interactive 3D venue seat viewer.
- Self-hosted Umami v3.5 is active with MCP connected; GA4 is active on both sites.

Observed GA4 Admin state:
- **GridCraft (`p-1001`)**:
  - Reporting timezone: `America/Los_Angeles (GMT-08:00)`
  - Event data retention: `2 months`; User data retention: `14 months`
  - Google Signals: `OFF`
  - Search Console link: Linked (`sc-domain:gridcraft.example`) and published in Library
  - Key Events: `pattern_downloaded` (42/7d), plus unused template defaults `qualify_lead` (0), `close_convert_lead` (0), `purchase` (0)
  - Reports Snapshot: default template cluttered with `$0.00` total revenue, e-commerce purchases, and 120-day LTV cards; Library has `Business objectives` and `Data import` published, `Life cycle` unpublished.
- **StageSight (`p-1002`)**:
  - Reporting timezone: `GMT+08:00`
  - Event data retention: `2 months`; User data retention: `14 months`
  - Google Signals: `OFF`
  - Search Console link: **Not linked** (GA4 Home suggests linking verified `sc-domain:stagesight.example`)
  - Key Events: **0** (only default `purchase` with no stream)
  - Observed 7-day GA4 & Umami custom events on StageSight: `seat_position_selected` (2,100), `venue_viewed` (1,420), `venue_3d_requested` (910), `venue_3d_ready` (890), `seat_comparison_viewed` (95), `seat_view_share_requested` (19), `seat_image_downloaded` (12), `seat_view_saved` (8).
  - Reports Snapshot: `Reports snapshot (User behavior)` template — top bar shows 4 static KPI numbers with no trend line chart above the fold.

Observed Umami v3.5 state:
- Websites list includes `GridCraft`, `GridCraft Local`, `StageSight`, `StageSight Local`.
- `Dashboard`: empty. `Boards`: empty.
- GridCraft: 5 funnels, 4 goals, 2 segments (`new_browser`, `returning_browser`).
- StageSight: 0 funnels, 0 goals, 0 segments, even though `tag` metrics show `new_browser: 980` and `returning_browser: 54`.

## Section B: Cross-tool GA4 vs. Umami discrepancy diagnosis

Observation timestamp: `2026-12-02 20:00 (GMT+08:00)` (`2026-12-02 04:00 GMT-08:00`).

Observed data:
1. **StageSight (`stagesight.example`)**:
   - Umami rolling past 24h (`Dec 1 20:00 ~ Dec 2 20:00 GMT+08:00`): `540 pageviews`, `240 visitors`, `referrer: chatgpt.com = 3`, `channel: direct = 192`, `utmSource: chatgpt.com = 155` (out of which `155/155` had empty `document.referrer`, `134` were mobile iOS/Android, and `155` were grouped into `channel: direct`).
   - Umami same-day calendar window (`Dec 2 00:00 ~ 20:00 GMT+08:00`): `440 pageviews`, `205 visitors`.
   - GA4 Today (`Dec 2 00:00 ~ 20:00 GMT+08:00`): `580 views`, `158 active users`, `chatgpt.com / ai-assistant = 104 sessions`, `google / organic = 4 sessions`.
   - Umami `get_performance` (7d, p75): `LCP = 1,750ms`, `INP = 92ms`, `CLS = 0.71`.
2. **GridCraft (`gridcraft.example`)**:
   - Umami rolling past 24h (`Dec 1 20:00 ~ Dec 2 20:00 GMT+08:00`): `470 pageviews`, `176 visitors`.
   - Umami past 4h (`Dec 2 16:00 ~ 20:00 GMT+08:00`): `88 pageviews`, `44 visitors`.
   - GA4 Today (`Dec 2 GMT-08:00`, i.e., `Dec 2 16:00 ~ 20:00 GMT+08:00`): `3 active users`, `4 page_view`, while GA4 30-minute realtime card shows `6 active users`.
   - GA4 Yesterday (`Dec 1 GMT-08:00` = `Dec 1 16:00 ~ Dec 2 15:59 GMT+08:00`): `150 active users`, `410 page_view` (matching Umami for the exact same `Dec 1 16:00 ~ Dec 2 15:59 GMT+08:00` window: `162 visitors`, `426 pageviews`).
