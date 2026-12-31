---
name: server-perf-patrol
description: >-
  Run read-only Linux server performance and capacity patrols over SSH (zero server scripts): collects 24h CPU/load/steal/iowait history (sysstat/sar or live fallback), per-container or top-process CPU/memory, unexpected container exits/OOMs, disk/inode and watched log-file growth, auto-discovered PostgreSQL/Redis size and hot-table bloat, and optional reverse-proxy slow-request hotspots; compares against a 30-day local trend ledger to catch slow creep and deduplicate alerts. Not for site-level Cloudflare/application bug patrols (site-bug-patrol), analytics setup, or mutating servers.
metadata:
  version: "0.2.0"
---

# Server Perf Patrol

Catch Linux server saturation, resource leaks, runaway processes/containers, database or log bloat, and slow origin hotspots before users notice—using read-only SSH probes and a lightweight local trend ledger with **zero server-side scripts or monitoring daemons**.

## Core Boundaries

1. **Strictly read-only on servers and code:** Never install `.sh` scripts, cron jobs, systemd timers, or agents on the target host; never restart containers, truncate logs, run `VACUUM`, kill processes, or alter firewall/proxy rules during a patrol. Report observed evidence, root-cause clues, and concrete actions for the user to approve separately.
2. **Never hardcode private infrastructure or secrets:** Never embed private hostnames, IP addresses, domains, credentials, database URLs, or local home paths inside reusable Skill files. Keep host lists, custom watched paths, systemd maintenance units, and threshold overrides inside `<workspace>/.server-perf-patrol/config.json`.
3. **Never leak secrets in output:** Never dump container environment variables, `.env` files, database passwords, tokens, or auth headers into snapshots, ledger files, or reports.
4. **Honest evidence separation:** Distinguish directly measured metrics (`sar`, `/proc/stat`, cgroup CPU, `free`, `df`, `docker inspect`, `pg_database_size`, `pg_stat_user_tables`, proxy access logs) from inferred causes. Never call a crash an OOM unless `OOMKilled: true` or explicit kernel OOM evidence is present; distinguish `ExitCode: 137` healthcheck timeouts (`FailingStreak >= 1`) from OOM kills. Report unavailable collectors (e.g., missing `sar`, unreachable SSH, auth-protected Redis) explicitly instead of treating them as healthy.
5. **Honor synthetic fixtures:** When evaluating an offline fixture or synthetic snapshot, analyze only the provided evidence without running live SSH or shell commands.

## How It Stays Generic Across Any Linux Host

Every collector auto-detects what exists on the target host and degrades gracefully when a layer is absent:

- **Bare Linux VPS (no Docker):** Collects 24h `sysstat`/`sar` CPU & load history (or live `/proc/stat` fallback), memory/swap (`free -b`), real local filesystems & inodes (`df`), top host processes (`ps`), optional watched files, and optional `systemd` unit states.
- **Docker / Compose / Swarm hosts:** Automatically adds accurate multi-second cgroup v2/v1 container CPU sampling (falling back to `docker stats`), container RSS memory with cgroup v2 `anon` vs. kernel `slab` anatomy & configured `memLimit` detection, plateau vs. rising memory pattern classification against ledger history, and unexpected exit / OOM / `unhealthy` classification (ignoring clean `0`/`143` stops when a newer healthy container replaced the service).
- **Databases (auto-discovered, read-only):** Automatically detects running PostgreSQL containers (size, active connections, longest query, top 5 largest tables with live/dead rows and cumulative inserts) and Redis containers (`used_memory`, `maxmemory`, `evicted_keys`, skipping auth-protected instances cleanly).
- **Reverse-proxy slow & flood hotspots (optional, auto-detected):** Reads the tail of readable JSON access logs (Traefik, Caddy, or Nginx JSON—auto-discovered from common paths or configured in `config.json`) in-memory over stdin to summarize slow origin routes and high-rate hotspots without downloading megabytes of raw logs.

## Patrol Workflow

### Step 1 — Run the Deterministic Collector

Always collect evidence first using the bundled zero-dependency Node script (requires Node `>= 20`):

```bash
node <skill-dir>/scripts/patrol.mjs collect --workspace <workspace>
```

Useful flags:
- `--host <sshTarget>`: Ad-hoc patrol of a single SSH host alias (or `local`) without needing `config.json`.
- `--hours <n>`: Lookback window in hours for `sar`, container exits, and access logs (default `24`).
- `--sample-seconds <n>`: Live `/proc/stat` and container cgroup CPU sampling duration in seconds (default `5`).
- `--dry-run`: Collect and evaluate against existing baselines without updating `ledger.json` or writing `runs/`.

