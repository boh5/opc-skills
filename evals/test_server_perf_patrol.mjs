import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  DEFAULT_CONFIG,
  buildHistoryPoint,
  buildRemoteProbeScript,
  classifyContainerHealth,
  collapseHighCardinalityRoutes,
  computeCgroupCpuPct,
  diffFindingsWithLedger,
  evaluateHostFindings,
  generalizeUrlPath,
  normalizeContainerService,
  parseDfMounts,
  parseFreeBytes,
  parseProbeOutput,
  parseProcStatDelta,
  parseSarCpu,
  parseSarLoad,
  parseSizeToBytes,
  redactSecrets,
  upsertDailyHistory,
  validateSafePath,
  validateSafeUnit,
  validateSshTarget,
} from "../skills/server-perf-patrol/scripts/patrol.mjs";

test("generated remote probe script passes bash -n syntax check and rejects unsafe config", () => {
  const script = buildRemoteProbeScript(
    {
      name: "edge-01",
      sshTarget: "edge-01",
      watchFiles: ["/var/log/traefik/access.log"],
      accessLogs: [{ path: "/var/log/traefik/access.log" }],
      systemdUnits: ["disk-cleanup.service"],
    },
    DEFAULT_CONFIG,
  );
  execFileSync("bash", ["-n"], { input: script, encoding: "utf8" });

  assert.throws(() => validateSshTarget("-oProxyCommand=evil"));
  assert.throws(() => validateSshTarget("host; rm -rf /"));
  assert.throws(() => validateSafePath("/var/log/../etc/shadow"));
  assert.throws(() => validateSafePath("/var/log/a;id"));
  assert.throws(() => validateSafeUnit("unit;reboot"));
  assert.equal(validateSshTarget("prod-arm-01"), "prod-arm-01");
  assert.equal(validateSshTarget("ubuntu@192.0.2.10"), "ubuntu@192.0.2.10");
});

test("normalizeContainerService strips Swarm task IDs and Compose replica numbers", () => {
  assert.equal(normalizeContainerService("/web-app-abc123.1.ighs09lhckfy6c5po2xk6mnfu"), "web-app-abc123");
  assert.equal(normalizeContainerService("analytics-stack-db-1"), "analytics-stack-db");
  assert.equal(normalizeContainerService("standalone-worker"), "standalone-worker");
});

test("parseSarCpu and parseSarLoad stitch yesterday + today, handle 12h/24h and LINUX RESTART, and compute sustained peaks", () => {
  const nowMs = Date.parse("2026-12-09T06:45:00Z");
  const sarCpuRaw = [
    "SAR_DATE\t2026-12-08",
    "Linux 6.17.0 (node-a) \t12/08/26 \t_aarch64_\t(2 CPU)",
    "00:00:03        CPU     %user     %nice   %system   %iowait    %steal     %idle",
    "05:00:00        all      5.00      0.00      1.00      0.10      0.10     93.80",
    "23:50:00        all     10.00      0.00      2.00      0.20      0.30     87.50",
    "Average:        all     10.00      0.00      2.00      0.20      0.30     87.50",
    "SAR_DATE\t2026-12-09",
    "00:00:03        CPU     %user     %nice   %system   %iowait    %steal     %idle",
    "05:50:00        all     72.00      0.00     10.00      0.50      6.00     11.50",
    "06:00:00 AM     all     74.00      0.00     12.00      0.40      6.20      7.40",
    "06:10:00        LINUX RESTART (2 CPU)",
    "06:30:00        all     18.00      0.00      4.00      0.20      1.00     76.80",
    "Average:        all     40.00      0.00      8.00      0.30      3.00     48.70",
  ].join("\n");

  const parsed = parseSarCpu(sarCpuRaw, { nowMs, hours: 24, tzOffset: "+0000" });
  assert.equal(parsed.available, true);
  // 05:00 on Dec 8 is > 24h before 06:45 Dec 9, so filtered out -> 4 samples remain
  assert.equal(parsed.sampleCount, 4);
  assert.equal(parsed.peakBusyPct, 92.6);
  // 05:50 (88.5%) and 06:00 (92.6%) are consecutive -> floor = 88.5%
  assert.equal(parsed.sustainedPeakPct, 88.5);
  assert.equal(parsed.peakStealPct, 6.2);

  const sarLoadRaw = [
    "SAR_DATE\t2026-12-09",
    "00:00:03      runq-sz  plist-sz   ldavg-1   ldavg-5  ldavg-15   blocked",
    "05:50:00            3       400      3.80      3.40      3.10         0",
    "06:30:00            1       400      0.50      0.60      0.90         0",
  ].join("\n");
  const load = parseSarLoad(sarLoadRaw, { nowMs, hours: 24, tzOffset: "+0000" });
  assert.equal(load.available, true);
  assert.equal(load.maxLoad15, 3.1);
});

