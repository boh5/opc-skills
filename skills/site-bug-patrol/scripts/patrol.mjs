#!/usr/bin/env node
/**
 * Site Bug Patrol — Zero-dependency read-only fleet bug-discovery collector & ledger.
 *
 * Dynamically discovers production apps & domains from Dokploy, matches Cloudflare zones
 * via `cf` CLI, inspects container crashes/OOM/healthcheck timeouts (distinguished from
 * normal deploys), clusters runtime log errors, queries Cloudflare `events.httpRequests`
 * SQL (5xx, real 404/4xx, cache hit rate, origin bandwidth, slow paths, crash-window traffic),
 * runs double-GET HTTP cache-header probes, and deduplicates findings in a local ledger.
 */

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const DEFAULT_CONFIG = {
  excludeProjects: ["test"],
  excludeAppNames: [],
  includeComposeNames: [],
  includeAppNames: [],
  includeUnmatchedZones: false,
  dokployEnvFiles: [],
  cfBin: null,
  repoSearchRoots: [],
  repoMap: {},
  extraProbes: {},
  ignoreLogPatterns: [],
  scannerPathPatterns: [],
  logLines: 1500,
  retainRuns: 30,
  thresholds: {
    cf5xxMin: 5,
    cf5xxHigh: 20,
    cf404Min: 25,
    cf403Min: 50,
    cf429Min: 30,
    logErrorMin: 3,
    cacheDropPp: 15,
    cacheMinReqs: 500,
    slowOriginMs: 2000,
    slowOriginMinReqs: 10,
    deployGraceMinutes: 10,
  },
};

const DEFAULT_SCANNER_PATTERNS = [
  /^\/wp-(login|admin|content|includes|cron|json|config)/i,
  /^\/xmlrpc\.php/i,
  /^\/(_darcs|CVS|SVN)(?:\/|$)/i,
  // Any hidden dotfile / dotdir segment (except standard /.well-known/)
  /(?:^|\/)\.(?!well-known(?:\/|$))[a-z0-9_~-]+/i,
  /(?:^|\/)(?:[a-z0-9_-]+\.)?env(?:\.[a-z0-9._-]+)?$/i,
  /(?:^|\/)(?:_?netrc|id_rsa(?:\.pub)?|authorized_keys|buildspec\.ya?ml|docker-compose(?:\.[a-z0-9_-]+)?\.ya?ml|(?:aws|gcp|service[_-]?account)[_-]?credentials(?:\.[a-z0-9_-]+)?(?:\.(?:json|ini|ya?ml))?|cpanel\.config|runtime-config\.js|databases\.ya?ml)$/i,
  /^\/(phpinfo|phpmyadmin|pma|adminer|cgi-bin|boaform|actuator|vendor\/phpunit|solr|jenkins|hudson|manager\/html|HNAP1|sdk|evox|autodiscover|owa|ecp|remote\/login|dns-query|geoserver|console)/i,
  /(?:^|\/)(?:configs?|secrets?|sftp-config|aws\.config|credentials)(?:\.[a-z0-9_-]+)?\.(?:json|js|ts|py|ya?ml|toml|ini|xml)$/i,
  /\.(php|asp|aspx|jsp|cgi|sql|sql\.gz|bak|backup|old|orig|swp|tar\.gz|tgz|zip|rar|7z|bz2|xz|dump|log|tfvars|ini|pem|key)$/i,
];

const LOCALE_SEGMENT_RE = /^\/(en|zh|zh-CN|zh-TW|zh-HK|ja|ko|de|fr|es|ru|it|pt|pt-BR|th|vi|id|ar|nl|pl|tr|uk|sv|da|fi|no|cs|hi)(?=\/|$)/;

export function generalizeUrlPath(urlPath) {
  let p = String(urlPath || "/").split("?")[0];
  p = p.replace(LOCALE_SEGMENT_RE, "/{locale}");
  p = p.replace(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, "<uuid>");
  // Collapse hashed static assets under /images/<name>-<hash>.<ext> or /models/<hash>/<file>
  p = p.replace(/^(\/images\/)[^/]+(\.[a-z0-9]{2,5})$/i, "$1*$2");
  p = p.replace(/^(\/models\/)[0-9a-f]{16,64}(\/[^/]+)$/i, "$1<hash>$2");
  p = p.replace(/\/[0-9a-f]{12,64}(\.[a-z0-9]{2,5})$/i, "/<hash>$1");
  p = p.replace(/-[0-9a-f]{8,16}(\.[a-z0-9]{2,5})$/i, "-<hash>$1");
  return p;
}

export function isNonStandardPortHost(host) {
  const m = String(host || "").match(/:(\d+)$/);
  if (!m) return false;
  return m[1] !== "80" && m[1] !== "443";
}

export function groupReal4xxFindings(real4xxRows) {
  const groups = new Map();
  for (const r of real4xxRows || []) {
    if (isNonStandardPortHost(r.host)) continue;
    const pattern = generalizeUrlPath(r.path);
    const key = `${r.edgeStatus}|${r.host}|${pattern}`;
    const existing = groups.get(key);
    if (existing) {
      existing.reqs += r.reqs;
      existing.bytes += r.bytes || 0;
      existing.pathCount += 1;
      if (existing.samples.length < 5) {
        existing.samples.push({ path: r.path, reqs: r.reqs, originStatus: r.originStatus });
      }
    } else {
      groups.set(key, {
        host: r.host,
        edgeStatus: r.edgeStatus,
        originStatus: r.originStatus,
        pattern,
        reqs: r.reqs,
        bytes: r.bytes || 0,
        pathCount: 1,
        samples: [{ path: r.path, reqs: r.reqs, originStatus: r.originStatus }],
      });
    }
  }
  return [...groups.values()].sort((a, b) => b.reqs - a.reqs);
}

const ERROR_HIGH_PATTERNS = [
  /\b(FATAL|PANIC|OOMKilled|ENOMEM|JavaScript heap out of memory|Allocation failed)\b/i,
  /\b(UnhandledPromiseRejection|UncaughtException|uncaughtException|unhandledRejection)\b/,
  /\b(ECONNREFUSED|ETIMEDOUT|EAI_AGAIN|EPIPE|Connection terminated unexpectedly|too many clients already|deadlock detected)\b/i,
  /\b(TypeError|ReferenceError|RangeError|SyntaxError|AggregateError)\b/,
  /\bstatus(?:Code)?[=:\s]+5\d\d\b/i,
  /\b50[0234]\b.*\b(error|failed|timeout|upstream|bad gateway)\b/i,
];

const ERROR_MEDIUM_PATTERNS = [
  /\b(ERROR|Exception|Failed to|failed with status)\b|\bERR_|Error:|ERR!/,
  /\b(DrizzleError|PostgresError|RedisError|ReplyError|AbortError|FetchError)\b/i,
  /\b(ECONNRESET|ENOTFOUND|socket hang up|headers timeout|body timeout)\b/i,
  /\[error\]/i,
];

const BENIGN_LOG_PATTERNS = [
  /^\s*▲\s*Next\.js/i,
  /^\s*✓\s*(Ready|Running|Starting|Compiled)/i,
  /^\s*-\s*(Local|Network|Environments|Experiments):/i,
  /\b(NEXT_REDIRECT|NEXT_NOT_FOUND)\b/,
  /\bGET\s+\/api\/health\b.*\b200\b/i,
];

export function expandHome(p) {
  if (!p) return p;
  if (p === "~") return os.homedir();
  if (p.startsWith("~/")) return path.join(os.homedir(), p.slice(2));
  return p;
}

export function sha256Short(input, len = 16) {
  return crypto.createHash("sha256").update(String(input)).digest("hex").slice(0, len);
}

