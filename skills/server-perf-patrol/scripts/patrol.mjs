#!/usr/bin/env node
/**
 * Server Perf Patrol — Zero-dependency read-only Linux SSH performance collector & 30-day trend ledger.
 *
 * Runs a single self-contained read-only probe over SSH (or locally) without installing any scripts
 * on target hosts. Auto-detects sysstat/sar, /proc/stat, Docker cgroups/containers, PostgreSQL,
 * Redis, reverse-proxy JSON access logs (Traefik/Caddy/Nginx), and optional systemd units; evaluates
 * scale-invariant absolute thresholds + 7-day rolling-median trend anomalies; and deduplicates
 * findings in a local workspace ledger.
 */

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

export const SCHEMA_VERSION = "server-perf-patrol/v1";
export const LEDGER_SCHEMA_VERSION = "server-perf-patrol-ledger/v1";

export const DEFAULT_CONFIG = {
  hosts: [],
  hours: 24,
  sampleSeconds: 5,
  accessLogTailLines: 20000,
  retainRuns: 30,
  retainHistoryDays: 35,
  defaultAccessLogCandidates: [
    "/var/log/traefik/access.log",
    "/var/log/nginx/access.log",
    "/var/log/caddy/access.log",
  ],
  thresholds: {
    cpuAvgWarnPct: 45,
    cpuAvgHighPct: 70,
    cpuSustainedWarnPct: 75,
    cpuSustainedHighPct: 85,
    cpuSustainedConsecutive: 2,
    cpuBaselineDriftMinPct: 25,
    cpuBaselineDriftFactor: 2.0,
    cpuBaselineMinDays: 3,
    stealAvgWarnPct: 5,
    stealAvgHighPct: 15,
    stealPeakWarnPct: 15,
    iowaitAvgWarnPct: 10,
    iowaitAvgHighPct: 20,
    iowaitPeakWarnPct: 25,
    loadPerCoreWarn: 1.0,
    loadPerCoreHigh: 1.5,
    sarLoadPerCorePeakWarn: 1.5,
    containerCpuHostWarnPct: 25,
    containerCpuHostHighPct: 50,
    memAvailWarnPct: 15,
    memAvailHighPct: 8,
    memAvailWarnMiB: 1024,
    memAvailHighMiB: 512,
    swapUsedWarnPct: 50,
    swapUsedHighPct: 80,
    containerMemHostWarnPct: 15,
    containerMemHostHighPct: 25,
    containerMemWarnMiB: null,
    containerMemCreepRuns: 3,
    containerMemCreepPct: 30,
    containerMemCreepMinMiB: 150,
    diskWarnPct: 75,
    diskHighPct: 85,
    diskJump24hPp: 5,
    inodeWarnPct: 75,
    inodeHighPct: 85,
    watchedFileWarnMiB: 200,
    watchedFileHighMiB: 500,
    watchedFileGrowth24hMiB: 200,
    pgDbWarnMiB: 2048,
    pgDbHighMiB: 5120,
    pgDbGrowth24hMiB: 200,
    pgDbGrowthHigh24hMiB: 500,
    pgDbGrowthPct: 25,
    pgDbGrowthPctMinMiB: 100,
    pgTableInsSpikeFactor: 3.0,
    pgTableInsSpikeMinRows: 50000,
    pgTableInsHighRows: 500000,
    pgTableDeadPctWarn: 30,
    pgTableDeadMinRows: 100000,
    pgTableDeadMinMiB: 50,
    pgLongQueryWarnSec: 30,
    pgLongQueryHighSec: 120,
    pgConnRatioWarn: 0.7,
    pgConnRatioHigh: 0.85,
    redisMemRatioWarn: 0.85,
    redisMemRatioHigh: 0.95,
    proxySlowMs: 2000,
    proxySlowHighMs: 5000,
    proxySlowP95HighMs: 10000,
    proxySlowMinReqs: 10,
    proxyFloodMinReqs: 3000,
    proxyFloodWarnRps: 10,
    proxyFloodHighRps: 30,
  },
};

const SAFE_SSH_TARGET_RE = /^[A-Za-z0-9][A-Za-z0-9._@:-]{0,127}$/;
const SAFE_PATH_RE = /^\/[A-Za-z0-9._/@:+-]{1,255}$/;
const SAFE_UNIT_RE = /^[A-Za-z0-9][A-Za-z0-9_.@-]{0,127}$/;
const IGNORED_FS_TYPES = new Set([
  "tmpfs",
  "devtmpfs",
  "overlay",
  "squashfs",
  "proc",
  "sysfs",
  "cgroup",
  "cgroup2",
  "efivarfs",
  "ramfs",
  "devpts",
  "mqueue",
  "hugetlbfs",
  "tracefs",
  "debugfs",
  "fusectl",
  "securityfs",
  "pstore",
  "autofs",
  "nsfs",
  "binfmt_misc",
]);
const IGNORED_MOUNT_PREFIXES = ["/boot/efi", "/snap", "/run", "/sys", "/proc", "/dev"];
const LOCALE_SEGMENT_RE =
  /^\/(en|zh|zh-CN|zh-TW|zh-HK|ja|ko|de|fr|es|ru|it|pt|pt-BR|th|vi|id|ar|nl|pl|tr|uk|sv|da|fi|no|cs|hi)(?=\/|$)/;

const MIB = 1024 * 1024;
const GIB = 1024 * 1024 * 1024;

export function redactSecrets(input) {
  let s = String(input || "");
  s = s.replace(/(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}/gi, "$1<redacted>");
  s = s.replace(/([a-z][a-z0-9+.-]*:\/\/[^:\s/]+:)([^@\s/]+)(@)/gi, "$1<redacted>$3");
  s = s.replace(
    /((?:password|passwd|secret|token|api[_-]?key|auth[_-]?key|access[_-]?key)["']?\s*[=:]\s*)(["']?)[^\s"',;}{]{4,}\2/gi,
    "$1<redacted>",
  );
  return s;
}

export function validateSshTarget(target) {
  const t = String(target || "").trim();
  if (!t || !SAFE_SSH_TARGET_RE.test(t) || t.startsWith("-")) {
    throw new Error(`Invalid sshTarget: ${JSON.stringify(target)}`);
  }
  return t;
}

export function validateSafePath(filePath) {
  const p = String(filePath || "").trim();
  if (!SAFE_PATH_RE.test(p) || p.includes("..")) {
    throw new Error(`Unsafe file path in config: ${JSON.stringify(filePath)}`);
  }
  return p;
}

export function validateSafeUnit(unit) {
  const u = String(unit || "").trim();
  if (!SAFE_UNIT_RE.test(u)) {
    throw new Error(`Unsafe systemd unit in config: ${JSON.stringify(unit)}`);
  }
  return u;
}

export function normalizeContainerService(name) {
  let n = String(name || "").trim().replace(/^\/+/, "");
  // Docker Swarm task format: <service>.<slot>.<25-char-task-id>
  n = n.replace(/\.\d+\.[a-z0-9]{15,}$/i, "");
  // Docker Compose replica suffix: <project>-<service>-1
  n = n.replace(/-\d+$/, "");
  return n || "unknown";
}

export function generalizeUrlPath(urlPath) {
  let p = String(urlPath || "/").split("?")[0].trim() || "/";
  p = p.replace(LOCALE_SEGMENT_RE, "/{locale}");
  p = p.replace(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, "<uuid>");
  p = p.replace(/\/[0-9a-f]{16,64}(?=\/|$|\.)/gi, "/<hash>");
  p = p.replace(/-[0-9a-f]{8,16}(\.[a-z0-9]{2,5})$/i, "-<hash>$1");
  p = p.replace(/\/\d+(?=\/|$)/g, "/<id>");
  return p;
}

export function collapseHighCardinalityRoutes(routes, minVariants = 4) {
  // Collapse routes with identical host/method/segment-count that differ in one slug segment
  const byShape = new Map();
  for (const r of routes || []) {
    const segs = String(r.path || "/").split("/").filter(Boolean);
    const key = `${r.host}|${r.method || "GET"}|${segs.length}`;
    if (!byShape.has(key)) byShape.set(key, []);
    byShape.get(key).push({ ...r, _segs: segs });
  }

  const merged = new Map();
  for (const group of byShape.values()) {
    if (group.length < minVariants || group[0]._segs.length < 2) {
      for (const item of group) {
        const k = `${item.host}|${item.method || "GET"}|${item.path}`;
        mergeRouteEntry(merged, k, item);
      }
      continue;
    }

    const segCount = group[0]._segs.length;
    // Check whether a specific segment position varies heavily while others stay shared
    const wildcardPositions = new Set();
    for (let idx = 0; idx < segCount; idx++) {
      const vals = new Set(group.map((g) => g._segs[idx]));
      if (vals.size >= minVariants) {
        // Confirm at least one other position stays anchored across these entries
        const hasAnchor = Array.from({ length: segCount }, (_, j) => j).some((j) => {
          if (j === idx) return false;
          const otherVals = new Set(group.map((g) => g._segs[j]));
          return otherVals.size <= Math.max(2, Math.floor(group.length / 3));
        });
        if (hasAnchor) wildcardPositions.add(idx);
      }
    }

    for (const item of group) {
      const collapsedPath =
        wildcardPositions.size > 0
          ? "/" + item._segs.map((seg, idx) => (wildcardPositions.has(idx) ? "*" : seg)).join("/")
          : item.path;
      const k = `${item.host}|${item.method || "GET"}|${collapsedPath}`;
      mergeRouteEntry(merged, k, { ...item, path: collapsedPath });
    }
  }

  return Array.from(merged.values()).map((r) => ({
    host: r.host,
    method: r.method,
    path: r.path,
    count: r.count,
    slowCount: r.slowCount,
    avgMs: r.count > 0 ? Math.round(r.sumMs / r.count) : 0,
    p95Ms: Math.round(r.maxP95Ms),
    maxMs: Math.round(r.maxMs),
    status4xx: r.status4xx,
    status5xx: r.status5xx,
    variants: r.variants,
  }));
}

function mergeRouteEntry(map, key, item) {
  const existing = map.get(key);
  const count = Number(item.count || 0);
  const sumMs = item.sumMs != null ? Number(item.sumMs) : Number(item.avgMs || 0) * count;
  if (existing) {
    existing.count += count;
    existing.slowCount += Number(item.slowCount || 0);
    existing.sumMs += sumMs;
    existing.maxP95Ms = Math.max(existing.maxP95Ms, Number(item.p95Ms || 0));
    existing.maxMs = Math.max(existing.maxMs, Number(item.maxMs || 0));
    existing.status4xx += Number(item.status4xx || 0);
    existing.status5xx += Number(item.status5xx || 0);
    existing.variants += Number(item.variants || 1);
  } else {
    map.set(key, {
      host: item.host,
      method: item.method || "GET",
      path: item.path,
      count,
      slowCount: Number(item.slowCount || 0),
      sumMs,
      maxP95Ms: Number(item.p95Ms || item.avgMs || 0),
      maxMs: Number(item.maxMs || 0),
      status4xx: Number(item.status4xx || 0),
      status5xx: Number(item.status5xx || 0),
      variants: Number(item.variants || 1),
    });
  }
}

export function median(values) {
  const nums = (values || []).map(Number).filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
  if (nums.length === 0) return null;
  const mid = Math.floor(nums.length / 2);
  return nums.length % 2 === 1 ? nums[mid] : (nums[mid - 1] + nums[mid]) / 2;
}

export function parseSizeToBytes(raw) {
  const m = String(raw || "").trim().match(/^([\d.]+)\s*([KMGTP]?i?B|B)?$/i);
  if (!m) return 0;
  const val = Number(m[1]);
  if (!Number.isFinite(val)) return 0;
  const unit = (m[2] || "B").toLowerCase();
  const mult = {
    b: 1,
    kb: 1e3,
    kib: 1024,
    mb: 1e6,
    mib: 1024 ** 2,
    gb: 1e9,
    gib: 1024 ** 3,
    tb: 1e12,
    tib: 1024 ** 4,
    pb: 1e15,
    pib: 1024 ** 5,
  };
  return Math.round(val * (mult[unit] || 1));
}

function parseTzOffsetMs(tzOffsetStr) {
  const m = String(tzOffsetStr || "+0000").trim().match(/^([+-])(\d{2}):?(\d{2})$/);
  if (!m) return 0;
  const sign = m[1] === "-" ? -1 : 1;
  return sign * (Number(m[2]) * 60 + Number(m[3])) * 60 * 1000;
}

function parseSarTimestampMs(dateYmd, timeStr, ampm, tzOffsetMs) {
  const dm = String(dateYmd || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
  const tm = String(timeStr || "").match(/^(\d{2}):(\d{2}):(\d{2})$/);
  if (!dm || !tm) return null;
  let hh = Number(tm[1]);
  const mm = Number(tm[2]);
  const ss = Number(tm[3]);
  if (ampm) {
    const tag = ampm.toUpperCase();
    if (tag === "PM" && hh < 12) hh += 12;
    else if (tag === "AM" && hh === 12) hh = 0;
  }
  const utcWall = Date.UTC(Number(dm[1]), Number(dm[2]) - 1, Number(dm[3]), hh, mm, ss);
  return utcWall - tzOffsetMs;
}

function extractSarHeaderDate(line) {
  const m = String(line || "").match(/(\d{4}-\d{2}-\d{2})|(\d{2})\/(\d{2})\/(\d{2,4})/);
  if (!m) return null;
  if (m[1]) return m[1];
  const yr = m[4].length === 2 ? `20${m[4]}` : m[4];
  return `${yr}-${m[2]}-${m[3]}`;
}

export function parseSarCpu(raw, { nowMs = Date.now(), hours = 24, tzOffset = "+0000", sustainedConsecutive = 2 } = {}) {
  const text = String(raw || "").trim();
  if (!text || text === "UNAVAILABLE") {
    return { available: false, samples: [], avgBusyPct: null, peakBusyPct: null, sustainedPeakPct: null, avgStealPct: null, peakStealPct: null, avgIowaitPct: null, peakIowaitPct: null };
  }

  const tzOffsetMs = parseTzOffsetMs(tzOffset);
  const cutoffMs = nowMs - hours * 3600 * 1000;
  const minWindow = Math.max(2, Number.isFinite(Number(sustainedConsecutive)) ? Math.floor(Number(sustainedConsecutive)) : 2);
  let currentDate = null;
  let colMap = { user: 0, nice: 1, system: 2, iowait: 3, steal: 4, idle: 5 };
  const samples = [];

  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line.startsWith("SAR_FALLBACK_DATE\t") || line.startsWith("SAR_DATE\t")) {
      currentDate = line.split("\t")[1]?.trim() || null;
      continue;
    }
    if (/^Linux\s+/i.test(line)) {
      const headerDate = extractSarHeaderDate(line);
      if (headerDate) currentDate = headerDate;
      continue;
    }
    if (line.includes("%idle") && line.includes("CPU")) {
      const hParts = line.split(/\s+/);
      const cpuIdx = hParts.indexOf("CPU");
      if (cpuIdx !== -1) {
        const metricCols = hParts.slice(cpuIdx + 1);
        const findCol = (name, fallback) => {
          const idx = metricCols.indexOf(name);
          return idx !== -1 ? idx : fallback;
        };
        colMap = {
          user: findCol("%user", 0),
          nice: findCol("%nice", 1),
          system: findCol("%system", 2),
          iowait: findCol("%iowait", 3),
          steal: findCol("%steal", 4),
          idle: findCol("%idle", 5),
        };
      }
      continue;
    }
    if (line.startsWith("Average:") || line.includes("LINUX RESTART")) continue;

    const parts = line.split(/\s+/);
    let idx = 0;
    const timeStr = parts[idx++];
    if (!/^\d{2}:\d{2}:\d{2}$/.test(timeStr)) continue;
    let ampm = null;
    if (parts[idx] && /^(AM|PM)$/i.test(parts[idx])) {
      ampm = parts[idx++];
    }
    const cpuCol = parts[idx++];
    if (cpuCol !== "all") continue;
    const vals = parts.slice(idx).map(Number);
    const user = vals[colMap.user];
    const nice = vals[colMap.nice] ?? 0;
    const system = vals[colMap.system];
    const iowait = vals[colMap.iowait] ?? 0;
    const steal = vals[colMap.steal] ?? 0;
    const idle = vals[colMap.idle];
    if (![user, nice, system, iowait, steal, idle].every(Number.isFinite)) continue;

    const tsMs = currentDate ? parseSarTimestampMs(currentDate, timeStr, ampm, tzOffsetMs) : null;
    if (tsMs != null && (tsMs < cutoffMs || tsMs > nowMs + 600_000)) continue;
    const busy = Math.max(0, Math.min(100, Number((100 - idle).toFixed(2))));
    samples.push({
      ts: tsMs != null ? new Date(tsMs).toISOString().replace(/\.\d{3}Z$/, "Z") : `${currentDate || ""}T${timeStr}`,
      tsMs: tsMs ?? 0,
      user,
      nice,
      system,
      iowait,
      steal,
      idle,
      busy,
    });
  }

  samples.sort((a, b) => a.tsMs - b.tsMs);
  if (samples.length === 0) {
    return { available: false, samples: [], avgBusyPct: null, peakBusyPct: null, sustainedPeakPct: null, avgStealPct: null, peakStealPct: null, avgIowaitPct: null, peakIowaitPct: null };
  }

  const avg = (arr) => Number((arr.reduce((s, x) => s + x, 0) / arr.length).toFixed(2));
  const avgBusyPct = avg(samples.map((s) => s.busy));
  const peakBusyPct = Number(Math.max(...samples.map((s) => s.busy)).toFixed(2));
  const avgStealPct = avg(samples.map((s) => s.steal));
  const peakStealPct = Number(Math.max(...samples.map((s) => s.steal)).toFixed(2));
  const avgIowaitPct = avg(samples.map((s) => s.iowait));
  const peakIowaitPct = Number(Math.max(...samples.map((s) => s.iowait)).toFixed(2));

  // Highest busy% sustained over minWindow consecutive intervals (minimum value within each window)
  let sustainedPeakPct = null;
  if (samples.length >= minWindow) {
    let best = null;
    for (let i = 0; i <= samples.length - minWindow; i++) {
      let contiguous = true;
      let floor = Infinity;
      for (let j = i; j < i + minWindow; j++) {
        if (j > i && samples[j - 1].tsMs > 0 && samples[j].tsMs - samples[j - 1].tsMs > 30 * 60 * 1000) {
          contiguous = false;
          break;
        }
        if (samples[j].busy < floor) floor = samples[j].busy;
      }
      if (contiguous && (best == null || floor > best)) best = floor;
    }
    if (best != null) sustainedPeakPct = Number(best.toFixed(2));
  }

  return {
    available: true,
    sampleCount: samples.length,
    samples,
    avgBusyPct,
    peakBusyPct,
    sustainedPeakPct,
    avgStealPct,
    peakStealPct,
    avgIowaitPct,
    peakIowaitPct,
  };
}