test("parseProcStatDelta, computeCgroupCpuPct, parseFreeBytes, and parseDfMounts parse standard Linux output", () => {
  const cpu = parseProcStatDelta("cpu  1000 0 200 8800 0 0 0 0", "cpu  1400 0 300 9200 50 0 0 50");
  assert.equal(cpu.busyPct, 60);
  assert.equal(cpu.stealPct, 5);
  assert.equal(cpu.iowaitPct, 5);

  const cg = computeCgroupCpuPct({ aaa: 1_000_000, bbb: 500_000 }, { aaa: 4_000_000, bbb: 1_000_000 }, 5);
  assert.equal(cg.aaa, 60);
  assert.equal(cg.bbb, 10);

  const mem = parseFreeBytes(
    [
      "               total        used        free      shared  buff/cache   available",
      "Mem:     12000000000  7000000000   500000000   300000000  4500000000  5000000000",
      "Swap:     2000000000  1200000000   800000000",
    ].join("\n"),
  );
  assert.equal(mem.availableBytes, 5000000000);
  assert.equal(mem.swapUsedPct, 60);

  const mounts = parseDfMounts(
    [
      "Filesystem Type 1-blocks Used Available Capacity Mounted on",
      "/dev/sda1 ext4 100000000000 51000000000 49000000000 51% /",
      "/dev/sdb1 ext4 50000000000 10000000000 40000000000 20% /devops",
      "/dev/sdc1 ext4 50000000000 10000000000 40000000000 20% /system",
      "tmpfs tmpfs 1000000 500000 500000 50% /run",
      "overlay overlay 100000000000 51000000000 49000000000 51% /var/lib/docker/overlay2/x",
      "/dev/sda15 vfat 100000000 5000000 95000000 5% /boot/efi",
    ].join("\n"),
    [
      "Filesystem Type Inodes IUsed IFree IUse% Mounted on",
      "/dev/sda1 ext4 10000000 800000 9200000 8% /",
      "/dev/sdb1 ext4 5000000 100000 4900000 2% /devops",
      "/dev/sdc1 ext4 5000000 100000 4900000 2% /system",
    ].join("\n"),
  );
  assert.deepEqual(
    mounts.map((m) => m.mount),
    ["/", "/devops", "/system"],
  );
  assert.equal(mounts[0].usedPct, 51);
  assert.equal(mounts[0].inodeUsedPct, 8);
  assert.equal(parseSizeToBytes("1.5GiB"), Math.round(1.5 * 1024 ** 3));
});

test("classifyContainerHealth distinguishes normal deploy SIGTERM from healthcheck kill and OOM", () => {
  const nowMs = Date.parse("2026-12-09T07:00:00Z");
  const runningServices = new Map([
    ["web-app", [{ name: "web-app.1.newtaskid1234567890", startedAt: "2026-12-09T06:00:05Z" }]],
  ]);

  const normalDeploy = classifyContainerHealth(
    {
      name: "web-app.1.oldtaskid1234567890",
      stateStatus: "exited",
      exitCode: 143,
      oomKilled: false,
      finishedAt: "2026-12-09T06:00:10Z",
      healthStatus: "healthy",
      failingStreak: 0,
    },
    runningServices,
    { nowMs, hours: 24 },
  );
  assert.equal(normalDeploy.isAnomaly, false);
  assert.equal(normalDeploy.classification, "normal_deploy_rollout");

  const hcKill = classifyContainerHealth(
    {
      name: "web-app.1.crashedid1234567890",
      stateStatus: "exited",
      exitCode: 137,
      oomKilled: false,
      finishedAt: "2026-12-09T05:51:00Z",
      healthStatus: "unhealthy",
      failingStreak: 3,
      lastHealthOutput: "Health check exceeded timeout (5s)",
    },
    runningServices,
    { nowMs, hours: 24 },
  );
  assert.equal(hcKill.isAnomaly, true);
  assert.equal(hcKill.classification, "healthcheck_timeout_kill");

  const oomKill = classifyContainerHealth(
    {
      name: "worker-1",
      stateStatus: "exited",
      exitCode: 137,
      oomKilled: true,
      finishedAt: "2026-12-09T04:00:00Z",
      healthStatus: "none",
      failingStreak: 0,
    },
    runningServices,
    { nowMs, hours: 24 },
  );
  assert.equal(oomKill.isAnomaly, true);
  assert.equal(oomKill.classification, "oom_killed");
});

