#!/usr/bin/env node
/**
 * Royalty-free, license-clean synthesized BGM + organic transition SFX generator for promo-studio.
 * Uses Node.js built-ins + ffmpeg only (zero external npm packages, zero harsh white-noise pads).
 *
 * Moods (--mood):
 *   - chill-lofi   (default): 92 BPM late-night minor Rhodes groove (events, venues, tech, travel, sports)
 *   - cozy-craft            : 96 BPM warm major keys + soft kalimba plucks (DIY, crafts, hobbies, recipes)
 *   - upbeat-clean          : 104 BPM crisp bright chord pocket (productivity, SaaS utilities, explainers)
 *
 * Usage:
 *   node generate_audio_bed.mjs --timeline timeline.json --out-music music.wav --out-sfx sfx.wav [--mood chill-lofi]
 */
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

function parseArgs(argv) {
  const out = { mood: "chill-lofi" };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k === "--timeline") out.timeline = argv[++i];
    else if (k === "--out-music") out.outMusic = argv[++i];
    else if (k === "--out-sfx") out.outSfx = argv[++i];
    else if (k === "--mood") out.mood = argv[++i];
    else if (k === "--help" || k === "-h") {
      console.log("Usage: node generate_audio_bed.mjs --timeline <timeline.json> --out-music <music.wav> --out-sfx <sfx.wav> [--mood chill-lofi|cozy-craft|upbeat-clean]");
      process.exit(0);
    }
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
if (!args.timeline || !args.outMusic || !args.outSfx) {
  console.error(JSON.stringify({ ok: false, error: "Required flags: --timeline, --out-music, --out-sfx" }));
  process.exit(2);
}

const MOODS = {
  "chill-lofi": {
    bpm: 92,
    lpHz: 4200,
    arpAmp: 0.0,
    prog: [
      { bass: 38, chord: [50, 53, 57, 60, 64] }, // Dm9
      { bass: 34, chord: [46, 50, 53, 57, 60] }, // Bbmaj7
      { bass: 43, chord: [55, 58, 62, 65, 69] }, // Gm9
      { bass: 45, chord: [57, 62, 64, 67, 71] }, // A7sus4
    ],
  },
  "cozy-craft": {
    bpm: 96,
    lpHz: 4800,
    arpAmp: 0.048,
    prog: [
      { bass: 41, chord: [53, 57, 60, 64, 67], arp: [69, 72, 76, 72] }, // Fmaj9
      { bass: 38, chord: [50, 53, 57, 60, 64], arp: [69, 72, 74, 69] }, // Dm9
      { bass: 46, chord: [58, 62, 65, 69, 72], arp: [70, 74, 77, 74] }, // Bbmaj9
      { bass: 48, chord: [55, 58, 62, 64, 67], arp: [72, 76, 79, 76] }, // C9
    ],
  },
  "upbeat-clean": {
    bpm: 104,
    lpHz: 5000,
    arpAmp: 0.036,
    prog: [
      { bass: 36, chord: [48, 52, 55, 59, 62], arp: [67, 71, 74, 71] }, // Cmaj9
      { bass: 45, chord: [57, 60, 64, 67, 71], arp: [69, 72, 76, 72] }, // Am9
      { bass: 41, chord: [53, 57, 60, 64, 67], arp: [69, 72, 76, 72] }, // Fmaj9
      { bass: 43, chord: [55, 59, 62, 65, 69], arp: [71, 74, 77, 74] }, // G13sus4
    ],
  },
};

if (!MOODS[args.mood]) {
  console.error(JSON.stringify({ ok: false, error: `Unknown --mood '${args.mood}'. Expected: ${Object.keys(MOODS).join(", ")}` }));
  process.exit(2);
}

const timeline = JSON.parse(fs.readFileSync(args.timeline, "utf8"));
const SR = 48000;
const durationSec = Math.max(2.0, Math.ceil(((timeline.totalDurationSec || 15) + 0.6) * 10) / 10);
const N = Math.floor(SR * durationSec);
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);