export function parseSarLoad(raw, { nowMs = Date.now(), hours = 24, tzOffset = "+0000" } = {}) {
  const text = String(raw || "").trim();
  if (!text || text === "UNAVAILABLE") {
    return { available: false, maxLoad1: null, maxLoad5: null, maxLoad15: null, avgLoad15: null, sampleCount: 0 };
  }
  const tzOffsetMs = parseTzOffsetMs(tzOffset);
  const cutoffMs = nowMs - hours * 3600 * 1000;
  let currentDate = null;
  const rows = [];

  for (const rawLine of text.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line.startsWith("SAR_FALLBACK_DATE\t") || line.startsWith("SAR_DATE\t")) {
      currentDate = line.split("\t")[1]?.trim() || null;
      continue;
    }
    if (/^Linux\s+/i.test(line)) {
      const headerDate = extractSarHeaderDate(line);
      if (headerDate) currentDate = headerDate;
      continue;
    }
    if (line.startsWith("Average:") || line.includes("LINUX RESTART") || line.includes("ldavg-15")) {
      continue;
    }
    const parts = line.split(/\s+/);
    let idx = 0;
    const timeStr = parts[idx++];
    if (!/^\d{2}:\d{2}:\d{2}$/.test(timeStr)) continue;
    let ampm = null;
    if (parts[idx] && /^(AM|PM)$/i.test(parts[idx])) ampm = parts[idx++];
    const runq = Number(parts[idx++]);
    const plist = Number(parts[idx++]);
    const ld1 = Number(parts[idx++]);
    const ld5 = Number(parts[idx++]);
    const ld15 = Number(parts[idx++]);
    if (![runq, plist, ld1, ld5, ld15].every(Number.isFinite)) continue;
    const tsMs = currentDate ? parseSarTimestampMs(currentDate, timeStr, ampm, tzOffsetMs) : null;
    if (tsMs != null && (tsMs < cutoffMs || tsMs > nowMs + 600_000)) continue;
    rows.push({ ld1, ld5, ld15 });
  }

  if (rows.length === 0) {
    return { available: false, maxLoad1: null, maxLoad5: null, maxLoad15: null, avgLoad15: null, sampleCount: 0 };
  }
  return {
    available: true,
    sampleCount: rows.length,
    maxLoad1: Number(Math.max(...rows.map((r) => r.ld1)).toFixed(2)),
    maxLoad5: Number(Math.max(...rows.map((r) => r.ld5)).toFixed(2)),
    maxLoad15: Number(Math.max(...rows.map((r) => r.ld15)).toFixed(2)),
    avgLoad15: Number((rows.reduce((s, r) => s + r.ld15, 0) / rows.length).toFixed(2)),
  };
}

export function parseProcStatDelta(line1, line2) {
  const parse = (line) => {
    const m = String(line || "").trim().match(/^cpu\s+(.+)$/);
    if (!m) return null;
    const vals = m[1].trim().split(/\s+/).map(Number);
    if (vals.length < 4 || vals.some((v) => !Number.isFinite(v))) return null;
    const [user = 0, nice = 0, system = 0, idle = 0, iowait = 0, irq = 0, softirq = 0, steal = 0] = vals;
    const total = user + nice + system + idle + iowait + irq + softirq + steal;
    return { user, nice, system, idle, iowait, irq, softirq, steal, total };
  };
  const a = parse(line1);
  const b = parse(line2);
  if (!a || !b) return null;
  const dt = b.total - a.total;
  if (dt <= 0) return null;
  const pct = (delta) => Number(((delta / dt) * 100).toFixed(2));
  const idlePct = pct(b.idle - a.idle);
  const iowaitPct = pct(b.iowait - a.iowait);
  const stealPct = pct(b.steal - a.steal);
  // Align with sar -u busy definition (100 - %idle) while still exposing iowaitPct separately
  const busyPct = Number(Math.max(0, Math.min(100, 100 - idlePct)).toFixed(2));
  return {
    busyPct,
    userPct: pct((b.user - a.user) + (b.nice - a.nice)),
    systemPct: pct((b.system - a.system) + (b.irq - a.irq) + (b.softirq - a.softirq)),
    iowaitPct,
    stealPct,
    idlePct,
  };
}

export function parseFreeBytes(raw) {
  let mem = null;
  let swap = null;
  for (const line of String(raw || "").split(/\r?\n/)) {
    const t = line.trim();
    if (/^Mem:/i.test(t)) {
      const p = t.split(/\s+/);
      const totalBytes = Number(p[1] || 0);
      const usedBytes = Number(p[2] || 0);
      const freeBytes = Number(p[3] || 0);
      const availableBytes = p[6] != null ? Number(p[6]) : freeBytes + Number(p[5] || 0);
      mem = {
        totalBytes,
        usedBytes,
        availableBytes,
        availablePct: totalBytes > 0 ? Number(((availableBytes / totalBytes) * 100).toFixed(2)) : 0,
        usedPct: totalBytes > 0 ? Number((((totalBytes - availableBytes) / totalBytes) * 100).toFixed(2)) : 0,
      };
    } else if (/^Swap:/i.test(t)) {
      const p = t.split(/\s+/);
      const swapTotalBytes = Number(p[1] || 0);
      const swapUsedBytes = Number(p[2] || 0);
      swap = {
        swapTotalBytes,
        swapUsedBytes,
        swapUsedPct: swapTotalBytes > 0 ? Number(((swapUsedBytes / swapTotalBytes) * 100).toFixed(2)) : 0,
      };
    }
  }
  return {
    totalBytes: mem?.totalBytes ?? 0,
    usedBytes: mem?.usedBytes ?? 0,
    availableBytes: mem?.availableBytes ?? 0,
    availablePct: mem?.availablePct ?? 0,
    usedPct: mem?.usedPct ?? 0,
    swapTotalBytes: swap?.swapTotalBytes ?? 0,
    swapUsedBytes: swap?.swapUsedBytes ?? 0,
    swapUsedPct: swap?.swapUsedPct ?? 0,
  };
}