test("generalizeUrlPath and collapseHighCardinalityRoutes collapse dynamic slugs generically", () => {
  assert.equal(generalizeUrlPath("/zh-CN/items/12345?foo=bar"), "/{locale}/items/<id>");
  const collapsed = collapseHighCardinalityRoutes([
    { host: "app.example", method: "GET", path: "/{locale}/catalog/alpha-item/details/<id>", count: 5, slowCount: 5, avgMs: 6000, p95Ms: 8000, maxMs: 9000, status4xx: 0, status5xx: 0 },
    { host: "app.example", method: "GET", path: "/{locale}/catalog/beta-item/details/<id>", count: 4, slowCount: 4, avgMs: 7000, p95Ms: 9000, maxMs: 11000, status4xx: 0, status5xx: 0 },
    { host: "app.example", method: "GET", path: "/{locale}/catalog/gamma-item/details/<id>", count: 3, slowCount: 3, avgMs: 5000, p95Ms: 6500, maxMs: 7000, status4xx: 0, status5xx: 0 },
    { host: "app.example", method: "GET", path: "/{locale}/catalog/delta-item/details/<id>", count: 2, slowCount: 2, avgMs: 8000, p95Ms: 9500, maxMs: 12000, status4xx: 0, status5xx: 0 },
  ]);
  assert.equal(collapsed.length, 1);
  assert.equal(collapsed[0].path, "/{locale}/catalog/*/details/<id>");
  assert.equal(collapsed[0].slowCount, 14);
  assert.equal(collapsed[0].variants, 4);
});

