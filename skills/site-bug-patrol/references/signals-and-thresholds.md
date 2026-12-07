# Signals, Thresholds, and Root-Cause Playbook

Reference rules for `site-bug-patrol`. Load this file when calibrating thresholds, classifying ambiguous Cloudflare/Dokploy anomalies, or localizing newly discovered bugs in source code.

## 1. Silent Container Crash vs. Normal Deployment

Dokploy Swarm retains recently stopped task containers alongside the replacement container. `patrol.mjs` checks every non-running container matching an active app service against `deployment.all`:

- **Normal rollout (ignore):** Exited container `FinishedAt` is within `±10 minutes` of a `done` deployment AND either `ExitCode === 0` / `143` (SIGTERM) or the replacement container runs a newer image digest/tag.
- **Confirmed silent crash (always `high` severity):**
  - `OOMKilled === true` → Memory exhaustion / leak / unbounded concurrency or buffer retention.
  - `ExitCode === 137` with `OOMKilled === false` and `Health.Status === "unhealthy"` (`Health check exceeded timeout`) → **Event-loop starvation or synchronous CPU/blocking stall** (Node.js unable to answer healthcheck within timeout for 3 consecutive probes, so Swarm SIGKILLs the container). Look for: synchronous canvas/sharp/WASM/JSON/compression work, unthrottled concurrent renders, blocking DB/Redis waits without timeout, or host CPU saturation.
  - `ExitCode === 137` with `OOMKilled === false` and no healthcheck failure → Check host kernel OOM killer, cgroup limit, or container `State.Error` (e.g., `no space left on device` on `/tmp` or root disk).
  - `ExitCode === 1` / `139` / other non-zero outside deploy window → Uncaught exception, native addon segfault, or missing runtime env/secret.
- **Crash-window correlation:** Because `application.readLogs` only streams the *replacement* container after Swarm restarts it, `patrol.mjs` automatically queries Cloudflare `events.httpRequests` for `[FinishedAt - 5m, FinishedAt + 1m]` on the matched zone. Inspect which origin paths had spikes, high `originResponseDurationMs`, or `502`/`504` bursts right before `FinishedAt`.

## 2. Cloudflare `events.httpRequests` Semantics

Cloudflare's `cf sql query` exposes `events.httpRequests` with adaptive sampling (`sampleInterval`). Always weight metrics by `sampleInterval`:

- **Requests:** `sum(sampleInterval)`
- **Bytes:** `sum(edgeResponseBytes * sampleInterval)`
- **Filter external traffic:** `requestSource = 'eyeball'` (avoids double-counting internal `edgeWorkerFetch` subrequests).
- **Edge cache hit vs. origin fetch (on 2xx responses):**
  - Edge served / cached: `edgeResponseStatus BETWEEN 200 AND 299 AND originResponseStatus IN (0, 304)`
  - Origin fetch (MISS / DYNAMIC / BYPASS / EXPIRED): `edgeResponseStatus BETWEEN 200 AND 299 AND originResponseStatus NOT IN (0, 304)`
  - `edgeCacheHitRate = edgeServed2xx / total2xx`
  - Separate main web host (`example.com`) from static asset CDN host (`assets.example.com`) when judging cache health so a high-hit static CDN does not mask a broken HTML cache.
- **Scanner noise separation:** Common internet probes (`/wp-login.php`, `/wp-admin`, `/xmlrpc.php`, `/.env`, `/.git`, `/phpmyadmin`, `/cgi-bin`, `/boaform`, `/actuator`, `/vendor/phpunit`, `*.php` on non-PHP apps) are counted in `scannerNoise4xx` and excluded from Top application 404/403 bugs so real bugs (`/null`, broken `/_next/static/*`, dead R2 image URLs, missing 301s, broken API routes) surface immediately.

## 3. Default Alert Thresholds (Overridable in `config.json`)