export function parseDfMounts(bytesRaw, inodesRaw) {
  const byMount = new Map();
  for (const line of String(bytesRaw || "").split(/\r?\n/).slice(1)) {
    const p = line.trim().split(/\s+/);
    if (p.length < 7) continue;
    const [filesystem, fsType, total, used, avail, capStr, ...mountParts] = p;
    const mount = mountParts.join(" ");
    if (IGNORED_FS_TYPES.has(fsType)) continue;
    if (IGNORED_MOUNT_PREFIXES.some((pre) => mount === pre || mount.startsWith(`${pre}/`))) continue;
    if (!mount.startsWith("/")) continue;
    const usedPct = Number(String(capStr).replace("%", ""));
    byMount.set(mount, {
      filesystem,
      fsType,
      mount,
      totalBytes: Number(total) || 0,
      usedBytes: Number(used) || 0,
      availableBytes: Number(avail) || 0,
      usedPct: Number.isFinite(usedPct) ? usedPct : 0,
      inodesTotal: 0,
      inodesUsed: 0,
      inodeUsedPct: 0,
    });
  }

  for (const line of String(inodesRaw || "").split(/\r?\n/).slice(1)) {
    const p = line.trim().split(/\s+/);
    if (p.length < 7) continue;
    const [, , total, used, , capStr, ...mountParts] = p;
    const mount = mountParts.join(" ");
    const entry = byMount.get(mount);
    if (!entry) continue;
    const pct = Number(String(capStr).replace("%", ""));
    entry.inodesTotal = Number(total) || 0;
    entry.inodesUsed = Number(used) || 0;
    entry.inodeUsedPct = Number.isFinite(pct) ? pct : 0;
  }

  return Array.from(byMount.values()).sort((a, b) => (a.mount === "/" ? -1 : b.mount === "/" ? 1 : a.mount.localeCompare(b.mount)));
}

export function computeCgroupCpuPct(sample1Map, sample2Map, elapsedSec) {
  const result = {};
  if (!Number.isFinite(elapsedSec) || elapsedSec <= 0) return result;
  for (const [id, u2] of Object.entries(sample2Map || {})) {
    const u1 = sample1Map?.[id];
    if (u1 == null || !Number.isFinite(u1) || !Number.isFinite(u2)) continue;
    const deltaUsec = u2 - u1;
    if (deltaUsec < 0) continue;
    result[id] = Number(((deltaUsec / (elapsedSec * 1e6)) * 100).toFixed(2));
  }
  return result;
}

export function classifyContainerHealth(container, runningServices, { nowMs = Date.now(), hours = 24 } = {}) {
  const status = String(container.stateStatus || container.state || "").toLowerCase();
  const health = String(container.healthStatus || "").toLowerCase();
  const exitCode = Number(container.exitCode ?? 0);
  const oomKilled = Boolean(container.oomKilled);
  const failingStreak = Number(container.failingStreak ?? 0);
  const lastHealthOutput = String(container.lastHealthOutput || "");
  const service = normalizeContainerService(container.name);

  if (status === "running") {
    if (health === "unhealthy") {
      return { isAnomaly: true, classification: "running_unhealthy", severity: "high", reason: `Running container is unhealthy (streak=${failingStreak})` };
    }
    return { isAnomaly: false, classification: "healthy", severity: null, reason: null };
  }

  if (status === "restarting") {
    return { isAnomaly: true, classification: "crash_loop_restarting", severity: "high", reason: `Container is in restarting loop (exitCode=${exitCode})` };
  }

  const finishedMs = container.finishedAt ? Date.parse(container.finishedAt) : NaN;
  const cutoffMs = nowMs - hours * 3600 * 1000;
  if (!Number.isFinite(finishedMs) || finishedMs < cutoffMs) {
    return { isAnomaly: false, classification: "stale_exited", severity: null, reason: null };
  }

  if (oomKilled) {
    return { isAnomaly: true, classification: "oom_killed", severity: "high", reason: `Container OOMKilled (ExitCode=${exitCode})` };
  }

  if (exitCode === 137 && (failingStreak >= 1 || /timeout|exceeded/i.test(lastHealthOutput))) {
    return {
      isAnomaly: true,
      classification: "healthcheck_timeout_kill",
      severity: "high",
      reason: `Container SIGKILLed (ExitCode=137, OOMKilled=false) after healthcheck failures (streak=${failingStreak})`,
    };
  }

  const hasNewerRunningReplacement = (runningServices?.get(service) || []).some((r) => {
    const startedMs = r.startedAt ? Date.parse(r.startedAt) : NaN;
    return Number.isFinite(startedMs) && startedMs >= finishedMs - 15 * 60 * 1000;
  });

  if (exitCode === 0) {
    return { isAnomaly: false, classification: "clean_stop", severity: null, reason: null };
  }

  if (exitCode === 143 && hasNewerRunningReplacement) {
    return { isAnomaly: false, classification: "normal_deploy_rollout", severity: null, reason: null };
  }

  return {
    isAnomaly: true,
    classification: exitCode === 137 ? "sigkill_non_oom" : "unexpected_exit",
    severity: "high",
    reason: `Unexpected container exit (ExitCode=${exitCode}, OOMKilled=${oomKilled})`,
  };
}

export function parseProbeSections(rawOutput) {
  const sections = {};
  let current = null;
  let buf = [];
  for (const line of String(rawOutput || "").split(/\r?\n/)) {
    const m = line.match(/^===SPP:([A-Z0-9_]+)===$/);
    if (m) {
      if (current) sections[current] = buf.join("\n").trim();
      current = m[1];
      buf = [];
    } else if (current) {
      buf.push(line);
    }
  }
  if (current) sections[current] = buf.join("\n").trim();
  return sections;
}

const REMOTE_PROBE_BODY = fs.readFileSync(new URL("./remote_probe.bash", import.meta.url), "utf8");

function clampInt(raw, fallback, min, max) {
  const n = Number(raw);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, Math.round(n)));
}

export function buildRemoteProbeScript(hostCfg, globalCfg) {
  const sampleSeconds = clampInt(hostCfg.sampleSeconds ?? globalCfg.sampleSeconds, 5, 1, 30);
  const hours = clampInt(hostCfg.hours ?? globalCfg.hours, 24, 1, 168);
  const tailLines = clampInt(hostCfg.accessLogTailLines ?? globalCfg.accessLogTailLines, 20000, 500, 100000);
  const slowMs = clampInt(
    hostCfg.thresholds?.proxySlowMs ?? globalCfg.thresholds?.proxySlowMs,
    DEFAULT_CONFIG.thresholds.proxySlowMs,
    100,
    600000,
  );

  const watchFiles = (hostCfg.watchFiles || []).map(validateSafePath);
  const accessLogPaths = (hostCfg.accessLogs || []).map((a) => validateSafePath(typeof a === "string" ? a : a.path));
  const defaultLogCandidates = (globalCfg.defaultAccessLogCandidates || DEFAULT_CONFIG.defaultAccessLogCandidates).map(validateSafePath);
  const systemdUnits = (hostCfg.systemdUnits || []).map(validateSafeUnit);

  const quoteList = (arr) => arr.map((x) => `'${x.replace(/'/g, "'\\''")}'`).join(" ");
  const header = [
    "#!/usr/bin/env bash",
    `SAMPLE_SEC=${sampleSeconds}`,
    `HOURS=${hours}`,
    `TAIL_LINES=${tailLines}`,
    `SLOW_MS=${slowMs}`,
    `CONFIG_WATCH_FILES=(${quoteList(watchFiles)})`,
    `CONFIG_ACCESS_LOGS=(${quoteList(accessLogPaths)})`,
    `DEFAULT_ACCESS_LOGS=(${quoteList(defaultLogCandidates)})`,
    `SYSTEMD_UNITS=(${quoteList(systemdUnits)})`,
    "",
  ].join("\n");

  return header + REMOTE_PROBE_BODY;
}