test("evaluateHostFindings catches CPU baseline drift, memory creep, DB table insert spike, slow/flood proxy routes, and failed systemd unit", () => {
  const nowIso = "2026-12-09T07:00:00Z";
  const rawProbe = [
    "===SPP:META===",
    "hostname\tedge-01",
    "uname\tLinux 6.17 aarch64",
    "cpuCores\t2",
    `nowUtc\t${nowIso}`,
    `nowEpoch\t${Math.floor(Date.parse(nowIso) / 1000)}`,
    "tzOffset\t+0000",
    "uptime\t864000 1000",
    "loadavg\t2.40 2.10 2.30 2/300 1234",
    "===SPP:MEM===",
    "               total        used        free      shared  buff/cache   available",
    "Mem:     12000000000  9500000000   400000000   200000000  2100000000  2500000000",
    "Swap:              0           0           0",
    "===SPP:DF_BYTES===",
    "Filesystem Type 1-blocks Used Available Capacity Mounted on",
    "/dev/sda1 ext4 100000000000 58000000000 42000000000 58% /",
    "===SPP:DF_INODES===",
    "Filesystem Type Inodes IUsed IFree IUse% Mounted on",
    "/dev/sda1 ext4 10000000 900000 9100000 9% /",
    "===SPP:SAR_U===",
    "SAR_DATE\t2026-12-09",
    "00:00:03        CPU     %user     %nice   %system   %iowait    %steal     %idle",
    "06:00:00        all     24.00      0.00      6.00      0.50      0.50     69.00",
    "06:10:00        all     26.00      0.00      6.00      0.50      0.50     67.00",
    "===SPP:SAR_Q===",
    "SAR_DATE\t2026-12-09",
    "06:00:00            1       300      1.80      1.90      2.10         0",
    "===SPP:SAMPLE_1===",
    "TS_US\t1000000000",
    "PROC_STAT\tcpu  1000 0 200 8800 0 0 0 0",
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\t1000000",
    "===SPP:SAMPLE_2===",
    "TS_US\t1005000000",
    "PROC_STAT\tcpu  1300 0 300 9400 0 0 0 0",
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\t4500000",
    "===SPP:TOP_PROCS===",
    "PID %CPU %MEM RSS COMMAND",
    "100 70.0 8.0 900000 node",
    "===SPP:DOCKER_INSPECT===",
    'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\t/web-app-1\tghcr.io/acme/web:1.0\trunning\t0\tfalse\t2026-12-08T01:00:00Z\t0001-01-01T00:00:00Z\t{"Status":"healthy","FailingStreak":0,"Log":[]}',
    "===SPP:DOCKER_STATS===",
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\tweb-app-1\t70.0%\t900MiB / 11.18GiB\t7.8%",
    "===SPP:POSTGRES===",
    "DB\tevents-db-1\tevents\t950000000\t2\t100\t0",
    "TBL\tevents-db-1\tevents\tpublic.app_events\t820000000\t500000\t350000\t1500000\t1000",
    "===SPP:REDIS===",
    "REDIS\tcache-redis-1\t100000000\t120000000\t110000000\t42\t5",
    "===SPP:WATCH_FILES===",
    "314572800\t1765263600\t/var/log/proxy/access.log",
    "===SPP:ACCESS_LOGS===",
    JSON.stringify({
      path: "/var/log/proxy/access.log",
      sampledLines: 5000,
      jsonLines: 5000,
      windowLines: 5000,
      spanSeconds: 120,
      slowRoutes: [{ host: "app.example", method: "GET", path: "/reports/<id>", count: 20, slowCount: 15, avgMs: 6400, p95Ms: 11200, maxMs: 14000, status4xx: 0, status5xx: 1 }],
      topRoutes: [{ host: "ingest.example", method: "POST", path: "/api/collect", count: 4200, slowCount: 0, avgMs: 12, p95Ms: 25, maxMs: 80, status4xx: 0, status5xx: 0 }],
    }),
    "===SPP:SYSTEMD_UNITS===",
    "disk-cleanup.service\tfailed\tfailed\texit-code\t1\tWed 2026-12-09 06:00:00 UTC",
  ].join("\n");

  const parsed = parseProbeOutput(rawProbe, { hours: 24 });
  const history = [
    { day: "2026-12-05", cpuAvgPct: 12.0, containerMemBytes: { "web-app": 400 * 1024 * 1024 }, tableIns24h: { "events-db/events/public.app_events": 20000 } },
    { day: "2026-12-06", cpuAvgPct: 13.0, containerMemBytes: { "web-app": 500 * 1024 * 1024 }, tableIns24h: { "events-db/events/public.app_events": 25000 } },
    { day: "2026-12-07", cpuAvgPct: 12.5, containerMemBytes: { "web-app": 520 * 1024 * 1024 }, tableIns24h: { "events-db/events/public.app_events": 22000 } },
    { day: "2026-12-08", cpuAvgPct: 13.2, containerMemBytes: { "web-app": 700 * 1024 * 1024 }, tableIns24h: { "events-db/events/public.app_events": 24000 } },
  ];
  const lastRun = {
    at: "2026-12-08T07:00:00Z",
    rootDiskUsedPct: 50,
    watchedFilesBytes: { "/var/log/proxy/access.log": 50 * 1024 * 1024 },
    dbBytes: { "events-db/events": 400 * 1024 * 1024 },
    tableStats: { "events-db/events/public.app_events": { bytes: 320 * 1024 * 1024, tupIns: 700000 } },
    redisEvicted: { "cache-redis": 10 },
  };

  const findings = evaluateHostFindings("edge-01", parsed, history, lastRun);
  const kinds = new Set(findings.map((f) => f.kind));
  assert.ok(kinds.has("cpu_baseline_drift"), "should detect CPU drift vs 7d median");
  assert.ok(kinds.has("load_high"), "should detect load15 >= 1.0x cores");
  assert.ok(kinds.has("container_cpu_hot"), "should detect container cgroup CPU >= 50% on 2-core");
  assert.ok(kinds.has("container_mem_creep"), "should detect 3-run monotonic RSS creep");
  assert.ok(kinds.has("disk_jump"), "should detect +8pp 24h root disk jump");
  assert.ok(kinds.has("watched_file_large"), "should detect oversized/growing log file");
  assert.ok(kinds.has("pg_db_growth"), "should detect >500 MiB/24h Postgres growth");
  assert.ok(kinds.has("pg_table_bloat"), "should detect dead tuple bloat");
  assert.ok(kinds.has("pg_table_insert_spike"), "should detect generic table insert spike");
  assert.ok(kinds.has("redis_pressure"), "should detect Redis evictions + maxmemory ratio");
  assert.ok(kinds.has("proxy_slow_route"), "should detect slow reverse-proxy route");
  assert.ok(kinds.has("proxy_route_flood"), "should detect high-rps flood route");
  assert.ok(kinds.has("systemd_unit_failed"), "should detect failed systemd unit");

  const pt = buildHistoryPoint(parsed, lastRun);
  const nextHist = upsertDailyHistory(history, pt, 35);
  assert.equal(nextHist.length, 5);
  assert.equal(nextHist[4].day, "2026-12-09");
});