function writeNormalizedWav(filePath, L, R, normLufs, lpHz) {
  const absOut = path.resolve(filePath);
  fs.mkdirSync(path.dirname(absOut), { recursive: true });
  let peak = 1e-6;
  for (let i = 0; i < L.length; i++) peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
  const raw = absOut.replace(/\.wav$/i, "") + ".raw.wav";
  const buf = Buffer.alloc(44 + L.length * 4);
  buf.write("RIFF", 0);
  buf.writeUInt32LE(buf.length - 8, 4);
  buf.write("WAVEfmt ", 8);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(2, 22);
  buf.writeUInt32LE(SR, 24);
  buf.writeUInt32LE(SR * 4, 28);
  buf.writeUInt16LE(4, 32);
  buf.writeUInt16LE(16, 34);
  buf.write("data", 36);
  buf.writeUInt32LE(L.length * 4, 40);
  const scale = (0.84 / peak) * 32767;
  for (let i = 0; i < L.length; i++) {
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(L[i] * scale))), 44 + i * 4);
    buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(R[i] * scale))), 46 + i * 4);
  }
  fs.writeFileSync(raw, buf);
  const res = spawnSync(
    "ffmpeg",
    ["-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-af", `lowpass=f=${lpHz},loudnorm=I=${normLufs}:TP=-1.5:LRA=8`, "-ar", "48000", "-ac", "2", absOut],
    { encoding: "utf8" }
  );
  try { fs.unlinkSync(raw); } catch {}
  if (res.status !== 0) {
    console.error(JSON.stringify({ ok: false, error: `ffmpeg failed for ${absOut}: ${res.stderr || res.status}` }));
    process.exit(1);
  }
}

const cfg = MOODS[args.mood];
const mL = new Float64Array(N);
const mR = new Float64Array(N);
const beat = 60 / cfg.bpm;

function addSoftKick(startSec, amp = 0.43) {
  const off = Math.floor(startSec * SR);
  const len = Math.floor(0.26 * SR);
  let phase = 0;
  for (let i = 0; i < len && off + i < N; i++) {
    const t = i / SR;
    const freq = 44 + 84 * Math.exp(-t * 28);
    phase += (2 * Math.PI * freq) / SR;
    const env = (1 - Math.exp(-t / 0.004)) * Math.exp(-t * 12);
    const v = Math.sin(phase) * env * amp;
    mL[off + i] += v;
    mR[off + i] += v;
  }
}

function addMellowRim(startSec, amp = 0.15, pan = 0.14) {
  const off = Math.floor(startSec * SR);
  const len = Math.floor(0.052 * SR);
  for (let i = 0; i < len && off + i < N; i++) {
    const t = i / SR;
    const v =
      (Math.sin(2 * Math.PI * 560 * t) * Math.exp(-t * 88) * 0.65 +
        Math.sin(2 * Math.PI * 1280 * t) * Math.exp(-t * 140) * 0.35) *
      (1 - Math.exp(-t / 0.0014)) *
      amp;
    mL[off + i] += v * (0.76 - pan * 0.24);
    mR[off + i] += v * (0.76 + pan * 0.24);
  }
}

function addWarmKeys(startSec, durSec, notes, amp = 0.09) {
  notes.forEach((midi, idx) => {
    const off = Math.floor((startSec + idx * 0.022) * SR);
    const len = Math.floor(durSec * SR);
    const f = hz(midi);
    const pan = (idx / Math.max(1, notes.length - 1)) * 0.7 - 0.35;
    for (let i = 0; i < len && off + i < N; i++) {
      const t = i / SR;
      const trem = 0.92 + 0.08 * Math.sin(2 * Math.PI * 3.1 * t + idx);
      const env = (1 - Math.exp(-t / 0.016)) * Math.exp(-t * 0.92) * Math.min(1, (durSec - t) / 0.08);
      const v = (Math.sin(2 * Math.PI * f * t) * 0.84 + Math.sin(2 * Math.PI * f * 2 * t) * 0.16 * Math.exp(-t * 3.8)) * env * trem * amp;
      mL[off + i] += v * (0.74 - pan * 0.26);
      mR[off + i] += v * (0.74 + pan * 0.26);
    }
  });
}

function addPluck(startSec, midi, amp = 0.048, pan = 0) {
  const off = Math.floor(startSec * SR);
  const len = Math.floor(0.5 * SR);
  const f = hz(midi);
  for (let i = 0; i < len && off + i < N; i++) {
    const t = i / SR;
    const env = (1 - Math.exp(-t / 0.004)) * Math.exp(-t * 6.5);
    const v = (Math.sin(2 * Math.PI * f * t) * 0.84 + Math.sin(2 * Math.PI * f * 2 * t) * 0.16 * Math.exp(-t * 9)) * env * amp;
    mL[off + i] += v * (0.75 - pan * 0.25);
    mR[off + i] += v * (0.75 + pan * 0.25);
  }
}

function addBass(startSec, durSec, midi, amp = 0.25) {
  const off = Math.floor(startSec * SR);
  const len = Math.floor(durSec * SR);
  const f = hz(midi);
  for (let i = 0; i < len && off + i < N; i++) {
    const t = i / SR;
    const env = (1 - Math.exp(-t / 0.02)) * Math.min(1, (durSec - t) / 0.06);
    const v = (Math.sin(2 * Math.PI * f * t) * 0.87 + Math.sin(2 * Math.PI * f * 2 * t) * 0.13) * env * amp;
    mL[off + i] += v;
    mR[off + i] += v;
  }
}