export function parseProbeOutput(rawOutput, { hours = 24, sustainedConsecutive = 2 } = {}) {
  const sec = parseProbeSections(rawOutput);
  const degraded = [];

  // META
  const meta = {};
  for (const line of String(sec.META || "").split(/\r?\n/)) {
    const [k, ...rest] = line.split("\t");
    if (k) meta[k.trim()] = rest.join("\t").trim();
  }
  const cpuCores = Math.max(1, Number(meta.cpuCores) || 1);
  const nowMs = meta.nowEpoch ? Number(meta.nowEpoch) * 1000 : Date.now();
  const tzOffset = meta.tzOffset || "+0000";
  const loadParts = String(meta.loadavg || "0 0 0").split(/\s+/).map(Number);
  const loadavg = {
    load1: Number.isFinite(loadParts[0]) ? loadParts[0] : 0,
    load5: Number.isFinite(loadParts[1]) ? loadParts[1] : 0,
    load15: Number.isFinite(loadParts[2]) ? loadParts[2] : 0,
  };
  const uptimeSeconds = Number(String(meta.uptime || "0").split(/\s+/)[0]) || 0;

  // MEMORY & DISKS
  const memory = parseFreeBytes(sec.MEM);
  const mounts = parseDfMounts(sec.DF_BYTES, sec.DF_INODES);

  // SAR
  const sarCpu = parseSarCpu(sec.SAR_U, { nowMs, hours, tzOffset, sustainedConsecutive });
  const sarLoad = parseSarLoad(sec.SAR_Q, { nowMs, hours, tzOffset });
  if (!sarCpu.available) degraded.push("sar_unavailable_live_only");

  // LIVE SAMPLE 1 & 2 (proc/stat + cgroups)
  const parseSample = (raw) => {
    let tsUs = null;
    let procStat = null;
    const cgroups = {};
    for (const line of String(raw || "").split(/\r?\n/)) {
      const [a, b] = line.split("\t");
      if (a === "TS_US") tsUs = Number(b);
      else if (a === "PROC_STAT") procStat = b;
      else if (a && b != null && /^[0-9a-f]{12,}$/i.test(a)) cgroups[a] = Number(b);
    }
    return { tsUs, procStat, cgroups };
  };
  const s1 = parseSample(sec.SAMPLE_1);
  const s2 = parseSample(sec.SAMPLE_2);
  const elapsedSec = s1.tsUs && s2.tsUs && s2.tsUs > s1.tsUs ? (s2.tsUs - s1.tsUs) / 1e6 : null;
  const liveCpu = parseProcStatDelta(s1.procStat, s2.procStat);
  const cgroupCpuMap = computeCgroupCpuPct(s1.cgroups, s2.cgroups, elapsedSec);

  // TOP PROCESSES
  const topProcesses = [];
  for (const line of String(sec.TOP_PROCS || "").split(/\r?\n/).slice(1)) {
    const p = line.trim().split(/\s+/);
    if (p.length < 5) continue;
    const [pid, pcpu, pmem, rssKb, ...commParts] = p;
    if (!/^\d+$/.test(pid)) continue;
    topProcesses.push({
      pid: Number(pid),
      cpuPct: Number(pcpu) || 0,
      memPct: Number(pmem) || 0,
      rssBytes: (Number(rssKb) || 0) * 1024,
      comm: commParts.join(" "),
    });
  }

  // DOCKER CONTAINERS
  const dockerDenied = sec.DOCKER_INSPECT === "DOCKER_DENIED" || sec.DOCKER_STATS === "DOCKER_DENIED";
  if (dockerDenied) degraded.push("docker_unreachable_or_denied");
  const dockerAvailable = !dockerDenied && sec.DOCKER_INSPECT !== "UNAVAILABLE" && sec.DOCKER_STATS !== "UNAVAILABLE";
  const statsById = new Map();
  if (dockerAvailable) {
    for (const line of String(sec.DOCKER_STATS || "").split(/\r?\n/)) {
      if (!line.trim()) continue;
      const [id, name, cpuStr, memUsage, memPercStr] = line.split("\t");
      if (!id) continue;
      const [usedPart, limitPart] = String(memUsage || "").split("/").map((x) => x.trim());
      statsById.set(id, {
        name: String(name || "").replace(/^\/+/, ""),
        statsCpuPct: Number(String(cpuStr || "0").replace("%", "")) || 0,
        memUsedBytes: parseSizeToBytes(usedPart),
        memLimitBytes: parseSizeToBytes(limitPart),
        memPct: Number(String(memPercStr || "0").replace("%", "")) || 0,
      });
    }
  }

  const memAnatomyById = new Map();
  if (dockerAvailable && sec.DOCKER_MEM_ANATOMY && sec.DOCKER_MEM_ANATOMY !== "UNAVAILABLE" && sec.DOCKER_MEM_ANATOMY !== "DOCKER_DENIED") {
    const numOrNull = (v) => (v != null && v !== "" && /^\d+$/.test(v.trim()) ? Number(v.trim()) : null);
    for (const line of String(sec.DOCKER_MEM_ANATOMY).split(/\r?\n/)) {
      if (!line.trim()) continue;
      const [id, memLimitCfgStr, anonStr, slabStr, fileStr, inactFileStr, peakStr] = line.split("\t");
      if (!id) continue;
      const memLimitCfgBytes = numOrNull(memLimitCfgStr);
      memAnatomyById.set(id, {
        memLimitConfigured: memLimitCfgBytes != null ? memLimitCfgBytes > 0 : null,
        memLimitCfgBytes,
        memAnonBytes: numOrNull(anonStr),
        memSlabBytes: numOrNull(slabStr),
        memFileBytes: numOrNull(fileStr),
        memInactiveFileBytes: numOrNull(inactFileStr),
        memPeakBytes: numOrNull(peakStr),
      });
    }
  }

  const containers = [];
  if (dockerAvailable) {
    for (const line of String(sec.DOCKER_INSPECT || "").split(/\r?\n/)) {
      if (!line.trim()) continue;
      const parts = line.split("\t");
      if (parts.length < 8) continue;
      const [id, rawName, image, stateStatus, exitCodeStr, oomStr, startedAt, finishedAt, ...healthParts] = parts;
      const healthRaw = healthParts.join("\t").trim();
      let healthStatus = "none";
      let failingStreak = 0;
      let lastHealthOutput = "";
      if (healthRaw && healthRaw !== "null") {
        if (healthRaw.startsWith("{")) {
          try {
            const h = JSON.parse(healthRaw);
            healthStatus = String(h?.Status || "none");
            failingStreak = Number(h?.FailingStreak || 0);
            const logs = Array.isArray(h?.Log) ? h.Log : [];
            const lastLog = logs[logs.length - 1];
            if (lastLog?.Output) {
              lastHealthOutput = redactSecrets(String(lastLog.Output).replace(/\s+/g, " ").trim()).slice(0, 200);
            }
          } catch {
            healthStatus = "unknown";
          }
        } else {
          healthStatus = healthParts[0] || "none";
          failingStreak = Number(healthParts[1]) || 0;
          lastHealthOutput = redactSecrets(healthParts.slice(2).join(" ")).slice(0, 200);
        }
      }
      const name = String(rawName || "").replace(/^\/+/, "");
      const st = statsById.get(id) || statsById.get(id.slice(0, 12)) || null;
      const anatomy = memAnatomyById.get(id) || memAnatomyById.get(id.slice(0, 12)) || null;
      const cgroupCpu = cgroupCpuMap[id];
      const cpuPct = cgroupCpu != null ? cgroupCpu : st?.statsCpuPct ?? 0;
      containers.push({
        id: id.slice(0, 12),
        fullId: id,
        name,
        service: normalizeContainerService(name),
        image,
        stateStatus,
        exitCode: Number(exitCodeStr) || 0,
        oomKilled: String(oomStr).toLowerCase() === "true",
        startedAt,
        finishedAt,
        healthStatus,
        failingStreak,
        lastHealthOutput,
        cpuPct: stateStatus === "running" ? cpuPct : 0,
        cpuSource: cgroupCpu != null ? "cgroup" : st ? "docker_stats" : "none",
        memUsedBytes: st?.memUsedBytes ?? 0,
        memLimitBytes: st?.memLimitBytes ?? 0,
        memPct: st?.memPct ?? 0,
        ...(anatomy
          ? {
              memLimitConfigured: anatomy.memLimitConfigured,
              memAnonBytes: anatomy.memAnonBytes,
              memSlabBytes: anatomy.memSlabBytes,
              memPeakBytes: anatomy.memPeakBytes,
            }
          : {}),
      });
    }
  }

  // POSTGRES
  const postgres = [];
  const pgMap = new Map();
  if (sec.POSTGRES && sec.POSTGRES !== "UNAVAILABLE") {
    for (const line of sec.POSTGRES.split(/\r?\n/)) {
      if (!line.trim()) continue;
      const p = line.split("\t");
      if (p[0] === "DB") {
        const [, container, dbName, sizeBytes, activeConns, maxConns, longestActiveQuerySec] = p;
        const service = normalizeContainerService(container);
        const entry = {
          container,
          service,
          dbName,
          key: `${service}/${dbName}`,
          sizeBytes: Number(sizeBytes) || 0,
          activeConns: Number(activeConns) || 0,
          maxConns: Number(maxConns) || 100,
          longestActiveQuerySec: Number(longestActiveQuerySec) || 0,
          otherDatabases: [],
          topTables: [],
        };
        pgMap.set(`${container}|${dbName}`, entry);
        postgres.push(entry);
      } else if (p[0] === "OTHER_DB") {
        const [, container, otherName, sizeBytes] = p;
        const parent = postgres.find((d) => d.container === container);
        if (parent) parent.otherDatabases.push({ dbName: otherName, sizeBytes: Number(sizeBytes) || 0 });
      } else if (p[0] === "TBL") {
        const [, container, dbName, tableName, totalBytes, liveRows, deadRows, tupIns, tupUpd] = p;
        const parent = pgMap.get(`${container}|${dbName}`);
        if (parent) {
          const live = Number(liveRows) || 0;
          const dead = Number(deadRows) || 0;
          const deadPct = live + dead > 0 ? Number(((dead / (live + dead)) * 100).toFixed(1)) : 0;
          parent.topTables.push({
            tableName,
            key: `${parent.key}/${tableName}`,
            totalBytes: Number(totalBytes) || 0,
            liveRows: live,
            deadRows: dead,
            deadPct,
            tupIns: Number(tupIns) || 0,
            tupUpd: Number(tupUpd) || 0,
          });
        }
      } else if (p[0] === "PG_ERR") {
        degraded.push(`postgres_query_failed:${normalizeContainerService(p[1])}`);
      }
    }
  }

  // REDIS
  const redis = [];
  if (sec.REDIS && sec.REDIS !== "UNAVAILABLE" && sec.REDIS !== "DOCKER_DENIED") {
    for (const line of sec.REDIS.split(/\r?\n/)) {
      if (!line.trim()) continue;
      const p = line.split("\t");
      if (p[0] === "REDIS_AUTH") {
        degraded.push(`redis_auth_skipped:${normalizeContainerService(p[1])}`);
      } else if (p[0] === "REDIS_ERR") {
        degraded.push(`redis_query_failed:${normalizeContainerService(p[1])}`);
      } else if (p[0] === "REDIS") {
        const [, container, usedMem, peakMem, maxMem, evicted, clients] = p;
        redis.push({
          container,
          service: normalizeContainerService(container),
          usedMemoryBytes: Number(usedMem) || 0,
          peakMemoryBytes: Number(peakMem) || 0,
          maxMemoryBytes: Number(maxMem) || 0,
          evictedKeys: Number(evicted) || 0,
          connectedClients: Number(clients) || 0,
        });
      }
    }
  }

  // WATCHED FILES
  const watchedFiles = [];
  for (const line of String(sec.WATCH_FILES || "").split(/\r?\n/)) {
    if (!line.trim()) continue;
    const [sizeStr, mtimeStr, ...pathParts] = line.split("\t");
    const filePath = pathParts.join("\t");
    if (!filePath) continue;
    if (sizeStr === "MISSING") {
      watchedFiles.push({ path: filePath, exists: false, sizeBytes: 0, mtimeEpoch: 0 });
    } else {
      watchedFiles.push({ path: filePath, exists: true, sizeBytes: Number(sizeStr) || 0, mtimeEpoch: Number(mtimeStr) || 0 });
    }
  }

  // ACCESS LOG SUMMARIES
  const accessLogs = [];
  if (sec.ACCESS_LOGS === "PYTHON3_UNAVAILABLE") {
    degraded.push("access_log_parser_python3_unavailable");
  } else if (sec.ACCESS_LOGS) {
    for (const line of sec.ACCESS_LOGS.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      if (trimmed.startsWith("ACCESS_LOG_UNREADABLE\t")) {
        degraded.push(`access_log_unreadable:${trimmed.split("\t")[1] || "unknown"}`);
        continue;
      }
      if (trimmed === "PYTHON3_UNAVAILABLE") {
        degraded.push("access_log_parser_python3_unavailable");
        continue;
      }
      if (!trimmed.startsWith("{")) continue;
      try {
        const obj = JSON.parse(trimmed);
        accessLogs.push({
          path: obj.path,
          sampledLines: obj.sampledLines || 0,
          jsonLines: obj.jsonLines || 0,
          windowLines: obj.windowLines || 0,
          spanSeconds: obj.spanSeconds ?? null,
          slowRoutes: collapseHighCardinalityRoutes(obj.slowRoutes || []),
          topRoutes: collapseHighCardinalityRoutes(obj.topRoutes || []),
        });
      } catch {
        degraded.push("access_log_json_parse_error");
      }
    }
  }

  // SYSTEMD UNITS
  const systemdUnits = [];
  for (const line of String(sec.SYSTEMD_UNITS || "").split(/\r?\n/)) {
    if (!line.trim()) continue;
    const [unit, activeState, subState, result, execMainStatus, exitTimestamp] = line.split("\t");
    if (!unit) continue;
    systemdUnits.push({
      unit,
      activeState: activeState || "unknown",
      subState: subState || "unknown",
      result: result || "",
      execMainStatus: Number(execMainStatus) || 0,
      exitTimestamp: exitTimestamp || "",
    });
  }

  return {
    meta: {
      hostname: meta.hostname || "unknown",
      uname: meta.uname || "",
      cpuCores,
      nowUtc: meta.nowUtc || new Date(nowMs).toISOString().replace(/\.\d{3}Z$/, "Z"),
      nowMs,
      tzOffset,
      uptimeSeconds,
    },
    loadavg,
    memory,
    mounts,
    sarCpu,
    sarLoad,
    liveCpu,
    sampleElapsedSec: elapsedSec ? Number(elapsedSec.toFixed(2)) : null,
    topProcesses,
    dockerAvailable,
    containers,
    postgres,
    redis,
    watchedFiles,
    accessLogs,
    systemdUnits,
    degraded,
  };
}

function makeFingerprint(hostName, kind, key) {
  return crypto.createHash("sha256").update(`${hostName}:${kind}:${key}`).digest("hex").slice(0, 16);
}

function isExcludedContainer(container, patterns) {
  const hay = `${container.name} ${container.service} ${container.image}`.toLowerCase();
  return (patterns || []).some((p) => {
    const s = String(p || "").trim().toLowerCase();
    return s && hay.includes(s);
  });
}

