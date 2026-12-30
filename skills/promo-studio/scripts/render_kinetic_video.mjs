#!/usr/bin/env node
/**
 * Studio Kinetic Motion-Graphics Video Engine for promo-studio.
 *
 * Uses Node.js stdlib + system Chrome Headless (CDP) + ffmpeg/ffprobe ONLY (zero npm, zero Remotion).
 * Turns declarative viral storyboards into agency-grade short-form videos modeled on proven
 * 100K-1.6M+ view social hits (SeatGeek editorial color-block typography + inline live video portals,
 * Screen Studio animated UI cursor zoom dives, glassmorphic live wipe reveals, animated hand-drawn
 * SVG arrows & callout circles, Apple-Wallet ticket POV flips, and true TikTok rounded speech-bubbles
 * with native Apple Color Emoji — zero jagged ASS boxes and zero tofu squares).
 *
 * Usage:
 *   node scripts/render_kinetic_video.mjs --spec kinetic.json --out final-9x16.mp4 [--audio mix.wav]
 */

import { spawn, execFileSync } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, isAbsolute, join, resolve } from "node:path";
import { setTimeout as pause } from "node:timers/promises";

const DEFAULT_CHROME_CANDIDATES = [
  process.env.PROMO_CHROME_BIN,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
].filter(Boolean);

const IMAGE_EXTS = new Set([".jpg", ".jpeg", ".png", ".webp"]);
const ALL_CAPS_SLOP_RE = /\b[A-Z]{2,}(?:\s+[A-Z]{2,}){2,}\b/;

class CliError extends Error {
  constructor(msg, code = 2, payload = null) {
    super(msg);
    this.code = code;
    this.payload = payload;
  }
}

function printFailAndExit(err) {
  if (err instanceof CliError) {
    const body = err.payload || { ok: false, error: err.message };
    console.error(JSON.stringify(body, null, 2));
    process.exit(err.code);
  }
  console.error(JSON.stringify({ ok: false, error: String(err?.stack || err) }));
  process.exit(2);
}

function parseArgs(argv) {
  const args = { crf: 20, maxrate: "12M", quality: 94 };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k === "--spec") args.spec = argv[++i];
    else if (k === "--out") args.out = argv[++i];
    else if (k === "--audio") args.audio = argv[++i];
    else if (k === "--crf") args.crf = Number(argv[++i]);
    else if (k === "--maxrate") args.maxrate = argv[++i];
    else if (k === "--quality") args.quality = Number(argv[++i]);
    else if (k === "--chrome-bin") args.chromeBin = argv[++i];
    else if (k === "-h" || k === "--help") {
      console.log("Usage: node render_kinetic_video.mjs --spec kinetic.json --out out.mp4 [--audio mix.wav] [--crf 20]");
      process.exit(0);
    } else {
      throw new CliError(`Unknown argument: ${k}`);
    }
  }
  if (!args.spec) throw new CliError("--spec is required");
  if (!args.out) throw new CliError("--out is required");
  if (!Number.isFinite(args.crf) || args.crf < 0 || args.crf > 51) {
    throw new CliError(`--crf must be a finite number in [0, 51], got ${args.crf}`);
  }
  if (!Number.isFinite(args.quality) || args.quality < 1 || args.quality > 100) {
    throw new CliError(`--quality must be a finite number in [1, 100], got ${args.quality}`);
  }
  return args;
}

function findChrome(customBin) {
  const list = customBin ? [customBin, ...DEFAULT_CHROME_CANDIDATES] : DEFAULT_CHROME_CANDIDATES;
  for (const p of list) {
    if (p && existsSync(p)) return p;
  }
  throw new CliError("No Chrome/Chromium binary found. Pass --chrome-bin or set PROMO_CHROME_BIN.");
}

function requireBin(name) {
  try {
    return execFileSync("which", [name], { encoding: "utf8" }).trim();
  } catch {
    throw new CliError(`Required binary '${name}' not found on PATH`);
  }
}

function validateAntiSlop(spec) {
  const errors = [];
  const allowSlop = Boolean(spec.allow_slop);
  const isViralShort = String(spec.profile || "viral-short").trim().toLowerCase() === "viral-short";
  const scenes = Array.isArray(spec.scenes) ? spec.scenes : [];
  if (!scenes.length) {
    errors.push("kinetic.json requires a non-empty 'scenes' array");
    return errors;
  }

  const OVERLAY_TEXT_FIELDS = [
    "bubble",
    "after_bubble",
    "sub_tag",
    "badge",
    "before_badge",
    "after_badge",
    "top_badge",
    "bottom_badge",
    "click_badge",
  ];

  for (let i = 0; i < scenes.length; i++) {
    const sc = scenes[i];
    if (!sc || typeof sc !== "object") {
      errors.push(`scenes[${i}] must be an object`);
      continue;
    }
    const dur = Number(sc.duration_sec);
    if (!Number.isFinite(dur) || dur <= 0) {
      errors.push(`scenes[${i}] must have positive finite duration_sec`);
    }
    if (allowSlop) continue;
    if (isViralShort && Number.isFinite(dur) && dur > 4.6 && !sc.continuous_interaction) {
      errors.push(
        `scenes[${i}] lasts ${dur.toFixed(2)}s (> 4.6s on viral-short; split into punchier beats or set continuous_interaction=true)`
      );
    }
    if (isViralShort && String(sc.role || "").toLowerCase() === "outro_billboard" && Number.isFinite(dur) && dur > 1.2) {
      errors.push(`scenes[${i}] outro_billboard lasts ${dur.toFixed(2)}s (> 1.2s kills viral loop completion)`);
    }

    // 1. Ban 3+ word ALL-CAPS corporate headers across real scene overlay fields
    for (const field of OVERLAY_TEXT_FIELDS) {
      const val = sc[field];
      const txt = typeof val === "string" ? val : val && typeof val === "object" ? val.text : null;
      if (txt && ALL_CAPS_SLOP_RE.test(String(txt))) {
        errors.push(`scenes[${i}].${field} uses ALL-CAPS corporate header ('${txt}'); use natural sentence-case native copy`);
      }
    }

    // 2. Enforce max 2 concurrent overlay text zones on non-poster scenes (prevents chyron clutter)
    const stype = String(sc.type || "callout_zoom").toLowerCase();
    if (!spec.allow_multi_layer && stype !== "editorial_poster" && stype !== "split_verdict") {
      const activeZones = [];
      if (sc.bubble) activeZones.push("bubble");
      if (sc.badge || sc.before_badge || sc.after_badge) activeZones.push("badge");
      if (sc.click_badge) activeZones.push("click_badge");
      if (sc.brand_chip) activeZones.push("brand_chip");
      if (sc.sub_tag) activeZones.push("sub_tag");
      if (activeZones.length > 2) {
        errors.push(
          `scenes[${i}] stacks ${activeZones.length} simultaneous overlay text zones (${activeZones.join(", ")}) > max 2`
        );
      }
    }
  }
  return errors;
}

function resolvePath(baseDir, raw) {
  if (!raw) return null;
  return isAbsolute(raw) ? resolve(raw) : resolve(baseDir, raw);
}

/** Collect every media source ({frames_dir | video | image}) referenced inside scenes and register it. */
function indexMediaSources(spec, baseDir, tmpDir, ffmpegBin, fps) {
  const sources = new Map();
  let seq = 0;

  function registerSource(src) {
    if (!src || typeof src !== "object") return null;
    const rawStart = src.start_frame == null ? null : Number(src.start_frame);
    const rawEnd = src.end_frame == null ? null : Number(src.end_frame);
    if (rawStart !== null && (!Number.isFinite(rawStart) || rawStart < 0)) {
      throw new CliError(`Invalid start_frame: ${src.start_frame}`);
    }
    if (rawEnd !== null && (!Number.isFinite(rawEnd) || rawEnd < 0)) {
      throw new CliError(`Invalid end_frame: ${src.end_frame}`);
    }

    const keyObj = {
      frames_dir: src.frames_dir ? resolvePath(baseDir, src.frames_dir) : null,
      video: src.video ? resolvePath(baseDir, src.video) : null,
      image: src.image ? resolvePath(baseDir, src.image) : null,
      start_frame: rawStart,
      end_frame: rawEnd,
    };
    const cacheKey = JSON.stringify(keyObj);
    if (sources.has(cacheKey)) {
      const existing = sources.get(cacheKey);
      return {
        ...src,
        _assetId: existing.id,
        _count: existing.files.length,
        _isImage: existing.isImage,
      };
    }

    const id = `s${seq++}`;
    if (keyObj.image) {
      if (!existsSync(keyObj.image)) throw new CliError(`Image asset not found: ${keyObj.image}`);
      sources.set(cacheKey, { id, dir: null, singleFile: keyObj.image, files: ["img"], isImage: true });
      return { ...src, _assetId: id, _count: 1, _isImage: true };
    }

    let dir = keyObj.frames_dir;
    if (keyObj.video) {
      if (!existsSync(keyObj.video)) throw new CliError(`Video asset not found: ${keyObj.video}`);
      dir = join(tmpDir, `vid-${id}`);
      mkdirSync(dir, { recursive: true });
      execFileSync(
        ffmpegBin,
        ["-y", "-hide_banner", "-loglevel", "error", "-i", keyObj.video, "-vf", `fps=${fps}`, "-q:v", "2", join(dir, "f-%05d.jpg")],
        { stdio: "pipe", cwd: tmpDir, shell: false }
      );
    }
    if (!dir || !existsSync(dir)) {
      throw new CliError(`Media source directory not found: ${dir || "(missing frames_dir/video/image)"}`);
    }
    let files = readdirSync(dir)
      .filter((f) => IMAGE_EXTS.has(extname(f).toLowerCase()))
      .sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
    if (!files.length) throw new CliError(`No image frames found in: ${dir}`);

    const sIdx = Math.max(0, Math.min(files.length - 1, rawStart ?? 0));
    const eIdx = rawEnd !== null ? Math.max(sIdx, Math.min(files.length - 1, rawEnd)) : files.length - 1;
    files = files.slice(sIdx, eIdx + 1);
    if (!files.length) throw new CliError(`Empty frame slice [${sIdx}..${eIdx}] for ${dir}`);
    sources.set(cacheKey, { id, dir, singleFile: null, files, isImage: false });
    return { ...src, _assetId: id, _count: files.length, _isImage: false };
  }

  const hydratedScenes = spec.scenes.map((sc) => {
    const out = { ...sc };
    for (const key of ["media", "before", "after", "top", "bottom", "ui"]) {
      if (out[key] && typeof out[key] === "object") {
        out[key] = registerSource(out[key]);
      }
    }
    return out;
  });

  const assetMap = new Map();
  for (const entry of sources.values()) assetMap.set(entry.id, entry);
  return { hydratedScenes, assetMap };
}

