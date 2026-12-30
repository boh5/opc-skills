#!/usr/bin/env python3
"""Clean, zero-muzak audio mixer & punchy transient SFX engine for promo-studio.

Uses Python 3 standard library + ffmpeg/ffprobe only (zero npm / zero external pip deps).

Supported audio modes (--mode):
  - muted-native         : No audio track (for muted-autoplay feeds like X / Threads).
  - platform-native      : Optional foley-only bed (no synthetic music) for clips that attach
                           native platform audio (TikTok Commercial / IG Reels / Shorts sound).
  - curated              : Mixes a real royalty-free / CC0 track (--track or --library manifest)
                           with beat-drop alignment, optional sidechain VO ducking, punchy
                           transient SFX, single-pass -14 LUFS mastering, and optional loop seam.
  - studio-groove        : Modern sidechained house/pop chord-stab groove + punchy harmonic bass +
                           layered percussion + tactile motion-design SFX (click/stamp/whoosh/boom/riser).
  - sfx-impact           : Alias sharing the modern groove + transient SFX engine when no local
                           CC0 music track is supplied yet (never sleepy Rhodes elevator loops).

Example events JSON (--events):
{
  "bpm": 124,
  "dropSec": 2.4,
  "events": [
    {"type": "riser", "timeSec": 1.75, "durationSec": 0.65, "amp": 0.45},
    {"type": "boom",  "timeSec": 2.40, "amp": 0.85},
    {"type": "whip",  "timeSec": 4.80, "amp": 0.60},
    {"type": "pop",   "timeSec": 5.10, "amp": 0.50}
  ]
}
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile


SR = 48000
AUDIO_MODES = ("muted-native", "platform-native", "curated", "sfx-impact", "studio-groove")


def fail(msg: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def require_bin(name: str) -> str:
    found = shutil.which(name)
    if not found:
        fail(f"Required binary '{name}' not found on PATH")
    return found


def probe_duration(ffprobe_bin: str, path: Path) -> float:
    out = subprocess.check_output(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def write_wav_pcm16(path: Path, left: list[float], right: list[float]) -> None:
    n = min(len(left), len(right))
    peak = 1e-6
    for i in range(n):
        a = abs(left[i])
        b = abs(right[i])
        if a > peak:
            peak = a
        if b > peak:
            peak = b
    gain = 0.88 / peak if peak > 0.88 else 1.0
    scale = gain * 32767.0
    raw = bytearray(44 + n * 4)
    struct.pack_into(
        "<4sI4s4sIHHIIHH4sI",
        raw,
        0,
        b"RIFF",
        36 + n * 4,
        b"WAVE",
        b"fmt ",
        16,
        1,
        2,
        SR,
        SR * 4,
        4,
        16,
        b"data",
        n * 4,
    )
    off = 44
    for i in range(n):
        lv = max(-32767, min(32767, int(round(left[i] * scale))))
        rv = max(-32767, min(32767, int(round(right[i] * scale))))
        struct.pack_into("<hh", raw, off, lv, rv)
        off += 4
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def _lcg_next(state: int) -> tuple[int, float]:
    state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
    return state, (state / 4294967296.0) * 2.0 - 1.0


def add_boom(left: list[float], right: list[float], start_sec: float, amp: float = 0.85) -> None:
    """Deep sub-bass drop + crisp punch transient for visual impact cuts."""
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = int(0.46 * SR)
    phase = 0.0
    rng = 7331
    lp = 0.0
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        t = i / SR
        freq = 36.0 + 135.0 * math.exp(-t * 26.0)
        phase += (2.0 * math.pi * freq) / SR
        sub_env = (1.0 - math.exp(-t / 0.0025)) * math.exp(-t * 6.8)
        sub = math.tanh(math.sin(phase) * 1.45) * sub_env * 0.82
        rng, noise = _lcg_next(rng)
        lp += 0.22 * (noise - lp)
        click = lp * math.exp(-t * 75.0) * 0.55
        v = (sub + click) * amp
        left[idx] += v
        right[idx] += v


def add_whip(left: list[float], right: list[float], start_sec: float, amp: float = 0.58, dur_sec: float = 0.17) -> None:
    """Tight directional bandpass sweep for whip cuts and animated wipe reveals."""
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = max(1, int(dur_sec * SR))
    rng = 4242
    lp1 = lp2 = hp = prev_x = 0.0
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        u = i / dur
        rng, x = _lcg_next(rng)
        # Rising-then-falling sweep across 300Hz -> 2900Hz
        fc = 320.0 + 2600.0 * (math.sin(math.pi * u) ** 1.4)
        a = min(0.55, (2.0 * math.pi * fc) / SR)
        lp1 += a * (x - lp1)
        lp2 += a * (lp1 - lp2)
        hp = 0.94 * (hp + lp2 - prev_x)
        prev_x = lp2
        env = math.sin(math.pi * u) ** 1.5
        pan = -0.35 + 0.70 * u
        v = hp * 2.4 * env * amp
        left[idx] += v * (0.75 - pan * 0.25)
        right[idx] += v * (0.75 + pan * 0.25)


def add_pop(left: list[float], right: list[float], start_sec: float, amp: float = 0.52) -> None:
    """Crisp pitched bubble/stamp pop for native sticker and verdict callouts."""
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = int(0.075 * SR)
    phase = 0.0
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        t = i / SR
        freq = 360.0 + 780.0 * math.exp(-t * 58.0)
        phase += (2.0 * math.pi * freq) / SR
        env = (1.0 - math.exp(-t / 0.0012)) * math.exp(-t * 62.0)
        v = (math.sin(phase) * 0.78 + math.sin(phase * 2.0) * 0.22) * env * amp
        left[idx] += v
        right[idx] += v


def add_tap(left: list[float], right: list[float], start_sec: float, amp: float = 0.40) -> None:
    """Ultra-crisp tactile UI click (Apple/Screen Studio mouse-click transient)."""
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = int(0.032 * SR)
    rng = 5151
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        t = i / SR
        rng, noise = _lcg_next(rng)
        env = (1.0 - math.exp(-t / 0.0005)) * math.exp(-t * 175.0)
        body = math.sin(2.0 * math.pi * 1350.0 * t) * 0.55 + math.sin(2.0 * math.pi * 2900.0 * t) * 0.25
        snap = noise * math.exp(-t * 320.0) * 0.45
        v = (body + snap) * env * amp
        left[idx] += v
        right[idx] += v


def add_stamp(left: list[float], right: list[float], start_sec: float, amp: float = 0.90) -> None:
    """Heavy editorial poster stamp slam (sub punch + crisp metallic crunch)."""
    add_boom(left, right, start_sec, amp * 0.82)
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = int(0.095 * SR)
    rng = 8841
    hp = prev = 0.0
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        t = i / SR
        rng, x = _lcg_next(rng)
        hp = 0.78 * (hp + x - prev)
        prev = x
        env = (1.0 - math.exp(-t / 0.0008)) * math.exp(-t * 52.0)
        tone = math.sin(2.0 * math.pi * 520.0 * t) * math.exp(-t * 70.0) * 0.45
        v = (hp * 0.70 + tone) * env * amp
        left[idx] += v * 0.95
        right[idx] += v * 1.05


def add_riser(left: list[float], right: list[float], start_sec: float, dur_sec: float = 0.65, amp: float = 0.44) -> None:
    """Accelerating tension swell leading straight into a visual reveal drop."""
    n = len(left)
    off = max(0, int(round(start_sec * SR)))
    dur = max(1, int(dur_sec * SR))
    rng = 9919
    lp = hp = prev_lp = 0.0
    phase = 0.0
    for i in range(dur):
        idx = off + i
        if idx >= n:
            break
        u = i / dur
        rng, x = _lcg_next(rng)
        fc = 240.0 + 4800.0 * (u ** 2.2)
        a = min(0.65, (2.0 * math.pi * fc) / SR)
        lp += a * (x - lp)
        hp = 0.92 * (hp + lp - prev_lp)
        prev_lp = lp
        freq = 130.0 + 390.0 * (u ** 2.0)
        phase += (2.0 * math.pi * freq) / SR
        env = (u ** 2.0) * min(1.0, (1.0 - u) / 0.04)
        v = (hp * 1.9 * 0.65 + math.sin(phase) * 0.35) * env * amp
        left[idx] += v * 0.95
        right[idx] += v * 1.05


def add_modern_pulse_bed(
    left: list[float],
    right: list[float],
    duration_sec: float,
    bpm: float = 124.0,
    drop_sec: float | None = None,
) -> None:
    """Punchy tight modern percussion + sub-bass pulse (explicitly NOT Rhodes elevator muzak).

    Before `drop_sec`: sparse tension pulse (filtered kick + crisp tick).
    From `drop_sec` onward: full driving groove (tight 808-style punch kick, crisp snare/clap,
    syncopated closed hats, and rhythmic low sub-bass stabs locked strictly to the beat grid).
    """
    n = len(left)
    beat = 60.0 / max(75.0, min(175.0, bpm))
    eighth = beat / 2.0
    drop = drop_sec if drop_sec is not None else 0.0
    rng = 31337

    def hit_kick(t0: float, gain: float) -> None:
        off = int(round(t0 * SR))
        dur = int(0.24 * SR)
        ph = 0.0
        for i in range(dur):
            idx = off + i
            if idx < 0 or idx >= n:
                continue
            t = i / SR
            f = 42.0 + 115.0 * math.exp(-t * 34.0)
            ph += (2.0 * math.pi * f) / SR
            env = (1.0 - math.exp(-t / 0.002)) * math.exp(-t * 13.5)
            v = math.tanh(math.sin(ph) * 1.35) * env * gain
            left[idx] += v
            right[idx] += v

    def hit_clap(t0: float, gain: float) -> None:
        nonlocal rng
        off = int(round(t0 * SR))
        dur = int(0.11 * SR)
        hp = prev_x = 0.0
        for i in range(dur):
            idx = off + i
            if idx < 0 or idx >= n:
                continue
            t = i / SR
            rng, x = _lcg_next(rng)
            hp = 0.85 * (hp + x - prev_x)
            prev_x = x
            # Triple micro-burst for snappy modern clap texture
            burst = (
                math.exp(-t * 65.0)
                + 0.7 * (math.exp(-max(0.0, t - 0.011) * 75.0) if t >= 0.011 else 0.0)
                + 0.85 * (math.exp(-max(0.0, t - 0.022) * 34.0) if t >= 0.022 else 0.0)
            )
            tone = math.sin(2.0 * math.pi * 210.0 * t) * math.exp(-t * 48.0) * 0.25
            v = (hp * 0.55 * burst + tone) * gain
            left[idx] += v * 0.96
            right[idx] += v * 1.04

    def hit_hat(t0: float, gain: float, open_hat: bool = False) -> None:
        nonlocal rng
        off = int(round(t0 * SR))
        dur = int((0.12 if open_hat else 0.032) * SR)
        decay = 28.0 if open_hat else 145.0
        hp = prev_x = 0.0
        for i in range(dur):
            idx = off + i
            if idx < 0 or idx >= n:
                continue
            t = i / SR
            rng, x = _lcg_next(rng)
            hp = 0.68 * (hp + x - prev_x)
            prev_x = x
            v = hp * math.exp(-t * decay) * gain
            left[idx] += v * 0.85
            right[idx] += v * 1.15

    def hit_sub_stab(t0: float, midi: int, dur_sec: float, gain: float) -> None:
        off = int(round(t0 * SR))
        dur = int(dur_sec * SR)
        f = 440.0 * (2.0 ** ((midi - 69) / 12.0))
        for i in range(dur):
            idx = off + i
            if idx < 0 or idx >= n:
                continue
            t = i / SR
            env = (1.0 - math.exp(-t / 0.006)) * math.exp(-t * 4.5) * min(1.0, (dur_sec - t) / 0.025)
            # Phone-speaker-punchy bass: fundamental + warm 2nd & 3rd harmonics
            sig = (
                math.sin(2.0 * math.pi * f * t) * 0.66
                + math.sin(2.0 * math.pi * 2.0 * f * t) * 0.28
                + math.sin(2.0 * math.pi * 3.0 * f * t) * 0.14
            )
            v = math.tanh(sig * 1.45) * env * gain
            left[idx] += v
            right[idx] += v

    def hit_chord_stab(t0: float, midis: tuple[int, ...], dur_sec: float, gain: float) -> None:
        """Warm modern sidechained house/pop chord stab with filter-pluck envelope."""
        off = int(round(t0 * SR))
        dur = int(dur_sec * SR)
        freqs = [440.0 * (2.0 ** ((m - 69) / 12.0)) for m in midis]
        inv = 1.0 / max(1, len(freqs))
        lp_l = lp_r = 0.0
        for i in range(dur):
            idx = off + i
            if idx < 0 or idx >= n:
                continue
            t = i / SR
            env = (1.0 - math.exp(-t / 0.008)) * math.exp(-t * 4.8) * min(1.0, (dur_sec - t) / 0.03)
            # Bright pluck opening -> warm decay
            fc = 650.0 + 3400.0 * math.exp(-t * 14.0)
            a = min(0.55, (2.0 * math.pi * fc) / SR)
            sl = sr_s = 0.0
            for k, f in enumerate(freqs):
                # Subtle stereo detune for wide studio gloss
                w1 = math.sin(2.0 * math.pi * f * 0.997 * t) + 0.35 * math.sin(2.0 * math.pi * f * 1.994 * t)
                w2 = math.sin(2.0 * math.pi * f * 1.003 * t) + 0.35 * math.sin(2.0 * math.pi * f * 2.006 * t)
                sl += w1 if k % 2 == 0 else w2
                sr_s += w2 if k % 2 == 0 else w1
            lp_l += a * (sl * inv - lp_l)
            lp_r += a * (sr_s * inv - lp_r)
            left[idx] += lp_l * env * gain
            right[idx] += lp_r * env * gain

    # Modern vibrant pop-house progression: Fmin9 -> DbMaj7 -> AbMaj7 -> Eb6
    bar_notes = (41, 37, 44, 39)
    chords = (
        (60, 63, 67, 68, 72),
        (56, 60, 61, 65, 68),
        (60, 63, 67, 68, 75),
        (58, 63, 67, 70, 72),
    )
    step = 0
    while True:
        t0 = step * eighth
        if t0 >= duration_sec - 0.02:
            break
        in_bar_8 = step % 8
        bar_idx = step // 8
        chord = chords[bar_idx % len(chords)]
        if t0 < drop - 0.02:
            # Tight tension pulse + filtered chord pluck before drop
            if in_bar_8 in (0, 4):
                hit_kick(t0, 0.36)
            if in_bar_8 in (0, 3):
                hit_chord_stab(t0, chord, eighth * 1.4, 0.14)
            if in_bar_8 % 2 == 1:
                hit_hat(t0, 0.09)
        else:
            # Full punchy studio groove (driving 4-on-floor/syncopated kick + clap + hats + bass + chord stabs)
            if in_bar_8 in (0, 2, 4, 6):
                hit_kick(t0, 0.60 if in_bar_8 in (0, 4) else 0.44)
            if in_bar_8 in (2, 6):
                hit_clap(t0, 0.36)
            hit_hat(t0, 0.14 if in_bar_8 % 2 == 0 else 0.11, open_hat=(in_bar_8 in (3, 7)))
            if in_bar_8 in (0, 3, 6):
                midi = bar_notes[bar_idx % len(bar_notes)]
                hit_sub_stab(t0, midi, eighth * (2.2 if in_bar_8 == 0 else 1.5), 0.30)
            if in_bar_8 in (0, 3, 6):
                hit_chord_stab(t0, chord, eighth * (2.0 if in_bar_8 == 3 else 1.4), 0.24)
        step += 1


def select_library_track(library_dir: Path, mood: str | None) -> tuple[Path, dict]:
    manifest_path = library_dir / "manifest.json"
    if not manifest_path.is_file():
        fail(f"Audio library manifest not found: {manifest_path}")
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    tracks = raw.get("tracks") if isinstance(raw, dict) else raw
    if not isinstance(tracks, list) or not tracks:
        fail(f"No tracks listed in {manifest_path}")
    chosen = None
    if mood:
        for tr in tracks:
            if isinstance(tr, dict) and str(tr.get("mood", "")).strip().lower() == mood.strip().lower():
                chosen = tr
                break
    if chosen is None:
        chosen = tracks[0]
    track_path = Path(str(chosen.get("path", "")))
    if not track_path.is_absolute():
        track_path = (library_dir / track_path).resolve()
    if not track_path.is_file():
        fail(f"Track file not found: {track_path}")
    return track_path, chosen


def main() -> None:
    p = argparse.ArgumentParser(description="Clean zero-muzak audio mixer and impact SFX engine for promo-studio")
    p.add_argument("--mode", required=True, choices=AUDIO_MODES, help="Audio architecture mode")
    p.add_argument("--duration", type=float, required=True, help="Target output duration in seconds")
    p.add_argument("--out", help="Output 48kHz stereo WAV path (required unless --mode muted-native)")
    p.add_argument("--track", help="Local CC0/royalty-free music track path (for --mode curated)")
    p.add_argument("--library", help="Optional CC0 audio library directory containing manifest.json")
    p.add_argument("--mood", help="Optional mood selector when using --library")
    p.add_argument("--track-drop-sec", type=float, default=None, help="Timestamp of beat drop inside --track")
    p.add_argument("--align-drop-to", type=float, default=None, help="Target video timestamp (sec) to align beat drop to")
    p.add_argument("--vo", help="Optional voiceover WAV path (single-pass ducking & -14 LUFS master)")
    p.add_argument("--events", help="Optional JSON file with transient SFX events ({bpm, dropSec, events:[...]})")
    p.add_argument("--pulse-bpm", type=float, default=None, help="Optional modern groove BPM (for --mode studio-groove / sfx-impact)")
    p.add_argument("--music-gain", type=float, default=0.72, help="Linear gain for music bed before ducking (default: 0.72)")
    p.add_argument("--sfx-gain", type=float, default=0.85, help="Linear gain for SFX layer (default: 0.85)")
    p.add_argument("--loop", action="store_true", help="Crossfade end cleanly for seamless platform auto-looping")
    args = p.parse_args()

    if args.duration <= 0:
        fail("--duration must be positive")

    if args.mode == "muted-native":
        print(json.dumps({"ok": True, "mode": "muted-native", "has_audio": False, "duration_sec": round(args.duration, 3)}))
        return

    if not args.out:
        fail("--out is required unless --mode muted-native")

    ffmpeg_bin = require_bin("ffmpeg")
    ffprobe_bin = require_bin("ffprobe")
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    events_spec: dict = {}
    if args.events:
        ep = Path(args.events).expanduser().resolve()
        if not ep.is_file():
            fail(f"Events JSON not found: {ep}")
        events_spec = json.loads(ep.read_text(encoding="utf-8"))

    n_samples = max(1, int(round(args.duration * SR)))
    sfx_l = [0.0] * n_samples
    sfx_r = [0.0] * n_samples

    ev_list = (events_spec.get("events") or events_spec.get("sfxEvents") or []) if isinstance(events_spec, dict) else []
    if not isinstance(ev_list, list):
        ev_list = []

    for ev in ev_list:
        if not isinstance(ev, dict):
            continue
        etype = str(ev.get("type") or "pop").strip().lower()
        t_sec = float(ev.get("timeSec", 0.0))
        amp = float(ev.get("amp", 0.65))
        if etype in ("boom", "drop", "impact"):
            add_boom(sfx_l, sfx_r, t_sec, amp)
        elif etype in ("stamp", "slam"):
            add_stamp(sfx_l, sfx_r, t_sec, amp)
        elif etype in ("whip", "wipe", "whoosh", "cut"):
            add_whip(sfx_l, sfx_r, t_sec, amp, float(ev.get("durationSec", 0.17)))
        elif etype in ("riser", "swell"):
            add_riser(sfx_l, sfx_r, t_sec, float(ev.get("durationSec", 0.65)), amp)
        elif etype in ("tap", "click"):
            add_tap(sfx_l, sfx_r, t_sec, amp)
        else:
            add_pop(sfx_l, sfx_r, t_sec, amp)

    bed_l = [0.0] * n_samples
    bed_r = [0.0] * n_samples
    has_pulse = False
    if args.mode in ("sfx-impact", "studio-groove"):
        bpm = args.pulse_bpm or float(events_spec.get("bpm") or 124.0)
        drop_sec = args.align_drop_to
        if drop_sec is None and "dropSec" in events_spec and events_spec["dropSec"] is not None:
            drop_sec = float(events_spec["dropSec"])
        add_modern_pulse_bed(bed_l, bed_r, args.duration, bpm=bpm, drop_sec=drop_sec)
        has_pulse = True

    with tempfile.TemporaryDirectory(prefix="promo-mix-") as tmp:
        tmp_dir = Path(tmp)
        inputs: list[str] = []
        fc_parts: list[str] = []
        mix_labels: list[str] = []
        idx = 0

        # 1. Optional music bed (curated CC0 track OR modern percussion pulse)
        bed_label: str | None = None
        track_meta: dict | None = None
        if args.mode == "curated":
            if args.track:
                track_path = Path(args.track).expanduser().resolve()
                if not track_path.is_file():
                    fail(f"Music track not found: {track_path}")
                track_meta = {"path": str(track_path), "drop_sec": args.track_drop_sec}
            elif args.library:
                track_path, track_meta = select_library_track(Path(args.library).expanduser().resolve(), args.mood)
            else:
                fail("--mode curated requires --track <file> or --library <dir>")

            t_drop = args.track_drop_sec
            if t_drop is None and track_meta and track_meta.get("drop_sec") is not None:
                t_drop = float(track_meta["drop_sec"])
            seek_sec = 0.0
            if t_drop is not None and args.align_drop_to is not None:
                seek_sec = max(0.0, t_drop - args.align_drop_to)

            inputs.extend(["-stream_loop", "-1", "-ss", f"{seek_sec:.3f}", "-i", str(track_path)])
            bed_label = f"[bed{idx}]"
            fade_tail = "" if args.loop else f",afade=t=out:st={max(0.0, args.duration - 0.18):.3f}:d=0.18"
            fc_parts.append(
                f"[{idx}:a]atrim=0:{args.duration:.3f},asetpts=PTS-STARTPTS,"
                f"aformat=sample_fmts=fltp:sample_rates={SR}:channel_layouts=stereo,"
                f"volume={args.music_gain:.3f}{fade_tail}{bed_label}"
            )
            idx += 1
        elif has_pulse:
            pulse_wav = tmp_dir / "pulse.wav"
            write_wav_pcm16(pulse_wav, bed_l, bed_r)
            inputs.extend(["-i", str(pulse_wav)])
            bed_label = f"[bed{idx}]"
            fade_tail = "" if args.loop else f",afade=t=out:st={max(0.0, args.duration - 0.14):.3f}:d=0.14"
            fc_parts.append(
                f"[{idx}:a]atrim=0:{args.duration:.3f},asetpts=PTS-STARTPTS,"
                f"volume={args.music_gain:.3f}{fade_tail}{bed_label}"
            )
            idx += 1

        # 2. Optional SFX layer
        sfx_has_energy = any(abs(v) > 1e-6 for v in sfx_l) or any(abs(v) > 1e-6 for v in sfx_r)
        if sfx_has_energy or (args.mode == "platform-native" and not args.vo):
            if not sfx_has_energy:
                add_tap(sfx_l, sfx_r, 0.02, 0.002)
            sfx_wav = tmp_dir / "sfx.wav"
            write_wav_pcm16(sfx_wav, sfx_l, sfx_r)
            inputs.extend(["-i", str(sfx_wav)])
            sfx_label = f"[sfx{idx}]"
            fc_parts.append(f"[{idx}:a]atrim=0:{args.duration:.3f},asetpts=PTS-STARTPTS,volume={args.sfx_gain:.3f}{sfx_label}")
            mix_labels.append(sfx_label)
            idx += 1

        # 3. Optional VO track with smooth sidechain ducking over the music bed
        if args.vo:
            vo_path = Path(args.vo).expanduser().resolve()
            if not vo_path.is_file():
                fail(f"VO file not found: {vo_path}")
            inputs.extend(["-i", str(vo_path)])
            vo_raw = f"[vo_in{idx}]"
            vo_mix = f"[vo_mix{idx}]"
            fc_parts.append(
                f"[{idx}:a]apad=whole_dur={args.duration:.3f},atrim=0:{args.duration:.3f},asetpts=PTS-STARTPTS,"
                f"aformat=sample_fmts=fltp:sample_rates={SR}:channel_layouts=stereo{vo_raw}"
            )
            if bed_label:
                vo_sc = f"[vo_sc{idx}]"
                ducked = f"[bed_duck{idx}]"
                fc_parts.append(f"{vo_raw}asplit=2{vo_mix}{vo_sc}")
                fc_parts.append(
                    f"{bed_label}{vo_sc}sidechaincompress=threshold=0.03:ratio=5.5:attack=15:release=220:makeup=1{ducked}"
                )
                mix_labels.insert(0, ducked)
                mix_labels.append(vo_mix)
            else:
                mix_labels.append(vo_raw)
            idx += 1
        elif bed_label:
            mix_labels.insert(0, bed_label)

        if not mix_labels:
            fail("Nothing to mix: provide --track/--library, --vo, --events, or --mode studio-groove/sfx-impact")

        # Single-pass final mastering to -14 LUFS (no double compression!)
        if len(mix_labels) == 1:
            sum_expr = f"{mix_labels[0]}anull[sum]"
        else:
            sum_expr = f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[sum]"
        fc_parts.append(sum_expr)

        # Unconditional 12-15ms boundary micro-fade eliminates zero-crossing end clicks on both looped and non-looped clips
        fade_in_d = 0.012 if args.loop else 0.015
        boundary_polish = f",afade=t=in:st=0:d={fade_in_d:.3f},afade=t=out:st={max(0.0, args.duration - 0.015):.3f}:d=0.015"
        fc_parts.append(
            f"[sum]alimiter=limit=0.95:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=9{boundary_polish}[out]"
        )

        cmd = [
            ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            "[out]",
            "-t",
            f"{args.duration:.3f}",
            "-ar",
            str(SR),
            "-ac",
            "2",
            str(out_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            fail(f"ffmpeg audio mix failed: {res.stderr.strip()}")

    actual_dur = probe_duration(ffprobe_bin, out_path)
    print(
        json.dumps(
            {
                "ok": True,
                "mode": args.mode,
                "has_audio": True,
                "out": str(out_path),
                "duration_sec": round(actual_dur, 3),
                "event_count": len(ev_list),
                "loop": bool(args.loop),
                "track": track_meta,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