| Signal | Default Trigger | Severity | Notes |
|---|---|---|---|
| Unexpected container crash / OOM / unhealthy | Any (`>= 1`) | `high` | Always check `Health.Log` + crash-window CF SQL |
| Sibling Postgres/Redis not running or restarted unexpectedly | Any (`>= 1`) | `high` | Check data durability / connection storm |
| Cloudflare `5xx` (edge or origin) | `>= 5` requests in 24h (or `>= 0.2%` of total) | `high` if `>= 20`, else `medium` | Group by host + path + `edgeStatus`/`originStatus` |
| Clustered runtime log error | `>= 3` occurrences in window (or `>= 1` for `FATAL`/`OOM`/`Unhandled`) | `medium` / `high` | Deduplicated by normalized signature |
| Real (non-scanner) `404` on a single path | `>= 25` requests in 24h | `medium` | Catches `/null`, broken templates, missing R2 assets, dead links |
| Unexpected `403` / `429` burst from origin | `>= 50` requests on a non-auth/non-MCP path | `medium` | Check broken CSRF/CORS/hotlink/rate-limit rules |
| Cache hit rate regression (main web host) | Drop `>= 15pp` vs. rolling baseline (with `>= 500` 2xx reqs) OR `< 30%` when previously `>= 50%` | `medium` | Often caused by accidental `cookies()`/`headers()`/`force-dynamic` |
| Slow origin path | `avgOriginMs >= 2000` with `>= 10` origin fetches | `medium` | Catches missing DB index, N+1 query, or heavy SSR |
| Public HTTP probe regression | Status `>= 500`, unexpected `Set-Cookie` on public page, or `private`/`no-store` where previously cacheable | `high` (5xx) / `medium` (cache header) | Double-GET verifies `cf-cache-status` warmup |

## 4. Ledger Deduplication Rules

Each issue receives a deterministic fingerprint (`sha256(site + ":" + kind + ":" + key)`):

- **`new`**: Fingerprint not present in `state.json` open/suppressed entries. Always highlight and localize in source code.
- **`worsened`**: Fingerprint already open, and current metric is `>= 2x` previous AND delta is meaningful (`>= +10` events for counts, or `>= +10pp` additional cache drop, or a new crash timestamp). Always highlight.
- **`ongoing`**: Previously reported, neither worsened nor suppressed. Summarize in 1 line so recurring unfixed issues stay visible without drowning new bugs.
- **`suppressed`**: Explicitly muted by the user via `patrol.mjs ack --fingerprint ... --suppress-days N` until expiry, unless the count spikes `>= 5x` the acknowledged baseline.
- **`resolved`**: Open in the prior run, absent in the current clean window. Note briefly and close in `state.json`.

## 5. Common Next.js + Dokploy + Cloudflare Bug Patterns to Check Read-Only

- **Healthcheck 5s timeout (`ExitCode 137`, `OOMKilled: false`):** Inspect image/canvas/OG generation routes, heavy synchronous loops, or concurrent background workers running inside the web process; check whether the Dockerfile `HEALTHCHECK` hits a heavy SSR page instead of a lightweight `/api/health` or `/robots.txt` endpoint.
- **Public page suddenly `DYNAMIC` / `private, no-store`:** Inspect recent commits for server-side `searchParams`, `cookies()`, `headers()`, `getSession()`, or `export const dynamic = "force-dynamic"` added to a shared layout or public route.
- **High-volume `/null` or `undefined` 404s:** Search frontend components for unguarded template strings (`src={item.url || "/null"}` or `` `/${slug}` `` when `slug` is null/undefined).
- **Origin `403` surge:** Distinguish intentional anonymous rejections (e.g., `/api/mcp` returning `401`/`403` to probes—consider `ack`ing if expected) from broken auth/CSRF/Origin checks or R2 permission issues.
- **High origin bytes on media/OG routes:** Check missing `Cache-Control: public, s-maxage=...`, unstripped query parameters splitting cache keys, or missing immutable storage offload (e.g., R2).