Workspace configuration (`<workspace>/.server-perf-patrol/config.json`, optional when `--host` is passed):

```json
{
  "hosts": [
    {
      "name": "prod-1",
      "sshTarget": "my-vps",
      "watchFiles": ["/var/log/traefik/access.log"],
      "accessLogs": [{ "path": "/var/log/traefik/access.log", "format": "auto" }],
      "systemdUnits": ["disk-cleanup.service"],
      "excludeContainers": ["buildx_buildkit"]
    }
  ]
}
```

### Step 2 — Evaluate Absolute & 7-Day Trend Signals

Load [references/signals-and-thresholds.md](references/signals-and-thresholds.md) when tuning thresholds, interpreting borderline signals, or diagnosing root causes. The collector automatically evaluates:

1. **CPU & Load (scale-invariant):** 24h `sar` average & sustained 20-min peak, `%steal` (cloud hypervisor contention), `%iowait`, load average normalized by CPU core count (`load15 / cores`), live per-container or top-process CPU share of host capacity, and **7-day rolling-median CPU baseline drift**.
2. **Memory & Container Health:** Host available RAM % and absolute floor, swap pressure, single container RSS cap (annotated with cgroup v2 `anon` vs. `slab` split, configured `memLimit` status, and `plateau` vs. `rising`/`spike` ledger pattern), **3-run consecutive memory creep** from the ledger, plus unexpected crashes, `OOMKilled`, `unhealthy`, or `restarting` containers.
3. **Disk, Inodes & File Growth:** Real local mount disk/inode usage, 24h disk jump (`>= +5pp`), and oversized or fast-growing watched/proxy log files.
4. **Database Growth & Bloat:** PostgreSQL database size and 24h growth rate, top table 24h insert spikes vs. 7-day median (catches runaway event/audit tables generically without app-specific SQL), dead-tuple bloat, active connection saturation, long-running queries, and Redis evictions / `maxmemory` pressure.
5. **Reverse-Proxy Hotspots & Systemd Units:** Slow origin route clusters (`>= 2s`), high-rate flood routes, and failed configured `systemd` maintenance units.

### Step 3 — Ledger Deduplication & Trend Memory

State is stored locally under `<workspace>/.server-perf-patrol/ledger.json` (30-day rolling daily metric history per host + alert state) and `<workspace>/.server-perf-patrol/runs/<timestamp>/snapshot.json`:

- **`new` / `worsened`:** Always highlight with concrete numbers and root-cause clues.
- **`ongoing`:** Previously reported and stable—summarize in one short line.
- **`resolved`:** Previously open, now back under threshold—note briefly to close the loop.
- **`suppressed`:** Muted via `node <skill-dir>/scripts/patrol.mjs ack --workspace <workspace> --fingerprint <fp> --suppress-days 14 --note "..."` unless it spikes sharply (`>= 3x` acked baseline).

### Step 4 — Read-Only Drill-Down (Only When New or Worsened Alerts Exist)

If a `new` or `worsened` alert needs one more read-only clue to name the exact culprit (e.g., inspecting the last 40 lines of a crashing container's `docker logs` or checking `ps` arguments for a hot process), run a targeted, strictly read-only check before reporting—never mutate host state.

## Reporting Contract (10-Second Scan)

Write concisely for a busy operator—lead with the conclusion, use plain language, and avoid raw JSON dumps or ops jargon walls:

1. **All green (`0` new/worsened/ongoing alerts):** Output **strictly 3–4 short lines** per host:
   - Status line (`Healthy` + host + cores/RAM + any resolved items or degraded collector notes).
   - 24h CPU avg / sustained peak (plus 7d baseline delta if available), load15, RAM free, disk free.
   - Top 2 containers/processes by CPU or memory + total DB size (and watched log size if notable).
2. **Alerts triggered:**
   - 1-line summary (counts of `new` / `worsened` / `ongoing` / `resolved` + host baseline snapshot).
   - Numbered `1 / 2 / 3` list for `new` and `worsened` items only: state **what crossed the threshold (with exact numbers/delta)**, **the identified culprit** (container, process, DB table, route, or file), and **1 concrete next action** awaiting user approval.
   - Collapse `ongoing` and `resolved` items to 1 compact line each at the bottom.