const bars = Math.ceil(durationSec / (beat * 4));
for (let bar = 0; bar < bars; bar++) {
  const bs = bar * beat * 4;
  const p = cfg.prog[bar % cfg.prog.length];
  addBass(bs, beat * 3.85, p.bass, 0.24);
  addWarmKeys(bs, beat * 3.8, p.chord, 0.09);
  addSoftKick(bs, 0.42);
  addSoftKick(bs + 2.5 * beat, 0.32);
  if (bar % 2 === 1) addSoftKick(bs + 3.25 * beat, 0.20);
  addMellowRim(bs + 1.0 * beat, 0.15, -0.16);
  addMellowRim(bs + 3.0 * beat, 0.16, 0.16);
  addWarmKeys(bs + 2.5 * beat, beat * 1.15, p.chord.slice(1, 4), 0.042);
  if (cfg.arpAmp > 0 && p.arp) {
    p.arp.forEach((m, idx) => addPluck(bs + (idx * 1.0 + 0.5) * beat, m, cfg.arpAmp, idx % 2 === 0 ? -0.28 : 0.28));
  }
}

for (const [d, g] of [[0.21, 0.13], [0.42, 0.06]]) {
  const del = Math.floor(d * SR);
  for (let i = N - 1; i >= del; i--) {
    mL[i] += mR[i - del] * g;
    mR[i] += mL[i - del] * g;
  }
}
for (let i = 0; i < N; i++) {
  const t = i / SR;
  const env = Math.min(1, t / 0.18, Math.max(0, (durationSec - t) / 1.3));
  mL[i] *= env;
  mR[i] *= env;
}
writeNormalizedWav(args.outMusic, mL, mR, -16, cfg.lpHz);

// Subtle organic SFX (3-pole low-passed air brush for scene cuts + soft tactile click for UI/craft taps)
const sL = new Float64Array(N);
const sR = new Float64Array(N);
let rng = 9001;
const rnd = () => { rng = (rng * 1664525 + 1013904223) >>> 0; return (rng / 4294967296) * 2 - 1; };

function addSubtleCut(startSec, amp = 0.24) {
  const off = Math.floor(Math.max(0, startSec) * SR);
  const len = Math.floor(0.19 * SR);
  let lp1 = 0, lp2 = 0, lp3 = 0, sp = 0;
  for (let i = 0; i < len && off + i < N; i++) {
    const u = i / len;
    const t = i / SR;
    const cutoff = 185 + 360 * Math.sin(Math.PI * u);
    const a = Math.min(0.4, (2 * Math.PI * cutoff) / SR);
    const n = rnd();
    lp1 += a * (n - lp1);
    lp2 += a * (lp1 - lp2);
    lp3 += a * (lp2 - lp3);
    sp += (2 * Math.PI * (46 + 32 * Math.exp(-t * 24))) / SR;
    const v = (lp3 * 3.3 * Math.sin(Math.PI * u) ** 2 * 0.45 + Math.sin(sp) * Math.exp(-t * 16.5) * 0.55) * amp;
    sL[off + i] += v;
    sR[off + i] += v;
  }
}

function addTactileTap(startSec, amp = 0.22) {
  for (const [dt, f1, g] of [[0, 740, 1.0], [0.048, 920, 0.7]]) {
    const off = Math.floor(Math.max(0, startSec + dt) * SR);
    const len = Math.floor(0.036 * SR);
    for (let i = 0; i < len && off + i < N; i++) {
      const t = i / SR;
      const env = (1 - Math.exp(-t / 0.001)) * Math.exp(-t * 115);
      const v = (Math.sin(2 * Math.PI * f1 * t) * 0.72 + Math.sin(2 * Math.PI * (f1 * 1.5) * t) * 0.28) * env * amp * g;
      sL[off + i] += v;
      sR[off + i] += v;
    }
  }
}

const sfxList = timeline.sfxEvents || [];
if (sfxList.length === 0) {
  // Ensure non-silent normalized buffer if no SFX events provided
  addSubtleCut(0.02, 0.001);
} else {
  for (const ev of sfxList) {
    if (ev.type === "tap" || ev.type === "bead") addTactileTap(ev.timeSec, ev.amp ?? 0.22);
    else addSubtleCut(ev.timeSec, ev.amp ?? 0.24);
  }
}
writeNormalizedWav(args.outSfx, sL, sR, -18, 3800);

console.log(
  JSON.stringify({
    ok: true,
    mood: args.mood,
    durationSec,
    music: path.resolve(args.outMusic),
    sfx: path.resolve(args.outSfx),
    sfxCount: sfxList.length,
  })
);
