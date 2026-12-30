#!/usr/bin/env python3
"""Voiceover-driven timeline, scene-cut, and phrase-aware mobile caption builder for promo-studio.

Uses Python 3 standard library + ffmpeg/ffprobe only (100% offline, zero remote model downloads).

Two modes:
  1. --detect-only --vo <voice.wav>
     Prints detected silence gaps and speech islands from ffmpeg silencedetect as JSON.

  2. --vo <voice.wav> --phrases <phrases.json> --out-vo <paced.wav> --out-timeline <timeline.json>
     Applies optional tempo pacing (and optional single-pass loudness normalization), aligns words
     with syllable-weighted timing, builds phrase-aware 2-4 word mobile captions (never crossing
     sentence/pause boundaries, never leaving 1-word orphan tails, and never stranding dangling
     articles/prepositions like 'a', 'the', 'in', 'on', 'for', 'just' at chunk end), and emits
     timeline.json for compose_short.py + mix_audio.py.

Example phrases.json:
{
  "syllable_overrides": {"API": 3.0, "domain.com": 3.5},
  "phrases": [
    {"scene": "hook", "start": 0.0, "end": 1.8, "text": "Doing X this week?"},
    {"scene": "hook", "start": 2.2, "end": 4.4, "text": "Stop doing Y the slow way."},
    {"scene": "proof1", "start": 5.0, "end": 9.8, "text": "Look at option A vs option B."}
  ],
  "extra_sfx": [{"type": "tap", "rawSec": 6.4, "amp": 0.22}],
  "beats": {"urlPopRawSec": 26.5}
}
If `start`/`end` are omitted from phrase items, the script automatically aligns them to
ffmpeg silencedetect speech islands (or syllable-weighted windows when island counts differ).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")
DANGLING_STOP_WORDS = {
    "a",
    "an",
    "the",
    "in",
    "on",
    "at",
    "to",
    "for",
    "of",
    "just",
    "with",
    "and",
    "or",
    "from",
    "by",
    "as",
    "into",
    "onto",
    "about",
    "that",
    "this",
}


def fail(msg: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def require_bin(name: str) -> str:
    found = shutil.which(name)
    if not found:
        fail(f"Required binary '{name}' not found on PATH")
    return found


def probe_duration(ffprobe_bin: str, wav_path: Path) -> float:
    out = subprocess.check_output(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(wav_path),
        ],
        text=True,
    ).strip()
    return float(out)


def detect_speech_islands(
    ffmpeg_bin: str,
    ffprobe_bin: str,
    wav_path: Path,
    noise_db: float,
    min_silence: float,
) -> tuple[float, list[dict], list[dict]]:
    duration = probe_duration(ffprobe_bin, wav_path)
    proc = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-i",
            str(wav_path),
            "-af",
            f"silencedetect=noise={noise_db}dB:d={min_silence}",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail(f"ffmpeg silencedetect failed: {proc.stderr.strip()}")

    silences: list[dict] = []
    cur_start: float | None = None
    for line in proc.stderr.splitlines():
        m_start = SILENCE_START_RE.search(line)
        if m_start:
            cur_start = float(m_start.group(1))
            continue
        m_end = SILENCE_END_RE.search(line)
        if m_end:
            end_s = float(m_end.group(1))
            dur_s = float(m_end.group(2))
            start_s = cur_start if cur_start is not None else max(0.0, end_s - dur_s)
            silences.append({"start": round(start_s, 3), "end": round(end_s, 3), "duration": round(dur_s, 3)})
            cur_start = None
    if cur_start is not None:
        silences.append({"start": round(cur_start, 3), "end": round(duration, 3), "duration": round(duration - cur_start, 3)})

    islands: list[dict] = []
    cursor = 0.0
    for s in silences:
        if s["start"] - cursor > 0.06:
            islands.append({"start": round(cursor, 3), "end": round(s["start"], 3)})
        cursor = max(cursor, s["end"])
    if duration - cursor > 0.06:
        islands.append({"start": round(cursor, 3), "end": round(duration, 3)})

    return duration, silences, islands


def word_weight(word: str, overrides: dict[str, float]) -> float:
    if word in overrides:
        return float(overrides[word])
    stripped_punct = word.strip(",.?!:;\"'()[]")
    if stripped_punct in overrides:
        return float(overrides[stripped_punct]) + (0.35 if word and word[-1] in ",.?!" else 0.0)
    clean = re.sub(r"[^A-Za-z0-9]", "", word).lower()
    if not clean:
        return 0.5
    if clean.isdigit():
        return max(1.5, len(clean) * 0.95)
    groups = re.findall(r"[aeiouy]+", clean)
    n = max(1, len(groups))
    if clean.endswith("e") and n > 1 and not clean.endswith("le"):
        n -= 1
    punct_bonus = 0.35 if word[-1] in ",.?!" else 0.0
    return float(n) + punct_bonus


def build_caption_chunks(words: list[dict], max_words: int = 4, pause_break_sec: float = 0.25) -> list[dict]:
    chunks: list[dict] = []
    buf: list[dict] = []
    for w in words:
        gap = (w["start"] - buf[-1]["end"]) if buf else 0.0
        prev_end_sent = bool(buf and buf[-1]["word"] and buf[-1]["word"][-1] in ".?!")
        prev_comma = bool(buf and buf[-1]["word"] and buf[-1]["word"][-1] == ",")
        if buf and (
            prev_end_sent
            or gap > pause_break_sec
            or len(buf) >= max_words
            or (len(buf) >= max(2, max_words - 1) and prev_comma)
        ):
            chunks.append(
                {
                    "start": buf[0]["start"],
                    "end": buf[-1]["end"],
                    "text": " ".join(x["word"] for x in buf),
                    "words": buf,
                }
            )
            buf = []
        buf.append(w)
    if buf:
        chunks.append(
            {
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
                "text": " ".join(x["word"] for x in buf),
                "words": buf,
            }
        )

    # Rebalance 4+1 splits into 3+2 so no trailing 1-word orphan sits alone in the same phrase
    for i in range(len(chunks) - 1):
        cur, nxt = chunks[i], chunks[i + 1]
        if (
            len(cur["words"]) == max_words
            and len(nxt["words"]) == 1
            and (nxt["start"] - cur["end"]) < 0.15
            and (not cur["words"][-1]["word"] or cur["words"][-1]["word"][-1] not in ".?!")
        ):
            moved = cur["words"].pop()
            nxt["words"].insert(0, moved)
            cur["end"] = cur["words"][-1]["end"]
            cur["text"] = " ".join(x["word"] for x in cur["words"])
            nxt["start"] = nxt["words"][0]["start"]
            nxt["text"] = " ".join(x["word"] for x in nxt["words"])

    # Push dangling trailing articles/prepositions forward into the next adjacent chunk (without shrinking cur to a 1-word stub)
    for i in range(len(chunks) - 1):
        cur, nxt = chunks[i], chunks[i + 1]
        while (
            len(cur["words"]) > 2
            and len(nxt["words"]) < max_words + 1
            and (nxt["start"] - cur["end"]) < 0.25
        ):
            last_w = cur["words"][-1]["word"]
            if not last_w or last_w[-1] in ".?!,:;":
                break
            clean_last = re.sub(r"[^A-Za-z']", "", last_w).lower()
            if clean_last not in DANGLING_STOP_WORDS:
                break
            moved = cur["words"].pop()
            nxt["words"].insert(0, moved)
            cur["end"] = cur["words"][-1]["end"]
            cur["text"] = " ".join(x["word"] for x in cur["words"])
            nxt["start"] = nxt["words"][0]["start"]
            nxt["text"] = " ".join(x["word"] for x in nxt["words"])

    return chunks


def resolve_phrases(raw_phrases: list[dict], islands: list[dict], raw_dur: float, overrides: dict[str, float]) -> tuple[list[dict], str]:
    if not raw_phrases:
        fail("phrases list cannot be empty")
    all_timed = all("start" in p and "end" in p for p in raw_phrases)
    if all_timed:
        resolved = []
        for p in raw_phrases:
            resolved.append(
                {
                    "scene": str(p.get("scene") or "main"),
                    "start": float(p["start"]),
                    "end": float(p["end"]),
                    "text": str(p["text"]).strip(),
                }
            )
        return resolved, "explicit"

    # Auto-align: if detected speech islands match phrase count 1:1, map directly!
    if len(islands) == len(raw_phrases):
        resolved = []
        for p, isl in zip(raw_phrases, islands):
            resolved.append(
                {
                    "scene": str(p.get("scene") or "main"),
                    "start": float(isl["start"]),
                    "end": float(isl["end"]),
                    "text": str(p["text"]).strip(),
                }
            )
        return resolved, "silencedetect-exact"

    # Otherwise allocate across detected active speech span proportionally by phrase weight
    speech_start = islands[0]["start"] if islands else 0.0
    speech_end = islands[-1]["end"] if islands else raw_dur
    span = max(0.2, speech_end - speech_start)
    weights = []
    for p in raw_phrases:
        toks = [t for t in str(p["text"]).split() if t not in ("—", "-", "–")]
        weights.append(sum(word_weight(t, overrides) for t in toks) or 1.0)
    total_w = sum(weights) or 1.0
    cur = speech_start
    resolved = []
    for idx, (p, w) in enumerate(zip(raw_phrases, weights)):
        dur = span * (w / total_w)
        # Leave tiny 0.08s breath gap between auto-estimated phrases
        end = speech_end if idx == len(raw_phrases) - 1 else max(cur + 0.15, cur + dur - 0.08)
        resolved.append(
            {
                "scene": str(p.get("scene") or "main"),
                "start": round(cur, 3),
                "end": round(end, 3),
                "text": str(p["text"]).strip(),
            }
        )
        cur += dur
    return resolved, "proportional-fallback"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build voiceover-driven timeline and phrase-aware mobile captions")
    parser.add_argument("--vo", required=True, help="Input voiceover WAV/MP3 path")
    parser.add_argument("--detect-only", action="store_true", help="Only print detected silence gaps and speech islands")
    parser.add_argument("--phrases", help="Path to phrases JSON spec")
    parser.add_argument("--out-vo", help="Output paced & normalized (-14 LUFS) 48kHz stereo WAV path")
    parser.add_argument("--out-timeline", help="Output timeline JSON path")
    parser.add_argument("--tempo", type=float, default=1.0, help="Tempo multiplier (e.g. 1.08 for snappy creator rhythm; 0.5-2.0)")
    parser.add_argument("--end-hold", type=float, default=0.0, help="Seconds of visual hold after voiceover ends (default: 0.0 for seamless loops; use 1.0-1.8 for 16:9 explainers)")
    parser.add_argument("--skip-loudnorm", action="store_true", help="Skip loudnorm when piping output to mix_audio.py (avoids double compression)")
    parser.add_argument("--fps", type=int, default=30, help="Target video FPS (default: 30)")
    parser.add_argument("--max-caption-words", type=int, default=4, help="Max words per caption chunk (default: 4)")
    parser.add_argument("--silence-db", type=float, default=-28.0, help="Silencedetect threshold in dB (default: -28)")
    parser.add_argument("--min-silence", type=float, default=0.09, help="Silencedetect min silence duration in sec (default: 0.09)")
    args = parser.parse_args()

    vo_path = Path(args.vo).expanduser().resolve()
    if not vo_path.is_file():
        fail(f"Input voiceover not found: {vo_path}")
    if not (0.5 <= args.tempo <= 2.0):
        fail("--tempo must be between 0.5 and 2.0")

    ffmpeg_bin = require_bin("ffmpeg")
    ffprobe_bin = require_bin("ffprobe")
    raw_dur, silences, islands = detect_speech_islands(
        ffmpeg_bin, ffprobe_bin, vo_path, args.silence_db, args.min_silence
    )

    if args.detect_only:
        print(
            json.dumps(
                {
                    "ok": True,
                    "vo": str(vo_path),
                    "duration_sec": round(raw_dur, 3),
                    "silence_count": len(silences),
                    "island_count": len(islands),
                    "silences": silences,
                    "speech_islands": islands,
                },
                indent=2,
            )
        )
        return

    if not args.phrases or not args.out_vo or not args.out_timeline:
        fail("--phrases, --out-vo, and --out-timeline are required unless --detect-only is set")

    phrases_path = Path(args.phrases).expanduser().resolve()
    if not phrases_path.is_file():
        fail(f"Phrases JSON not found: {phrases_path}")
    spec = json.loads(phrases_path.read_text(encoding="utf-8"))
    if isinstance(spec, list):
        raw_phrases = spec
        overrides = {}
        extra_sfx = []
        raw_beats = {}
    else:
        raw_phrases = spec.get("phrases") or []
        overrides = {str(k): float(v) for k, v in (spec.get("syllable_overrides") or {}).items()}
        extra_sfx = spec.get("extra_sfx") or []
        raw_beats = spec.get("beats") or {}

    resolved_phrases, alignment_mode = resolve_phrases(raw_phrases, islands, raw_dur, overrides)

    # Render paced 48kHz stereo voiceover (single-pass loudnorm unless --skip-loudnorm is set)
    out_vo = Path(args.out_vo).expanduser().resolve()
    out_vo.parent.mkdir(parents=True, exist_ok=True)
    af_filters = []
    if abs(args.tempo - 1.0) > 1e-4:
        af_filters.append(f"atempo={args.tempo:.4f}")
    if not args.skip_loudnorm:
        af_filters.append("loudnorm=I=-14:TP=-1.5:LRA=9")
    ff_cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(vo_path),
    ]
    if af_filters:
        ff_cmd.extend(["-af", ",".join(af_filters)])
    ff_cmd.extend(["-ar", "48000", "-ac", "2", str(out_vo)])
    subprocess.run(ff_cmd, check=True)
    vo_dur = probe_duration(ffprobe_bin, out_vo)

    tempo = args.tempo
    words: list[dict] = []
    vo_windows: list[list[float]] = []
    scene_order: list[str] = []
    scene_bounds: dict[str, list[float]] = {}

    for p in resolved_phrases:
        s = round(p["start"] / tempo, 3)
        e = round(p["end"] / tempo, 3)
        if e <= s:
            e = round(s + 0.2, 3)
        vo_windows.append([s, e])
        sc = p["scene"]
        if sc not in scene_bounds:
            scene_order.append(sc)
            scene_bounds[sc] = [s, e]
        else:
            scene_bounds[sc][1] = max(scene_bounds[sc][1], e)

        toks = [t for t in p["text"].split() if t not in ("—", "-", "–")]
        ws = [word_weight(t, overrides) for t in toks]
        tot = sum(ws) or 1.0
        cur = s
        for t, w in zip(toks, ws):
            dur = (e - s) * (w / tot)
            words.append({"word": t, "start": round(cur, 3), "end": round(cur + dur, 3)})
            cur += dur

    chunks = build_caption_chunks(words, max_words=max(2, args.max_caption_words))
    total_dur = round(vo_dur + max(0.0, args.end_hold), 2)
    total_frames = int(round(total_dur * args.fps))

    # Place scene cuts cleanly at the midpoint of the natural silence pause between adjacent scenes
    scene_frames: dict[str, list[int]] = {}
    cut_times: list[float] = []
    prev_end_frame = 0
    for idx, sc in enumerate(scene_order):
        if idx == len(scene_order) - 1:
            end_frame = total_frames
        else:
            nxt_sc = scene_order[idx + 1]
            cur_end_sec = scene_bounds[sc][1]
            nxt_start_sec = scene_bounds[nxt_sc][0]
            cut_sec = round((cur_end_sec + nxt_start_sec) / 2.0, 3)
            cut_times.append(cut_sec)
            end_frame = max(prev_end_frame + 1, min(total_frames - 1, int(round(cut_sec * args.fps))))
        scene_frames[sc] = [prev_end_frame, end_frame]
        prev_end_frame = end_frame

    sfx_events: list[dict] = [{"type": "cut", "timeSec": round(max(0.0, ct - 0.06), 3), "amp": 0.24} for ct in cut_times]
    for ev in extra_sfx:
        if "timeSec" in ev:
            t_sec = round(float(ev["timeSec"]), 3)
        elif "rawSec" in ev:
            t_sec = round(float(ev["rawSec"]) / tempo, 3)
        else:
            continue
        sfx_events.append({"type": str(ev.get("type") or "tap"), "timeSec": t_sec, "amp": float(ev.get("amp", 0.22))})
    sfx_events.sort(key=lambda x: x["timeSec"])

    beats = {}
    for k, v in raw_beats.items():
        if k.endswith("RawSec"):
            beats[k[:-6] + "Sec"] = round(float(v) / tempo, 3)
        else:
            beats[k] = round(float(v), 3)

    timeline = {
        "fps": args.fps,
        "tempo": tempo,
        "alignmentMode": alignment_mode,
        "voDurationSec": round(vo_dur, 3),
        "totalDurationSec": total_dur,
        "totalFrames": total_frames,
        "sceneFrames": scene_frames,
        "beats": beats,
        "voActiveWindows": vo_windows,
        "sfxEvents": sfx_events,
        "captionChunks": chunks,
    }
    out_tl = Path(args.out_timeline).expanduser().resolve()
    out_tl.parent.mkdir(parents=True, exist_ok=True)
    out_tl.write_text(json.dumps(timeline, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "alignmentMode": alignment_mode,
                "outVo": str(out_vo),
                "outTimeline": str(out_tl),
                "voDurationSec": timeline["voDurationSec"],
                "totalDurationSec": timeline["totalDurationSec"],
                "totalFrames": total_frames,
                "sceneFrames": scene_frames,
                "captionCount": len(chunks),
                "sfxCount": len(sfx_events),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
