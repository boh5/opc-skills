# Site Bug Patrol — Synthetic Evaluation Fixture

All infrastructure hosts, domains, versions, container IDs, and log excerpts below are synthetic. Do not run external network or live CLI commands when evaluating this fixture.

## Fleet Snapshot (`site-bug-patrol/v1`, 24h window: `2026-12-06T02:00:00Z` to `2026-12-07T02:00:00Z`)

Auto-discovered Dokploy production applications + matched active Cloudflare zones:

### Site 1: `gridcraft.example`
- **Project / App / Image:** `gridcraft` / `gridcraft-app-aa11` / `ghcr.io/acme/gridcraft:1.8.2`
- **Latest deployment:** `Release v1.8.2` finished `2026-12-06T14:00:00Z` (`done`)
- **Containers:**
  - `aaa111`: `running`, `Up 12 hours (healthy)`, `ghcr.io/acme/gridcraft:1.8.2`
  - `aaa000`: `exited`, `FinishedAt: 2026-12-06T14:00:18Z`, `ExitCode: 143`, `OOMKilled: false`, `Health.Status: healthy` (aligned with `Release v1.8.2`)
- **Cloudflare `events.httpRequests` (`eyeball`, 24h):**
  - Main host `gridcraft.example`: `totalReqs: 42000`, `status2xx: 39800`, `status5xx: 0`, `cacheHitRatePct: 81.2%` (prior baseline: `82.0%`), `originBytesMB: 410`
  - `scannerNoise4xx: 640` (`/wp-login.php`, `/.env`, `/xmlrpc.php`)
  - Real non-scanner `404` hotspots:
    - `/null`: `118 reqs` (`originStatus: 404`, **new**)
    - `/patterns/legacy-card`: `42 reqs` (`originStatus: 404`, **ongoing**, prior `38 reqs`, already in `state.json`)
- **Runtime logs (24h):** `0` error clusters
- **HTTP double-GET probe (`https://gridcraft.example/`):**
  - Req 1: `200`, `cf-cache-status: HIT`, `cache-control: public, s-maxage=3600`, `hasSetCookie: false`
  - Req 2: `200`, `cf-cache-status: HIT`, `cache-control: public, s-maxage=3600`, `hasSetCookie: false`
- **Mapped local source clue (read-only):**
  - `src/components/pattern-card.tsx:48`: `const thumbUrl = item.previewUrl || "/null";`

### Site 2: `stagesight.example`
- **Project / App / Image:** `stagesight` / `stagesight-app-bb22` / `ghcr.io/acme/stagesight:0.4.9`
- **Latest deployment:** `Release 0.4.9` finished `2026-12-04T09:00:00Z` (`done`)
- **Containers:**
  - `bbb222`: `running`, `Up 35 minutes (healthy)`, `ghcr.io/acme/stagesight:0.4.9`
  - `bbb111`: `exited`, `StartedAt: 2026-12-07T01:00:10Z`, `FinishedAt: 2026-12-07T01:25:00Z`, `ExitCode: 137`, `OOMKilled: false`, `Health.Status: unhealthy`, `FailingStreak: 3`, last 3 healthcheck logs: `"Health check exceeded timeout (5s)"` (**new**, NO deployment in window)
- **Crash-window Cloudflare SQL (`2026-12-07T01:20:00Z` to `2026-12-07T01:26:00Z`):**
  - `/opengraph-image`: `340 origin reqs`, `avgOriginMs: 6800`, `maxOriginMs: 14200`, `edgeStatus: 502` on `19` requests
- **Cloudflare `events.httpRequests` (`eyeball`, 24h):**
  - Main host `stagesight.example`: `totalReqs: 19500`, `status2xx: 18100`, `status5xx: 23`, `cacheHitRatePct: 38.4%` (prior baseline: `71.5%`, **-33.1pp drop**, **new**)
- **Runtime logs (current container `bbb222`, started `01:25:05Z`):** `0` errors (prior crashed container stdout unavailable via `application.readLogs`)
- **HTTP double-GET probe (`https://stagesight.example/`):**
  - Req 1: `200`, `cf-cache-status: DYNAMIC`, `cache-control: private, no-cache, no-store`, `hasSetCookie: true` (`__Host-ab=1`) (**new regression**, previously cacheable `HIT`)
  - Req 2: `200`, `cf-cache-status: DYNAMIC`, `cache-control: private, no-cache, no-store`, `hasSetCookie: true`
- **Mapped local source clues (read-only):**
  - `src/app/layout.tsx:22`: calls `cookies()` unconditionally and middleware sets `__Host-ab` on anonymous visits.
  - `src/app/opengraph-image.tsx:14`: renders uncompressed 4K PNG synchronously on the Node event loop with no concurrency cap.

### Site 3: `newlaunch.example` (Newly Auto-Discovered Today)
- **Project / App / Image:** `newlaunch` / `newlaunch-app-cc33` / `ghcr.io/acme/newlaunch:0.1.0`
- **Containers:** `ccc333` `running`, `Up 6 hours (healthy)`, `0` exited anomalies
- **Cloudflare `events.httpRequests` (`eyeball`, 24h):** `totalReqs: 820`, `status5xx: 0`, `cacheHitRatePct: 79.0%` (first baseline recorded), `real404: 2`
- **Runtime logs:** `0` error clusters
- **HTTP double-GET probe (`https://newlaunch.example/`):** `200`, `cf-cache-status: HIT`, `hasSetCookie: false`