export function evaluateHostFindings(hostName, data, hostHistory, lastRun, hostCfg = {}, globalCfg = DEFAULT_CONFIG) {
  const t = { ...DEFAULT_CONFIG.thresholds, ...(globalCfg.thresholds || {}), ...(hostCfg.thresholds || {}) };
  const excludePatterns = [...(globalCfg.excludeContainers || []), ...(hostCfg.excludeContainers || [])];
  const findings = [];
  const push = (kind, key, severity, title, metric, unit, details = {}, eventStamp = null) => {
    findings.push({
      fingerprint: makeFingerprint(hostName, kind, key),
      host: hostName,
      kind,
      key,
      severity,
      title,
      metric: Number(Number(metric || 0).toFixed(2)),
      unit,
      details,
      eventStamp,
    });
  };

  const cpuCores = Math.max(1, data.meta.cpuCores || 1);
  const nowMs = data.meta.nowMs || Date.now();
  const currentDay = data.meta.nowUtc.slice(0, 10);
  const priorDays = (hostHistory || []).filter((h) => h.day && h.day < currentDay).slice(-7);

  // Elapsed hours since last run (used for normalized 24h rate alerts; require >= 1h to avoid noisy short-interval scaling)
  const prevMs = lastRun?.at ? Date.parse(lastRun.at) : NaN;
  const elapsedHours = Number.isFinite(prevMs) && nowMs > prevMs ? (nowMs - prevMs) / 3600_000 : null;
  const canComputeRate = elapsedHours != null && elapsedHours >= 1.0 && elapsedHours <= 72;
  const rateScale24h = canComputeRate ? 24 / elapsedHours : null;

  // 1. CPU & Load
  const cpuAvg = data.sarCpu.available ? data.sarCpu.avgBusyPct : data.liveCpu?.busyPct ?? null;
  if (data.sarCpu.available) {
    if (data.sarCpu.avgBusyPct >= t.cpuAvgWarnPct) {
      push(
        "cpu_avg_high",
        "host",
        data.sarCpu.avgBusyPct >= t.cpuAvgHighPct ? "high" : "medium",
        `24h CPU average ${data.sarCpu.avgBusyPct}% (peak ${data.sarCpu.peakBusyPct}%)`,
        data.sarCpu.avgBusyPct,
        "%",
        { avgBusyPct: data.sarCpu.avgBusyPct, peakBusyPct: data.sarCpu.peakBusyPct, sustainedPeakPct: data.sarCpu.sustainedPeakPct },
      );
    }
    if (data.sarCpu.sustainedPeakPct != null && data.sarCpu.sustainedPeakPct >= t.cpuSustainedWarnPct) {
      push(
        "cpu_sustained_spike",
        "host",
        data.sarCpu.sustainedPeakPct >= t.cpuSustainedHighPct ? "high" : "medium",
        `Sustained CPU spike >= ${data.sarCpu.sustainedPeakPct}% across consecutive intervals (peak ${data.sarCpu.peakBusyPct}%)`,
        data.sarCpu.sustainedPeakPct,
        "%",
        { sustainedPeakPct: data.sarCpu.sustainedPeakPct, peakBusyPct: data.sarCpu.peakBusyPct },
      );
    }
    if (data.sarCpu.avgStealPct >= t.stealAvgWarnPct || data.sarCpu.peakStealPct >= t.stealPeakWarnPct) {
      push(
        "cpu_steal_high",
        "host",
        data.sarCpu.avgStealPct >= t.stealAvgHighPct ? "high" : "medium",
        `Cloud hypervisor CPU steal elevated (avg ${data.sarCpu.avgStealPct}%, peak ${data.sarCpu.peakStealPct}%)`,
        Math.max(data.sarCpu.avgStealPct, data.sarCpu.peakStealPct),
        "%",
        { avgStealPct: data.sarCpu.avgStealPct, peakStealPct: data.sarCpu.peakStealPct },
      );
    }
    if (data.sarCpu.avgIowaitPct >= t.iowaitAvgWarnPct || data.sarCpu.peakIowaitPct >= t.iowaitPeakWarnPct) {
      push(
        "cpu_iowait_high",
        "host",
        data.sarCpu.avgIowaitPct >= t.iowaitAvgHighPct ? "high" : "medium",
        `Disk I/O wait elevated (avg ${data.sarCpu.avgIowaitPct}%, peak ${data.sarCpu.peakIowaitPct}%)`,
        Math.max(data.sarCpu.avgIowaitPct, data.sarCpu.peakIowaitPct),
        "%",
        { avgIowaitPct: data.sarCpu.avgIowaitPct, peakIowaitPct: data.sarCpu.peakIowaitPct },
      );
    }
  } else if (data.liveCpu && data.liveCpu.busyPct >= t.cpuAvgHighPct) {
    push(
      "cpu_live_high",
      "host",
      data.liveCpu.busyPct >= 85 ? "high" : "medium",
      `Live host CPU busy ${data.liveCpu.busyPct}% (sar history unavailable)`,
      data.liveCpu.busyPct,
      "%",
      data.liveCpu,
    );
  }

  // 7-day rolling median CPU baseline drift (require >= minDays with non-null CPU samples)
  const priorCpuValues = priorDays.map((h) => h.cpuAvgPct).filter((v) => Number.isFinite(v));
  if (cpuAvg != null && priorCpuValues.length >= t.cpuBaselineMinDays) {
    const baseCpu = median(priorCpuValues);
    if (baseCpu != null && baseCpu > 0 && cpuAvg >= t.cpuBaselineDriftMinPct && cpuAvg >= baseCpu * t.cpuBaselineDriftFactor) {
      push(
        "cpu_baseline_drift",
        "host",
        "medium",
        `CPU average ${cpuAvg}% is ${(cpuAvg / baseCpu).toFixed(1)}x the 7d median (${baseCpu.toFixed(1)}%)`,
        cpuAvg,
        "%",
        { currentCpuAvgPct: cpuAvg, baseline7dMedianPct: Number(baseCpu.toFixed(2)), ratio: Number((cpuAvg / baseCpu).toFixed(2)) },
      );
    }
  }

  // Load average normalized by CPU cores
  const liveLoadPerCore = data.loadavg.load15 / cpuCores;
  const sarPeakLoadPerCore = data.sarLoad.available && data.sarLoad.maxLoad15 != null ? data.sarLoad.maxLoad15 / cpuCores : 0;
  if (liveLoadPerCore >= t.loadPerCoreWarn || sarPeakLoadPerCore >= t.sarLoadPerCorePeakWarn) {
    const severe = liveLoadPerCore >= t.loadPerCoreHigh;
    push(
      "load_high",
      "host",
      severe ? "high" : "medium",
      `Load15 elevated: live ${data.loadavg.load15} (${liveLoadPerCore.toFixed(2)}x/${cpuCores}c)` +
        (data.sarLoad.available ? `, 24h peak ${data.sarLoad.maxLoad15}` : ""),
      Number(Math.max(liveLoadPerCore, sarPeakLoadPerCore).toFixed(2)),
      "x_cores",
      { liveLoad15: data.loadavg.load15, sarMaxLoad15: data.sarLoad.maxLoad15, cpuCores },
    );
  }

  // 2. Containers (CPU, Memory, Creep, Health/Crash)
  const runningServices = new Map();
  for (const c of data.containers) {
    if (c.stateStatus === "running") {
      if (!runningServices.has(c.service)) runningServices.set(c.service, []);
      runningServices.get(c.service).push(c);
    }
  }

  const hotCpuThresholdPct = (t.containerCpuHostWarnPct / 100) * cpuCores * 100;
  const hotCpuHighPct = (t.containerCpuHostHighPct / 100) * cpuCores * 100;
  const memCeilingBytes =
    t.containerMemWarnMiB != null
      ? t.containerMemWarnMiB * MIB
      : Math.round((t.containerMemHostWarnPct / 100) * (data.memory.totalBytes || 0));
  const memHighBytes = Math.round((t.containerMemHostHighPct / 100) * (data.memory.totalBytes || 0));

  for (const c of data.containers) {
    if (isExcludedContainer(c, excludePatterns)) continue;
    const healthCheck = classifyContainerHealth(c, runningServices, { nowMs, hours: hostCfg.hours ?? globalCfg.hours ?? 24 });
    if (healthCheck.isAnomaly) {
      push(
        "container_health",
        `${c.service}:${healthCheck.classification}`,
        healthCheck.severity,
        `${c.service}: ${healthCheck.reason}`,
        c.failingStreak || c.exitCode || 1,
        "count",
        {
          container: c.name,
          service: c.service,
          image: c.image,
          classification: healthCheck.classification,
          exitCode: c.exitCode,
          oomKilled: c.oomKilled,
          failingStreak: c.failingStreak,
          finishedAt: c.finishedAt,
          lastHealthOutput: c.lastHealthOutput,
        },
        c.finishedAt || data.meta.nowUtc,
      );
    }

    if (c.stateStatus !== "running") continue;

    if (c.cpuPct >= hotCpuThresholdPct) {
      push(
        "container_cpu_hot",
        c.service,
        c.cpuPct >= hotCpuHighPct ? "high" : "medium",
        `Container ${c.service} using ${c.cpuPct}% CPU (${((c.cpuPct / (cpuCores * 100)) * 100).toFixed(0)}% of ${cpuCores}-core host)`,
        c.cpuPct,
        "%",
        { container: c.name, service: c.service, cpuPct: c.cpuPct, cpuSource: c.cpuSource, cpuCores },
      );
    }

    if (memCeilingBytes > 0 && c.memUsedBytes >= memCeilingBytes) {
      const mib = Math.round(c.memUsedBytes / MIB);
      const priorMemSeries = priorDays
        .slice(-14)
        .map((h) => h.containerMemBytes?.[c.service])
        .filter((v) => Number.isFinite(v) && v > 0);
      let memPattern = "new";
      let memHistoryRangeMiB = null;
      if (priorMemSeries.length >= 3) {
        const minPrior = Math.min(...priorMemSeries);
        const maxPrior = Math.max(...priorMemSeries);
        memHistoryRangeMiB = [Math.round(minPrior / MIB), Math.round(maxPrior / MIB)];
        const recent = [...priorMemSeries.slice(-(t.containerMemCreepRuns - 1)), c.memUsedBytes];
        const strictlyUp =
          recent.length >= t.containerMemCreepRuns &&
          recent.every((v, idx) => idx === 0 || v > recent[idx - 1]);
        if (strictlyUp && c.memUsedBytes - recent[0] >= t.containerMemCreepMinMiB * MIB) {
          memPattern = "rising";
        } else if (c.memUsedBytes > maxPrior * 1.25) {
          memPattern = "spike";
        } else if (priorMemSeries.length >= 4 && c.memUsedBytes >= minPrior * 0.85 && c.memUsedBytes <= maxPrior * 1.15) {
          memPattern = "plateau";
        }
      }
      const memAnonMiB = c.memAnonBytes != null ? Math.round(c.memAnonBytes / MIB) : null;
      const memSlabMiB = c.memSlabBytes != null ? Math.round(c.memSlabBytes / MIB) : null;
      const memPeakMiB = c.memPeakBytes != null ? Math.round(c.memPeakBytes / MIB) : null;
      const memLimitConfigured = c.memLimitConfigured ?? null;
      const clues = [];
      if (memAnonMiB != null) clues.push(`anon ${memAnonMiB} MiB`);
      if (memSlabMiB != null && memSlabMiB >= 64) clues.push(`slab ${memSlabMiB} MiB`);
      if (memPattern === "plateau" && memHistoryRangeMiB) {
        clues.push(`plateau ${memHistoryRangeMiB[0]}-${memHistoryRangeMiB[1]} MiB`);
      } else if (memPattern === "rising" && memHistoryRangeMiB) {
        clues.push(`rising from ${memHistoryRangeMiB[0]} MiB`);
      } else if (memPattern === "spike" && memHistoryRangeMiB) {
        clues.push(`spike vs ${memHistoryRangeMiB[0]}-${memHistoryRangeMiB[1]} MiB`);
      }
      if (memLimitConfigured === false) clues.push("no memLimit");
      const clueText = clues.length > 0 ? `; ${clues.join(", ")}` : "";
      push(
        "container_mem_high",
        c.service,
        memHighBytes > 0 && c.memUsedBytes >= memHighBytes ? "high" : "medium",
        `Container ${c.service} RSS ${mib} MiB (${((c.memUsedBytes / data.memory.totalBytes) * 100).toFixed(1)}% of host RAM${clueText})`,
        mib,
        "MiB",
        {
          container: c.name,
          service: c.service,
          memUsedMiB: mib,
          memPct: c.memPct,
          ...(memAnonMiB != null ? { memAnonMiB } : {}),
          ...(memSlabMiB != null ? { memSlabMiB } : {}),
          ...(memPeakMiB != null ? { memPeakMiB } : {}),
          ...(memLimitConfigured != null ? { memLimitConfigured } : {}),
          memPattern,
          ...(memHistoryRangeMiB ? { memHistoryRangeMiB } : {}),
        },
      );
    }

    // Ledger trend: monotonic memory creep across N consecutive calendar days
    if (priorDays.length >= t.containerMemCreepRuns - 1 && c.memUsedBytes > 0) {
      const recentSeries = priorDays
        .slice(-(t.containerMemCreepRuns - 1))
        .map((h) => h.containerMemBytes?.[c.service])
        .filter((v) => Number.isFinite(v) && v > 0);
      if (recentSeries.length === t.containerMemCreepRuns - 1) {
        const series = [...recentSeries, c.memUsedBytes];
        let strictlyRising = true;
        for (let i = 1; i < series.length; i++) {
          if (series[i] <= series[i - 1]) {
            strictlyRising = false;
            break;
          }
        }
        const first = series[0];
        const last = series[series.length - 1];
        const deltaBytes = last - first;
        const pctRise = ((deltaBytes / first) * 100);
        if (strictlyRising && pctRise >= t.containerMemCreepPct && deltaBytes >= t.containerMemCreepMinMiB * MIB) {
          push(
            "container_mem_creep",
            c.service,
            "medium",
            `Container ${c.service} RSS rose ${series.length} runs in a row: ${Math.round(first / MIB)} -> ${Math.round(last / MIB)} MiB (+${pctRise.toFixed(0)}%)`,
            Math.round(last / MIB),
            "MiB",
            { service: c.service, seriesMiB: series.map((x) => Math.round(x / MIB)), risePct: Number(pctRise.toFixed(1)) },
          );
        }
      }
    }
  }

  // Non-Docker host top process CPU check (when Docker is absent)
  if (!data.dockerAvailable) {
    for (const proc of data.topProcesses) {
      if (proc.cpuPct >= hotCpuThresholdPct) {
        push(
          "process_cpu_hot",
          proc.comm,
          proc.cpuPct >= hotCpuHighPct ? "high" : "medium",
          `Process ${proc.comm} (pid ${proc.pid}) using ${proc.cpuPct}% CPU`,
          proc.cpuPct,
          "%",
          proc,
        );
      }
    }
  }

  // 3. Host Memory & Swap
  const availMiB = Math.round(data.memory.availableBytes / MIB);
  if (data.memory.totalBytes > 0 && (data.memory.availablePct < t.memAvailWarnPct || availMiB < t.memAvailWarnMiB)) {
    const high = data.memory.availablePct < t.memAvailHighPct || availMiB < t.memAvailHighMiB;
    push(
      "mem_low",
      "host",
      high ? "high" : "medium",
      `Low available memory: ${availMiB} MiB (${data.memory.availablePct}% of ${(data.memory.totalBytes / GIB).toFixed(1)} GiB)`,
      Number((100 - data.memory.availablePct).toFixed(1)),
      "%_used",
      { availableMiB: availMiB, availablePct: data.memory.availablePct, totalGiB: Number((data.memory.totalBytes / GIB).toFixed(2)) },
    );
  }
  if (data.memory.swapTotalBytes > 0 && data.memory.swapUsedPct >= t.swapUsedWarnPct) {
    push(
      "swap_high",
      "host",
      data.memory.swapUsedPct >= t.swapUsedHighPct ? "high" : "medium",
      `Swap usage ${data.memory.swapUsedPct}% (${Math.round(data.memory.swapUsedBytes / MIB)} MiB)`,
      data.memory.swapUsedPct,
      "%",
      { swapUsedMiB: Math.round(data.memory.swapUsedBytes / MIB), swapTotalMiB: Math.round(data.memory.swapTotalBytes / MIB) },
    );
  }

  // 4. Disk & Inodes
  for (const m of data.mounts) {
    if (m.usedPct >= t.diskWarnPct) {
      push(
        "disk_high",
        m.mount,
        m.usedPct >= t.diskHighPct ? "high" : "medium",
        `Disk ${m.mount} at ${m.usedPct}% (${(m.availableBytes / GIB).toFixed(1)} GiB free)`,
        m.usedPct,
        "%",
        { mount: m.mount, usedPct: m.usedPct, availableGiB: Number((m.availableBytes / GIB).toFixed(2)) },
      );
    }
    if (m.inodeUsedPct >= t.inodeWarnPct) {
      push(
        "inode_high",
        m.mount,
        m.inodeUsedPct >= t.inodeHighPct ? "high" : "medium",
        `Inodes on ${m.mount} at ${m.inodeUsedPct}%`,
        m.inodeUsedPct,
        "%",
        { mount: m.mount, inodeUsedPct: m.inodeUsedPct },
      );
    }
    if (m.mount === "/" && canComputeRate && lastRun?.rootDiskUsedPct != null) {
      const jumpPp = (m.usedPct - lastRun.rootDiskUsedPct) * rateScale24h;
      if (jumpPp >= t.diskJump24hPp && m.usedPct - lastRun.rootDiskUsedPct >= 3) {
        push(
          "disk_jump",
          m.mount,
          "medium",
          `Root disk jumped +${(m.usedPct - lastRun.rootDiskUsedPct).toFixed(1)}pp (~+${jumpPp.toFixed(1)}pp/24h, now ${m.usedPct}%)`,
          Number(jumpPp.toFixed(1)),
          "pp_per_24h",
          { prevPct: lastRun.rootDiskUsedPct, currentPct: m.usedPct, rate24hPp: Number(jumpPp.toFixed(1)) },
        );
      }
    }
  }

  // 5. Watched / Proxy Log Files
  for (const f of data.watchedFiles) {
    if (!f.exists) continue;
    const sizeMiB = Number((f.sizeBytes / MIB).toFixed(1));
    const prevBytes = lastRun?.watchedFilesBytes?.[f.path];
    const growth24hMiB =
      canComputeRate && prevBytes != null && f.sizeBytes > prevBytes
        ? Number((((f.sizeBytes - prevBytes) / MIB) * rateScale24h).toFixed(1))
        : 0;
    if (sizeMiB >= t.watchedFileWarnMiB || growth24hMiB >= t.watchedFileGrowth24hMiB) {
      push(
        "watched_file_large",
        f.path,
        sizeMiB >= t.watchedFileHighMiB ? "high" : "medium",
        `Log/file ${f.path} is ${sizeMiB} MiB` + (growth24hMiB >= 20 ? ` (+${growth24hMiB} MiB/24h)` : ""),
        Math.max(sizeMiB, growth24hMiB),
        "MiB",
        { path: f.path, sizeMiB, growth24hMiB },
      );
    }
  }

  // 6. PostgreSQL Databases & Tables
  for (const db of data.postgres) {
    const sizeMiB = Number((db.sizeBytes / MIB).toFixed(1));
    const prevBytes = lastRun?.dbBytes?.[db.key];
    const deltaBytes = prevBytes != null ? db.sizeBytes - prevBytes : 0;
    const growth24hMiB = canComputeRate && deltaBytes > 0 ? Number(((deltaBytes / MIB) * rateScale24h).toFixed(1)) : 0;
    const growthPct = prevBytes > 0 && deltaBytes > 0 ? (deltaBytes / prevBytes) * 100 : 0;

    if (
      sizeMiB >= t.pgDbWarnMiB ||
      growth24hMiB >= t.pgDbGrowth24hMiB ||
      (canComputeRate && growthPct >= t.pgDbGrowthPct && deltaBytes >= t.pgDbGrowthPctMinMiB * MIB)
    ) {
      const high = sizeMiB >= t.pgDbHighMiB || growth24hMiB >= t.pgDbGrowthHigh24hMiB;
      push(
        "pg_db_growth",
        db.key,
        high ? "high" : "medium",
        `Postgres ${db.key} is ${sizeMiB} MiB` + (growth24hMiB >= 10 ? ` (+${growth24hMiB} MiB/24h)` : ""),
        Math.max(sizeMiB, growth24hMiB),
        "MiB",
        { dbKey: db.key, sizeMiB, growth24hMiB, growthPct: Number(growthPct.toFixed(1)) },
      );
    }

    const connRatio = db.maxConns > 0 ? db.activeConns / db.maxConns : 0;
    if (db.longestActiveQuerySec >= t.pgLongQueryWarnSec || connRatio >= t.pgConnRatioWarn) {
      const high = db.longestActiveQuerySec >= t.pgLongQueryHighSec || connRatio >= t.pgConnRatioHigh;
      push(
        "pg_activity_pressure",
        db.key,
        high ? "high" : "medium",
        `Postgres ${db.key} active=${db.activeConns}/${db.maxConns}, longest query=${db.longestActiveQuerySec}s`,
        Math.max(db.longestActiveQuerySec, Number((connRatio * 100).toFixed(1))),
        "sec_or_pct",
        { dbKey: db.key, activeConns: db.activeConns, maxConns: db.maxConns, longestActiveQuerySec: db.longestActiveQuerySec },
      );
    }

    for (const tbl of db.topTables) {
      const tblMiB = Number((tbl.totalBytes / MIB).toFixed(1));
      if (tbl.deadPct >= t.pgTableDeadPctWarn && tbl.deadRows >= t.pgTableDeadMinRows && tblMiB >= t.pgTableDeadMinMiB) {
        push(
          "pg_table_bloat",
          tbl.key,
          "medium",
          `Table ${tbl.key} has ${tbl.deadPct}% dead tuples (${tbl.deadRows.toLocaleString()} dead rows, ${tblMiB} MiB)`,
          tbl.deadPct,
          "%",
          { tableKey: tbl.key, totalMiB: tblMiB, liveRows: tbl.liveRows, deadRows: tbl.deadRows, deadPct: tbl.deadPct },
        );
      }

      const prevTbl = lastRun?.tableStats?.[tbl.key];
      if (canComputeRate && prevTbl && tbl.tupIns >= prevTbl.tupIns) {
        const ins24h = Math.round((tbl.tupIns - prevTbl.tupIns) * rateScale24h);
        if (ins24h >= t.pgTableInsSpikeMinRows) {
          const priorRates = priorDays
            .map((h) => h.tableIns24h?.[tbl.key])
            .filter((v) => Number.isFinite(v) && v >= 0);
          const med = median(priorRates);
          const isSpikeVsBaseline = med != null && med > 0 ? ins24h >= med * t.pgTableInsSpikeFactor : ins24h >= t.pgTableInsHighRows;
          if (isSpikeVsBaseline) {
            push(
              "pg_table_insert_spike",
              tbl.key,
              ins24h >= t.pgTableInsHighRows ? "high" : "medium",
              `Table ${tbl.key} insert rate spiked to ~${ins24h.toLocaleString()} rows/24h` +
                (med != null ? ` (7d median ~${Math.round(med).toLocaleString()})` : ""),
              ins24h,
              "rows_per_24h",
              { tableKey: tbl.key, ins24h, median7d: med != null ? Math.round(med) : null, totalMiB: tblMiB },
            );
          }
        }
      }
    }
  }

  // 7. Redis
  for (const r of data.redis) {
    const prevEvicted = lastRun?.redisEvicted?.[r.service];
    const newEvictions = prevEvicted != null && r.evictedKeys > prevEvicted ? r.evictedKeys - prevEvicted : 0;
    const memRatio = r.maxMemoryBytes > 0 ? r.usedMemoryBytes / r.maxMemoryBytes : 0;
    if (newEvictions > 0 || memRatio >= t.redisMemRatioWarn) {
      push(
        "redis_pressure",
        r.service,
        memRatio >= t.redisMemRatioHigh ? "high" : "medium",
        `Redis ${r.service} pressure: used ${Math.round(r.usedMemoryBytes / MIB)} MiB` +
          (r.maxMemoryBytes > 0 ? ` (${(memRatio * 100).toFixed(0)}% of maxmemory)` : "") +
          (newEvictions > 0 ? `, +${newEvictions} evictions` : ""),
        Math.max(newEvictions, Number((memRatio * 100).toFixed(1))),
        "evictions_or_pct",
        { service: r.service, usedMiB: Math.round(r.usedMemoryBytes / MIB), maxMiB: Math.round(r.maxMemoryBytes / MIB), newEvictions },
      );
    }
  }

  // 8. Reverse-Proxy Slow & Flood Routes
  for (const log of data.accessLogs) {
    for (const r of log.slowRoutes || []) {
      if (r.slowCount >= t.proxySlowMinReqs && r.avgMs >= t.proxySlowMs) {
        const high = r.p95Ms >= t.proxySlowP95HighMs || r.avgMs >= t.proxySlowHighMs;
        push(
          "proxy_slow_route",
          `${r.host}:${r.method}:${r.path}`,
          high ? "high" : "medium",
          `Slow route ${r.method} ${r.host}${r.path}: ${r.slowCount} slow hits (avg ${r.avgMs}ms, p95 ${r.p95Ms}ms, max ${r.maxMs}ms)`,
          r.avgMs,
          "ms",
          { ...r, logPath: log.path },
        );
      }
    }

    if (log.spanSeconds && log.spanSeconds >= 10) {
      for (const r of log.topRoutes || []) {
        const rps = r.count / log.spanSeconds;
        if (r.count >= t.proxyFloodMinReqs && rps >= t.proxyFloodWarnRps) {
          push(
            "proxy_route_flood",
            `${r.host}:${r.method}:${r.path}`,
            rps >= t.proxyFloodHighRps ? "high" : "medium",
            `High-rate route ${r.method} ${r.host}${r.path}: ~${rps.toFixed(1)} req/s (${r.count} hits in ${Math.round(log.spanSeconds)}s)`,
            Number(rps.toFixed(1)),
            "req_per_s",
            { ...r, estimatedRps: Number(rps.toFixed(1)), spanSeconds: log.spanSeconds, logPath: log.path },
          );
        }
      }
    }
  }

  // 9. Configured Systemd Units
  for (const u of data.systemdUnits) {
    const failed = u.activeState === "failed" || (u.result && u.result !== "success" && u.result !== "done");
    if (failed) {
      push(
        "systemd_unit_failed",
        u.unit,
        "high",
        `Systemd unit ${u.unit} failed (state=${u.activeState}, result=${u.result}, exit=${u.execMainStatus})`,
        u.execMainStatus || 1,
        "exit_code",
        u,
      );
    }
  }

  return findings;
}