function buildStageHtml(config) {
  const cfgJson = JSON.stringify(config).replace(/</g, "\\u003c");
  return `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: ${config.width}px;
    height: ${config.height}px;
    overflow: hidden;
    background: #0d0f15;
    font-family: "Avenir Next", -apple-system, BlinkMacSystemFont, "Helvetica Neue", "Apple Color Emoji", sans-serif;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }
  #stage {
    position: relative;
    width: ${config.width}px;
    height: ${config.height}px;
    overflow: hidden;
    background: #0d0f15;
  }
  .scene-layer {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    will-change: transform, opacity;
  }
  .display-font {
    font-family: "DIN Condensed", "Avenir Next Condensed", "Impact", "Helvetica Neue", "Apple Color Emoji", sans-serif;
    font-weight: 800;
    letter-spacing: -0.015em;
    line-height: 0.92;
  }
  .ui-font {
    font-family: "Avenir Next", -apple-system, "Helvetica Neue", "Apple Color Emoji", sans-serif;
  }
  .tt-bubble-wrap {
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    gap: 0;
    filter: drop-shadow(0 12px 28px rgba(0, 0, 0, 0.34));
  }
  .tt-bubble-line {
    background: #ffffff;
    color: #111318;
    font-family: "Avenir Next", -apple-system, "Helvetica Neue", "Apple Color Emoji", sans-serif;
    font-weight: 700;
    padding: 12px 28px;
    border-radius: 18px;
    line-height: 1.18;
    white-space: nowrap;
  }
  .tt-bubble-line + .tt-bubble-line {
    margin-top: -6px;
  }
  .tt-bubble-dark .tt-bubble-line {
    background: rgba(15, 18, 26, 0.86);
    color: #ffffff;
    backdrop-filter: blur(16px);
    border: 1.5px solid rgba(255, 255, 255, 0.16);
  }
  .tt-outline {
    color: #ffffff;
    font-family: "Avenir Next", -apple-system, "Helvetica Neue", "Apple Color Emoji", sans-serif;
    font-weight: 800;
    text-align: center;
    line-height: 1.14;
    white-space: nowrap;
    text-shadow:
      0 3px 0 #090b10,
      0 -3px 0 #090b10,
      3px 0 0 #090b10,
      -3px 0 0 #090b10,
      2px 2px 0 #090b10,
      -2px 2px 0 #090b10,
      2px -2px 0 #090b10,
      -2px -2px 0 #090b10,
      0 10px 26px rgba(0, 0, 0, 0.65);
  }
  .glass-pill {
    display: inline-flex;
    align-items: center;
    gap: 12px;
    padding: 14px 26px;
    border-radius: 999px;
    background: rgba(16, 19, 28, 0.78);
    backdrop-filter: blur(22px);
    -webkit-backdrop-filter: blur(22px);
    border: 1.5px solid rgba(255, 255, 255, 0.22);
    color: #ffffff;
    font-weight: 700;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.38);
    white-space: nowrap;
  }
  .glass-pill.bad {
    background: rgba(220, 38, 38, 0.90);
    border-color: rgba(255, 255, 255, 0.28);
  }
  .glass-pill.good {
    background: rgba(22, 163, 74, 0.92);
    border-color: rgba(255, 255, 255, 0.30);
  }
  .glass-pill.light {
    background: rgba(255, 255, 255, 0.94);
    color: #111318;
    border-color: rgba(17, 19, 24, 0.10);
  }
  #grain {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 900;
    opacity: 0.045;
    mix-blend-mode: overlay;
    background-image: radial-gradient(rgba(255,255,255,0.65) 1px, transparent 0),
                      radial-gradient(rgba(0,0,0,0.65) 1px, transparent 0);
    background-size: 6px 6px;
    background-position: 0 0, 3px 3px;
  }
  #flash {
    position: absolute;
    inset: 0;
    background: #ffffff;
    opacity: 0;
    pointer-events: none;
    z-index: 950;
  }
  .grade-concert-hdr {
    filter: contrast(1.13) saturate(1.24) brightness(1.04);
  }
  .grade-crisp-ui {
    filter: contrast(1.05) saturate(1.08) brightness(1.01);
  }
  .grade-vibrant {
    filter: contrast(1.10) saturate(1.18) brightness(1.02);
  }
</style>
</head>
<body>
<div id="stage">
  <div id="sceneA" class="scene-layer"></div>
  <div id="sceneB" class="scene-layer" style="display:none;"></div>
  <div id="grain"></div>
  <div id="flash"></div>
</div>
<script>
const CFG = ${cfgJson};
const W = CFG.width;
const H = CFG.height;
const FPS = CFG.fps;
const DEFAULT_GRADE = CFG.grade || "concert-hdr";

const PALETTES = {
  paper:    { bg: "#F5F2EA", fg: "#13151A", accent: "#E11D48", secondary: "#F06A5A", muted: "#5A5D66" },
  coral:    { bg: "#F06A5A", fg: "#14161D", accent: "#FFFFFF", secondary: "#FFF4E6", muted: "#351713" },
  obsidian: { bg: "#13151D", fg: "#FFFFFF", accent: "#FF5A4E", secondary: "#38BDF8", muted: "#9CA3AF" },
  lime:     { bg: "#D4FF3F", fg: "#111318", accent: "#111318", secondary: "#16A34A", muted: "#324008" },
  cobalt:   { bg: "#1D4ED8", fg: "#FFFFFF", accent: "#FDE047", secondary: "#93C5FD", muted: "#DBEAFE" },
};
const ALLOWED_TONES = new Set(["bad", "good", "light", "dark"]);
const ALLOWED_ALIGNS = new Set(["left", "center", "right"]);

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, t) => a + (b - a) * t;
const safeNum = (v, fb) => {
  if (v === null || v === undefined || v === "") return fb;
  const n = Number(v);
  return Number.isFinite(n) ? n : fb;
};
const safeColor = (v, fb) => {
  const s = String(v || "").trim();
  return /^(?:#[0-9a-fA-F]{3,8}|rgba?\([0-9.,\s%]+\))$/.test(s) ? s : fb;
};
const safeTone = (v, fb = "light") => {
  const s = String(v || "").trim().toLowerCase();
  return ALLOWED_TONES.has(s) ? s : fb;
};
const safeAlign = (v, fb = "left") => {
  const s = String(v || "").trim().toLowerCase();
  return ALLOWED_ALIGNS.has(s) ? s : fb;
};

const easeOutCubic = (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 3);
const easeInOutCubic = (u) => {
  u = clamp(u, 0, 1);
  return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
};
const easeOutQuint = (u) => 1 - Math.pow(1 - clamp(u, 0, 1), 5);
function springPop(t, start, dur = 0.22) {
  const u = clamp((t - start) / Math.max(0.001, dur), 0, 1);
  if (u <= 0) return 0;
  if (u >= 1) return 1;
  const c1 = 2.15;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2);
}

function rampProgress(u, mode = "linear") {
  u = clamp(u, 0, 1);
  if (mode === "fast_in_slow_out") return 1 - Math.pow(1 - u, 2.35);
  if (mode === "slow_in_fast_out") return Math.pow(u, 2.15);
  if (mode === "whip_dive") {
    if (u < 0.28) return 0.56 * (u / 0.28);
    const v = (u - 0.28) / 0.72;
    return 0.56 + 0.44 * (1 - Math.pow(1 - v, 2.15));
  }
  if (mode === "snap_hold") return u < 0.32 ? 0.80 * (u / 0.32) : 0.80 + 0.20 * ((u - 0.32) / 0.68);
  return u;
}

// Bounded LRU image cache (prevents unbounded Chromium RGBA memory growth on long renders)
const MAX_IMG_CACHE = 24;
const imgCache = new Map();
function loadImg(url) {
  if (imgCache.has(url)) {
    const val = imgCache.get(url);
    imgCache.delete(url);
    imgCache.set(url, val);
    return val;
  }
  const p = new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("Failed to load " + url));
    img.src = url;
  });
  imgCache.set(url, p);
  while (imgCache.size > MAX_IMG_CACHE) {
    const oldest = imgCache.keys().next().value;
    imgCache.delete(oldest);
  }
  return p;
}

async function getSourceImg(src, progress) {
  if (!src || !src._assetId) return null;
  if (src._isImage || src._count <= 1) {
    return await loadImg(\`/asset/\${src._assetId}/0\`);
  }
  const rp = rampProgress(progress, src.speed_ramp || "linear");
  const idx = clamp(Math.round(rp * (src._count - 1)), 0, src._count - 1);
  return await loadImg(\`/asset/\${src._assetId}/\${idx}\`);
}

function drawCover(ctx, img, cw, ch, { zoom = 1.0, focusX = 0.5, focusY = 0.5, offsetX = 0, offsetY = 0 } = {}) {
  if (!img) return;
  const iw = img.naturalWidth || img.width;
  const ih = img.naturalHeight || img.height;
  const scale = Math.max(cw / iw, ch / ih) * zoom;
  const dw = iw * scale;
  const dh = ih * scale;
  const dx = clamp(cw * 0.5 - dw * focusX + offsetX, cw - dw, 0);
  const dy = clamp(ch * 0.5 - dh * focusY + offsetY, ch - dh, 0);
  ctx.drawImage(img, dx, dy, dw, dh);
}

function gradeClass(grade) {
  const g = grade || DEFAULT_GRADE;
  if (g === "concert-hdr") return "grade-concert-hdr";
  if (g === "crisp-ui") return "grade-crisp-ui";
  if (g === "vibrant") return "grade-vibrant";
  return "";
}

function escapeHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderAccentHtml(text, accentText, accentColor) {
  const esc = escapeHtml(text);
  if (!accentText) return esc;
  const escA = escapeHtml(accentText);
  const col = safeColor(accentColor, "#E11D48");
  // Replacer callback prevents $/$$/$& interpretation in prices like "$2,032"
  return esc.replace(escA, () => \`<span style="color:\${col}">\${escA}</span>\`);
}

function renderTikTokBubbleHtml(bubble, t) {
  if (!bubble) return "";
  const cfg = typeof bubble === "string" ? { text: bubble } : bubble;
  const start = safeNum(cfg.start, 0);
  const end = safeNum(cfg.end, 99);
  if (t < start || t > end) return "";
  const sc = springPop(t, start, 0.18);
  const x = safeNum(cfg.x, H > W ? W * 0.48 : W * 0.50);
  const y = safeNum(cfg.y, H > W ? H * 0.22 : H * 0.14);
  const fs = safeNum(cfg.font_size, H > W ? 48 : 42);
  const style = cfg.style || "white_bubble";
  const lines = String(cfg.text || "").split("\\n");

  if (style === "outline") {
    const inner = lines.map((ln) => renderAccentHtml(ln, cfg.accent_text, cfg.accent_color)).join("<br/>");
    return \`<div style="position:absolute;left:\${x}px;top:\${y}px;transform:translate(-50%,-50%) scale(\${sc.toFixed(4)});z-index:60;width:max-content;max-width:\${Math.round(W*0.88)}px;">
      <div class="tt-outline" style="font-size:\${fs}px;">\${inner}</div>
    </div>\`;
  }
  const darkCls = style === "dark_bubble" ? "tt-bubble-dark" : "";
  const rows = lines
    .map((ln) => \`<div class="tt-bubble-line" style="font-size:\${fs}px;">\${renderAccentHtml(ln, cfg.accent_text, cfg.accent_color)}</div>\`)
    .join("");
  return \`<div style="position:absolute;left:\${x}px;top:\${y}px;transform:translate(-50%,-50%) scale(\${sc.toFixed(4)});z-index:60;">
    <div class="tt-bubble-wrap \${darkCls}">\${rows}</div>
  </div>\`;
}

/** Hand-drawn SVG arrows using pathLength="1" so every resolution draws cleanly as one solid stroke. */
function renderEditorialArrowsSvg(kind, t, color) {
  if (!kind) return "";
  const col = safeColor(color, "#FFFFFF");
  const p1 = easeOutCubic((t - 0.14) / 0.34);
  const p2 = easeOutCubic((t - 0.24) / 0.34);
  if (kind === "spin") {
    const head1 = p1 > 0.72 ? clamp((p1 - 0.72) / 0.28, 0, 1) : 0;
    const head2 = p2 > 0.72 ? clamp((p2 - 0.72) / 0.28, 0, 1) : 0;
    return \`<svg viewBox="0 0 \${W} \${H}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:45;">
      <g fill="none" stroke="\${col}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
        <path pathLength="1" d="M \${W*0.72} \${H*0.23} Q \${W*0.89} \${H*0.25} \${W*0.88} \${H*0.36}" stroke-dasharray="1" stroke-dashoffset="\${(1-p1).toFixed(4)}" />
        <path d="M \${W*0.835} \${H*0.335} L \${W*0.882} \${H*0.368} L \${W*0.922} \${H*0.328}" opacity="\${head1.toFixed(2)}" />
        <path pathLength="1" d="M \${W*0.28} \${H*0.77} Q \${W*0.11} \${H*0.75} \${W*0.12} \${H*0.64}" stroke-dasharray="1" stroke-dashoffset="\${(1-p2).toFixed(4)}" />
        <path d="M \${W*0.165} \${H*0.665} L \${W*0.118} \${H*0.632} L \${W*0.078} \${H*0.672}" opacity="\${head2.toFixed(2)}" />
      </g>
    </svg>\`;
  }
  if (kind === "point_down") {
    const head = p1 > 0.7 ? clamp((p1 - 0.7) / 0.3, 0, 1) : 0;
    return \`<svg viewBox="0 0 \${W} \${H}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:45;">
      <g fill="none" stroke="\${col}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round">
        <path pathLength="1" d="M \${W*0.80} \${H*0.27} Q \${W*0.85} \${H*0.34} \${W*0.76} \${H*0.39}" stroke-dasharray="1" stroke-dashoffset="\${(1-p1).toFixed(4)}" />
        <path d="M \${W*0.755} \${H*0.352} L \${W*0.755} \${H*0.394} L \${W*0.798} \${H*0.388}" opacity="\${head.toFixed(2)}" />
      </g>
    </svg>\`;
  }
  if (kind === "point_right") {
    const head = p1 > 0.7 ? clamp((p1 - 0.7) / 0.3, 0, 1) : 0;
    return \`<svg viewBox="0 0 \${W} \${H}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:45;">
      <g fill="none" stroke="\${col}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round">
        <path pathLength="1" d="M \${W*0.14} \${H*0.77} Q \${W*0.28} \${H*0.75} \${W*0.41} \${H*0.76}" stroke-dasharray="1" stroke-dashoffset="\${(1-p1).toFixed(4)}" />
        <path d="M \${W*0.37} \${H*0.735} L \${W*0.415} \${H*0.76} L \${W*0.37} \${H*0.785}" opacity="\${head.toFixed(2)}" />
      </g>
    </svg>\`;
  }
  return "";
}

/** 1. EDITORIAL POSTER (SeatGeek 1.64M-view high-contrast kinetic poster + live rounded video portal) */
async function renderEditorialPoster(container, sc, t, dur) {
  const basePal = PALETTES[sc.palette || "paper"] || PALETTES.paper;
  const pal = {
    bg: safeColor(sc.colors?.bg, basePal.bg),
    fg: safeColor(sc.colors?.fg, basePal.fg),
    accent: safeColor(sc.colors?.accent, basePal.accent),
  };
  const u = clamp(t / Math.max(0.001, dur), 0, 1);
  const topDelay = safeNum(sc.top_delay, 0.02);
  const botDelay = safeNum(sc.bottom_delay, 0.16);
  const portalDelay = safeNum(sc.portal_delay, 0.08);

  const sTop = springPop(t, topDelay, 0.20);
  const sBot = springPop(t, botDelay, 0.22);
  const sPortal = springPop(t, portalDelay, 0.24);
  const tilt = lerp(safeNum(sc.portal_tilt_start, -2.6), safeNum(sc.portal_tilt_end, 0.8), easeOutCubic(u));

  let shakeX = 0, shakeY = 0;
  let stampHtml = "";
  if (sc.stamp) {
    const stAt = safeNum(sc.stamp.at_sec, 0.52);
    if (t >= stAt) {
      const dt = t - stAt;
      const slamScale = dt < 0.09 ? lerp(2.6, 0.94, easeOutCubic(dt / 0.09)) : lerp(0.94, 1.0, clamp((dt - 0.09) / 0.08, 0, 1));
      const ang = safeNum(sc.stamp.angle, -9);
      if (dt < 0.16) {
        const mag = (1 - dt / 0.16) * 14;
        shakeX = Math.sin(dt * 95) * mag;
        shakeY = Math.cos(dt * 110) * mag * 0.7;
      }
      const stBg = safeColor(sc.stamp.bg, "#E11D48");
      const stFg = safeColor(sc.stamp.fg, "#FFFFFF");
      const stX = safeNum(sc.stamp.x, W * 0.68);
      const stY = safeNum(sc.stamp.y, H * 0.58);
      const stFs = safeNum(sc.stamp.font_size, 88);
      stampHtml = \`<div style="position:absolute;left:\${stX}px;top:\${stY}px;transform:translate(-50%,-50%) rotate(\${ang}deg) scale(\${slamScale.toFixed(3)});z-index:70;">
        <div class="display-font" style="background:\${stBg};color:\${stFg};font-size:\${stFs}px;padding:14px 34px 8px;border-radius:20px;border:5px solid #ffffff;box-shadow:0 22px 48px rgba(0,0,0,0.42);letter-spacing:0.02em;white-space:nowrap;">
          \${escapeHtml(sc.stamp.text)}
        </div>
      </div>\`;
    }
  }

  const isVert = H > W;
  const portalW = Math.round(W * safeNum(sc.portal_w_frac, isVert ? 0.80 : 0.44));
  const portalH = Math.round(H * safeNum(sc.portal_h_frac, isVert ? 0.34 : 0.44));
  const headlineSize = safeNum(sc.headline_size, isVert ? 156 : 132);
  const topAlign = safeAlign(sc.top_align, "left");
  const botAlign = safeAlign(sc.bottom_align, "right");
  const topY = safeNum(sc.top_y, isVert ? 295 : 105);
  const portalY = safeNum(sc.portal_y, isVert ? 935 : 540);
  const botY = safeNum(sc.bottom_y, isVert ? 1315 : 795);

  const ulProg = easeOutCubic((t - topDelay - 0.14) / 0.25);
  const underlineHtml = sc.underline
    ? \`<svg viewBox="0 0 420 28" style="width:320px;height:22px;display:block;margin-top:6px;\${topAlign==='right'?'margin-left:auto;':''}">
         <path pathLength="1" d="M 8 18 Q 210 4 412 16" fill="none" stroke="\${pal.accent}" stroke-width="11" stroke-linecap="round"
               stroke-dasharray="1" stroke-dashoffset="\${(1-ulProg).toFixed(4)}" />
       </svg>\`
    : "";

  const kickerHtml = sc.kicker
    ? \`<div class="ui-font" style="position:absolute;top:\${isVert?185:70}px;left:50%;transform:translateX(-50%) scale(\${springPop(t,0.0,0.18).toFixed(3)});z-index:40;">
         <span style="background:\${pal.fg};color:\${pal.bg};font-size:\${isVert?32:26}px;font-weight:800;padding:10px 26px;border-radius:999px;letter-spacing:0.04em;white-space:nowrap;">
           \${escapeHtml(sc.kicker)}
         </span>
       </div>\`
    : "";

  const subTagHtml = sc.sub_tag
    ? \`<div class="ui-font" style="position:absolute;bottom:\${isVert?275:78}px;left:50%;transform:translateX(-50%) scale(\${springPop(t,botDelay+0.12,0.20).toFixed(3)});z-index:40;">
         <span class="glass-pill \${safeTone(sc.sub_tag_tone, 'light')}" style="font-size:\${isVert?34:28}px;">
           \${escapeHtml(sc.sub_tag)}
         </span>
       </div>\`
    : "";

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:\${pal.bg};transform:translate(\${shakeX.toFixed(1)}px,\${shakeY.toFixed(1)}px);">
      \${kickerHtml}
      <div class="display-font" style="position:absolute;top:\${topY}px;left:\${isVert?74:95}px;right:\${isVert?90:95}px;text-align:\${topAlign};font-size:\${headlineSize}px;color:\${pal.fg};transform:scale(\${sTop.toFixed(4)}) translateY(\${((1-sTop)*36).toFixed(1)}px);transform-origin:\${topAlign} center;z-index:35;">
        \${renderAccentHtml(sc.top_text || "", sc.top_accent, pal.accent)}
        \${underlineHtml}
      </div>

      <div style="position:absolute;left:50%;top:\${portalY}px;width:\${portalW}px;height:\${portalH}px;transform:translate(-50%,-50%) scale(\${sPortal.toFixed(4)}) rotate(\${tilt.toFixed(2)}deg);border-radius:34px;overflow:hidden;box-shadow:0 34px 80px rgba(0,0,0,0.34), 0 0 0 4px rgba(255,255,255,0.22);background:#0c0e14;z-index:30;">
        <canvas id="ep-canvas" width="\${portalW}" height="\${portalH}" class="\${gradeClass(sc.grade)}" style="width:100%;height:100%;display:block;"></canvas>
        \${sc.portal_badge ? \`<div style="position:absolute;bottom:20px;right:20px;background:rgba(255,255,255,0.95);color:#111318;font-weight:800;font-size:28px;padding:10px 22px;border-radius:999px;box-shadow:0 8px 24px rgba(0,0,0,0.28);">\${escapeHtml(sc.portal_badge)}</div>\` : ""}
      </div>

      <div class="display-font" style="position:absolute;top:\${botY}px;left:\${isVert?74:95}px;right:\${isVert?96:95}px;text-align:\${botAlign};font-size:\${headlineSize}px;color:\${pal.fg};transform:scale(\${sBot.toFixed(4)}) translateY(\${((1-sBot)*42).toFixed(1)}px);transform-origin:\${botAlign} center;z-index:35;">
        \${renderAccentHtml(sc.bottom_text || "", sc.bottom_accent, pal.accent)}
      </div>

      \${renderEditorialArrowsSvg(sc.arrows, t, sc.arrow_color || pal.accent)}
      \${stampHtml}
      \${subTagHtml}
    </div>
  \`;

  if (sc.media) {
    const img = await getSourceImg(sc.media, u);
    const cv = container.querySelector("#ep-canvas");
    const ctx = cv.getContext("2d");
    const z = lerp(safeNum(sc.media.zoom_start, 1.02), safeNum(sc.media.zoom_end, 1.16), easeOutCubic(u));
    drawCover(ctx, img, portalW, portalH, {
      zoom: z,
      focusX: safeNum(sc.media.focus_x, 0.5),
      focusY: safeNum(sc.media.focus_y, 0.52),
    });
  }
}

/** 2. UI CURSOR DIVE (Screen Studio + Live Seat Map Tap -> Elastic Zoom into Clicked Target) */
async function renderUiCursorDive(container, sc, t, dur) {
  const basePal = PALETTES[sc.palette || "obsidian"] || PALETTES.obsidian;
  const bgCol = safeColor(sc.colors?.bg, basePal.bg);
  const clickAt = safeNum(sc.click_at_sec, Math.min(dur * 0.48, 1.0));
  const zoomStartAt = safeNum(sc.zoom_at_sec, clickAt + 0.14);
  const zoomDur = Math.max(0.25, dur - zoomStartAt);

  const moveU = easeInOutCubic(t / Math.max(0.18, clickAt));
  const sx = safeNum(sc.cursor_start_x, 0.25);
  const sy = safeNum(sc.cursor_start_y, 0.72);
  const cx = safeNum(sc.click_x, 0.62);
  const cy = safeNum(sc.click_y, 0.36);
  const curX = lerp(sx, cx, moveU);
  const curY = lerp(sy, cy, moveU) - Math.sin(Math.PI * moveU) * 0.04;

  const clickDt = t - clickAt;
  const cursorScale = clickDt >= 0 && clickDt < 0.16 ? 1 - 0.22 * Math.sin((clickDt / 0.16) * Math.PI) : 1.0;

  const zu = t > zoomStartAt ? easeInOutCubic((t - zoomStartAt) / zoomDur) : 0;
  const curScale = lerp(safeNum(sc.base_scale, 1.06), safeNum(sc.zoom_end, 2.45), zu);

  const ripU = clickDt >= 0 ? clamp(clickDt / 0.45, 0, 1) : -1;
  const ripScale = ripU >= 0 ? lerp(0.3, 2.5, easeOutCubic(ripU)) : 0;
  const ripOp = ripU >= 0 ? (1 - ripU) * 0.85 : 0;

  let popCardHtml = "";
  if (sc.click_badge && clickDt >= 0.04) {
    const bsc = springPop(t, clickAt + 0.04, 0.20);
    popCardHtml = \`<div style="position:absolute;left:\${(cx*100).toFixed(1)}%;top:\${((cy-0.08)*100).toFixed(1)}%;transform:translate(-50%,-100%) scale(\${bsc.toFixed(3)});z-index:50;">
      <div class="glass-pill \${safeTone(sc.click_badge_tone, 'good')}" style="font-size:34px;padding:12px 24px;">
        \${escapeHtml(sc.click_badge)}
      </div>
    </div>\`;
  }

  const cardW = Math.round(W * safeNum(sc.frame_w_frac, 0.88));
  const cardH = Math.round(H * safeNum(sc.frame_h_frac, 0.72));
  const ox = (cx * 100).toFixed(2);
  const oy = (cy * 100).toFixed(2);

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 30%, #242b3d 0%, \${bgCol} 78%);">
      <div style="position:absolute;left:50%;top:53%;width:\${cardW}px;height:\${cardH}px;transform:translate(-50%,-50%) scale(\${curScale.toFixed(4)});transform-origin:\${ox}% \${oy}%;border-radius:36px;overflow:hidden;box-shadow:0 40px 100px rgba(0,0,0,0.58), 0 0 0 3px rgba(255,255,255,0.16);background:#ffffff;">
        <canvas id="ui-canvas" width="\${cardW}" height="\${cardH}" class="\${gradeClass(sc.grade || 'crisp-ui')}" style="width:100%;height:100%;display:block;"></canvas>
        \${ripOp > 0.01 ? \`<div style="position:absolute;left:\${(cx*100).toFixed(2)}%;top:\${(cy*100).toFixed(2)}%;width:96px;height:96px;border-radius:50%;border:6px solid #22c55e;background:rgba(34,197,94,0.20);transform:translate(-50%,-50%) scale(\${ripScale.toFixed(3)});opacity:\${ripOp.toFixed(3)};pointer-events:none;"></div>\` : ""}
        \${popCardHtml}
        <svg viewBox="0 0 48 56" style="position:absolute;left:\${(curX*100).toFixed(2)}%;top:\${(curY*100).toFixed(2)}%;width:64px;height:74px;transform:translate(-6px,-6px) scale(\${cursorScale.toFixed(3)});filter:drop-shadow(0 8px 16px rgba(0,0,0,0.45));z-index:65;pointer-events:none;">
          <path d="M6 4 L6 44 L17 34 L25 50 L32 46 L24 31 L39 30 Z" fill="#111318" stroke="#ffffff" stroke-width="3.6" stroke-linejoin="round" />
        </svg>
      </div>
      \${renderTikTokBubbleHtml(sc.bubble, t)}
    </div>
  \`;

  const img = await getSourceImg(sc.ui || sc.media, clamp(t / Math.max(0.001, dur), 0, 1));
  const cv = container.querySelector("#ui-canvas");
  const ctx = cv.getContext("2d");
  drawCover(ctx, img, cardW, cardH, {
    zoom: safeNum((sc.ui || sc.media)?.zoom, 1.0),
    focusX: safeNum((sc.ui || sc.media)?.focus_x, 0.5),
    focusY: safeNum((sc.ui || sc.media)?.focus_y, 0.36),
  });
}

/** 3. LIVE GLASSMORPHIC WIPE REVEAL (Glowing handle bar + live glass pills) */
async function renderLiveWipe(container, sc, t, dur) {
  const u = clamp(t / Math.max(0.001, dur), 0, 1);
  const holdIn = safeNum(sc.hold_in_sec, 0.25);
  const sweepDur = Math.max(0.001, safeNum(sc.sweep_dur_sec, Math.max(0.6, dur * 0.48)));
  const sweepU = easeInOutCubic((t - holdIn) / sweepDur);
  const splitX = Math.round(W * sweepU);

  const leftTag = sc.before_badge;
  const rightTag = sc.after_badge;
  const showAfter = sweepU > 0.45;
  const activeBadge = showAfter ? rightTag : leftTag;
  const badgeTone = showAfter ? "good" : "bad";
  const badgeScale = showAfter ? springPop(t, holdIn + sweepDur * 0.45, 0.18) : springPop(t, 0.04, 0.18);

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:#090b10;">
      <canvas id="wipe-cv" width="\${W}" height="\${H}" class="\${gradeClass(sc.grade)}" style="width:100%;height:100%;display:block;"></canvas>
      \${sweepU > 0.005 && sweepU < 0.995 ? \`
        <div style="position:absolute;top:0;bottom:0;left:\${splitX - 4}px;width:8px;background:#ffffff;box-shadow:0 0 28px rgba(255,255,255,0.95), 0 0 60px rgba(56,189,248,0.55);z-index:40;"></div>
        <div style="position:absolute;left:\${splitX}px;top:52%;transform:translate(-50%,-50%);width:76px;height:76px;border-radius:50%;background:rgba(255,255,255,0.96);color:#111318;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:32px;box-shadow:0 12px 32px rgba(0,0,0,0.45);z-index:45;letter-spacing:-2px;">
          ◀▶
        </div>
      \` : ""}
      \${activeBadge ? \`
        <div style="position:absolute;left:\${H>W?W*0.47:W*0.50}px;top:\${H>W?360:130}px;transform:translate(-50%,-50%) scale(\${badgeScale.toFixed(3)});z-index:55;">
          <div class="glass-pill \${badgeTone}" style="font-size:\${H>W?42:38}px;">
            \${escapeHtml(activeBadge)}
          </div>
        </div>
      \` : ""}
      \${renderTikTokBubbleHtml(sc.bubble, t)}
    </div>
  \`;

  const [imgBefore, imgAfter] = await Promise.all([getSourceImg(sc.before, u), getSourceImg(sc.after, u)]);
  const cv = container.querySelector("#wipe-cv");
  const ctx = cv.getContext("2d");
  drawCover(ctx, imgBefore, W, H, {
    zoom: lerp(1.0, 1.06, u),
    focusX: safeNum(sc.before?.focus_x, 0.5),
    focusY: safeNum(sc.before?.focus_y, 0.5),
  });
  if (splitX > 0 && imgAfter) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, 0, splitX, H);
    ctx.clip();
    drawCover(ctx, imgAfter, W, H, {
      zoom: lerp(1.02, 1.10, u),
      focusX: safeNum(sc.after?.focus_x, 0.5),
      focusY: safeNum(sc.after?.focus_y, 0.5),
    });
    ctx.restore();
  }
}

/** 4. CALLOUT ZOOM (Full-bleed punchy 3D/product shot + animated hand-drawn red SVG callout circle/arrow + TikTok bubble) */
async function renderCalloutZoom(container, sc, t, dur) {
  const u = clamp(t / Math.max(0.001, dur), 0, 1);
  const imp = safeNum(sc.impact_punch, 0.8);
  const punchZoom = imp > 0 && t < 0.24 ? 0.14 * imp * Math.exp(-t * 14) : 0;
  const shakeX = imp > 0 && t < 0.20 ? Math.sin(t * 95) * (1 - t / 0.20) * 14 * imp : 0;
  const shakeY = imp > 0 && t < 0.20 ? Math.cos(t * 115) * (1 - t / 0.20) * 10 * imp : 0;
  const z = lerp(safeNum(sc.zoom_start, 1.0), safeNum(sc.zoom_end, 1.18), easeOutCubic(u)) + punchZoom;

  let calloutSvg = "";
  if (sc.callout) {
    const c = sc.callout;
    const at = safeNum(c.at_sec, 0.22);
    const pCirc = easeOutCubic((t - at) / 0.34);
    const pArr = easeOutCubic((t - at - 0.18) / 0.26);
    const cx = safeNum(c.cx, 0.5) * W;
    const cy = safeNum(c.cy, 0.5) * H;
    const rx = safeNum(c.rx, 0.16) * W;
    const ry = safeNum(c.ry, 0.12) * H;
    const col = safeColor(c.color, "#FF3B30");
    let arrPath = "";
    if (Array.isArray(c.arrow_from) && c.arrow_from.length >= 2) {
      const ax = safeNum(c.arrow_from[0], 0.5) * W;
      const ay = safeNum(c.arrow_from[1], 0.3) * H;
      const mx = (ax + cx) * 0.5 + safeNum(c.arrow_curve_x, 45);
      const my = (ay + cy) * 0.5 - 35;
      const tx = cx + (ax > cx ? rx * 0.85 : -rx * 0.85);
      const ty = cy + (ay > cy ? ry * 0.55 : -ry * 0.55);
      arrPath = \`
        <path pathLength="1" d="M \${ax.toFixed(0)} \${ay.toFixed(0)} Q \${mx.toFixed(0)} \${my.toFixed(0)} \${tx.toFixed(0)} \${ty.toFixed(0)}"
              stroke-dasharray="1" stroke-dashoffset="\${(1-pArr).toFixed(4)}" />
        <circle cx="\${tx.toFixed(0)}" cy="\${ty.toFixed(0)}" r="10" fill="\${col}" opacity="\${pArr>0.85?1:0}" />
      \`;
    }
    calloutSvg = \`<svg viewBox="0 0 \${W} \${H}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:48;filter:drop-shadow(0 6px 18px rgba(0,0,0,0.55));">
      <g fill="none" stroke="\${col}" stroke-width="11" stroke-linecap="round">
        <ellipse pathLength="1" cx="\${cx.toFixed(0)}" cy="\${cy.toFixed(0)}" rx="\${rx.toFixed(0)}" ry="\${ry.toFixed(0)}"
                 transform="rotate(-8 \${cx.toFixed(0)} \${cy.toFixed(0)})"
                 stroke-dasharray="1" stroke-dashoffset="\${(1-pCirc).toFixed(4)}" />
        \${arrPath}
      </g>
    </svg>\`;
  }

  let badgeHtml = "";
  if (sc.badge) {
    const bsc = springPop(t, safeNum(sc.badge_at_sec, 0.08), 0.18);
    const badgeY = safeNum(sc.badge_y, H > W ? 360 : 130);
    badgeHtml = \`<div style="position:absolute;left:\${H>W?W*0.47:W*0.50}px;top:\${badgeY}px;transform:translate(-50%,-50%) scale(\${bsc.toFixed(3)});z-index:55;">
      <div class="glass-pill \${safeTone(sc.badge_tone, 'bad')}" style="font-size:\${H>W?42:38}px;">
        \${escapeHtml(sc.badge)}
      </div>
    </div>\`;
  }

  let brandChipHtml = "";
  if (sc.brand_chip) {
    const bsc = springPop(t, safeNum(sc.brand_chip_at, 0.25), 0.20);
    brandChipHtml = \`<div style="position:absolute;left:50%;bottom:\${H>W?280:66}px;transform:translateX(-50%) scale(\${bsc.toFixed(3)});z-index:62;">
      <div class="glass-pill light" style="font-size:34px;padding:12px 28px;">
        \${escapeHtml(sc.brand_chip)}
      </div>
    </div>\`;
  }

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:#090b10;">
      <canvas id="cz-cv" width="\${W}" height="\${H}" class="\${gradeClass(sc.grade)}" style="width:100%;height:100%;display:block;"></canvas>
      \${calloutSvg}
      \${badgeHtml}
      \${renderTikTokBubbleHtml(sc.bubble, t)}
      \${brandChipHtml}
    </div>
  \`;

  const img = await getSourceImg(sc.media, u);
  const cv = container.querySelector("#cz-cv");
  const ctx = cv.getContext("2d");
  drawCover(ctx, img, W, H, {
    zoom: z,
    focusX: safeNum(sc.media?.focus_x, 0.5),
    focusY: safeNum(sc.media?.focus_y, 0.5),
    offsetX: shakeX,
    offsetY: shakeY,
  });
}

/** 5. SPLIT VERDICT (Top reframes cleanly + Bottom slams in + Floating Glass Price Pills + Debate Pill) */
async function renderSplitVerdict(container, sc, t, dur) {
  const u = clamp(t / Math.max(0.001, dur), 0, 1);
  const slamAt = safeNum(sc.slam_at_sec, 0.30);
  const slamDur = Math.max(0.001, safeNum(sc.slam_dur_sec, 0.16));
  const su = easeOutCubic((t - slamAt) / slamDur);
  const halfH = Math.round(H / 2);
  const botY = Math.round(halfH + halfH * (1 - su));

  const topTagHtml = sc.top_badge
    ? \`<div style="position:absolute;left:56px;top:160px;transform:scale(\${springPop(t,0.06,0.18).toFixed(3)});transform-origin:left center;z-index:55;">
         <div class="glass-pill bad" style="font-size:36px;padding:12px 24px;">\${escapeHtml(sc.top_badge)}</div>
       </div>\`
    : "";
  const botTagHtml = sc.bottom_badge && t >= slamAt + 0.06
    ? \`<div style="position:absolute;left:56px;top:\${halfH + 86}px;transform:scale(\${springPop(t,slamAt+0.06,0.18).toFixed(3)});transform-origin:left center;z-index:55;">
         <div class="glass-pill good" style="font-size:36px;padding:12px 24px;">\${escapeHtml(sc.bottom_badge)}</div>
       </div>\`
    : "";

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:#090b10;">
      <canvas id="sv-cv" width="\${W}" height="\${H}" class="\${gradeClass(sc.grade)}" style="width:100%;height:100%;display:block;"></canvas>
      \${t >= slamAt ? \`<div style="position:absolute;left:0;right:0;top:\${botY - 4}px;height:8px;background:#ffffff;box-shadow:0 0 24px rgba(255,255,255,0.95);z-index:45;"></div>\` : ""}
      \${topTagHtml}
      \${botTagHtml}
      \${renderTikTokBubbleHtml(sc.bubble, t)}
    </div>
  \`;

  const [imgTop, imgBot] = await Promise.all([getSourceImg(sc.top, u), getSourceImg(sc.bottom, u)]);
  const cv = container.querySelector("#sv-cv");
  const ctx = cv.getContext("2d");

  const topCropY = safeNum(sc.top?.crop_y, 0.60);
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, W, botY);
  ctx.clip();
  if (imgTop) {
    const iw = imgTop.naturalWidth || imgTop.width;
    const ih = imgTop.naturalHeight || imgTop.height;
    const z = lerp(1.02, 1.08, u);
    const scale = Math.max(W / iw, H / ih) * z;
    const dw = iw * scale;
    const dh = ih * scale;
    const dx = clamp(W * 0.5 - dw * safeNum(sc.top?.focus_x, 0.5), W - dw, 0);
    const dyStart = clamp(H * 0.5 - dh * 0.5, H - dh, 0);
    const dyTarget = clamp(halfH * 0.5 - dh * topCropY, halfH - dh, 0);
    const dy = lerp(dyStart, dyTarget, su);
    ctx.drawImage(imgTop, dx, dy, dw, dh);
  }
  ctx.restore();

  if (botY < H && imgBot) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, botY, W, H - botY);
    ctx.clip();
    ctx.translate(0, botY);
    drawCover(ctx, imgBot, W, halfH, {
      zoom: lerp(1.04, 1.12, u),
      focusX: safeNum(sc.bottom?.focus_x, 0.5),
      focusY: safeNum(sc.bottom?.crop_y, 0.54),
    });
    ctx.restore();
  }
}

/** 6. TICKET FLIP POV (Apple Wallet Concert Ticket Card -> Snaps away with flash into raw 3D Seat POV) */
async function renderTicketFlipPov(container, sc, t, dur) {
  const u = clamp(t / Math.max(0.001, dur), 0, 1);
  const flipAt = safeNum(sc.flip_at_sec, 1.45);
  const tk = sc.ticket || {};

  let cardOp = 1;
  let cardTransform = "";
  let dimOp = 0.52;
  let bgZoom = lerp(1.0, 1.14, u);
  let shakeX = 0, shakeY = 0;

  if (t < flipAt) {
    const scIn = springPop(t, 0.02, 0.22);
    const floatY = Math.sin(t * 4.5) * 8;
    const rot = -2.2 + Math.sin(t * 2.8) * 1.1;
    cardTransform = \`translate(-50%,-50%) translateY(\${floatY.toFixed(1)}px) rotate(\${rot.toFixed(2)}deg) scale(\${scIn.toFixed(4)})\`;
  } else {
    const dt = t - flipAt;
    const fu = easeOutQuint(dt / 0.26);
    cardOp = clamp(1 - fu * 1.35, 0, 1);
    dimOp = 0.52 * clamp(1 - fu * 1.4, 0, 1);
    cardTransform = \`translate(-50%,-50%) translateY(\${(-fu * 950).toFixed(0)}px) rotate(\${(-2.2 - fu * 18).toFixed(1)}deg) scale(\${(1 + fu * 0.28).toFixed(3)})\`;
    if (dt < 0.22) {
      bgZoom += 0.14 * Math.exp(-dt * 14);
      const mag = (1 - dt / 0.22) * 16;
      shakeX = Math.sin(dt * 95) * mag;
      shakeY = Math.cos(dt * 115) * mag * 0.7;
    }
    if (dt >= 0 && dt < 0.13) {
      const fl = document.getElementById("flash");
      if (fl) fl.style.opacity = String(clamp(Math.pow(1 - dt / 0.13, 1.7) * 0.85, 0, 0.85));
    }
  }

  const cardHtml = cardOp > 0.01 ? \`
    <div style="position:absolute;left:50%;top:53%;width:\${Math.round(W*0.76)}px;transform:\${cardTransform};opacity:\${cardOp.toFixed(3)};z-index:55;">
      <div style="background:linear-gradient(155deg,#181b26 0%,#0f1119 100%);border-radius:34px;border:2px solid rgba(255,255,255,0.16);box-shadow:0 36px 90px rgba(0,0,0,0.68);overflow:hidden;color:#ffffff;">
        <div style="background:linear-gradient(90deg,#e11d48 0%,#f97316 100%);padding:22px 34px;display:flex;justify-content:space-between;align-items:center;">
          <div style="font-size:26px;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;">\${escapeHtml(tk.venue || "LIVE ARENA PASS")}</div>
          <div style="font-size:26px;font-weight:800;background:rgba(0,0,0,0.28);padding:6px 16px;border-radius:999px;">\${escapeHtml(tk.date || "TONIGHT")}</div>
        </div>
        <div style="padding:32px 34px 28px;">
          <div class="display-font" style="font-size:74px;color:#ffffff;letter-spacing:0.01em;margin-bottom:24px;">\${escapeHtml(tk.event || "CONCERT TOUR")}</div>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;border-top:1.5px dashed rgba(255,255,255,0.20);padding-top:24px;">
            <div>
              <div style="font-size:20px;color:#9ca3af;font-weight:700;letter-spacing:0.08em;">SECTION</div>
              <div style="font-size:44px;font-weight:800;margin-top:4px;">\${escapeHtml(tk.section || "FLOOR 7")}</div>
            </div>
            <div>
              <div style="font-size:20px;color:#9ca3af;font-weight:700;letter-spacing:0.08em;">ROW</div>
              <div style="font-size:44px;font-weight:800;margin-top:4px;">\${escapeHtml(tk.row || "18")}</div>
            </div>
            <div>
              <div style="font-size:20px;color:#9ca3af;font-weight:700;letter-spacing:0.08em;">PRICE</div>
              <div style="font-size:44px;font-weight:800;color:#fb7185;margin-top:4px;">\${escapeHtml(tk.price || "$2,032")}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  \` : "";

  const afterBubbleHtml = sc.after_bubble && t >= flipAt + 0.10
    ? renderTikTokBubbleHtml({ ...(typeof sc.after_bubble === "string" ? { text: sc.after_bubble } : sc.after_bubble), start: flipAt + 0.10 }, t)
    : "";

  container.innerHTML = \`
    <div style="position:absolute;inset:0;background:#090b10;">
      <canvas id="tk-cv" width="\${W}" height="\${H}" class="\${gradeClass(sc.grade)}" style="width:100%;height:100%;display:block;"></canvas>
      <div style="position:absolute;inset:0;background:rgba(8,10,16,\${dimOp.toFixed(3)});backdrop-filter:blur(\${(dimOp*16).toFixed(1)}px);pointer-events:none;z-index:20;"></div>
      \${cardHtml}
      \${t < flipAt + 0.08 ? renderTikTokBubbleHtml(sc.bubble, t) : ""}
      \${afterBubbleHtml}
    </div>
  \`;

  const img = await getSourceImg(sc.media, u);
  const cv = container.querySelector("#tk-cv");
  const ctx = cv.getContext("2d");
  drawCover(ctx, img, W, H, {
    zoom: bgZoom,
    focusX: safeNum(sc.media?.focus_x, 0.54),
    focusY: safeNum(sc.media?.focus_y, 0.52),
    offsetX: shakeX,
    offsetY: shakeY,
  });
}

async function renderScene(container, sc, t, dur) {
  const type = String(sc.type || "callout_zoom").toLowerCase();
  if (type === "editorial_poster") return renderEditorialPoster(container, sc, t, dur);
  if (type === "ui_cursor_dive") return renderUiCursorDive(container, sc, t, dur);
  if (type === "live_wipe") return renderLiveWipe(container, sc, t, dur);
  if (type === "split_verdict") return renderSplitVerdict(container, sc, t, dur);
  if (type === "ticket_flip_pov") return renderTicketFlipPov(container, sc, t, dur);
  return renderCalloutZoom(container, sc, t, dur);
}

// Compute exact scene timeline with bounded overlap transitions (whip_left, whip_right, zoom_punch)
const timeline = [];
let cursorT = 0;
for (let i = 0; i < CFG.scenes.length; i++) {
  const sc = CFG.scenes[i];
  const dur = safeNum(sc.duration_sec, 1.5);
  const tr = i > 0 ? (CFG.transitions?.[i - 1] || { type: "hard" }) : null;
  const prevDur = i > 0 ? timeline[i - 1].dur : 0;
  const rawTd = safeNum(tr?.duration_sec, 0.14);
  const overlap = tr && ["whip_left", "whip_right", "zoom_punch"].includes(String(tr.type || "").toLowerCase())
    ? Math.max(0, Math.min(0.18, rawTd, dur * 0.35, prevDur * 0.35))
    : 0;
  const start = Math.max(0, cursorT - overlap);
  const end = start + dur;
  timeline.push({ idx: i, sc, start, end, dur, tr, overlap });
  cursorT = end;
}
window.__TOTAL_DURATION__ = cursorT;

window.renderFrame = async function renderFrame(frameIdx) {
  const t = frameIdx / FPS;
  const elA = document.getElementById("sceneA");
  const elB = document.getElementById("sceneB");
  const flashEl = document.getElementById("flash");
  flashEl.style.opacity = "0";

  // Scan backwards so an incoming overlapping scene takes precedence during [active.start, prev.end)
  let active = timeline[timeline.length - 1];
  for (let i = timeline.length - 1; i >= 0; i--) {
    const item = timeline[i];
    if (t >= item.start && t < item.end) {
      active = item;
      break;
    }
  }
  const prev = active.idx > 0 ? timeline[active.idx - 1] : null;
  const inOverlap = prev && active.overlap > 0 && t < prev.end;

  if (active.tr && String(active.tr.type).toLowerCase() === "flash") {
    const dt = t - active.start;
    const fd = Math.max(0.02, safeNum(active.tr.duration_sec, 0.12));
    if (dt >= 0 && dt < fd) {
      flashEl.style.opacity = String(clamp(Math.pow(1 - dt / fd, 1.8) * 0.88, 0, 0.88));
    }
  }

  if (inOverlap) {
    const tu = easeInOutCubic((t - active.start) / Math.max(0.001, active.overlap));
    const trType = String(active.tr.type).toLowerCase();
    elA.style.display = "block";
    elB.style.display = "block";
    await Promise.all([
      renderScene(elA, prev.sc, clamp(t - prev.start, 0, prev.dur), prev.dur),
      renderScene(elB, active.sc, clamp(t - active.start, 0, active.dur), active.dur),
    ]);
    if (trType === "whip_left") {
      elA.style.transform = \`translateX(\${(-W * tu).toFixed(1)}px)\`;
      elB.style.transform = \`translateX(\${(W * (1 - tu)).toFixed(1)}px)\`;
      elA.style.opacity = "1"; elB.style.opacity = "1";
    } else if (trType === "whip_right") {
      elA.style.transform = \`translateX(\${(W * tu).toFixed(1)}px)\`;
      elB.style.transform = \`translateX(\${(-W * (1 - tu)).toFixed(1)}px)\`;
      elA.style.opacity = "1"; elB.style.opacity = "1";
    } else if (trType === "zoom_punch") {
      elA.style.transform = \`scale(\${(1 + 0.45 * tu).toFixed(4)})\`;
      elA.style.opacity = String((1 - tu).toFixed(3));
      elB.style.transform = \`scale(\${(0.86 + 0.14 * tu).toFixed(4)})\`;
      elB.style.opacity = String(tu.toFixed(3));
    }
  } else {
    elA.style.display = "block";
    elA.style.transform = "none";
    elA.style.opacity = "1";
    elB.style.display = "none";
    elB.style.transform = "none";
    elB.innerHTML = "";
    await renderScene(elA, active.sc, clamp(t - active.start, 0, active.dur), active.dur);
  }
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
};
</script>
</body>
</html>`;
}

