# Signals, Thresholds, and Diagnosis Playbook

Reference rules for `server-perf-patrol`. Load this file when calibrating thresholds, interpreting borderline host metrics, or tracing a newly triggered performance alert.

## 1. Scale-Invariant Default Thresholds

All thresholds live in `DEFAULT_CONFIG.thresholds` inside `scripts/patrol.mjs` and can be overridden globally or per host in `<workspace>/.server-perf-patrol/config.json`.

| Signal | Default Trigger | Severity | Notes |
|---|---|---|---|
| 24h CPU average (`sar -u`) | `>= 45%` busy (`100 - %idle`) | `high` if `>= 70%`, else `medium` | Uses full `--hours` sliding window across yesterday + today sysstat files |
| Sustained CPU spike (`sar -u`) | Any `>= 2` consecutive intervals (~20 min) `>= 75%` busy | `high` if `>= 85%`, else `medium` | Catches mid-day storms that average out over 24h |
| CPU baseline drift (ledger) | 24h avg `>= 25%` AND `>= 2.0x` rolling 7-day median (`>= 3` prior days) | `medium` | Catches gradual load creep before hitting hard ceilings |
| Hypervisor CPU steal (`sar -u`) | 24h avg `%steal >= 5%` OR peak `%steal >= 15%` | `medium` (`high` if avg `>= 15%`) | Indicates noisy-neighbor VM throttling on shared cloud hosts |
| Disk I/O wait (`sar -u`) | 24h avg `%iowait >= 10%` OR peak `%iowait >= 25%` | `medium` (`high` if avg `>= 20%`) | Indicates storage saturation, swapping, or heavy DB checkpointing |
| Load average (`load15 / cpuCores`) | Live `load15 / cores >= 1.0` OR 24h `sar -q` max `ldavg-15 / cores >= 1.5` | `high` if live `>= 1.5`, else `medium` | Automatically scales across 1-core, 2-core, 4-core, and larger hosts |
| Hot container / process CPU | Live CPU `>= 25%` of total host cores (e.g. `>= 50%` on 2-core, `>= 100%` on 4-core) | `high` if `>= 50%` of host cores, else `medium` | Measured over `--sample-seconds` cgroup delta (falls back to `docker stats` / `ps`) |
| Low available memory | Available RAM `< 15%` of total OR `< 1024 MiB` | `high` if `< 8%` or `< 512 MiB`, else `medium` | Uses `free -b` `available` column (correctly counts reclaimable page cache) |
| Swap pressure | `swapTotal > 0` AND `swapUsed >= 50%` | `medium` (`high` if `>= 80%`) | Ignored cleanly on swapless hosts |
| High container RSS | Single non-excluded container RSS `>= 15%` of host RAM (or explicit `containerMemWarnMiB`) | `medium` (`high` if `>= 25%`) | Ignores user-excluded ephemeral builders (e.g., `buildx_buildkit`) |
| Container memory creep (ledger) | Monotonic RSS growth across `>= 3` consecutive runs AND total rise `>= +30%` AND `>= +150 MiB` | `medium` | Catches slow memory leaks well before OOM |
| Container unhealthy / unexpected exit | `Health == unhealthy`, `State == restarting`, `OOMKilled == true`, `ExitCode == 137` + `FailingStreak >= 1`, or non-zero non-`143` exit within `--hours` | `high` | Ignores clean `0`/`143` exits when a newer healthy container of the same service is running |
| Disk / inode utilization | Real mount used `>= 75%` (bytes or inodes) OR `>= +5pp` jump in 24h | `high` if `>= 85%`, else `medium` | Ignores virtual mounts (`tmpfs`, `overlay`, `squashfs`, `/boot/efi`) |
| Watched / proxy log file size | Size `>= 200 MB` OR growth `>= 200 MB/24h` | `high` if `>= 500 MB`, else `medium` | Catches unrotated reverse-proxy or application logs |
| PostgreSQL DB size / growth | DB size `>= 2048 MB` OR 24h growth `>= 200 MB` (or `>= +25%` and `>= +100 MB`) | `medium` (`high` if `>= 500 MB/24h` or `>= 5120 MB`) | Auto-discovered across running Postgres containers |
| PostgreSQL table insert spike / bloat | 24h `n_tup_ins` `>= 3x` 7-day median AND `>= 50,000` rows; OR `deadPct >= 30%` with `>= 100k` dead rows and `>= 50 MB` | `medium` (`high` if `>= 500k` rows/day) | Generic `pg_stat_user_tables` check—catches runaway event/audit tables in any app |
| PostgreSQL active / slow queries | `longestActiveQuerySec >= 30` OR `activeConns / maxConns >= 0.70` | `high` if `>= 120s` or `>= 0.85`, else `medium` | Uses read-only `pg_stat_activity` with a 3s statement timeout |
| Redis memory / eviction pressure | New `evicted_keys` since last run (`> 0`) OR (`maxmemory > 0` and `used/max >= 85%`) | `medium` (`high` if `>= 95%`) | Skips auth-protected Redis cleanly and notes collector status |
| Reverse-proxy slow route | Generalized route has `>= 10` slow hits (`>= 2000ms`) AND `avgMs >= 2000` | `high` if `p95Ms >= 10000` or `avgMs >= 5000`, else `medium` | Works with Traefik, Caddy, and Nginx JSON access logs |
| Reverse-proxy route flood | Single generalized route `>= 3000` sampled reqs AND estimated `>= 10 req/s` | `high` if `>= 30 req/s`, else `medium` | Catches runaway client retry/history loops and aggressive crawlers |
| Configured systemd unit failure | `ActiveState == failed` OR non-empty `Result` not in `("success", "done")` | `high` | Only runs for units explicitly listed in workspace `config.json` |