export function redactSecrets(text) {
  if (!text) return "";
  return String(text)
    .replace(/\b(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}/gi, "$1[REDACTED]")
    .replace(/\b(ms|sk|pk|ghp|gho|ghu|ghs|xoxb|xoxp|AKIA)[-_A-Za-z0-9]{10,}/g, "$1-[REDACTED]")
    .replace(/\b(postgres(?:ql)?|redis(?:s)?|mysql|mongodb(?:\+srv)?):\/\/[^\s"'`]+/gi, "$1://[REDACTED]")
    .replace(/\b(api[_-]?key|token|secret|password|passwd|auth)=([^&\s"'`]+)/gi, "$1=[REDACTED]");
}

export function stripAnsi(text) {
  return String(text || "").replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "");
}

export function parseCfJson(raw) {
  const clean = stripAnsi(raw).replace(/\r/g, "");
  const lines = clean.split("\n");
  const startIdx = lines.findIndex((l) => {
    const t = l.trim();
    return t.startsWith("{") || t.startsWith("[");
  });
  if (startIdx === -1) {
    throw new Error(`No JSON payload found in cf output: ${clean.trim().slice(0, 220)}`);
  }
  const candidate = lines.slice(startIdx).join("\n").trim();
  return JSON.parse(candidate);
}

export function matchZoneForHost(host, zones) {
  const h = String(host || "").toLowerCase().replace(/\.$/, "");
  if (!h) return null;
  let best = null;
  for (const z of zones || []) {
    if (!z || z.status !== "active" || !z.name) continue;
    const zn = String(z.name).toLowerCase().replace(/\.$/, "");
    if (h === zn || h.endsWith("." + zn)) {
      if (!best || zn.length > best.name.length) best = z;
    }
  }
  return best;
}

export function parseImageRepo(dockerImage) {
  if (!dockerImage) return null;
  const withoutDigest = String(dockerImage).split("@")[0];
  const lastSlash = withoutDigest.lastIndexOf("/");
  const lastColon = withoutDigest.lastIndexOf(":");
  const withoutTag = lastColon > lastSlash ? withoutDigest.slice(0, lastColon) : withoutDigest;
  const parts = withoutTag.split("/").filter(Boolean);
  if (parts.length >= 2) {
    return {
      full: withoutTag,
      owner: parts[parts.length - 2],
      repo: parts[parts.length - 1],
      tag: lastColon > lastSlash ? withoutDigest.slice(lastColon + 1) : "",
    };
  }
  return { full: withoutTag, owner: "", repo: parts[0] || "", tag: "" };
}

export function isScannerPath(urlPath, extraPatterns = []) {
  const p = String(urlPath || "");
  for (const rx of DEFAULT_SCANNER_PATTERNS) {
    if (rx.test(p)) return true;
  }
  for (const pat of extraPatterns || []) {
    try {
      if (new RegExp(pat, "i").test(p)) return true;
    } catch {
      // ignore invalid user regex
    }
  }
  return false;
}

export function normalizeLogSignature(line) {
  return redactSecrets(stripAnsi(line))
    .replace(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?\s+/, "")
    .replace(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, "<uuid>")
    .replace(/\b[0-9a-f]{16,64}\b/gi, "<hex>")
    .replace(/\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b/g, "<ip>")
    .replace(/\b\d{4,}\b/g, "<num>")
    .replace(/\?[^\s"'`]+/g, "?<query>")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 180);
}

export function clusterLogErrors(rawLogs, { sinceMs = 0, ignorePatterns = [] } = {}) {
  let text = "";
  if (typeof rawLogs === "string") {
    try {
      const parsed = JSON.parse(rawLogs);
      text = typeof parsed === "string" ? parsed : rawLogs;
    } catch {
      text = rawLogs;
    }
  }
  const extraIgnore = (ignorePatterns || [])
    .map((p) => {
      try {
        return new RegExp(p, "i");
      } catch {
        return null;
      }
    })
    .filter(Boolean);

  const lines = text.split(/\r?\n/);
  const clusters = new Map();
  let scannedLines = 0;
  let inWindow = sinceMs <= 0;

  for (const rawLine of lines) {
    const clean = stripAnsi(rawLine).trim();
    if (!clean) continue;

    let ts = null;
    const m = clean.match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z)\s+(.*)$/);
    const body = m ? m[2] : clean;
    if (m) {
      const parsedMs = Date.parse(m[1]);
      if (!Number.isNaN(parsedMs)) {
        ts = m[1];
        inWindow = parsedMs >= sinceMs;
      }
    }
    if (!inWindow) continue;
    scannedLines++;

    if (BENIGN_LOG_PATTERNS.some((rx) => rx.test(body))) continue;
    if (extraIgnore.some((rx) => rx.test(body))) continue;

    const isHigh = ERROR_HIGH_PATTERNS.some((rx) => rx.test(body));
    const isMed = !isHigh && ERROR_MEDIUM_PATTERNS.some((rx) => rx.test(body));
    if (!isHigh && !isMed) continue;

    const sig = normalizeLogSignature(body);
    if (!sig) continue;
    const key = sha256Short(sig, 12);
    const existing = clusters.get(key);
    if (existing) {
      existing.count += 1;
      if (isHigh) existing.severity = "high";
      if (ts) existing.lastSeen = ts;
    } else {
      clusters.set(key, {
        key,
        signature: sig,
        severity: isHigh ? "high" : "medium",
        count: 1,
        firstSeen: ts,
        lastSeen: ts,
        sample: redactSecrets(body).slice(0, 320),
      });
    }
  }

  return {
    scannedLines,
    clusters: [...clusters.values()].sort((a, b) => {
      if (a.severity !== b.severity) return a.severity === "high" ? -1 : 1;
      return b.count - a.count;
    }),
  };
}

export function classifyContainerExit(container, containerConfig, deployments, { sinceMs = 0, deployGraceMinutes = 10 } = {}) {
  const state = containerConfig?.State || {};
  const finishedMs = state.FinishedAt && state.FinishedAt !== "0001-01-01T00:00:00Z" ? Date.parse(state.FinishedAt) : NaN;
  const startedMs = state.StartedAt && state.StartedAt !== "0001-01-01T00:00:00Z" ? Date.parse(state.StartedAt) : NaN;
  const exitCode = typeof state.ExitCode === "number" ? state.ExitCode : null;
  const oomKilled = Boolean(state.OOMKilled);
  const healthStatus = state.Health?.Status || null;
  const healthLogs = Array.isArray(state.Health?.Log)
    ? state.Health.Log.slice(-5).map((l) => ({
        start: l.Start,
        end: l.End,
        exitCode: l.ExitCode,
        output: redactSecrets(String(l.Output || "")).trim().slice(0, 240),
      }))
    : [];

  if (container.state === "running") {
    if (healthStatus === "unhealthy" || (containerConfig?.RestartCount || 0) > 0) {
      return {
        isAnomaly: true,
        classification: healthStatus === "unhealthy" ? "running_unhealthy" : "restarted_container",
        exitCode,
        oomKilled,
        healthStatus,
        restartCount: containerConfig?.RestartCount || 0,
        startedAt: state.StartedAt || null,
        finishedAt: null,
        healthLogs,
        error: redactSecrets(state.Error || ""),
      };
    }
    return { isAnomaly: false, classification: "healthy_running" };
  }

  // Non-running container: ignore if older than lookback window
  if (!Number.isNaN(finishedMs) && sinceMs > 0 && finishedMs < sinceMs) {
    return { isAnomaly: false, classification: "exited_before_window" };
  }

  // Check if aligned with a normal Dokploy deployment rollout
  const graceMs = deployGraceMinutes * 60 * 1000;
  const matchedDeploy = (deployments || []).find((d) => {
    const depTimes = [Date.parse(d.createdAt || ""), Date.parse(d.finishedAt || "")].filter((t) => !Number.isNaN(t));
    if (depTimes.length === 0 || Number.isNaN(finishedMs)) return false;
    return depTimes.some((t) => Math.abs(finishedMs - t) <= graceMs);
  });

  // Docker marks stopped containers' Health.Status as "unhealthy" on SIGTERM even when
  // FailingStreak is 0 and all pre-stop probes succeeded (exitCode 0). Only treat health
  // as genuinely failed when FailingStreak > 0 or a recent health probe returned non-zero.
  const failingStreak = Number(state.Health?.FailingStreak ?? 0);
  const hadRealHealthFailure =
    healthStatus === "unhealthy" && (failingStreak > 0 || healthLogs.some((l) => l.exitCode !== 0));

  if (matchedDeploy && !oomKilled && !hadRealHealthFailure && (exitCode === 0 || exitCode === 143 || exitCode === 137)) {
    return {
      isAnomaly: false,
      classification: "normal_deploy_rollout",
      matchedDeployId: matchedDeploy.deploymentId || matchedDeploy.id || null,
      finishedAt: state.FinishedAt || null,
    };
  }

  let classification = "unexpected_exit";
  if (oomKilled) {
    classification = "oom_killed";
  } else if (healthStatus === "unhealthy" && healthLogs.some((l) => /timeout|exceeded/i.test(l.output))) {
    classification = "healthcheck_timeout_kill";
  } else if (healthStatus === "unhealthy") {
    classification = "unhealthy_kill";
  } else if (exitCode === 137) {
    classification = "sigkill_137";
  }

  return {
    isAnomaly: true,
    classification,
    exitCode,
    oomKilled,
    healthStatus,
    failingStreak: state.Health?.FailingStreak ?? null,
    startedAt: state.StartedAt || null,
    finishedAt: state.FinishedAt || null,
    uptimeSec: !Number.isNaN(startedMs) && !Number.isNaN(finishedMs) ? Math.max(0, Math.round((finishedMs - startedMs) / 1000)) : null,
    healthLogs,
    error: redactSecrets(state.Error || ""),
  };
}

export function diffFindingsWithLedger(currentFindings, prevState, nowIso = new Date().toISOString()) {
  const prevIssues = prevState?.issues || {};
  const nextIssues = {};
  const nowMs = Date.parse(nowIso);

  const categorized = {
    new: [],
    worsened: [],
    ongoing: [],
    suppressed: [],
    resolved: [],
  };

  const seenFingerprints = new Set();

  for (const f of currentFindings) {
    seenFingerprints.add(f.fingerprint);
    const prev = prevIssues[f.fingerprint];
    const ackUntilMs = prev?.ackUntil ? Date.parse(prev.ackUntil) : NaN;
    const isAckActive = !Number.isNaN(ackUntilMs) && ackUntilMs > nowMs;

    let status = "new";
    let worsenedReason = null;

    if (prev && prev.status !== "resolved") {
      const prevVal = Number(prev.lastMetric ?? 0);
      const currVal = Number(f.metric ?? 0);
      const isNewEventStamp = Boolean(f.eventStamp && prev.lastEventStamp && f.eventStamp !== prev.lastEventStamp);

      if (isAckActive) {
        const spikeOverride = prevVal > 0 && currVal >= prevVal * 5 && currVal - prevVal >= 20;
        if (spikeOverride || isNewEventStamp) {
          status = "worsened";
          worsenedReason = isNewEventStamp ? `new occurrence (${f.eventStamp})` : `spiked ${prevVal} -> ${currVal} (overrode ack)`;
        } else {
          status = "suppressed";
        }
      } else if (
        isNewEventStamp ||
        (prevVal > 0 && currVal >= prevVal * 2 && currVal - prevVal >= 10) ||
        (f.kind === "cache_regression" && currVal - prevVal >= 10)
      ) {
        status = "worsened";
        worsenedReason = isNewEventStamp ? `new occurrence (${f.eventStamp})` : `${prevVal} -> ${currVal}`;
      } else {
        status = "ongoing";
      }
    } else if (isAckActive) {
      status = "suppressed";
    }

    const enriched = {
      ...f,
      ledgerStatus: status,
      worsenedReason,
      firstSeen: prev?.firstSeen || nowIso,
      occurrences: (prev?.occurrences || 0) + 1,
      ackNote: prev?.ackNote || null,
      ackUntil: isAckActive ? prev.ackUntil : null,
    };

    categorized[status].push(enriched);

    nextIssues[f.fingerprint] = {
      fingerprint: f.fingerprint,
      site: f.site,
      kind: f.kind,
      title: f.title,
      severity: f.severity,
      status: status === "suppressed" ? "suppressed" : "open",
      firstSeen: enriched.firstSeen,
      lastSeen: nowIso,
      lastMetric: Number(f.metric ?? 0),
      lastEventStamp: f.eventStamp || prev?.lastEventStamp || null,
      occurrences: enriched.occurrences,
      ackUntil: enriched.ackUntil,
      ackNote: enriched.ackNote,
    };
  }

  for (const [fp, prev] of Object.entries(prevIssues)) {
    if (seenFingerprints.has(fp)) continue;
    const ackUntilMs = prev?.ackUntil ? Date.parse(prev.ackUntil) : NaN;
    if (!Number.isNaN(ackUntilMs) && ackUntilMs > nowMs) {
      // Keep active suppression record even if quiet in this window
      nextIssues[fp] = prev;
      continue;
    }
    if (prev.status === "open") {
      categorized.resolved.push({
        fingerprint: fp,
        site: prev.site,
        kind: prev.kind,
        title: prev.title,
        severity: prev.severity,
        firstSeen: prev.firstSeen,
        lastSeen: prev.lastSeen,
        lastMetric: prev.lastMetric,
      });
    }
  }

  return { categorized, nextIssues };
}

function loadEnvFile(envPath, target) {
  const full = expandHome(envPath);
  if (!full || !fs.existsSync(full)) return false;
  for (const rawLine of fs.readFileSync(full, "utf8").split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^(?:export\s+)?([A-Z0-9_]+)=(.*)$/);
    if (!m) continue;
    const [, key, rawVal] = m;
    const val = rawVal.trim().replace(/^(['"])(.*)\1$/, "$2");
    if (!target[key] && val) target[key] = val;
  }
  return true;
}

function loadWorkspaceConfig(workspace) {
  const stateDir = path.join(workspace, ".site-bug-patrol");
  const configPath = path.join(stateDir, "config.json");
  let userCfg = {};
  if (fs.existsSync(configPath)) {
    userCfg = JSON.parse(fs.readFileSync(configPath, "utf8"));
  }
  return {
    stateDir,
    configPath,
    statePath: path.join(stateDir, "state.json"),
    runsDir: path.join(stateDir, "runs"),
    config: {
      ...DEFAULT_CONFIG,
      ...userCfg,
      thresholds: { ...DEFAULT_CONFIG.thresholds, ...(userCfg.thresholds || {}) },
    },
  };
}

function resolveDokployCreds(workspace, stateDir, config) {
  const bag = {
    DOKPLOY_URL: process.env.DOKPLOY_URL || "",
    DOKPLOY_API_KEY: process.env.DOKPLOY_API_KEY || "",
  };
  const candidates = [
    path.join(stateDir, ".env"),
    path.join(workspace, ".env.local"),
    ...(config.dokployEnvFiles || []),
  ];
  for (const p of candidates) {
    if (bag.DOKPLOY_URL && bag.DOKPLOY_API_KEY) break;
    loadEnvFile(p, bag);
  }
  const baseUrl = (bag.DOKPLOY_URL || "").replace(/\/+$/, "");
  const apiKey = bag.DOKPLOY_API_KEY || "";
  if (!baseUrl || !apiKey) return null;
  return { baseUrl, apiKey };
}

function resolveCfBin(config) {
  const candidates = [
    config.cfBin,
    process.env.CF_BIN,
    "cf",
    path.join(os.homedir(), "Library/pnpm/cf"),
    path.join(os.homedir(), ".local/share/pnpm/cf"),
    "/opt/homebrew/bin/cf",
    "/usr/local/bin/cf",
  ].filter(Boolean);

  for (const bin of candidates) {
    try {
      if (bin === "cf") {
        const found = execFileSync("which", ["cf"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
        if (found) return found;
      } else if (fs.existsSync(expandHome(bin))) {
        return expandHome(bin);
      }
    } catch {
      // continue
    }
  }
  return null;
}

async function dokployGet(creds, endpoint) {
  const url = `${creds.baseUrl}/api/${endpoint}`;
  const res = await fetch(url, {
    headers: { "x-api-key": creds.apiKey, accept: "application/json" },
    signal: AbortSignal.timeout(20000),
  });
  const text = await res.text();
  let data = text;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // keep raw text
  }
  if (!res.ok) {
    throw new Error(`Dokploy GET ${endpoint} failed (${res.status}): ${String(text).slice(0, 180)}`);
  }
  return data;
}

function cfExec(cfBin, args, timeoutMs = 30000) {
  try {
    const out = execFileSync(cfBin, args, {
      encoding: "utf8",
      timeout: timeoutMs,
      maxBuffer: 10 * 1024 * 1024,
      stdio: ["ignore", "pipe", "pipe"],
    });
    return parseCfJson(out);
  } catch (err) {
    const detail = stripAnsi(`${err?.stderr || ""}\n${err?.stdout || ""}`).trim();
    throw new Error(detail ? detail.slice(0, 320) : String(err?.message || err).slice(0, 240));
  }
}

function runCfSql(cfBin, zoneId, sql, sinceIso, untilIso) {
  if (!/^[a-f0-9]{32}$/.test(zoneId)) {
    throw new Error(`Invalid Cloudflare zone ID: ${zoneId}`);
  }
  const parsed = cfExec(cfBin, [
    "-q",
    "sql",
    "query",
    sql.replace(/\s+/g, " ").trim(),
    "--scope-zone",
    zoneId,
    "--time-since",
    sinceIso,
    "--time-until",
    untilIso,
  ]);
  return Array.isArray(parsed?.data) ? parsed.data : [];
}

function collectCloudflareZone(cfBin, zoneId, sinceIso, untilIso, scannerPatterns) {
  const hostRows = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      sum(sampleInterval) AS totalReqs,
      sum(CASE WHEN edgeResponseStatus >= 200 AND edgeResponseStatus < 300 THEN sampleInterval ELSE 0 END) AS status2xx,
      sum(CASE WHEN edgeResponseStatus >= 300 AND edgeResponseStatus < 400 THEN sampleInterval ELSE 0 END) AS status3xx,
      sum(CASE WHEN edgeResponseStatus >= 400 AND edgeResponseStatus < 500 THEN sampleInterval ELSE 0 END) AS status4xx,
      sum(CASE WHEN edgeResponseStatus = 404 THEN sampleInterval ELSE 0 END) AS status404,
      sum(CASE WHEN edgeResponseStatus = 403 THEN sampleInterval ELSE 0 END) AS status403,
      sum(CASE WHEN edgeResponseStatus = 429 THEN sampleInterval ELSE 0 END) AS status429,
      sum(CASE WHEN edgeResponseStatus >= 500 OR originResponseStatus >= 500 THEN sampleInterval ELSE 0 END) AS status5xx,
      sum(CASE WHEN edgeResponseStatus >= 200 AND edgeResponseStatus < 300 AND originResponseStatus IN (0, 304) THEN sampleInterval ELSE 0 END) AS edgeServed2xx,
      sum(CASE WHEN edgeResponseStatus >= 200 AND edgeResponseStatus < 300 AND originResponseStatus NOT IN (0, 304) THEN sampleInterval ELSE 0 END) AS originFetched2xx,
      sum(edgeResponseBytes * sampleInterval) AS totalBytes,
      sum(CASE WHEN originResponseStatus NOT IN (0, 304) THEN edgeResponseBytes * sampleInterval ELSE 0 END) AS originBytes,
      sum(CASE WHEN originResponseStatus > 0 THEN originResponseDurationMs * sampleInterval ELSE 0 END) AS originDurSum,
      sum(CASE WHEN originResponseStatus > 0 THEN sampleInterval ELSE 0 END) AS originDurReqs,
      APPROX_MAX(originResponseDurationMs) AS maxOriginMs
    FROM events.httpRequests
    WHERE requestSource = 'eyeball'
    GROUP BY host
    ORDER BY totalReqs DESC
    LIMIT 20
    FORMAT JSON`,
    sinceIso,
    untilIso,
  );

  const hosts = hostRows.map((r) => {
    const totalReqs = Number(r.totalReqs || 0);
    const status2xx = Number(r.status2xx || 0);
    const edgeServed2xx = Number(r.edgeServed2xx || 0);
    const originFetched2xx = Number(r.originFetched2xx || 0);
    const totalBytes = Number(r.totalBytes || 0);
    const originBytes = Number(r.originBytes || 0);
    const originDurReqs = Number(r.originDurReqs || 0);
    const originDurSum = Number(r.originDurSum || 0);
    return {
      host: r.host,
      totalReqs,
      status2xx,
      status3xx: Number(r.status3xx || 0),
      status4xx: Number(r.status4xx || 0),
      status404: Number(r.status404 || 0),
      status403: Number(r.status403 || 0),
      status429: Number(r.status429 || 0),
      status5xx: Number(r.status5xx || 0),
      edgeServed2xx,
      originFetched2xx,
      cacheHitRatePct: status2xx > 0 ? Number(((edgeServed2xx / status2xx) * 100).toFixed(1)) : null,
      totalBytes,
      originBytes,
      byteOffloadPct: totalBytes > 0 ? Number((((totalBytes - originBytes) / totalBytes) * 100).toFixed(1)) : null,
      avgOriginMs: originDurReqs > 0 ? Math.round(originDurSum / originDurReqs) : 0,
      maxOriginMs: Number(r.maxOriginMs || 0),
    };
  });

  const top5xx = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      clientRequestPath AS path,
      edgeResponseStatus AS edgeStatus,
      originResponseStatus AS originStatus,
      sum(sampleInterval) AS reqs,
      sum(originResponseDurationMs * sampleInterval) AS durSum,
      APPROX_MAX(originResponseDurationMs) AS maxOriginMs
    FROM events.httpRequests
    WHERE requestSource = 'eyeball' AND (edgeResponseStatus >= 500 OR originResponseStatus >= 500)
    GROUP BY host, path, edgeStatus, originStatus
    ORDER BY reqs DESC
    LIMIT 25
    FORMAT JSON`,
    sinceIso,
    untilIso,
  )
    .map((r) => ({
      host: r.host,
      path: r.path,
      edgeStatus: Number(r.edgeStatus || 0),
      originStatus: Number(r.originStatus || 0),
      reqs: Number(r.reqs || 0),
      avgOriginMs: Number(r.reqs || 0) > 0 ? Math.round(Number(r.durSum || 0) / Number(r.reqs || 1)) : 0,
      maxOriginMs: Number(r.maxOriginMs || 0),
    }))
    .filter((r) => !isNonStandardPortHost(r.host));

  const raw4xx = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      clientRequestPath AS path,
      edgeResponseStatus AS edgeStatus,
      originResponseStatus AS originStatus,
      sum(sampleInterval) AS reqs,
      sum(edgeResponseBytes * sampleInterval) AS bytes
    FROM events.httpRequests
    WHERE requestSource = 'eyeball' AND edgeResponseStatus IN (404, 403, 429)
    GROUP BY host, path, edgeStatus, originStatus
    ORDER BY reqs DESC
    LIMIT 60
    FORMAT JSON`,
    sinceIso,
    untilIso,
  );

  let scannerNoise4xx = 0;
  const real4xx = [];
  for (const r of raw4xx) {
    const reqs = Number(r.reqs || 0);
    if (isScannerPath(r.path, scannerPatterns) || isNonStandardPortHost(r.host)) {
      scannerNoise4xx += reqs;
      continue;
    }
    real4xx.push({
      host: r.host,
      path: r.path,
      edgeStatus: Number(r.edgeStatus || 0),
      originStatus: Number(r.originStatus || 0),
      reqs,
      bytes: Number(r.bytes || 0),
    });
  }
  const real4xxGroups = groupReal4xxFindings(real4xx).slice(0, 20);

  const originBandwidthHotspots = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      clientRequestPath AS path,
      sum(sampleInterval) AS totalReqs,
      sum(CASE WHEN originResponseStatus IN (0, 304) THEN sampleInterval ELSE 0 END) AS edgeHitReqs,
      sum(CASE WHEN originResponseStatus NOT IN (0, 304) THEN sampleInterval ELSE 0 END) AS originReqs,
      sum(CASE WHEN originResponseStatus NOT IN (0, 304) THEN edgeResponseBytes * sampleInterval ELSE 0 END) AS originBytes,
      sum(CASE WHEN originResponseStatus > 0 THEN originResponseDurationMs * sampleInterval ELSE 0 END) AS durSum,
      sum(CASE WHEN originResponseStatus > 0 THEN sampleInterval ELSE 0 END) AS durReqs
    FROM events.httpRequests
    WHERE requestSource = 'eyeball' AND edgeResponseStatus >= 200 AND edgeResponseStatus < 300
    GROUP BY host, path
    ORDER BY originBytes DESC
    LIMIT 15
    FORMAT JSON`,
    sinceIso,
    untilIso,
  ).map((r) => {
    const totalReqs = Number(r.totalReqs || 0);
    const edgeHitReqs = Number(r.edgeHitReqs || 0);
    const durReqs = Number(r.durReqs || 0);
    return {
      host: r.host,
      path: r.path,
      totalReqs,
      originReqs: Number(r.originReqs || 0),
      cacheHitRatePct: totalReqs > 0 ? Number(((edgeHitReqs / totalReqs) * 100).toFixed(1)) : null,
      originBytes: Number(r.originBytes || 0),
      avgOriginMs: durReqs > 0 ? Math.round(Number(r.durSum || 0) / durReqs) : 0,
    };
  });

  const slowOriginPaths = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      clientRequestPath AS path,
      sum(sampleInterval) AS originReqs,
      sum(originResponseDurationMs * sampleInterval) AS durSum,
      APPROX_MAX(originResponseDurationMs) AS maxOriginMs
    FROM events.httpRequests
    WHERE requestSource = 'eyeball' AND originResponseStatus > 0 AND originResponseDurationMs > 0
    GROUP BY host, path
    ORDER BY durSum DESC
    LIMIT 30
    FORMAT JSON`,
    sinceIso,
    untilIso,
  )
    .map((r) => ({
      host: r.host,
      path: r.path,
      originReqs: Number(r.originReqs || 0),
      avgOriginMs: Math.round(Number(r.durSum || 0) / Math.max(1, Number(r.originReqs || 1))),
      maxOriginMs: Number(r.maxOriginMs || 0),
    }))
    .filter((r) => r.originReqs >= 10)
    .sort((a, b) => b.avgOriginMs - a.avgOriginMs)
    .slice(0, 12);

  return {
    hosts: hosts.filter((h) => !isNonStandardPortHost(h.host)),
    top5xx,
    real4xx: real4xx.slice(0, 25),
    real4xxGroups,
    scannerNoise4xx,
    originBandwidthHotspots,
    slowOriginPaths,
  };
}

function collectCrashWindowCf(cfBin, zoneId, finishedAtIso) {
  const finishedMs = Date.parse(finishedAtIso);
  if (Number.isNaN(finishedMs)) return null;
  const winStart = new Date(finishedMs - 5 * 60 * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
  const winEnd = new Date(finishedMs + 60 * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
  const rows = runCfSql(
    cfBin,
    zoneId,
    `SELECT
      clientRequestHttpHost AS host,
      clientRequestPath AS path,
      edgeResponseStatus AS edgeStatus,
      originResponseStatus AS originStatus,
      sum(sampleInterval) AS reqs,
      sum(CASE WHEN originResponseStatus > 0 THEN originResponseDurationMs * sampleInterval ELSE 0 END) AS durSum,
      APPROX_MAX(originResponseDurationMs) AS maxOriginMs
    FROM events.httpRequests
    WHERE requestSource = 'eyeball' AND (originResponseStatus > 0 OR edgeResponseStatus >= 500)
    GROUP BY host, path, edgeStatus, originStatus
    ORDER BY reqs DESC
    LIMIT 15
    FORMAT JSON`,
    winStart,
    winEnd,
  );
  return {
    windowStart: winStart,
    windowEnd: winEnd,
    topOriginRequests: rows.map((r) => ({
      host: r.host,
      path: r.path,
      edgeStatus: Number(r.edgeStatus || 0),
      originStatus: Number(r.originStatus || 0),
      reqs: Number(r.reqs || 0),
      avgOriginMs: Number(r.reqs || 0) > 0 ? Math.round(Number(r.durSum || 0) / Number(r.reqs || 1)) : 0,
      maxOriginMs: Number(r.maxOriginMs || 0),
    })),
  };
}

async function doubleProbeUrl(url) {
  const headers = {
    "user-agent": "Mozilla/5.0 (compatible; SiteBugPatrol/0.1; +read-only)",
    accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
  };
  const attempt = async () => {
    const t0 = Date.now();
    try {
      const res = await fetch(url, { headers, redirect: "follow", signal: AbortSignal.timeout(12000) });
      // Drain body minimally to release socket cleanly
      try {
        await res.arrayBuffer();
      } catch {
        // ignore body read error
      }
      const setCookies = typeof res.headers.getSetCookie === "function" ? res.headers.getSetCookie() : [];
      return {
        ok: res.ok,
        status: res.status,
        latencyMs: Date.now() - t0,
        finalUrl: res.url,
        cacheControl: res.headers.get("cache-control") || "",
        cfCacheStatus: res.headers.get("cf-cache-status") || "",
        age: res.headers.get("age") || "",
        hasSetCookie: setCookies.length > 0 || Boolean(res.headers.get("set-cookie")),
        error: null,
      };
    } catch (err) {
      return {
        ok: false,
        status: 0,
        latencyMs: Date.now() - t0,
        finalUrl: url,
        cacheControl: "",
        cfCacheStatus: "",
        age: "",
        hasSetCookie: false,
        error: String(err?.message || err).slice(0, 180),
      };
    }
  };
  const first = await attempt();
  await new Promise((r) => setTimeout(r, 300));
  const second = await attempt();
  return { url, first, second };
}

function findLocalRepo(siteInfo, config) {
  const map = config.repoMap || {};
  for (const key of [siteInfo.primaryHost, siteInfo.appName, siteInfo.repo?.repo, siteInfo.projectName].filter(Boolean)) {
    if (map[key]) {
      const p = expandHome(map[key]);
      if (fs.existsSync(p)) return p;
    }
  }
  const targetRepo = (siteInfo.repo?.repo || "").toLowerCase();
  const targetFull = siteInfo.repo?.owner && siteInfo.repo?.repo ? `${siteInfo.repo.owner}/${siteInfo.repo.repo}`.toLowerCase() : "";
  if (!targetRepo) return null;

  for (const rootRaw of config.repoSearchRoots || []) {
    const root = expandHome(rootRaw);
    if (!fs.existsSync(root)) continue;
    const queue = [{ dir: root, depth: 0 }];
    while (queue.length > 0) {
      const { dir, depth } = queue.shift();
      let entries = [];
      try {
        entries = fs.readdirSync(dir, { withFileTypes: true });
      } catch {
        continue;
      }
      for (const ent of entries) {
        if (!ent.isDirectory() || ent.name.startsWith(".") || ent.name === "node_modules") continue;
        const full = path.join(dir, ent.name);
        const gitCfg = path.join(full, ".git", "config");
        if (fs.existsSync(gitCfg)) {
          try {
            const cfgText = fs.readFileSync(gitCfg, "utf8").toLowerCase();
            if ((targetFull && cfgText.includes(targetFull)) || ent.name.toLowerCase() === targetRepo) {
              return full;
            }
          } catch {
            // ignore
          }
        } else if (depth < 2) {
          queue.push({ dir: full, depth: depth + 1 });
        }
      }
    }
  }
  return null;
}

function pickPrimaryHost(domains) {
  const hosts = [];
  for (const d of domains || []) {
    try {
      const u = new URL(d);
      hosts.push({ host: u.hostname.toLowerCase(), origin: u.origin });
    } catch {
      // ignore
    }
  }
  if (hosts.length === 0) return null;
  hosts.sort((a, b) => {
    const aWww = a.host.startsWith("www.") ? 1 : 0;
    const bWww = b.host.startsWith("www.") ? 1 : 0;
    if (aWww !== bWww) return aWww - bWww;
    return a.host.length - b.host.length;
  });
  return hosts[0];
}

function evaluateSiteFindings(site, prevSiteBaseline, thresholds) {
  const findings = [];
  const siteId = site.primaryHost || site.appName;

  // 1. Container crashes / unhealthy / sibling DB or Redis anomalies
  for (const anomaly of site.containerAnomalies || []) {
    findings.push({
      fingerprint: sha256Short(`${siteId}:container:${anomaly.serviceName}:${anomaly.classification}`),
      site: siteId,
      kind: "container_crash",
      severity: "high",
      title: `${anomaly.serviceName} ${anomaly.classification} (exit=${anomaly.exitCode ?? "?"}${anomaly.oomKilled ? ", OOM" : ""})`,
      metric: anomaly.failingStreak || 1,
      eventStamp: anomaly.finishedAt || anomaly.startedAt || null,
      details: anomaly,
    });
  }

  // 2. Runtime log error clusters
  for (const c of site.logSummary?.clusters || []) {
    const minNeeded = c.severity === "high" ? 1 : thresholds.logErrorMin;
    if (c.count < minNeeded) continue;
    findings.push({
      fingerprint: sha256Short(`${siteId}:log:${c.key}`),
      site: siteId,
      kind: "log_error",
      severity: c.severity,
      title: `Runtime log error (x${c.count}): ${c.signature.slice(0, 90)}`,
      metric: c.count,
      eventStamp: null,
      details: c,
    });
  }

  // 3. Cloudflare 5xx, 404, 403, 429, cache regression, slow origin
  if (site.cloudflare && !site.cloudflare.error) {
    const cf = site.cloudflare;
    const mainHost = cf.hosts.find((h) => h.host === site.primaryHost) || cf.hosts[0] || null;
    const total5xx = cf.hosts.reduce((acc, h) => acc + h.status5xx, 0);

    if (total5xx >= thresholds.cf5xxMin) {
      findings.push({
        fingerprint: sha256Short(`${siteId}:cf_5xx:zone`),
        site: siteId,
        kind: "cf_5xx",
        severity: total5xx >= thresholds.cf5xxHigh ? "high" : "medium",
        title: `Cloudflare 5xx burst (${total5xx} reqs across ${cf.top5xx.length} path(s))`,
        metric: total5xx,
        eventStamp: null,
        details: { total5xx, top5xx: cf.top5xx.slice(0, 8) },
      });
    }

    for (const g of cf.real4xxGroups || []) {
      const limit = g.edgeStatus === 404 ? thresholds.cf404Min : g.edgeStatus === 403 ? thresholds.cf403Min : thresholds.cf429Min;
      if (g.reqs < limit) continue;
      const scopeLabel = g.pathCount > 1 ? ` across ${g.pathCount} paths` : "";
      findings.push({
        fingerprint: sha256Short(`${siteId}:cf_${g.edgeStatus}:${g.host}:${g.pattern}`),
        site: siteId,
        kind: `cf_${g.edgeStatus}`,
        severity: g.edgeStatus === 404 && g.reqs >= 1000 ? "high" : "medium",
        title: `Real ${g.edgeStatus} hotspot (${g.reqs} reqs${scopeLabel}): ${g.host}${g.pattern}`,
        metric: g.reqs,
        eventStamp: null,
        details: g,
      });
    }

    if (mainHost && mainHost.status2xx >= thresholds.cacheMinReqs && mainHost.cacheHitRatePct !== null) {
      const prevHit = prevSiteBaseline?.lastCacheHitRatePct;
      if (typeof prevHit === "number" && prevHit - mainHost.cacheHitRatePct >= thresholds.cacheDropPp) {
        const dropPp = Number((prevHit - mainHost.cacheHitRatePct).toFixed(1));
        findings.push({
          fingerprint: sha256Short(`${siteId}:cache_regression:${mainHost.host}`),
          site: siteId,
          kind: "cache_regression",
          severity: "medium",
          title: `Cache hit rate dropped ${dropPp}pp (${prevHit}% -> ${mainHost.cacheHitRatePct}%) on ${mainHost.host}`,
          metric: dropPp,
          eventStamp: null,
          details: {
            host: mainHost.host,
            prevCacheHitRatePct: prevHit,
            currentCacheHitRatePct: mainHost.cacheHitRatePct,
            originBytes: mainHost.originBytes,
            topOriginHotspots: cf.originBandwidthHotspots.slice(0, 5),
          },
        });
      }
    }

    for (const s of cf.slowOriginPaths || []) {
      if (s.avgOriginMs >= thresholds.slowOriginMs && s.originReqs >= thresholds.slowOriginMinReqs) {
        findings.push({
          fingerprint: sha256Short(`${siteId}:slow_origin:${s.host}:${s.path}`),
          site: siteId,
          kind: "slow_origin",
          severity: "medium",
          title: `Slow origin path (avg ${s.avgOriginMs}ms, max ${s.maxOriginMs}ms, ${s.originReqs} reqs): ${s.host}${s.path}`,
          metric: s.avgOriginMs,
          eventStamp: null,
          details: s,
        });
      }
    }
  }

  // 4. Live HTTP double-GET probe checks
  for (const p of site.httpProbes || []) {
    const finalStatus = p.second.status || p.first.status;
    if (finalStatus === 0 || finalStatus >= 500) {
      findings.push({
        fingerprint: sha256Short(`${siteId}:http_down:${p.url}`),
        site: siteId,
        kind: "http_probe_error",
        severity: "high",
        title: `Public HTTP probe failed (status=${finalStatus}): ${p.url}`,
        metric: finalStatus || 599,
        eventStamp: null,
        details: p,
      });
    } else if (p.second.hasSetCookie) {
      findings.push({
        fingerprint: sha256Short(`${siteId}:http_set_cookie:${p.url}`),
        site: siteId,
        kind: "http_cache_header",
        severity: "medium",
        title: `Public page emits Set-Cookie (breaks edge caching): ${p.url}`,
        metric: 1,
        eventStamp: null,
        details: p,
      });
    } else {
      const isUncacheableNow = /private|no-store/i.test(p.second.cacheControl);
      const wasCacheableBefore = prevSiteBaseline?.probeCacheable?.[p.url] === true;
      if (isUncacheableNow && wasCacheableBefore) {
        findings.push({
          fingerprint: sha256Short(`${siteId}:http_no_store:${p.url}`),
          site: siteId,
          kind: "http_cache_header",
          severity: "medium",
          title: `Public page regressed to uncacheable (${p.second.cacheControl}): ${p.url}`,
          metric: 1,
          eventStamp: null,
          details: p,
        });
      }
    }
  }

  return findings;
}

function pruneOldRuns(runsDir, keep) {
  if (!fs.existsSync(runsDir)) return;
  const dirs = fs.readdirSync(runsDir).sort();
  while (dirs.length > keep) {
    const oldest = dirs.shift();
    fs.rmSync(path.join(runsDir, oldest), { recursive: true, force: true });
  }
}

async function cmdCollect(opts) {
  const workspace = path.resolve(expandHome(opts.workspace || process.cwd()));
  const { stateDir, statePath, runsDir, config } = loadWorkspaceConfig(workspace);
  const hours = Number(opts.hours || 24);
  const now = new Date();
  const since = new Date(now.getTime() - hours * 3600 * 1000);
  const nowIso = now.toISOString().replace(/\.\d{3}Z$/, "Z");
  const sinceIso = since.toISOString().replace(/\.\d{3}Z$/, "Z");
  const sinceMs = since.getTime();

  const degradedSources = [];
  const prevState = fs.existsSync(statePath) ? JSON.parse(fs.readFileSync(statePath, "utf8")) : { sites: {}, issues: {} };

  const creds = resolveDokployCreds(workspace, stateDir, config);
  if (!creds) {
    throw new Error(
      `Missing DOKPLOY_URL / DOKPLOY_API_KEY. Set env vars, create ${path.join(stateDir, ".env")}, or list env file path in config.json dokployEnvFiles.`,
    );
  }

  const [projects, allContainers] = await Promise.all([
    dokployGet(creds, "project.all"),
    dokployGet(creds, "docker.getContainers"),
  ]);

  let cfBin = null;
  let cfZones = [];
  if (!opts.noCf) {
    cfBin = resolveCfBin(config);
    if (!cfBin) {
      degradedSources.push("Cloudflare CLI `cf` not found in PATH or config.cfBin");
    } else {
      try {
        cfZones = cfExec(cfBin, ["-q", "zones", "list"]);
        if (!Array.isArray(cfZones)) cfZones = [];
      } catch (err) {
        degradedSources.push(`Cloudflare zones list failed: ${String(err.message || err).slice(0, 160)}`);
      }
    }
  }

  const excludeProjects = new Set((config.excludeProjects || []).map((s) => s.toLowerCase()));
  const excludeApps = new Set((config.excludeAppNames || []).map((s) => s.toLowerCase()));
  const includeCompose = new Set((config.includeComposeNames || []).map((s) => s.toLowerCase()));
  const siteFilter = opts.site ? String(opts.site).toLowerCase() : null;

  const discoveredSites = [];
  const skippedServices = [];
  const matchedZoneIds = new Set();

  for (const proj of projects || []) {
    if (excludeProjects.has(String(proj.name || "").toLowerCase())) {
      skippedServices.push({ project: proj.name, reason: "excluded_project" });
      continue;
    }
    for (const env of proj.environments || []) {
      const siblingServices = [];
      for (const pg of env.postgres || []) {
        if (!pg.postgresId) continue;
        const pgDetail = await dokployGet(creds, `postgres.one?postgresId=${encodeURIComponent(pg.postgresId)}`).catch(() => null);
        if (pgDetail?.appName) siblingServices.push({ kind: "postgres", appName: pgDetail.appName, name: pg.name });
      }
      for (const rd of env.redis || []) {
        if (!rd.redisId) continue;
        const rdDetail = await dokployGet(creds, `redis.one?redisId=${encodeURIComponent(rd.redisId)}`).catch(() => null);
        if (rdDetail?.appName) siblingServices.push({ kind: "redis", appName: rdDetail.appName, name: rd.name });
      }

      for (const app of env.applications || []) {
        if (app.applicationStatus !== "done") {
          skippedServices.push({ project: proj.name, appName: app.name, reason: `inactive(${app.applicationStatus})` });
          continue;
        }

        const appDetail = await dokployGet(creds, `application.one?applicationId=${encodeURIComponent(app.applicationId)}`);
        const resolvedAppName = appDetail?.appName || app.name;
        if (excludeApps.has(String(resolvedAppName || "").toLowerCase())) {
          skippedServices.push({ project: proj.name, appName: resolvedAppName, reason: "excluded_app" });
          continue;
        }
        const matchingContainers = (allContainers || []).filter(
          (c) => c.name.startsWith(resolvedAppName + ".") || c.name === resolvedAppName,
        );
        const domains = (appDetail?.domains || []).map((d) => `${d.https ? "https" : "http"}://${d.host}${d.path || ""}`);
        const primary = pickPrimaryHost(domains);
        if (!primary && !(config.includeAppNames || []).includes(resolvedAppName)) {
          skippedServices.push({ project: proj.name, appName: resolvedAppName, reason: "no_public_domain" });
          continue;
        }

        const repo = parseImageRepo(appDetail?.dockerImage || matchingContainers[0]?.image || "");
        const siteKey = (primary?.host || resolvedAppName).toLowerCase();
        if (
          siteFilter &&
          !siteKey.includes(siteFilter) &&
          !proj.name.toLowerCase().includes(siteFilter) &&
          !resolvedAppName.toLowerCase().includes(siteFilter)
        ) {
          continue;
        }

        const matchedZone = primary ? matchZoneForHost(primary.host, cfZones) : null;
        if (matchedZone) matchedZoneIds.add(matchedZone.id);

        const deployments = await dokployGet(creds, `deployment.all?applicationId=${encodeURIComponent(app.applicationId)}`).catch(() => []);
        const containerAnomalies = [];
        const containerSummaries = [];

        // Inspect app containers
        for (const c of matchingContainers) {
          const isRunning = c.state === "running";
          const needsInspect = !isRunning || /unhealthy|restarting/i.test(c.status || "");
          let cfg = null;
          if (needsInspect) {
            cfg = await dokployGet(creds, `docker.getConfig?containerId=${encodeURIComponent(c.containerId)}`).catch(() => null);
          }
          containerSummaries.push({
            containerId: c.containerId,
            name: c.name,
            image: c.image,
            state: c.state,
            status: c.status,
          });
          if (cfg) {
            const verdict = classifyContainerExit(c, cfg, deployments, {
              sinceMs,
              deployGraceMinutes: config.thresholds.deployGraceMinutes,
            });
            if (verdict.isAnomaly) {
              const anomaly = {
                serviceKind: "app",
                serviceName: resolvedAppName,
                containerId: c.containerId,
                containerName: c.name,
                ...verdict,
              };
              if (matchedZone && cfBin && verdict.finishedAt) {
                try {
                  anomaly.crashWindowCf = collectCrashWindowCf(cfBin, matchedZone.id, verdict.finishedAt);
                } catch (err) {
                  anomaly.crashWindowCfError = String(err.message || err).slice(0, 140);
                }
              }
              containerAnomalies.push(anomaly);
            }
          }
        }

        // Inspect sibling Postgres / Redis containers
        for (const sib of siblingServices) {
          if (!sib.appName) continue;
          const sibContainers = (allContainers || []).filter((c) => c.name.startsWith(sib.appName + ".") || c.name === sib.appName);
          for (const c of sibContainers) {
            if (c.state !== "running" || /unhealthy|restarting/i.test(c.status || "")) {
              const cfg = await dokployGet(creds, `docker.getConfig?containerId=${encodeURIComponent(c.containerId)}`).catch(() => null);
              if (cfg) {
                const verdict = classifyContainerExit(c, cfg, [], { sinceMs, deployGraceMinutes: 0 });
                if (verdict.isAnomaly) {
                  containerAnomalies.push({
                    serviceKind: sib.kind,
                    serviceName: sib.appName,
                    containerId: c.containerId,
                    containerName: c.name,
                    ...verdict,
                  });
                }
              }
            }
          }
        }

        // Read and cluster runtime application logs
        let logSummary = { scannedLines: 0, clusters: [], error: null };
        if (!opts.noLogs) {
          try {
            const rawLogs = await dokployGet(
              creds,
              `application.readLogs?applicationId=${encodeURIComponent(app.applicationId)}&lines=${config.logLines}`,
            );
            logSummary = {
              ...clusterLogErrors(typeof rawLogs === "string" ? rawLogs : JSON.stringify(rawLogs || ""), {
                sinceMs,
                ignorePatterns: config.ignoreLogPatterns,
              }),
              error: null,
            };
          } catch (err) {
            logSummary.error = String(err.message || err).slice(0, 160);
          }
        }

        // Cloudflare analytics
        let cloudflare = null;
        if (matchedZone && cfBin && !opts.noCf) {
          try {
            cloudflare = {
              zoneId: matchedZone.id,
              zoneName: matchedZone.name,
              ...collectCloudflareZone(cfBin, matchedZone.id, sinceIso, nowIso, config.scannerPathPatterns),
              error: null,
            };
          } catch (err) {
            cloudflare = { zoneId: matchedZone.id, zoneName: matchedZone.name, error: String(err.message || err).slice(0, 200) };
            degradedSources.push(`Cloudflare SQL (${matchedZone.name}) failed: ${cloudflare.error}`);
          }
        }

        // Public HTTP double-GET probes
        const httpProbes = [];
        if (!opts.noHttp && primary) {
          const pathsToProbe = ["/", ...(config.extraProbes?.[primary.host] || [])];
          const uniquePaths = [...new Set(pathsToProbe)];
          for (const p of uniquePaths) {
            const url = p.startsWith("http") ? p : `${primary.origin}${p.startsWith("/") ? p : "/" + p}`;
            httpProbes.push(await doubleProbeUrl(url));
          }
        }

        const siteObj = {
          projectName: proj.name,
          applicationId: app.applicationId,
          appName: resolvedAppName,
          dockerImage: appDetail?.dockerImage || "",
          repo,
          domains,
          primaryHost: primary?.host || null,
          localRepoPath: null,
          latestDeploy: deployments?.[0]
            ? {
                title: deployments[0].title,
                status: deployments[0].status,
                createdAt: deployments[0].createdAt,
                finishedAt: deployments[0].finishedAt,
              }
            : null,
          containers: containerSummaries,
          containerAnomalies,
          logSummary,
          cloudflare,
          httpProbes,
        };
        siteObj.localRepoPath = findLocalRepo(siteObj, config);
        discoveredSites.push(siteObj);
      }

      // Optional explicitly opted-in compose services (e.g., self-hosted Umami)
      for (const comp of env.compose || []) {
        if (!includeCompose.has(String(comp.name || "").toLowerCase()) && !includeCompose.has(String(comp.appName || "").toLowerCase())) {
          continue;
        }
        const compContainers = (allContainers || []).filter((c) => c.name.includes(comp.appName || comp.name));
        const containerAnomalies = [];
        for (const c of compContainers) {
          if (c.state !== "running" || /unhealthy|restarting/i.test(c.status || "")) {
            const cfg = await dokployGet(creds, `docker.getConfig?containerId=${encodeURIComponent(c.containerId)}`).catch(() => null);
            if (cfg) {
              const verdict = classifyContainerExit(c, cfg, [], { sinceMs, deployGraceMinutes: 0 });
              if (verdict.isAnomaly) {
                containerAnomalies.push({ serviceKind: "compose", serviceName: comp.appName || comp.name, containerId: c.containerId, containerName: c.name, ...verdict });
              }
            }
          }
        }
        discoveredSites.push({
          projectName: proj.name,
          applicationId: null,
          composeId: comp.composeId,
          appName: comp.appName || comp.name,
          dockerImage: compContainers[0]?.image || "",
          repo: null,
          domains: [],
          primaryHost: comp.appName || comp.name,
          localRepoPath: null,
          latestDeploy: null,
          containers: compContainers.map((c) => ({ containerId: c.containerId, name: c.name, image: c.image, state: c.state, status: c.status })),
          containerAnomalies,
          logSummary: { scannedLines: 0, clusters: [], error: null },
          cloudflare: null,
          httpProbes: [],
        });
      }
    }
  }

  // Evaluate findings across all discovered sites
  const allFindings = [];
  const nextSitesState = { ...(prevState.sites || {}) };

  for (const site of discoveredSites) {
    const key = site.primaryHost || site.appName;
    const prevBase = prevState.sites?.[key] || {};
    const siteFindings = evaluateSiteFindings(site, prevBase, config.thresholds);
    allFindings.push(...siteFindings);

    const mainHostStats = site.cloudflare?.hosts?.find((h) => h.host === site.primaryHost) || site.cloudflare?.hosts?.[0];
    const probeCacheable = { ...(prevBase.probeCacheable || {}) };
    for (const p of site.httpProbes || []) {
      const hitOrMaxAge = /HIT|REVALIDATED/i.test(p.second.cfCacheStatus) || /s-maxage=\d+/i.test(p.second.cacheControl);
      if (hitOrMaxAge) probeCacheable[p.url] = true;
    }

    nextSitesState[key] = {
      projectName: site.projectName,
      appName: site.appName,
      lastImage: site.dockerImage,
      localRepoPath: site.localRepoPath,
      lastCacheHitRatePct: mainHostStats?.cacheHitRatePct ?? prevBase.lastCacheHitRatePct ?? null,
      probeCacheable,
      lastCheckedAt: nowIso,
    };
  }

  const { categorized, nextIssues } = diffFindingsWithLedger(allFindings, prevState, nowIso);
  const unmatchedZones = (cfZones || []).filter((z) => z.status === "active" && !matchedZoneIds.has(z.id)).map((z) => z.name);

  const snapshot = {
    schemaVersion: "site-bug-patrol/v1",
    collectedAt: nowIso,
    window: { since: sinceIso, until: nowIso, hours },
    dryRun: Boolean(opts.dryRun),
    degradedSources,
    fleet: {
      discoveredCount: discoveredSites.length,
      sites: discoveredSites.map((s) => {
        const mh = s.cloudflare?.hosts?.find((h) => h.host === s.primaryHost) || s.cloudflare?.hosts?.[0] || null;
        const prevHit = prevState.sites?.[s.primaryHost || s.appName]?.lastCacheHitRatePct ?? null;
        return {
          site: s.primaryHost || s.appName,
          projectName: s.projectName,
          appName: s.appName,
          version: s.repo?.tag || s.dockerImage,
          localRepoPath: s.localRepoPath,
          runningContainers: s.containers.filter((c) => c.state === "running").length,
          crashAnomalies: s.containerAnomalies.length,
          cf5xx: s.cloudflare?.hosts ? s.cloudflare.hosts.reduce((a, h) => a + h.status5xx, 0) : null,
          cfReal404: s.cloudflare?.real4xxGroups
            ? s.cloudflare.real4xxGroups.filter((g) => g.edgeStatus === 404).reduce((a, g) => a + g.reqs, 0)
            : null,
          cfScannerNoise4xx: s.cloudflare?.scannerNoise4xx ?? null,
          mainCacheHitRatePct: mh?.cacheHitRatePct ?? null,
          cacheHitDeltaPp:
            mh?.cacheHitRatePct != null && typeof prevHit === "number" ? Number((mh.cacheHitRatePct - prevHit).toFixed(1)) : null,
          originBytesMB: mh ? Number((mh.originBytes / (1024 * 1024)).toFixed(1)) : null,
          avgOriginMs: mh?.avgOriginMs ?? null,
          logErrorClusters: s.logSummary?.clusters?.length ?? 0,
        };
      }),
      skippedServices,
      unmatchedActiveCfZones: unmatchedZones,
    },
    findings: categorized,
    details: discoveredSites,
  };

  let snapshotPath = null;
  if (!opts.dryRun) {
    fs.mkdirSync(runsDir, { recursive: true });
    const stamp = nowIso.replace(/[:]/g, "").replace("T", "-").replace("Z", "");
    const runDir = path.join(runsDir, stamp);
    fs.mkdirSync(runDir, { recursive: true });
    snapshotPath = path.join(runDir, "snapshot.json");
    fs.writeFileSync(snapshotPath, JSON.stringify(snapshot, null, 2));
    pruneOldRuns(runsDir, config.retainRuns);

    const nextState = {
      schemaVersion: "site-bug-patrol-state/v1",
      lastRunAt: nowIso,
      sites: nextSitesState,
      issues: nextIssues,
    };
    fs.writeFileSync(statePath, JSON.stringify(nextState, null, 2));
  }

  // Output compact actionable report JSON (full raw details live in snapshotPath)
  const output = {
    schemaVersion: snapshot.schemaVersion,
    collectedAt: snapshot.collectedAt,
    window: snapshot.window,
    dryRun: snapshot.dryRun,
    snapshotPath,
    degradedSources: snapshot.degradedSources,
    fleet: snapshot.fleet,
    counts: {
      new: categorized.new.length,
      worsened: categorized.worsened.length,
      ongoing: categorized.ongoing.length,
      suppressed: categorized.suppressed.length,
      resolved: categorized.resolved.length,
    },
    findings: categorized,
  };
  process.stdout.write(JSON.stringify(output, null, 2) + "\n");
}

function cmdStatus(opts) {
  const workspace = path.resolve(expandHome(opts.workspace || process.cwd()));
  const { statePath, configPath } = loadWorkspaceConfig(workspace);
  const state = fs.existsSync(statePath) ? JSON.parse(fs.readFileSync(statePath, "utf8")) : null;
  process.stdout.write(
    JSON.stringify(
      {
        workspace,
        configExists: fs.existsSync(configPath),
        stateExists: Boolean(state),
        lastRunAt: state?.lastRunAt || null,
        sites: state?.sites || {},
        issues: Object.values(state?.issues || {}),
      },
      null,
      2,
    ) + "\n",
  );
}

function cmdAck(opts, remove = false) {
  const workspace = path.resolve(expandHome(opts.workspace || process.cwd()));
  const { stateDir, statePath } = loadWorkspaceConfig(workspace);
  if (!opts.fingerprint) {
    throw new Error("--fingerprint is required");
  }
  const state = fs.existsSync(statePath) ? JSON.parse(fs.readFileSync(statePath, "utf8")) : { schemaVersion: "site-bug-patrol-state/v1", lastRunAt: null, sites: {}, issues: {} };
  const existing = state.issues[opts.fingerprint] || {
    fingerprint: opts.fingerprint,
    site: opts.site || "unknown",
    kind: "manual",
    title: opts.note || "Acknowledged issue",
    severity: "medium",
    status: "open",
    firstSeen: new Date().toISOString(),
    lastSeen: new Date().toISOString(),
    lastMetric: 0,
    occurrences: 1,
  };

  if (remove) {
    existing.ackUntil = null;
    existing.ackNote = null;
    existing.status = "open";
  } else {
    const days = Number(opts.suppressDays || 14);
    existing.ackUntil = new Date(Date.now() + days * 86400 * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
    existing.ackNote = opts.note || "Acknowledged by owner";
    existing.status = "suppressed";
  }

  state.issues[opts.fingerprint] = existing;
  fs.mkdirSync(stateDir, { recursive: true });
  fs.writeFileSync(statePath, JSON.stringify(state, null, 2));
  process.stdout.write(JSON.stringify({ ok: true, issue: existing }, null, 2) + "\n");
}

function parseArgs(argv) {
  const cmd = argv[0] || "help";
  const opts = {};
  for (let i = 1; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--workspace") opts.workspace = argv[++i];
    else if (a === "--hours") opts.hours = Number(argv[++i]);
    else if (a === "--site") opts.site = argv[++i];
    else if (a === "--fingerprint") opts.fingerprint = argv[++i];
    else if (a === "--suppress-days") opts.suppressDays = Number(argv[++i]);
    else if (a === "--note") opts.note = argv[++i];
    else if (a === "--no-cf") opts.noCf = true;
    else if (a === "--no-http") opts.noHttp = true;
    else if (a === "--no-logs") opts.noLogs = true;
    else if (a === "--dry-run") opts.dryRun = true;
    else if (a === "-h" || a === "--help") opts.help = true;
    else throw new Error(`Unknown argument: ${a}`);
  }
  return { cmd, opts };
}

async function main() {
  const { cmd, opts } = parseArgs(process.argv.slice(2));
  if (cmd === "help" || opts.help) {
    process.stdout.write(
      [
        "Usage: node patrol.mjs <command> [options]",
        "",
        "Commands:",
        "  collect   Discover Dokploy+Cloudflare fleet, collect bug signals, diff ledger",
        "  status    Show saved fleet baselines and open/suppressed issues",
        "  ack       Suppress a known benign fingerprint for N days",
        "  unack     Clear suppression on a fingerprint",
        "",
        "Options:",
        "  --workspace <dir>       Workspace holding .site-bug-patrol/ (default: cwd)",
        "  --hours <n>             Lookback window in hours (default: 24)",
        "  --site <substring>      Filter to matching site/app",
        "  --dry-run               Collect without writing snapshot/state.json",
        "  --no-cf / --no-http / --no-logs",
        "  --fingerprint <fp>      Target fingerprint for ack/unack",
        "  --suppress-days <n>     Days to mute (default: 14)",
        "  --note <text>           Reason for ack",
      ].join("\n") + "\n",
    );
    return;
  }

  if (cmd === "collect") await cmdCollect(opts);
  else if (cmd === "status") cmdStatus(opts);
  else if (cmd === "ack") cmdAck(opts, false);
  else if (cmd === "unack") cmdAck(opts, true);
  else throw new Error(`Unknown command: ${cmd}`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch((err) => {
    console.error(`patrol.mjs error: ${err?.message || err}`);
    process.exit(1);
  });
}