const SEVERITY_RANK = { low: 1, medium: 2, high: 3 };

function mergeDuplicateFinding(a, b) {
  const rankA = SEVERITY_RANK[a.severity] || 0;
  const rankB = SEVERITY_RANK[b.severity] || 0;
  const primary = rankB > rankA || (rankB === rankA && (b.metric || 0) > (a.metric || 0)) ? b : a;
  const stampA = a.eventStamp ? Date.parse(a.eventStamp) : NaN;
  const stampB = b.eventStamp ? Date.parse(b.eventStamp) : NaN;
  let newestStamp = primary.eventStamp || null;
  if (Number.isFinite(stampA) && Number.isFinite(stampB)) {
    newestStamp = stampB >= stampA ? b.eventStamp : a.eventStamp;
  } else if (Number.isFinite(stampA)) {
    newestStamp = a.eventStamp;
  } else if (Number.isFinite(stampB)) {
    newestStamp = b.eventStamp;
  }
  const runOccurrences = (a.runOccurrences || 1) + (b.runOccurrences || 1);
  return {
    ...primary,
    metric: Math.max(Number(a.metric || 0), Number(b.metric || 0)),
    eventStamp: newestStamp,
    runOccurrences,
  };
}

export function diffFindingsWithLedger(currentFindings, prevLedger, nowIso, { probedHosts = null } = {}) {
  const prevIssues = prevLedger?.issues || {};
  const nextIssues = {};
  const categorized = { new: [], worsened: [], ongoing: [], suppressed: [], resolved: [] };
  const currentMap = new Map();

  for (const f of currentFindings || []) {
    const existing = currentMap.get(f.fingerprint);
    currentMap.set(f.fingerprint, existing ? mergeDuplicateFinding(existing, f) : { ...f, runOccurrences: f.runOccurrences || 1 });
  }

  for (const [fp, f] of currentMap.entries()) {
    const prev = prevIssues[fp];
    if (!prev || prev.status === "resolved") {
      const rec = {
        fingerprint: fp,
        host: f.host,
        kind: f.kind,
        key: f.key,
        title: f.title,
        severity: f.severity,
        status: "open",
        firstSeen: nowIso,
        lastSeen: nowIso,
        lastMetric: f.metric,
        reportedMetric: f.metric,
        unit: f.unit,
        lastEventStamp: f.eventStamp || null,
        occurrences: 1,
      };
      nextIssues[fp] = rec;
      categorized.new.push({ ...f, ledgerStatus: "new" });
      continue;
    }

    const ackActive = prev.status === "suppressed" && prev.ackUntil && Date.parse(prev.ackUntil) > Date.parse(nowIso);
    const ackBase = prev.ackBaselineMetric ?? prev.lastMetric ?? 0;
    if (ackActive && !(ackBase > 0 && f.metric >= ackBase * 3)) {
      nextIssues[fp] = {
        ...prev,
        ackBaselineMetric: ackBase,
        lastSeen: nowIso,
        lastMetric: f.metric,
        occurrences: (prev.occurrences || 1) + 1,
      };
      categorized.suppressed.push({ ...f, ledgerStatus: "suppressed", ackNote: prev.ackNote, ackUntil: prev.ackUntil });
      continue;
    }

    const escalated = (SEVERITY_RANK[f.severity] || 0) > (SEVERITY_RANK[prev.severity] || 0);
    const pctUnit = f.unit === "%" || f.unit === "%_used";
    const compareMetric = prev.reportedMetric ?? prev.lastMetric ?? 0;
    const metricWorsened = pctUnit
      ? f.metric >= compareMetric + 10
      : compareMetric > 0 && f.metric >= compareMetric * 1.5;
    const newEvent = Boolean(f.eventStamp && prev.lastEventStamp && Date.parse(f.eventStamp) > Date.parse(prev.lastEventStamp));
    const reopenedFromAck = ackActive;
    const worsened = escalated || metricWorsened || newEvent || reopenedFromAck;

    nextIssues[fp] = {
      ...prev,
      title: f.title,
      severity: f.severity,
      status: "open",
      ackUntil: null,
      ackNote: null,
      ackBaselineMetric: null,
      lastSeen: nowIso,
      lastMetric: f.metric,
      reportedMetric: worsened ? f.metric : compareMetric,
      unit: f.unit,
      lastEventStamp: f.eventStamp || prev.lastEventStamp || null,
      occurrences: (prev.occurrences || 1) + 1,
    };

    if (worsened) {
      categorized.worsened.push({ ...f, ledgerStatus: "worsened", prevMetric: compareMetric });
    } else {
      categorized.ongoing.push({ ...f, ledgerStatus: "ongoing", firstSeen: prev.firstSeen, occurrences: nextIssues[fp].occurrences });
    }
  }

  for (const [fp, prev] of Object.entries(prevIssues)) {
    if (currentMap.has(fp)) continue;
    // Never falsely resolve issues belonging to unprobed or SSH-unreachable hosts
    const hostWasProbed = probedHosts == null || probedHosts.has(prev.host);
    if (prev.status === "open") {
      if (!hostWasProbed) {
        nextIssues[fp] = prev;
      } else {
        nextIssues[fp] = { ...prev, status: "resolved", resolvedAt: nowIso };
        categorized.resolved.push({ ...prev, ledgerStatus: "resolved" });
      }
    } else if (prev.status === "suppressed" && prev.ackUntil && Date.parse(prev.ackUntil) > Date.parse(nowIso)) {
      nextIssues[fp] = prev;
    } else if (prev.status === "resolved") {
      // Retain resolved entries for 14 days for auditability
      const ageMs = Date.parse(nowIso) - Date.parse(prev.resolvedAt || prev.lastSeen || nowIso);
      if (ageMs < 14 * 86400 * 1000) nextIssues[fp] = prev;
    }
  }

  return { nextIssues, categorized };
}

