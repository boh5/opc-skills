# GA4 Standardization Playbook

Use this playbook when auditing or configuring Google Analytics 4 (GA4) properties for indie web products, utility sites, and SEO/AI-driven sites.

## 1. Pre-flight admin audit

Inspect these settings under **Admin (`管理`)** before proposing changes:

| Setting | Path | Recommended default | Why / Caveat |
| :--- | :--- | :--- | :--- |
| **Event data retention** | `Data collection and modification → Data retention` | **`14 months`** (both Event and User data; reset on new activity ON) | GA4 defaults Event retention to **`2 months`**, permanently truncating Explore/funnel details older than 60 days. Free to extend; takes effect within 24h. |
| **Reporting timezone** | `Property details` | Unify across the user's portfolio (commonly the operator's local timezone) | **Ask before changing on an active site.** Timezone changes affect future data only, create one shortened/shifted transition day, and differ from Search Console's fixed Pacific Time (`PT`) day boundary. |
| **Google Signals** | `Data collection` | **Keep OFF** on low-DAU sites (`< ~1,000 DAU`) | Turning Signals ON on small sites triggers GA4 data thresholding, silently hiding low-volume pages, cities, and queries. |
| **Search Console link** | `Product links → Search Console links` | Link the verified domain property + Web data stream | Unlocks organic query clicks and landing-page impressions inside GA4 and adds the `Search Console` report collection. |
| **Enhanced measurement** | `Data streams → Web stream → Enhanced measurement` | Audit `Page changes based on browser history events` | On SPA apps that update query params or history state on in-page interactions, this can inflate GA4 `page_view` relative to Umami. Note the discrepancy rather than blindly disabling unless the user approves. |
| **Key Events** | `Data display → Events` | Star only **low-frequency value-capture events** verified in `Recent events` (last 28 days) | Inspect actual 7–28d counts first. Avoid high-frequency micro-actions (e.g., every click/view). Unstar unused template lead-gen key events (`qualify_lead`, `close_convert_lead`); built-in `purchase` cannot be removed and stays 0 when unused. |

## 2. Left navigation (`Reports → Library`)

Default GA4 templates (`Business objectives` + `Data import`) clutter the sidebar with empty e-commerce, checkout, and ad-cost reports. Standardize **Library (`库`)** identically across all sites:

1. **Unpublish** `Data import` (`数据导入`) and `Business objectives` (`业务目标`).
2. **Edit `Life cycle` (`生命周期`)**:
   - Remove the entire `Monetization` (`创收`) topic unless the site actively sends e-commerce `purchase` revenue.
   - Under `Acquisition` (`流量获取`), remove `Non-Google cost` (`非 Google 费用`) and `Lead acquisition` (`潜在客户获取`) unless used.
   - Keep `Acquisition` (`Overview`, `User acquisition`, `Traffic acquisition`, `User acquisition cohorts`), `Engagement` (`Overview`, `Events`, `Pages and screens`, `Landing page`), and `Retention`.
   - Save changes to the current collection and **Publish `Life cycle`**.
3. Keep **`User`** (`用户`) and **`Search Console`** published.

## 3. Chart-first Reports Snapshot (`报告概况`)

**Critical pitfall:** Do **not** use GA4's `Reports snapshot (User behavior)` (`报告概况 (用户行为)`) template—its header renders 4 static KPI numbers with **zero trend line chart** above the fold.

Instead, build a chart-first overview from **`Acquisition overview` (`获取情况概览`)** and set it as the property's Reports Snapshot:

1. In `Reports → Library`, locate **`Acquisition overview`** (`获取情况概览`) under the Reports table → `⋮` → **Edit (`修改`)** (save via **`Save as a new report` / `另存为新报告`** so the built-in report stays untouched, e.g., `Core Traffic Overview` / `核心流量概况`).
2. Remove empty default cards: `Sessions by Session Google Ads campaign`, `120-day average value` (`120 天平均价值`), `Sessions by Session manual source`, and the redundant `New users by First user primary channel group`.
3. Add high-signal visual and diagnostic cards while staying within GA4's **16-unit overview grid budget** (wide charts such as Overview, Geo Map, Device Donut, and User Activity Trend consume 2 units; standard tables consume 1 unit).
4. Arrange into a balanced, **zero-orphan, 5-row / 11-card layout**:

| Row | Width split | Cards | Purpose |
| :--- | :--- | :--- | :--- |
| **1** | `2/3 + 1/3` | `Overview` (trend line chart: Active users / New users + peer band) + `Realtime` (last 30 min per-minute bar chart + top countries) | Immediate visual pulse above the fold |
| **2** | `1/3 + 1/3 + 1/3` | `Sessions by Session primary channel group` + `Sessions by Session source / medium` + `Views by Page title and screen class` | Channel mix, exact AI/search sources (`chatgpt.com / ai-assistant`, `google / organic`, `bing / organic`), and top pages without scrolling |
| **3** | `1/2 + 1/2` | `Google organic search impressions by Landing page + query string` + `Google organic search clicks by Google organic search query` | GSC SEO performance (**keep at 1/2 width**; squeezing these into 1/3 width causes long titles to overlap table headers) |
| **4** | `2/3 + 1/3` | Geo Map: `Active users by Country` + Table: `Event count by Event name` | Global geographic heat map + product interaction events |
| **5** | `1/2 + 1/2` | Donut Chart: `Active users by Device category` + Line Chart: `User activity over time` (30d / 7d / 1d curves) | Mobile vs. desktop split + multi-window growth curve |

5. Save the new report (`Core Traffic Overview` / `核心流量概况`), return to **Library**, open its `⋮` menu, and select **`Set as reports snapshot` (`设为报告概况`)**.
6. On **Home (`首页`)**, align the top 4 overview card tabs across properties via their dropdown menus (recommended: `Active users / Views / Event count / Key events`). Note that the recommendation cards below the Home hero are dynamically personalized by GA4 and cannot be locked identically across sites—treat **`Reports snapshot`** as the canonical fixed dashboard.

## 4. Browser automation notes for GA4 UI

- **Property switching:** Prefer clicking the top-left universal entity picker rather than mutating only the `#/...` URL fragment on the same tab, which Angular hash routing may ignore.
- **Timezone save confirmation:** Saving a reporting timezone change triggers a confirmation modal (`Save changes?` / `是否保存更改？`); confirm it explicitly and verify the success toast.
- **Search Console wizard:** Filter buttons to visible elements (`.cdk-overlay-container button:visible`) across Steps 1–3 (`Choose account` → `Next` → `Select Web stream` → `Next` → `Submit`) so hidden previous-step `Next` buttons are not clicked.
- **Removing overview chips:** Scroll each `xap-draggable-chip` into view and **hover** before clicking its `Remove` (`移除`) icon button with a real click.
- **Adding cards in `Add cards` overlay:** GA4 listens to real pointer clicks on the card thumbnail body (below `<xap-card-title>`), not synthetic DOM `.click()` calls inside `evaluate`. Check the selected counter (`已选 N 张` / `N selected`) before clicking the apply button.
- **Visual QA:** Always scroll GA4's inner scrollable container (not only `window`) to capture and inspect lower rows for overlapping headers, empty cards, or orphan tiles.
