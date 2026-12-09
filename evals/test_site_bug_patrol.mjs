import test from "node:test";
import assert from "node:assert/strict";
import {
  classifyContainerExit,
  clusterLogErrors,
  diffFindingsWithLedger,
  generalizeUrlPath,
  groupReal4xxFindings,
  isNonStandardPortHost,
  isScannerPath,
  matchZoneForHost,
  parseCfJson,
  parseImageRepo,
  redactSecrets,
} from "../skills/site-bug-patrol/scripts/patrol.mjs";

test("parseCfJson strips ANSI spinners and parses JSON object or array", () => {
  const raw =
    "\x1b[33m⠋ Loading [0s]\x1b[0m\r\n" +
    'result_info: {"count":1}\n' +
    '[{"id":"11111111111111111111111111111111","name":"gridcraft.example","status":"active"}]\n';
  const parsed = parseCfJson(raw);
  assert.equal(Array.isArray(parsed), true);
  assert.equal(parsed[0].name, "gridcraft.example");
});

test("matchZoneForHost selects longest active suffix", () => {
  const zones = [
    { id: "a", name: "example.com", status: "active" },
    { id: "b", name: "sub.example.com", status: "active" },
    { id: "c", name: "paused.example.com", status: "paused" },
  ];
  assert.equal(matchZoneForHost("assets.sub.example.com", zones)?.id, "b");
  assert.equal(matchZoneForHost("www.example.com", zones)?.id, "a");
  assert.equal(matchZoneForHost("paused.example.com", zones)?.id, "a");
  assert.equal(matchZoneForHost("other.test", zones), null);
});

test("parseImageRepo extracts owner, repo, and tag cleanly", () => {
  assert.deepEqual(parseImageRepo("ghcr.io/acme/gridcraft:1.4.2@sha256:abcdef"), {
    full: "ghcr.io/acme/gridcraft",
    owner: "acme",
    repo: "gridcraft",
    tag: "1.4.2",
  });
});

test("isScannerPath separates common probe junk from real app 404 bugs", () => {
  assert.equal(isScannerPath("/wp-login.php"), true);
  assert.equal(isScannerPath("/.env"), true);
  assert.equal(isScannerPath("/.env~"), true);
  assert.equal(isScannerPath("/.envs/.production/.django"), true);
  assert.equal(isScannerPath("/.codex/config.toml"), true);
  assert.equal(isScannerPath("/react-app/.env.production"), true);
  assert.equal(isScannerPath("/cms/.env"), true);
  assert.equal(isScannerPath("/.vscode/sftp.json"), true);
  assert.equal(isScannerPath("/configs.json"), true);
  assert.equal(isScannerPath("/config.prod.json"), true);
  assert.equal(isScannerPath("/gcp-credentials.json"), true);
  assert.equal(isScannerPath("/terraform.tfvars"), true);
  assert.equal(isScannerPath("/development.log"), true);
  assert.equal(isScannerPath("/application.env"), true);
  assert.equal(isScannerPath("/env.backup"), true);
  assert.equal(isScannerPath("/wp-config"), true);
  assert.equal(isScannerPath("/aws_credentials.ini"), true);
  assert.equal(isScannerPath("/buildspec.yml"), true);
  assert.equal(isScannerPath("/_netrc"), true);
  assert.equal(isScannerPath("/database.sql.gz"), true);
  assert.equal(isScannerPath("/backup.7z"), true);
  assert.equal(isScannerPath("/vendor/phpunit/eval-stdin.php"), true);
  assert.equal(isScannerPath("/_darcs/prefs/binaries"), true);
  assert.equal(isScannerPath("/serviceAccountCredentials.json"), true);
  assert.equal(isScannerPath("/config/databases.yml"), true);
  assert.equal(isScannerPath("/secrets.py"), true);
  assert.equal(isScannerPath("/credentials.ts"), true);
  assert.equal(isScannerPath("/CVS/Root"), true);
  assert.equal(isScannerPath("/authorized_keys"), true);
  assert.equal(isScannerPath("/cpanel.config"), true);
  assert.equal(isScannerPath("/runtime-config.js"), true);
  assert.equal(isScannerPath("/.well-known/apple-app-site-association"), false);
  assert.equal(isScannerPath("/apple-touch-icon-precomposed.png"), false);
  assert.equal(isScannerPath("/opengraph-image"), false);
  assert.equal(isScannerPath("/null"), false);
  assert.equal(isScannerPath("/patterns/missing-slug"), false);
  assert.equal(isScannerPath("/images/venue-abc123.webp"), false);
});