## 2. Container Exit Classification Rules

Do not guess OOM when a container dies with `ExitCode: 137`:

- **`oom_killed` (`high`):** `State.OOMKilled === true`. Inspect container RSS trend, heap limits, and unbounded concurrency or buffers.
- **`healthcheck_timeout_kill` (`high`):** `ExitCode === 137`, `OOMKilled === false`, and `Health.FailingStreak >= 1` (or last health log contains `timeout` / `exceeded`). Usually caused by CPU starvation, synchronous event-loop blocking, or uncached heavy SSR pages under bot traffic.
- **`unexpected_exit` / `sigkill_non_oom` (`high`):** Non-zero exit inside `--hours` where `ExitCode !== 143` (or `143` with no newer healthy replacement container for the same service).
- **`normal_deploy_rollout` / `clean_stop` (ignore):** `ExitCode === 0`, OR `ExitCode === 143` (graceful SIGTERM) when a newer running container for the same service prefix/image exists, OR container exited before the `--hours` lookback window.

## 3. Ledger Deduplication & Baseline Rules

Each alert receives a deterministic fingerprint `sha256(host + ":" + kind + ":" + key)`:

- **`new`:** Fingerprint not currently open or suppressed in `ledger.json`. Always highlight.
- **`worsened`:** Already open, and either severity escalated (`medium -> high`) OR current metric grew meaningfully (`>= 1.5x` previous for counts/sizes/ms, or `>= +10pp` for percentages, or a newer crash timestamp).
- **`ongoing`:** Open and stable. Collapse to one line so recurring known items stay visible without noise.
- **`suppressed`:** Muted via `patrol.mjs ack --fingerprint <fp> --suppress-days N --note "..."` until `ackUntil`, automatically re-opening if the metric spikes `>= 3x` the acknowledged baseline.
- **`resolved`:** Open in the prior run, no longer triggered in the current run. Close in `ledger.json` and note briefly.

History retention:
- Keep up to `retainHistoryDays` (default `35`) daily points per host in `ledger.json` (deduplicated to the latest entry per calendar day or keeping intraday points within the rolling cap, while computing 7-day medians from distinct prior UTC dates so multiple manual runs on the same day never distort the baseline).

## 4. Common Root-Cause Playbook (Read-Only Diagnosis)

- **High CPU + slow reverse-proxy route + `healthcheck_timeout_kill`:** Look for bots crawling uncached dynamic routes (e.g., multi-locale SSR pages doing repeated schema validation/DB reads on every hit). Fix at the source via in-process caching, edge cache rules, or crawl rate limits.
- **High CPU + proxy route flood + Postgres table insert spike:** Look for a runaway frontend loop (e.g., React `useEffect` + `history.replaceState` loop or retry storm) hammering an ingestion API. Fix client loop + add an edge rate limit well above P99.9 normal traffic.
- **Growing watched log file (`access.log` > 200 MB/day):** Check whether `logrotate` covers that path (`copytruncate` or proxy reload signal) or whether access-log verbosity can filter static assets/healthchecks.
- **High container RSS (`container_mem_high` — plateau vs. true leak):**
  1. Separate **steady plateau** (`memPattern: "plateau"` over 4+ ledger days) from **true leak** (`container_mem_creep` / `"rising"`). A plateau means bounded caches, allocator retention, or an oversized runtime heap limit—not an unbounded leak.
  2. Check **`anon` vs. `slab`** in alert details (`memAnonMiB`, `memSlabMiB`, `memLimitConfigured`):
     - High `slab` (`>= 150 MiB` of cgroup total): usually tens of thousands of cached/generated files on container overlayfs or mounted disk caches (e.g., unbounded framework ISR/image disk caches). Check `docker ps -s` writable layer size and whether a disk-eviction policy exists.
     - High `anon` on Node.js / Next.js Debian containers: inspect `/proc/<pid>/smaps` (read-only) by zone—`v8` 256 KiB old-space pages, `>= 1 MiB` V8 large-object VMAs surviving GC, and `brk[heap]` + high-address `mmap` native arenas:
       - Missing container `memLimit` (`memLimitConfigured: false`) + unset `NODE_OPTIONS` lets V8 auto-size its heap limit to ~2+ GiB on large hosts and lazily hold 400–500+ MiB old space; set a generous safety fuse rather than over-tightening on CPU-scarce / RAM-rich hosts (e.g., `--max-old-space-size=1024..1536` + container `memLimit` 2.5–3 GiB so GC does not thrash CPU).
       - Multi-MiB V8 large-object VMAs surviving GC point to uncompressed blobs pinned in in-process `Map`/query caches (e.g., multi-MiB XML sitemaps cached verbatim -> gzip in RAM for ~50–70x reduction).
       - Large `brk[heap]` / arena retention under Debian glibc with heavy `Buffer`, `sharp`/`libvips`, or Canvas churn: check `/proc/<pid>/maps` for duplicate native addon versions (e.g., two `sharp`/`libvips` copies), trim oversized in-RAM binary LRUs that duplicate local SSD/CDN page cache, release temporary image/canvas buffers before async encoding, and switch Debian containers from glibc to `libjemalloc2` (`LD_PRELOAD` placed *after* package install + `MALLOC_CONF="narenas:2,dirty_decay_ms:5000,muzzy_decay_ms:0"`, verifying `getconf PAGESIZE` compatibility on ARM64).
- **Monotonic container RSS creep:** Inspect unbounded in-memory Maps/caches without LRU caps, unclosed streams/connections, or SSR memory retention.
- **High `%steal` with normal container CPU:** Not an app bug—cloud VM hypervisor contention or burstable CPU credit exhaustion; check provider metrics or migrate instance shape.
