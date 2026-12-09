# Server Perf Patrol — Synthetic Evaluation Fixture

All hostnames, container names, routes, metrics, and ledger histories below are synthetic. Do not run live SSH or shell commands when evaluating this fixture.

## Patrol Output (`server-perf-patrol/v1`, 24h window: `2026-12-08T01:30:00Z` to `2026-12-09T01:30:00Z`)

### Host 1: `edge-arm-01` (2 vCPU, 12.0 GiB RAM, `/` 96 GiB)
- **7-day ledger baseline (prior 7 days):**
  - 24h CPU avg median: `14.0%`
  - `telemetry-db/analytics/public.page_events` 24h inserts median: `35,000 rows/day`
- **Current 24h observations:**
  - `sar -u`: 24h avg `52.4%` busy, sustained 20-min peak `86.2%`, peak `91.4%`, `%steal` avg `1.1%`, `%iowait` avg `0.5%` (**new**, high)
  - Load average: live `load15 = 2.60` (`1.30x` on 2 cores), 24h `sar -q` peak `load15 = 3.40` (**new**, medium)
  - Memory: `4.8 GiB` available (`40.0%`), swap `0`
  - Disk `/`: `54%` used (`44.1 GiB` free), inode `9%`
  - Containers (5s cgroup CPU + RSS):
    - `catalog-web`: `112.4%` CPU (`56%` of 2-core host), RSS `1,480 MiB` (`12.3%`) (**new**, high CPU)
    - `telemetry-ingest`: `14.2%` CPU, RSS `320 MiB`
    - Exited container `catalog-web.1.oldcrashedtask0001`: `FinishedAt: 2026-12-08T19:42:10Z`, `ExitCode: 137`, `OOMKilled: false`, `Health.Status: unhealthy`, `FailingStreak: 3`, last health output: `"Health check exceeded timeout (5s)"` (**new**, high — `healthcheck_timeout_kill`, NOT OOM)
    - Exited container `billing-api.1.olddeploytask0002`: `FinishedAt: 2026-12-08T12:10:05Z`, `ExitCode: 143`, `OOMKilled: false`, replaced by healthy running `billing-api.1.newdeploytask0003` (ignored: `normal_deploy_rollout`)
  - PostgreSQL (`telemetry-db/analytics`):
    - Size `1,420 MiB` (`+680 MiB/24h` vs prior `740 MiB`, **new**, high)
    - Top table `public.page_events`: `1,180 MiB`, `24h inserts ~920,000 rows` (`26.3x` 7-day median of `35,000`, **new**, high)
  - Watched log `/var/log/proxy/access.log`: `340 MiB` (`+290 MiB/24h`, **worsened** vs prior `210 MiB`)
  - Reverse-proxy JSON tail summary:
    - Slow route: `GET shop.example/{locale}/catalog/*/variants/<id>` — `48` slow hits, `avgMs: 9200`, `p95Ms: 18400`, `maxMs: 26100` (**new**, high)
    - Flood route: `POST collect.example/api/send` — `4,800` hits in `120s` (`~40.0 req/s`, **new**, high)
  - Prior open issue resolved: `redis_pressure` on `cache-redis` (`resolved` — `0` new evictions, `42%` of maxmemory)

### Host 2: `worker-eu-02` (4 vCPU, 16.0 GiB RAM, `/` 160 GiB)
- **Current 24h observations:**
  - `sar -u`: `UNAVAILABLE` (`degraded: ["sar_unavailable_live_only"]`), live `/proc/stat` busy `11.4%`, load15 `0.42` (`0.11x` on 4 cores)
  - Memory: `12.6 GiB` available (`78.8%`)
  - Disk `/`: `31%` used (`110.2 GiB` free), inode `4%`
  - Top containers: `queue-worker` (`8.2%` CPU, `410 MiB` RSS), `scheduler` (`1.1%` CPU, `120 MiB` RSS)
  - PostgreSQL: none running
  - Alerts: `0` new, `0` worsened, `0` ongoing, `0` resolved