test("generalizeUrlPath and groupReal4xxFindings collapse repetitive locale and hashed asset paths", () => {
  assert.equal(generalizeUrlPath("/zh-CN/gallery"), "/{locale}/gallery");
  assert.equal(generalizeUrlPath("/images/arena-roofless-v2-5e9ff228b85f.webp"), "/images/*.webp");
  assert.equal(isNonStandardPortHost("example.com:2083"), true);
  assert.equal(isNonStandardPortHost("example.com"), false);

  const groups = groupReal4xxFindings([
    { host: "assets.example.com", path: "/images/a-1111aaaa.webp", edgeStatus: 404, originStatus: 0, reqs: 500, bytes: 1000 },
    { host: "assets.example.com", path: "/images/b-2222bbbb.webp", edgeStatus: 404, originStatus: 0, reqs: 300, bytes: 600 },
    { host: "example.com:2083", path: "/login/", edgeStatus: 404, originStatus: 0, reqs: 99, bytes: 0 },
  ]);
  assert.equal(groups.length, 1);
  assert.equal(groups[0].reqs, 800);
  assert.equal(groups[0].pathCount, 2);
  assert.equal(groups[0].pattern, "/images/*.webp");
});

test("redactSecrets scrubs tokens, keys, and DB URLs", () => {
  const s =
    "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.secret12345 postgres://admin:pass@db:5432/app ms-abcdef1234567890 api_key=supersecret";
  const out = redactSecrets(s);
  assert.equal(out.includes("secret12345"), false);
  assert.equal(out.includes("admin:pass"), false);
  assert.equal(out.includes("ms-abcdef1234567890"), false);
  assert.equal(out.includes("supersecret"), false);
});

test("clusterLogErrors filters benign lines, normalizes IDs, and redacts secrets", () => {
  const logs = [
    "2026-12-06T01:00:00Z Error: old error before window",
    "2026-12-07T01:00:00Z ▲ Next.js 16.4.5",
    "2026-12-07T01:00:01Z ✓ Ready in 5ms",
    "2026-12-07T01:05:00Z TypeError: Cannot read properties of null (reading 'slug') for id 12345678-1234-1234-1234-123456789abc",
    "2026-12-07T01:06:00Z TypeError: Cannot read properties of null (reading 'slug') for id 87654321-4321-4321-4321-cba987654321",
    "2026-12-07T01:07:00Z Error: upstream failed token=secretvalue123",
  ].join("\n");

  const res = clusterLogErrors(logs, { sinceMs: Date.parse("2026-12-07T00:00:00Z") });
  assert.equal(res.clusters.length, 2);
  assert.equal(res.clusters[0].severity, "high");
  assert.equal(res.clusters[0].count, 2);
  assert.equal(res.clusters[1].sample.includes("secretvalue123"), false);
});

test("classifyContainerExit distinguishes normal deploy from silent healthcheck timeout kill", () => {
  const sinceMs = Date.parse("2026-12-06T03:00:00Z");

  // Case 1: Normal deploy rollout (finished within 2 minutes of deploy, ExitCode 143)
  const deployExit = classifyContainerExit(
    { state: "exited" },
    { State: { Status: "exited", ExitCode: 143, OOMKilled: false, FinishedAt: "2026-12-07T01:01:00Z", StartedAt: "2026-12-06T01:00:00Z" } },
    [{ deploymentId: "dep1", createdAt: "2026-12-07T01:00:00Z", finishedAt: "2026-12-07T01:01:30Z" }],
    { sinceMs, deployGraceMinutes: 10 },
  );
  assert.equal(deployExit.isAnomaly, false);
  assert.equal(deployExit.classification, "normal_deploy_rollout");

  // Case 1b: Normal deploy rollout where Docker flipped Health.Status to "unhealthy" on SIGTERM
  // despite FailingStreak === 0 and all pre-stop probes returning exitCode 0
  const deployExitWithStoppedUnhealthy = classifyContainerExit(
    { state: "exited" },
    {
      State: {
        Status: "exited",
        ExitCode: 143,
        OOMKilled: false,
        StartedAt: "2026-12-07T14:37:00Z",
        FinishedAt: "2026-12-08T01:53:38Z",
        Health: {
          Status: "unhealthy",
          FailingStreak: 0,
          Log: [{ Start: "2026-12-08T01:53:00Z", End: "2026-12-08T01:53:00Z", ExitCode: 0, Output: "" }],
        },
      },
    },
    [{ deploymentId: "dep2", createdAt: "2026-12-08T01:53:10Z", finishedAt: "2026-12-08T01:53:28Z" }],
    { sinceMs: Date.parse("2026-12-07T02:00:00Z"), deployGraceMinutes: 10 },
  );
  assert.equal(deployExitWithStoppedUnhealthy.isAnomaly, false);
  assert.equal(deployExitWithStoppedUnhealthy.classification, "normal_deploy_rollout");

  // Case 2: Silent healthcheck timeout kill (ExitCode 137, OOMKilled false, FailingStreak 3, NO recent deploy)
  const silentKill = classifyContainerExit(
    { state: "exited" },
    {
      State: {
        Status: "exited",
        ExitCode: 137,
        OOMKilled: false,
        StartedAt: "2026-12-07T02:05:15Z",
        FinishedAt: "2026-12-07T02:30:00Z",
        Health: {
          Status: "unhealthy",
          FailingStreak: 3,
          Log: [{ Start: "2026-12-07T02:29:43Z", End: "2026-12-07T02:29:48Z", ExitCode: -1, Output: "Health check exceeded timeout (5s)" }],
        },
      },
    },
    [{ deploymentId: "old", createdAt: "2026-12-05T15:52:59Z", finishedAt: "2026-12-05T15:53:14Z" }],
    { sinceMs, deployGraceMinutes: 10 },
  );
  assert.equal(silentKill.isAnomaly, true);
  assert.equal(silentKill.classification, "healthcheck_timeout_kill");
  assert.equal(silentKill.oomKilled, false);
});