test("diffFindingsWithLedger classifies new, worsened, ongoing, suppressed, and resolved accurately", () => {
  const prevLedger = {
    issues: {
      fp_ongoing: { fingerprint: "fp_ongoing", host: "edge-01", kind: "disk_high", key: "/", title: "Disk 76%", severity: "medium", status: "open", firstSeen: "2026-12-07T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 76, unit: "%", occurrences: 2 },
      fp_worsened: { fingerprint: "fp_worsened", host: "edge-01", kind: "watched_file_large", key: "/var/log/a.log", title: "Log 220 MiB", severity: "medium", status: "open", firstSeen: "2026-12-08T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 220, unit: "MiB", occurrences: 1 },
      fp_ack: { fingerprint: "fp_ack", host: "edge-01", kind: "cpu_steal_high", key: "host", title: "Steal 6%", severity: "medium", status: "suppressed", firstSeen: "2026-12-05T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 6, unit: "%", ackUntil: "2026-12-20T00:00:00Z", ackNote: "Known noisy cloud period", occurrences: 3 },
      fp_resolved: { fingerprint: "fp_resolved", host: "edge-01", kind: "load_high", key: "host", title: "Load 2.5", severity: "medium", status: "open", firstSeen: "2026-12-08T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 1.25, unit: "x_cores", occurrences: 1 },
    },
  };

  const current = [
    { fingerprint: "fp_new", host: "edge-01", kind: "container_cpu_hot", key: "web", severity: "high", title: "web 120%", metric: 120, unit: "%" },
    { fingerprint: "fp_ongoing", host: "edge-01", kind: "disk_high", key: "/", title: "Disk 78%", severity: "medium", metric: 78, unit: "%" },
    { fingerprint: "fp_worsened", host: "edge-01", kind: "watched_file_large", key: "/var/log/a.log", title: "Log 410 MiB", severity: "medium", metric: 410, unit: "MiB" },
    { fingerprint: "fp_ack", host: "edge-01", kind: "cpu_steal_high", key: "host", title: "Steal 7%", severity: "medium", metric: 7, unit: "%" },
  ];

  const { categorized } = diffFindingsWithLedger(current, prevLedger, "2026-12-09T01:00:00Z");
  assert.equal(categorized.new.length, 1);
  assert.equal(categorized.worsened.length, 1);
  assert.equal(categorized.ongoing.length, 1);
  assert.equal(categorized.suppressed.length, 1);
  assert.equal(categorized.resolved.length, 1);
  assert.equal(categorized.resolved[0].fingerprint, "fp_resolved");
});

test("redactSecrets scrubs bearer tokens, DB URLs, JSON keys, and key/password assignments", () => {
  const out = redactSecrets(
    'Bearer eyJsecret12345 postgres://admin:topsecret@db:5432/app password=hunter2 {"api_key":"sk_live_abc123456","token":"tok_999999"}',
  );
  assert.equal(out.includes("eyJsecret12345"), false);
  assert.equal(out.includes("topsecret"), false);
  assert.equal(out.includes("hunter2"), false);
  assert.equal(out.includes("sk_live_abc123456"), false);
  assert.equal(out.includes("tok_999999"), false);
});

test("remote probe embedded access-log parser handles Traefik, Caddy, Nginx fallback, and Go RFC3339Nano", () => {
  const script = buildRemoteProbeScript({ name: "t", sshTarget: "local" }, DEFAULT_CONFIG);
  const pyMatch = script.match(/ACCESS_LOG_PY=\$\(cat <<'PYEOF'\n([\s\S]*?)\nPYEOF\n\)/);
  assert.ok(pyMatch, "embedded python parser should exist");
  const nowFiveDigitFrac = new Date().toISOString().replace(/\.\d{3}Z$/, ".12345Z");
  const sampleLines = [
    JSON.stringify({ RequestHost: "shop.example", RequestMethod: "GET", RequestPath: "/zh-CN/items/123", OriginDuration: 0, Duration: 3_500_000_000, OriginStatus: 200, StartUTC: nowFiveDigitFrac }),
    JSON.stringify({ request: { host: "api.example", method: "POST", uri: "/v1/events?x=1" }, duration: 2.8, status: 201, ts: Date.now() / 1000 }),
    JSON.stringify({ host: "blog.example", request_method: "GET", uri: "/posts/42", upstream_response_time: "-", request_time: "2.45", status: "-", time_iso8601: nowFiveDigitFrac }),
    "not-json-noise-line",
  ].join("\n");
  const out = execFileSync("python3", ["-c", pyMatch[1], "/var/log/test.log", "24", "2000"], {
    input: sampleLines,
    encoding: "utf8",
  });
  const parsed = JSON.parse(out);
  assert.equal(parsed.sampledLines, 4);
  assert.equal(parsed.jsonLines, 3);
  assert.equal(parsed.windowLines, 3);
  assert.equal(parsed.slowRoutes.length, 3);
  assert.equal(parsed.slowRoutes.some((r) => r.host === "shop.example" && r.path === "/{locale}/items/<id>" && r.avgMs === 3500), true);
  assert.equal(parsed.slowRoutes.some((r) => r.host === "api.example" && r.path === "/v1/events" && r.avgMs === 2800), true);
  assert.equal(parsed.slowRoutes.some((r) => r.host === "blog.example" && r.path === "/posts/<id>" && r.avgMs === 2450), true);
});

test("ledger protects unprobed/unreachable hosts, prevents ack/ongoing ratchet, and merges duplicate fingerprints", () => {
  const prevLedger = {
    issues: {
      fp_other_host: { fingerprint: "fp_other_host", host: "worker-02", kind: "disk_high", key: "/", title: "Disk 80%", severity: "medium", status: "open", firstSeen: "2026-12-08T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 80, reportedMetric: 80, unit: "%", occurrences: 1 },
      fp_ack_ratchet: { fingerprint: "fp_ack_ratchet", host: "edge-01", kind: "watched_file_large", key: "/var/log/x.log", title: "Log 100 MiB", severity: "medium", status: "suppressed", firstSeen: "2026-12-07T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 200, ackBaselineMetric: 100, unit: "MiB", ackUntil: "2026-12-25T00:00:00Z", ackNote: "Watch", occurrences: 2 },
      fp_slow_climb: { fingerprint: "fp_slow_climb", host: "edge-01", kind: "pg_db_growth", key: "db/main", title: "DB 100 MiB", severity: "medium", status: "open", firstSeen: "2026-12-07T01:00:00Z", lastSeen: "2026-12-08T01:00:00Z", lastMetric: 130, reportedMetric: 100, unit: "MiB", occurrences: 2 },
    },
  };

  // Run only probed edge-01; worker-02 was not probed (or unreachable)
  const current = [
    // ackBaselineMetric is 100, metric=320 >= 3*100 -> must reopen even though lastMetric was 200!
    { fingerprint: "fp_ack_ratchet", host: "edge-01", kind: "watched_file_large", key: "/var/log/x.log", title: "Log 320 MiB", severity: "medium", metric: 320, unit: "MiB" },
    // reportedMetric is 100, metric=160 >= 1.5*100 -> must trigger worsened even though lastMetric was 130!
    { fingerprint: "fp_slow_climb", host: "edge-01", kind: "pg_db_growth", key: "db/main", title: "DB 160 MiB", severity: "medium", metric: 160, unit: "MiB" },
    // Duplicate fingerprints in same run: newer high severity must not be clobbered by older medium
    { fingerprint: "fp_dup", host: "edge-01", kind: "container_health", key: "web:unexpected_exit", title: "Newer crash", severity: "high", metric: 3, unit: "count", eventStamp: "2026-12-09T06:00:00Z" },
    { fingerprint: "fp_dup", host: "edge-01", kind: "container_health", key: "web:unexpected_exit", title: "Older crash", severity: "medium", metric: 1, unit: "count", eventStamp: "2026-12-09T02:00:00Z" },
  ];

  const { nextIssues, categorized } = diffFindingsWithLedger(current, prevLedger, "2026-12-09T07:00:00Z", {
    probedHosts: new Set(["edge-01"]),
  });
  assert.equal(categorized.resolved.length, 0, "unprobed host issue must not be resolved");
  assert.equal(nextIssues.fp_other_host.status, "open");
  assert.equal(categorized.worsened.length, 2, "both ack 3x breach and slow cumulative climb must be worsened");
  assert.equal(categorized.new.length, 1);
  assert.equal(categorized.new[0].severity, "high");
  assert.equal(categorized.new[0].eventStamp, "2026-12-09T06:00:00Z");
  assert.equal(categorized.new[0].runOccurrences, 2);
});

test("stale last-month sar file is filtered out by real sar header date, and DOCKER_DENIED falls back to host processes", () => {
  const nowMs = Date.parse("2026-12-09T07:00:00Z");
  const staleSar = [
    "SAR_FALLBACK_DATE\t2026-12-08",
    "Linux 6.17.0 (node) \t2026-11-08 \t_aarch64_\t(2 CPU)",
    "00:00:03        CPU     %user     %nice   %system   %iowait    %steal     %idle",
    "23:50:00        all     95.00      0.00      3.00      0.00      0.00      2.00",
    "SAR_FALLBACK_DATE\t2026-12-09",
    "Linux 6.17.0 (node) \t2026-12-09 \t_aarch64_\t(2 CPU)",
    "00:00:03        CPU     %user     %nice   %system   %iowait    %steal     %idle",
    "06:50:00        all     88.00      0.00      4.00      0.00      0.00      8.00",
  ].join("\n");
  const sar = parseSarCpu(staleSar, { nowMs, hours: 24, tzOffset: "+0000" });
  assert.equal(sar.sampleCount, 1, "last-month sa08 row must be filtered out");
  assert.equal(sar.sustainedPeakPct, null, "single sar sample must not trigger sustained spike");

  const deniedProbe = [
    "===SPP:META===",
    "hostname\tbox-1",
    "cpuCores\t2",
    "nowUtc\t2026-12-09T07:00:00Z",
    `nowEpoch\t${Math.floor(nowMs / 1000)}`,
    "tzOffset\t+0000",
    "loadavg\t0.40 0.50 0.60 1/100 100",
    "===SPP:MEM===",
    "Mem:     8000000000  2000000000   4000000000   100000000  2000000000  6000000000",
    "===SPP:TOP_PROCS===",
    "PID %CPU %MEM RSS COMMAND",
    "999 85.0 5.0 200000 worker-bin",
    "===SPP:DOCKER_INSPECT===",
    "DOCKER_DENIED",
    "===SPP:DOCKER_STATS===",
    "DOCKER_DENIED",
  ].join("\n");
  const parsed = parseProbeOutput(deniedProbe, { hours: 24 });
  assert.equal(parsed.dockerAvailable, false);
  assert.ok(parsed.degraded.includes("docker_unreachable_or_denied"));
  const findings = evaluateHostFindings("box-1", parsed, [], null);
  assert.ok(findings.some((f) => f.kind === "process_cpu_hot" && f.key === "worker-bin"));

  // Intraday history upsert preserves earlier tableIns24h when second run has empty tableIns24h
  const merged = upsertDailyHistory(
    [{ day: "2026-12-09", cpuAvgPct: 12, tableIns24h: { "db/app/public.events": 45000 } }],
    { day: "2026-12-09", cpuAvgPct: 14, tableIns24h: {} },
  );
  assert.equal(merged[0].tableIns24h["db/app/public.events"], 45000);
});

test("DOCKER_MEM_ANATOMY parses cgroup v2 anon/slab/peak/memLimit and classifies plateau vs rising on container_mem_high", () => {
  const nowMs = Date.parse("2026-12-31T02:00:00Z");
  const cid = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
  const raw = [
    "===SPP:META===",
    "hostname\tarm-01",
    "cpuCores\t2",
    "nowUtc\t2026-12-31T02:00:00Z",
    `nowEpoch\t${Math.floor(nowMs / 1000)}`,
    "tzOffset\t+0000",
    "loadavg\t0.30 0.40 0.45 1/100 100",
    "===SPP:MEM===",
    "Mem:     10000000000  5000000000   1000000000   100000000  4000000000  5000000000",
    "===SPP:DOCKER_INSPECT===",
    `${cid}\t/web-app.1.abc123def456ghi789jkl012\tghcr.io/org/web:1.0.0\trunning\t0\tfalse\t2026-12-30T10:00:00Z\t0001-01-01T00:00:00Z\tnull`,
    "===SPP:DOCKER_STATS===",
    `${cid}\tweb-app.1.abc123def456ghi789jkl012\t5.0%\t1800MiB / 10GiB\t18.0%`,
    "===SPP:DOCKER_MEM_ANATOMY===",
    `${cid}\t0\t1625292800\t196083712\t300000000\t290000000\t3000000000`,
  ].join("\n");

  const parsed = parseProbeOutput(raw, { hours: 24 });
  assert.equal(parsed.containers.length, 1);
  assert.equal(parsed.containers[0].memLimitConfigured, false);
  assert.equal(parsed.containers[0].memAnonBytes, 1625292800);
  assert.equal(parsed.containers[0].memSlabBytes, 196083712);
  assert.equal(parsed.containers[0].memPeakBytes, 3000000000);

  const mib = 1024 * 1024;
  const plateauHistory = [
    { day: "2026-12-26", containerMemBytes: { "web-app": 1750 * mib } },
    { day: "2026-12-27", containerMemBytes: { "web-app": 1900 * mib } },
    { day: "2026-12-28", containerMemBytes: { "web-app": 1700 * mib } },
    { day: "2026-12-29", containerMemBytes: { "web-app": 1850 * mib } },
    { day: "2026-12-30", containerMemBytes: { "web-app": 1780 * mib } },
  ];
  const plateauFindings = evaluateHostFindings("arm-01", parsed, plateauHistory, null);
  const memHigh = plateauFindings.find((f) => f.kind === "container_mem_high");
  assert.ok(memHigh);
  assert.equal(memHigh.details.memPattern, "plateau");
  assert.equal(memHigh.details.memLimitConfigured, false);
  assert.equal(memHigh.details.memAnonMiB, 1550);
  assert.equal(memHigh.details.memSlabMiB, 187);
  assert.deepEqual(memHigh.details.memHistoryRangeMiB, [1700, 1900]);
  assert.match(memHigh.title, /anon 1550 MiB, slab 187 MiB, plateau 1700-1900 MiB, no memLimit/);

  const risingHistory = [
    { day: "2026-12-28", containerMemBytes: { "web-app": 1100 * mib } },
    { day: "2026-12-29", containerMemBytes: { "web-app": 1400 * mib } },
    { day: "2026-12-30", containerMemBytes: { "web-app": 1600 * mib } },
  ];
  const risingFindings = evaluateHostFindings("arm-01", parsed, risingHistory, null);
  const risingHigh = risingFindings.find((f) => f.kind === "container_mem_high");
  assert.equal(risingHigh.details.memPattern, "rising");
  assert.match(risingHigh.title, /rising from 1100 MiB/);
});