export function buildHistoryPoint(data, prevLastRun) {
  const nowMs = data.meta.nowMs || Date.now();
  const prevMs = prevLastRun?.at ? Date.parse(prevLastRun.at) : NaN;
  const elapsedHours = Number.isFinite(prevMs) && nowMs > prevMs ? (nowMs - prevMs) / 3600_000 : null;
  const scale24h = elapsedHours != null && elapsedHours >= 1.0 && elapsedHours <= 72 ? 24 / elapsedHours : null;

  const containerMemBytes = {};
  for (const c of data.containers) {
    if (c.stateStatus !== "running") continue;
    containerMemBytes[c.service] = Math.max(containerMemBytes[c.service] || 0, c.memUsedBytes || 0);
  }
  const watchedFilesBytes = {};
  for (const f of data.watchedFiles) {
    if (f.exists) watchedFilesBytes[f.path] = f.sizeBytes;
  }
  const dbBytes = {};
  const tableStats = {};
  const tableIns24h = {};
  for (const db of data.postgres) {
    dbBytes[db.key] = db.sizeBytes;
    for (const tbl of db.topTables) {
      tableStats[tbl.key] = { bytes: tbl.totalBytes, tupIns: tbl.tupIns };
      const prevTbl = prevLastRun?.tableStats?.[tbl.key];
      if (scale24h && prevTbl && tbl.tupIns >= prevTbl.tupIns) {
        tableIns24h[tbl.key] = Math.round((tbl.tupIns - prevTbl.tupIns) * scale24h);
      }
    }
  }
  const redisEvicted = {};
  for (const r of data.redis) redisEvicted[r.service] = r.evictedKeys;

  const rootMount = data.mounts.find((m) => m.mount === "/") || data.mounts[0] || null;
  return {
    at: data.meta.nowUtc,
    day: data.meta.nowUtc.slice(0, 10),
    cpuAvgPct: data.sarCpu.available ? data.sarCpu.avgBusyPct : data.liveCpu?.busyPct ?? null,
    cpuSustainedPeakPct: data.sarCpu.available ? data.sarCpu.sustainedPeakPct : null,
    cpuLiveBusyPct: data.liveCpu?.busyPct ?? null,
    stealAvgPct: data.sarCpu.available ? data.sarCpu.avgStealPct : data.liveCpu?.stealPct ?? null,
    iowaitAvgPct: data.sarCpu.available ? data.sarCpu.avgIowaitPct : data.liveCpu?.iowaitPct ?? null,
    load15: data.loadavg.load15,
    memAvailPct: data.memory.availablePct,
    rootDiskUsedPct: rootMount?.usedPct ?? null,
    rootInodeUsedPct: rootMount?.inodeUsedPct ?? null,
    containerMemBytes,
    watchedFilesBytes,
    dbBytes,
    tableStats,
    tableIns24h,
    redisEvicted,
  };
}

export function upsertDailyHistory(history, point, retainDays = 35) {
  const existingSameDay = (history || []).find((h) => h && h.day === point.day);
  const mergedPoint = existingSameDay
    ? {
        ...point,
        tableIns24h:
          point.tableIns24h && Object.keys(point.tableIns24h).length > 0
            ? point.tableIns24h
            : existingSameDay.tableIns24h || {},
      }
    : point;
  const list = [...(history || [])].filter((h) => h && h.day !== point.day);
  list.push(mergedPoint);
  list.sort((a, b) => String(a.day).localeCompare(String(b.day)));
  return list.slice(-retainDays);
}

function runRemoteProbe(sshTarget, script) {
  const target = validateSshTarget(sshTarget);
  const execOpts = { input: script, encoding: "utf8", maxBuffer: 16 * 1024 * 1024, timeout: 90_000 };
  if (target === "local") {
    return execFileSync("bash", ["-s"], execOpts);
  }
  return execFileSync(
    "ssh",
    ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=10", target, "bash", "-s"],
    execOpts,
  );
}

function loadConfig(workspaceDir) {
  const stateDir = path.join(workspaceDir, ".server-perf-patrol");
  const cfgPath = path.join(stateDir, "config.json");
  let userCfg = {};
  if (fs.existsSync(cfgPath)) {
    userCfg = JSON.parse(fs.readFileSync(cfgPath, "utf8"));
  }
  return {
    stateDir,
    cfgPath,
    ledgerPath: path.join(stateDir, "ledger.json"),
    runsDir: path.join(stateDir, "runs"),
    config: {
      ...DEFAULT_CONFIG,
      ...userCfg,
      thresholds: { ...DEFAULT_CONFIG.thresholds, ...(userCfg.thresholds || {}) },
    },
  };
}

function loadLedger(ledgerPath) {
  if (fs.existsSync(ledgerPath)) {
    return JSON.parse(fs.readFileSync(ledgerPath, "utf8"));
  }
  return { schemaVersion: LEDGER_SCHEMA_VERSION, lastRunAt: null, hosts: {}, issues: {} };
}

function pruneOldRuns(runsDir, retainRuns) {
  if (!fs.existsSync(runsDir)) return;
  const entries = fs
    .readdirSync(runsDir)
    .filter((d) => fs.statSync(path.join(runsDir, d)).isDirectory())
    .sort();
  while (entries.length > retainRuns) {
    const oldest = entries.shift();
    fs.rmSync(path.join(runsDir, oldest), { recursive: true, force: true });
  }
}