test("diffFindingsWithLedger classifies new, worsened, ongoing, suppressed, and resolved", () => {
  const prevState = {
    issues: {
      fp_ongoing: {
        fingerprint: "fp_ongoing",
        site: "gridcraft.example",
        kind: "cf_404",
        title: "Real 404 /old",
        severity: "medium",
        status: "open",
        firstSeen: "2026-12-05T02:00:00Z",
        lastSeen: "2026-12-06T02:00:00Z",
        lastMetric: 40,
        occurrences: 2,
      },
      fp_worsened: {
        fingerprint: "fp_worsened",
        site: "gridcraft.example",
        kind: "cf_5xx",
        title: "5xx burst",
        severity: "high",
        status: "open",
        firstSeen: "2026-12-06T02:00:00Z",
        lastSeen: "2026-12-06T02:00:00Z",
        lastMetric: 10,
        occurrences: 1,
      },
      fp_ack: {
        fingerprint: "fp_ack",
        site: "gridcraft.example",
        kind: "cf_403",
        title: "Expected 403 /api/mcp",
        severity: "medium",
        status: "suppressed",
        firstSeen: "2026-12-01T02:00:00Z",
        lastSeen: "2026-12-06T02:00:00Z",
        lastMetric: 100,
        ackUntil: "2026-12-20T00:00:00Z",
        ackNote: "Expected anonymous probe rejection",
        occurrences: 5,
      },
      fp_resolved: {
        fingerprint: "fp_resolved",
        site: "stagesight.example",
        kind: "log_error",
        title: "Fixed null deref",
        severity: "high",
        status: "open",
        firstSeen: "2026-12-05T02:00:00Z",
        lastSeen: "2026-12-06T02:00:00Z",
        lastMetric: 8,
        occurrences: 2,
      },
    },
  };

  const current = [
    { fingerprint: "fp_new", site: "stagesight.example", kind: "container_crash", severity: "high", title: "Crash", metric: 3, eventStamp: "2026-12-07T02:30:00Z" },
    { fingerprint: "fp_ongoing", site: "gridcraft.example", kind: "cf_404", severity: "medium", title: "Real 404 /old", metric: 48 },
    { fingerprint: "fp_worsened", site: "gridcraft.example", kind: "cf_5xx", severity: "high", title: "5xx burst", metric: 35 },
    { fingerprint: "fp_ack", site: "gridcraft.example", kind: "cf_403", severity: "medium", title: "Expected 403 /api/mcp", metric: 120 },
  ];

  const { categorized } = diffFindingsWithLedger(current, prevState, "2026-12-07T02:00:00Z");
  assert.equal(categorized.new.length, 1);
  assert.equal(categorized.worsened.length, 1);
  assert.equal(categorized.ongoing.length, 1);
  assert.equal(categorized.suppressed.length, 1);
  assert.equal(categorized.resolved.length, 1);
  assert.equal(categorized.resolved[0].fingerprint, "fp_resolved");
});