class CDP {
  #id = 0;
  #pending = new Map();
  constructor(ws) {
    this.ws = ws;
    ws.addEventListener("message", ({ data }) => {
      const m = JSON.parse(data);
      if (m.id && this.#pending.has(m.id)) {
        const entry = this.#pending.get(m.id);
        this.#pending.delete(m.id);
        clearTimeout(entry.timer);
        if (m.error) entry.reject(new Error(`${entry.method}: ${m.error.message}`));
        else entry.resolve(m.result);
      }
    });
  }
  send(method, params = {}, timeoutMs = 30000) {
    const id = ++this.#id;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.#pending.delete(id);
        reject(new Error(`CDP timeout: ${method}`));
      }, timeoutMs);
      this.#pending.set(id, { resolve, reject, timer, method });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
}

async function main() {
  const args = parseArgs(process.argv);
  const chromeBin = findChrome(args.chromeBin);
  const ffmpegBin = requireBin("ffmpeg");
  const ffprobeBin = requireBin("ffprobe");

  const specPath = resolve(args.spec);
  if (!existsSync(specPath)) throw new CliError(`Spec not found: ${specPath}`);
  const spec = JSON.parse(readFileSync(specPath, "utf8"));
  const baseDir = resolve(specPath, "..");

  const slopErrors = validateAntiSlop(spec);
  if (slopErrors.length) {
    throw new CliError("Anti-slop validation failed", 1, { ok: false, anti_slop_errors: slopErrors });
  }

  const width = Number(spec.width ?? 1080);
  const height = Number(spec.height ?? 1920);
  const fps = Number(spec.fps ?? 30);
  if (!Number.isInteger(width) || width <= 0 || width % 2 !== 0) {
    throw new CliError(`width must be a positive even integer (yuv420p), got ${spec.width}`);
  }
  if (!Number.isInteger(height) || height <= 0 || height % 2 !== 0) {
    throw new CliError(`height must be a positive even integer (yuv420p), got ${spec.height}`);
  }
  if (!Number.isFinite(fps) || fps <= 0 || fps > 120) {
    throw new CliError(`fps must be a positive number <= 120, got ${spec.fps}`);
  }

  const outPath = resolve(args.out);
  await mkdir(resolve(outPath, ".."), { recursive: true });

  const tmpDir = await mkdtemp(join(tmpdir(), "promo-kinetic-"));
  let server = null;
  let chrome = null;
  let ws = null;
  let ff = null;

  try {
    const { hydratedScenes, assetMap } = indexMediaSources(spec, baseDir, tmpDir, ffmpegBin, fps);
    const stageConfig = {
      width,
      height,
      fps,
      grade: spec.grade || "concert-hdr",
      scenes: hydratedScenes,
      transitions: spec.transitions || [],
    };
    const stageHtml = buildStageHtml(stageConfig);

    server = createServer((req, res) => {
      const urlPath = (req.url || "/").split("?")[0];
      if (urlPath === "/") {
        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        res.end(stageHtml);
        return;
      }
      const m = urlPath.match(/^\/asset\/(s\d+)\/(\d+)$/);
      if (m) {
        const entry = assetMap.get(m[1]);
        const idx = Number(m[2]);
        if (entry && entry.files.length > 0) {
          const fname = entry.files[Math.min(entry.files.length - 1, idx)];
          const fp = entry.singleFile || (fname ? join(entry.dir, fname) : null);
          if (fp && existsSync(fp)) {
            const ext = extname(fp).toLowerCase();
            const mime = ext === ".png" ? "image/png" : ext === ".webp" ? "image/webp" : "image/jpeg";
            res.writeHead(200, { "Content-Type": mime, "Cache-Control": "public, max-age=3600" });
            res.end(readFileSync(fp));
            return;
          }
        }
      }
      res.writeHead(404);
      res.end("Not found");
    });

    await new Promise((r) => server.listen(0, "127.0.0.1", r));
    const httpPort = server.address().port;

    const profileDir = join(tmpDir, "chrome-profile");
    await mkdir(profileDir, { recursive: true });
    const chromeFlags = [
      "--headless=new",
      `--user-data-dir=${profileDir}`,
      "--remote-debugging-port=0",
      "--no-first-run",
      "--no-default-browser-check",
      `--window-size=${width},${height}`,
      "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
    ];
    if (process.platform === "darwin") {
      chromeFlags.push("--use-gl=angle", "--use-angle=metal");
    }
    chromeFlags.push("about:blank");

    chrome = spawn(chromeBin, chromeFlags, { stdio: ["ignore", "ignore", "pipe"] });
    let chromeErr = "";
    chrome.stderr?.on("data", (d) => {
      if (chromeErr.length < 16384) chromeErr += d.toString().slice(0, 16384 - chromeErr.length);
    });

    let devPort = null;
    const deadline = Date.now() + 15000;
    while (Date.now() < deadline) {
      if (chrome.exitCode !== null || chrome.signalCode !== null) {
        throw new CliError(`Chrome exited prematurely (${chrome.exitCode ?? chrome.signalCode}): ${chromeErr.slice(0, 400)}`);
      }
      try {
        devPort = (await readFile(join(profileDir, "DevToolsActivePort"), "utf8")).split("\n")[0].trim();
        if (devPort) break;
      } catch {}
      await pause(80);
    }
    if (!devPort) throw new CliError("Chrome DevTools failed to start");

    const targets = await fetch(`http://127.0.0.1:${devPort}/json/list`).then((r) => r.json());
    const pageTarget = targets.find((t) => t.type === "page") ?? targets[0];
    ws = new WebSocket(pageTarget.webSocketDebuggerUrl);
    await once(ws, "open");
    const cdp = new CDP(ws);
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width,
      height,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await cdp.send("Page.navigate", { url: `http://127.0.0.1:${httpPort}/` });

    // Wait deterministically for stage script and fonts instead of a blind sleep
    const readyDeadline = Date.now() + 15000;
    let totalDur = 0;
    while (Date.now() < readyDeadline) {
      const ev = await cdp.send("Runtime.evaluate", {
        expression: `(() => ({ ready: typeof window.renderFrame === "function" && Number.isFinite(window.__TOTAL_DURATION__), dur: window.__TOTAL_DURATION__ }))()`,
        returnByValue: true,
      });
      if (ev.result?.value?.ready) {
        totalDur = Number(ev.result.value.dur);
        break;
      }
      await pause(60);
    }
    if (!Number.isFinite(totalDur) || totalDur <= 0) {
      throw new CliError("Stage failed to initialize or computed zero total duration");
    }
    await cdp.send("Runtime.evaluate", { expression: "document.fonts.ready", awaitPromise: true });
    const totalFrames = Math.max(6, Math.round(totalDur * fps));

    const audioPath = args.audio ? resolve(args.audio) : spec.audio ? resolvePath(baseDir, spec.audio) : null;
    if (audioPath && !existsSync(audioPath)) throw new CliError(`Audio file not found: ${audioPath}`);

    const ffArgs = [
      "-y",
      "-hide_banner",
      "-loglevel",
      "error",
      "-f",
      "image2pipe",
      "-vcodec",
      "mjpeg",
      "-framerate",
      String(fps),
      "-i",
      "pipe:0",
    ];
    if (audioPath) {
      ffArgs.push("-i", audioPath, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest");
    } else {
      ffArgs.push("-map", "0:v:0", "-an");
    }
    ffArgs.push(
      "-r",
      String(fps),
      "-color_range",
      "tv",
      "-colorspace",
      "bt709",
      "-color_primaries",
      "bt709",
      "-color_trc",
      "bt709",
      "-c:v",
      "libx264",
      "-preset",
      "medium",
      "-crf",
      String(args.crf),
      "-maxrate",
      String(args.maxrate),
      "-bufsize",
      "24M",
      "-pix_fmt",
      "yuv420p",
      "-movflags",
      "+faststart",
      outPath
    );

    ff = spawn(ffmpegBin, ffArgs, { stdio: ["pipe", "ignore", "pipe"] });
    let ffErr = "";
    let ffClosed = false;
    let stdinBroken = false;
    ff.stderr?.on("data", (d) => {
      if (ffErr.length < 16384) ffErr += d.toString().slice(0, 16384 - ffErr.length);
    });
    const ffDone = once(ff, "close").then(([code, sig]) => {
      ffClosed = true;
      return { code, sig };
    });
    ff.on("error", (err) => {
      ffErr += `\nspawn error: ${err.message}`;
    });
    ff.stdin.on("error", (err) => {
      stdinBroken = true;
      if (err.code !== "EPIPE" && err.code !== "ERR_STREAM_DESTROYED") {
        ffErr += `\nstdin error: ${err.message}`;
      }
    });

    let renderedCount = 0;
    for (let f = 0; f < totalFrames; f++) {
      if (ffClosed || stdinBroken) break;
      const ev = await cdp.send("Runtime.evaluate", {
        expression: `window.renderFrame(${f})`,
        awaitPromise: true,
      });
      if (ev.exceptionDetails) {
        throw new CliError(`Frame ${f} render exception: ${ev.exceptionDetails.exception?.description || ev.exceptionDetails.text}`);
      }
      const { data } = await cdp.send("Page.captureScreenshot", {
        format: "jpeg",
        quality: args.quality,
        fromSurface: true,
      });
      if (ffClosed || stdinBroken) break;
      const buf = Buffer.from(data, "base64");
      if (!ff.stdin.write(buf)) {
        await Promise.race([once(ff.stdin, "drain").catch(() => {}), ffDone]);
      }
      renderedCount++;
    }
    if (!ff.stdin.destroyed && !ff.stdin.writableEnded) {
      ff.stdin.end();
    }
    const { code: ffCode, sig: ffSig } = await ffDone;
    if (ffCode !== 0) {
      throw new CliError(`ffmpeg encode failed (code ${ffCode ?? ffSig}): ${ffErr.trim()}`);
    }

    const probedDur = Number(
      execFileSync(ffprobeBin, ["-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", outPath], {
        encoding: "utf8",
      }).trim()
    );
    const bytes = statSync(outPath).size;

    console.log(
      JSON.stringify(
        {
          ok: true,
          engine: "render_kinetic_video",
          out: outPath,
          width,
          height,
          fps,
          scene_count: spec.scenes.length,
          frames_rendered: renderedCount,
          duration_sec: Number(probedDur.toFixed(3)),
          bytes,
          has_audio: Boolean(audioPath),
        },
        null,
        2
      )
    );
  } finally {
    try { ws?.close(); } catch {}
    if (ff && ff.exitCode === null && ff.signalCode === null) {
      try { ff.stdin?.destroy(); } catch {}
      try { ff.kill("SIGKILL"); } catch {}
      await Promise.race([once(ff, "exit").catch(() => {}), pause(1500)]);
    }
    if (chrome && chrome.exitCode === null && chrome.signalCode === null) {
      try { chrome.kill("SIGKILL"); } catch {}
      await Promise.race([once(chrome, "exit").catch(() => {}), pause(1500)]);
    }
    if (server) {
      try { server.closeAllConnections?.(); } catch {}
      server.close();
    }
    await rm(tmpDir, { recursive: true, force: true }).catch(() => {});
  }
}

main()
  .then(() => process.exit(0))
  .catch((err) => printFailAndExit(err));