function summarizeHostForOutput(hostName, data, hostHistory) {
  const root = data.mounts.find((m) => m.mount === "/") || data.mounts[0] || null;
  const running = data.containers.filter((c) => c.stateStatus === "running");
  const topCpuContainers = [...running]
    .sort((a, b) => b.cpuPct - a.cpuPct)
    .slice(0, 4)
    .map((c) => ({ service: c.service, cpuPct: c.cpuPct, memMiB: Math.round(c.memUsedBytes / MIB), health: c.healthStatus }));
  const topMemContainers = [...running]
    .sort((a, b) => b.memUsedBytes - a.memUsedBytes)
    .slice(0, 4)
    .map((c) => ({ service: c.service, memMiB: Math.round(c.memUsedBytes / MIB), cpuPct: c.cpuPct }));

  const currentDay = data.meta.nowUtc.slice(0, 10);
  const priorDays = (hostHistory || []).filter((h) => h.day && h.day < currentDay).slice(-7);
  const cpu7dMedian = median(priorDays.map((h) => h.cpuAvgPct).filter((v) => v != null));

  return {
    host: hostName,
    hostname: data.meta.hostname,
    cpuCores: data.meta.cpuCores,
    memTotalGiB: Number((data.memory.totalBytes / GIB).toFixed(2)),
    memAvailGiB: Number((data.memory.availableBytes / GIB).toFixed(2)),
    memAvailPct: data.memory.availablePct,
    cpu24hAvgPct: data.sarCpu.available ? data.sarCpu.avgBusyPct : null,
    cpu24hSustainedPeakPct: data.sarCpu.available ? data.sarCpu.sustainedPeakPct : null,
    cpu24hPeakPct: data.sarCpu.available ? data.sarCpu.peakBusyPct : null,
    cpu7dMedianPct: cpu7dMedian != null ? Number(cpu7dMedian.toFixed(1)) : null,
    cpuLiveBusyPct: data.liveCpu?.busyPct ?? null,
    stealAvgPct: data.sarCpu.available ? data.sarCpu.avgStealPct : data.liveCpu?.stealPct ?? null,
    iowaitAvgPct: data.sarCpu.available ? data.sarCpu.avgIowaitPct : data.liveCpu?.iowaitPct ?? null,
    loadavg: data.loadavg,
    sarMaxLoad15: data.sarLoad.available ? data.sarLoad.maxLoad15 : null,
    rootDiskUsedPct: root?.usedPct ?? null,
    rootDiskAvailGiB: root ? Number((root.availableBytes / GIB).toFixed(1)) : null,
    rootInodeUsedPct: root?.inodeUsedPct ?? null,
    topCpuContainers,
    topMemContainers,
    topProcesses: data.dockerAvailable ? [] : data.topProcesses.slice(0, 5),
    postgres: data.postgres.map((d) => ({
      key: d.key,
      sizeMiB: Number((d.sizeBytes / MIB).toFixed(1)),
      activeConns: d.activeConns,
      maxConns: d.maxConns,
      longestQuerySec: d.longestActiveQuerySec,
      topTable: d.topTables[0] ? { name: d.topTables[0].tableName, sizeMiB: Number((d.topTables[0].totalBytes / MIB).toFixed(1)), deadPct: d.topTables[0].deadPct } : null,
    })),
    watchedFiles: data.watchedFiles.filter((f) => f.exists).map((f) => ({ path: f.path, sizeMiB: Number((f.sizeBytes / MIB).toFixed(1)) })),
    accessLogs: data.accessLogs.map((l) => ({
      path: l.path,
      windowLines: l.windowLines,
      spanSeconds: l.spanSeconds,
      topSlowRoutes: (l.slowRoutes || []).slice(0, 3),
      topVolumeRoutes: (l.topRoutes || []).slice(0, 3),
    })),
    degraded: data.degraded,
  };
}

async function cmdCollect(opts) {
  const workspaceDir = path.resolve(opts.workspace || process.cwd());
  const { stateDir, ledgerPath, runsDir, config } = loadConfig(workspaceDir);
  if (opts.hours) config.hours = opts.hours;
  if (opts.sampleSeconds) config.sampleSeconds = opts.sampleSeconds;

  let targets = config.hosts || [];
  if (opts.host) {
    const matched = targets.filter((h) => h.name === opts.host || h.sshTarget === opts.host);
    targets = matched.length > 0 ? matched : [{ name: opts.host, sshTarget: opts.host }];
  }
  if (targets.length === 0) {
    throw new Error("No hosts configured. Add hosts to .server-perf-patrol/config.json or pass --host <sshTarget>.");
  }

  const prevLedger = loadLedger(ledgerPath);
  const nowIso = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const allFindings = [];
  const hostSummaries = [];
  const rawSnapshots = {};
  const nextHosts = { ...(prevLedger.hosts || {}) };
  const probedHosts = new Set();

  for (const hostCfg of targets) {
    const hostName = hostCfg.name || hostCfg.sshTarget;
    const prevHostState = prevLedger.hosts?.[hostName] || { history: [], lastRun: null };
    try {
      const script = buildRemoteProbeScript(hostCfg, config);
      const raw = runRemoteProbe(hostCfg.sshTarget, script);
      const sustainedConsecutive =
        hostCfg.thresholds?.cpuSustainedConsecutive ?? config.thresholds?.cpuSustainedConsecutive ?? 2;
      const parsed = parseProbeOutput(raw, { hours: hostCfg.hours ?? config.hours, sustainedConsecutive });
      const hostFindings = evaluateHostFindings(hostName, parsed, prevHostState.history, prevHostState.lastRun, hostCfg, config);
      allFindings.push(...hostFindings);
      hostSummaries.push(summarizeHostForOutput(hostName, parsed, prevHostState.history));
      rawSnapshots[hostName] = parsed;
      probedHosts.add(hostName);

      const point = buildHistoryPoint(parsed, prevHostState.lastRun);
      nextHosts[hostName] = {
        lastSeenAt: parsed.meta.nowUtc,
        hostname: parsed.meta.hostname,
        cpuCores: parsed.meta.cpuCores,
        memTotalBytes: parsed.memory.totalBytes,
        lastRun: point,
        history: upsertDailyHistory(prevHostState.history, point, config.retainHistoryDays),
      };
    } catch (err) {
      const msg = redactSecrets(err?.stderr?.toString?.() || err?.message || String(err)).slice(0, 300);
      allFindings.push({
        fingerprint: makeFingerprint(hostName, "ssh_unreachable", hostName),
        host: hostName,
        kind: "ssh_unreachable",
        key: hostName,
        severity: "high",
        title: `Host ${hostName} unreachable over SSH: ${msg}`,
        metric: 1,
        unit: "error",
        details: { sshTarget: hostCfg.sshTarget, error: msg },
        eventStamp: nowIso,
      });
      hostSummaries.push({ host: hostName, reachable: false, error: msg });
    }
  }

  const { nextIssues, categorized } = diffFindingsWithLedger(allFindings, prevLedger, nowIso, { probedHosts });
  const nextLedger = {
    schemaVersion: LEDGER_SCHEMA_VERSION,
    lastRunAt: nowIso,
    hosts: nextHosts,
    issues: nextIssues,
  };

  let snapshotPath = null;
  if (!opts.dryRun) {
    fs.mkdirSync(stateDir, { recursive: true });
    const runSlug = nowIso.replace(/[:]/g, "-");
    const runDir = path.join(runsDir, runSlug);
    fs.mkdirSync(runDir, { recursive: true });
    snapshotPath = path.join(runDir, "snapshot.json");
    fs.writeFileSync(
      snapshotPath,
      JSON.stringify({ schemaVersion: SCHEMA_VERSION, collectedAt: nowIso, summaries: hostSummaries, findings: categorized, hosts: rawSnapshots }, null, 2),
    );
    fs.writeFileSync(ledgerPath, JSON.stringify(nextLedger, null, 2));
    pruneOldRuns(runsDir, config.retainRuns);
  }

  const output = {
    schemaVersion: SCHEMA_VERSION,
    collectedAt: nowIso,
    dryRun: Boolean(opts.dryRun),
    snapshotPath,
    ledgerPath: opts.dryRun ? null : ledgerPath,
    counts: {
      hosts: hostSummaries.length,
      new: categorized.new.length,
      worsened: categorized.worsened.length,
      ongoing: categorized.ongoing.length,
      suppressed: categorized.suppressed.length,
      resolved: categorized.resolved.length,
    },
    hosts: hostSummaries,
    findings: categorized,
  };
  process.stdout.write(JSON.stringify(output, null, 2) + "\n");
}

function cmdStatus(opts) {
  const workspaceDir = path.resolve(opts.workspace || process.cwd());
  const { ledgerPath } = loadConfig(workspaceDir);
  const ledger = loadLedger(ledgerPath);
  const hosts = {};
  for (const [name, h] of Object.entries(ledger.hosts || {})) {
    const hist = h.history || [];
    const last7 = hist.slice(-7);
    hosts[name] = {
      lastSeenAt: h.lastSeenAt,
      cpuCores: h.cpuCores,
      memTotalGiB: h.memTotalBytes ? Number((h.memTotalBytes / GIB).toFixed(2)) : null,
      historyDays: hist.length,
      cpu7dMedianPct: median(last7.map((x) => x.cpuAvgPct).filter((v) => v != null)),
      latest: h.lastRun
        ? {
            at: h.lastRun.at,
            cpuAvgPct: h.lastRun.cpuAvgPct,
            load15: h.lastRun.load15,
            memAvailPct: h.lastRun.memAvailPct,
            rootDiskUsedPct: h.lastRun.rootDiskUsedPct,
          }
        : null,
    };
  }
  const openIssues = Object.values(ledger.issues || {}).filter((i) => i.status === "open" || i.status === "suppressed");
  process.stdout.write(JSON.stringify({ lastRunAt: ledger.lastRunAt, hosts, activeIssues: openIssues }, null, 2) + "\n");
}

function cmdAck(opts, remove) {
  const workspaceDir = path.resolve(opts.workspace || process.cwd());
  const { stateDir, ledgerPath } = loadConfig(workspaceDir);
  if (!opts.fingerprint) throw new Error("--fingerprint is required");
  const ledger = loadLedger(ledgerPath);
  const existing = ledger.issues[opts.fingerprint] || {
    fingerprint: opts.fingerprint,
    host: opts.host || "unknown",
    kind: "manual",
    key: opts.fingerprint,
    title: opts.note || "Acknowledged alert",
    severity: "medium",
    status: "open",
    firstSeen: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
    lastSeen: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
    lastMetric: 0,
    occurrences: 1,
  };
  if (remove) {
    existing.ackUntil = null;
    existing.ackNote = null;
    existing.ackBaselineMetric = null;
    existing.status = "open";
  } else {
    const days = Number(opts.suppressDays || 14);
    existing.ackUntil = new Date(Date.now() + days * 86400 * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
    existing.ackNote = opts.note || "Acknowledged by operator";
    existing.ackBaselineMetric = existing.lastMetric || 0;
    existing.status = "suppressed";
  }
  ledger.issues[opts.fingerprint] = existing;
  fs.mkdirSync(stateDir, { recursive: true });
  fs.writeFileSync(ledgerPath, JSON.stringify(ledger, null, 2));
  process.stdout.write(JSON.stringify({ ok: true, issue: existing }, null, 2) + "\n");
}

function parseArgs(argv) {
  const cmd = argv[0] || "help";
  const opts = {};
  for (let i = 1; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--workspace") opts.workspace = argv[++i];
    else if (a === "--host") opts.host = argv[++i];
    else if (a === "--hours") opts.hours = Number(argv[++i]);
    else if (a === "--sample-seconds") opts.sampleSeconds = Number(argv[++i]);
    else if (a === "--fingerprint") opts.fingerprint = argv[++i];
    else if (a === "--suppress-days") opts.suppressDays = Number(argv[++i]);
    else if (a === "--note") opts.note = argv[++i];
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
        "  collect   Run read-only SSH performance patrol, compare 30d trend ledger, diff alerts",
        "  status    Show saved host 7d baselines and active/suppressed alerts",
        "  ack       Suppress a known benign alert fingerprint for N days",
        "  unack     Clear suppression on an alert fingerprint",
        "",
        "Options:",
        "  --workspace <dir>       Workspace holding .server-perf-patrol/ (default: cwd)",
        "  --host <sshTarget>      Run against a single SSH alias (or 'local')",
        "  --hours <n>             Lookback window in hours (default: 24)",
        "  --sample-seconds <n>    Live CPU/cgroup sampling duration in seconds (default: 5)",
        "  --dry-run               Collect without writing snapshot or ledger.json",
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
