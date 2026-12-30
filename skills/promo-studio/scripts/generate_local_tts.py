#!/usr/bin/env python3
"""Optional local Apple Silicon MLX Qwen3-TTS voiceover generator & environment checker for promo-studio.

Zero hardcoded machine paths or usernames. Discovers:
  - ffmpeg / ffprobe / node
  - Local MLX Python interpreter (current python3, PROMO_MLX_PYTHON, or mlx_audio import)
  - Optional local Whisper verifier (mlx_whisper / whisper) for proper-noun pronunciation checks
  - Locally cached HuggingFace Qwen3-TTS VoiceDesign models (~/.cache/huggingface/hub)

Usage:
  1. Check local host capabilities:
     python3 scripts/generate_local_tts.py --check-env

  2. Generate tight, jump-cut voiceover takes (single script OR multi-beat JSON for energy contrast):
     <mlx-python> scripts/generate_local_tts.py \
       --text "Paid floor prices for this? Watch what happens..." \
       --instruct "A sharp, casual 24-year-old concert fan reacting to a friend..." \
       --language English \
       --out-dir ./audio \
       --seeds 42,88 \
       --max-internal-silence 0.18
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


DEFAULT_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16"


def fail(msg: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def check_env(model_id: str) -> dict:
    hf_hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    cached_qwen = []
    if hf_hub.is_dir():
        for p in sorted(hf_hub.iterdir()):
            if "qwen3-tts" in p.name.lower() or "qwen3_tts" in p.name.lower():
                cached_qwen.append(p.name)

    mlx_python_env = os.environ.get("PROMO_MLX_PYTHON")
    mlx_in_current = importlib.util.find_spec("mlx_audio") is not None
    mlx_in_env_py = False
    if mlx_python_env and Path(mlx_python_env).is_file():
        probe = subprocess.run(
            [mlx_python_env, "-c", "import mlx_audio; print('ok')"],
            capture_output=True,
            text=True,
        )
        mlx_in_env_py = probe.returncode == 0

    whisper_avail = (
        importlib.util.find_spec("mlx_whisper") is not None
        or importlib.util.find_spec("whisper") is not None
        or shutil.which("mlx_whisper") is not None
        or shutil.which("whisper") is not None
    )

    return {
        "ok": True,
        "binaries": {
            "ffmpeg": shutil.which("ffmpeg"),
            "ffprobe": shutil.which("ffprobe"),
            "node": shutil.which("node"),
        },
        "tts": {
            "default_model": model_id,
            "current_python": sys.executable,
            "mlx_audio_in_current_python": mlx_in_current,
            "promo_mlx_python_env": mlx_python_env,
            "mlx_audio_in_env_python": mlx_in_env_py,
            "whisper_verifier_available": whisper_avail,
            "cached_qwen3_tts_models": cached_qwen,
            "ready": bool((mlx_in_current or mlx_in_env_py) and shutil.which("ffmpeg")),
        },
    }


def _verify_entities_with_whisper(wav_path: Path, entities: list[str]) -> dict | None:
    if not entities:
        return None
    transcript = ""
    if importlib.util.find_spec("mlx_whisper") is not None:
        try:
            import mlx_whisper  # type: ignore

            res = mlx_whisper.transcribe(str(wav_path))
            transcript = str(res.get("text", "")).strip()
        except Exception:
            transcript = ""
    elif importlib.util.find_spec("whisper") is not None:
        try:
            import whisper  # type: ignore

            mdl = whisper.load_model("base")
            res = mdl.transcribe(str(wav_path))
            transcript = str(res.get("text", "")).strip()
        except Exception:
            transcript = ""
    if not transcript:
        return {
            "checked": False,
            "reason": "Local Whisper unavailable; listen via read_file to verify proper-noun pronunciation",
            "expected_entities": entities,
        }
    norm_tr = re.sub(r"[^\w]+", " ", transcript.lower(), flags=re.U).strip()
    missing = []
    for ent in entities:
        norm_ent = re.sub(r"[^\w]+", " ", ent.lower(), flags=re.U).strip()
        if not norm_ent:
            continue
        # Match whole word/phrase for Latin/alphanumeric entities; substring match for CJK scripts
        if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", norm_ent):
            found = norm_ent.replace(" ", "") in norm_tr.replace(" ", "")
        else:
            found = re.search(rf"(?<!\w){re.escape(norm_ent)}(?!\w)", norm_tr) is not None
        if not found:
            missing.append(ent)
    return {
        "checked": True,
        "transcript": transcript,
        "missing_entities": missing,
        "ok": len(missing) == 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Local MLX Qwen3-TTS voiceover generator and host capability probe")
    parser.add_argument("--check-env", action="store_true", help="Report local ffmpeg, node, MLX Qwen3-TTS, and Whisper readiness")
    parser.add_argument("--text", help="Inline TTS script text")
    parser.add_argument("--script-file", help="Path to plain-text TTS script file")
    parser.add_argument("--beats-json", help="Optional JSON array of {text, instruct?, temperature?, pause_after_sec?} beats for expressive energy shifts")
    parser.add_argument("--instruct", help="Natural creator voice-design prompt (avoid commercial announcer tone)")
    parser.add_argument("--language", default="English", help="TTS language (default: English)")
    parser.add_argument("--out-dir", help="Output directory for take WAV files")
    parser.add_argument("--prefix", default="vo", help="Output filename prefix (default: vo)")
    parser.add_argument("--seeds", default="42,88", help="Comma-separated random seeds for multi-take auditioning (default: 42,88)")
    parser.add_argument("--model", default=os.environ.get("PROMO_TTS_MODEL", DEFAULT_MODEL), help=f"HF model id (default: {DEFAULT_MODEL})")
    parser.add_argument("--temperature", type=float, default=0.72)
    parser.add_argument("--top-p", type=float, default=0.92)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument(
        "--max-internal-silence",
        type=float,
        default=0.18,
        help="Trim internal dead-air pauses longer than N seconds for jump-cut pacing (default: 0.18; set 0 to preserve natural pauses for 16:9 explainers)",
    )
    parser.add_argument(
        "--skip-loudnorm",
        action="store_true",
        help="Skip loudnorm here (recommended when piping into mix_audio.py so loudness normalization happens once, avoiding double compression)",
    )
    parser.add_argument(
        "--verify-entities",
        default="",
        help="Optional comma-separated proper nouns (artist/brand/venue) to verify via local Whisper if installed",
    )
    args = parser.parse_args()

    if args.check_env:
        print(json.dumps(check_env(args.model), indent=2, ensure_ascii=False))
        return

    beats: list[dict] = []
    if args.beats_json:
        bp = Path(args.beats_json).expanduser().resolve()
        if not bp.is_file():
            fail(f"Beats JSON not found: {bp}")
        loaded = json.loads(bp.read_text(encoding="utf-8"))
        if not isinstance(loaded, list) or not loaded:
            fail("--beats-json must be a non-empty JSON array")
        beats = loaded
    else:
        text = args.text
        if args.script_file:
            sp = Path(args.script_file).expanduser().resolve()
            if not sp.is_file():
                fail(f"Script file not found: {sp}")
            text = sp.read_text(encoding="utf-8").strip()
        if not text:
            fail("--text, --script-file, or --beats-json is required")
        beats = [{"text": text, "instruct": args.instruct}]

    if not args.out_dir:
        fail("--out-dir is required")
    if any(not str(b.get("instruct") or args.instruct or "").strip() for b in beats):
        fail("--instruct is required (globally or per beat)")

    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        fail("ffmpeg and ffprobe are required on PATH")

    try:
        import mlx.core as mx
        from mlx_audio.audio_io import write as audio_write
        from mlx_audio.tts.utils import load_model
    except ImportError as exc:
        fail(
            f"mlx_audio is not installed in {sys.executable}: {exc}. "
            "Invoke this script using an Apple Silicon MLX Python environment (or set PROMO_MLX_PYTHON)."
        )

    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    if not seeds:
        fail("--seeds must contain at least one integer")
    entities = [e.strip() for e in args.verify_entities.split(",") if e.strip()]

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    model = load_model(args.model)

    takes = []
    for idx, seed in enumerate(seeds, start=1):
        beat_arrays = []
        sr = None
        for b_idx, beat in enumerate(beats):
            mx.random.seed(seed)
            b_text = str(beat.get("text") or "").strip()
            b_inst = str(beat.get("instruct") or args.instruct).strip()
            b_temp = float(beat.get("temperature", args.temperature))
            if not b_text:
                continue
            chunks = []
            for seg in model.generate_voice_design(
                text=b_text,
                instruct=b_inst,
                language=args.language,
                temperature=b_temp,
                top_p=args.top_p,
                repetition_penalty=args.repetition_penalty,
            ):
                chunks.append(seg.audio)
                sr = int(seg.sample_rate)
            if not chunks or not sr:
                fail(f"TTS returned empty audio for seed={seed} beat={b_idx}")
            seg_audio = mx.concatenate(chunks, axis=0) if len(chunks) > 1 else chunks[0]
            beat_arrays.append(seg_audio)
            pause_sec = float(beat.get("pause_after_sec", 0.08 if b_idx < len(beats) - 1 else 0.0))
            if pause_sec > 0 and b_idx < len(beats) - 1:
                beat_arrays.append(mx.zeros((int(round(pause_sec * sr)),), dtype=seg_audio.dtype))

        if not beat_arrays or not sr:
            fail(f"No audio synthesized for seed={seed}")
        combined = mx.concatenate(beat_arrays, axis=0) if len(beat_arrays) > 1 else beat_arrays[0]
        raw_wav = out_dir / f"{args.prefix}-take{idx}-raw.wav"
        clean_wav = out_dir / f"{args.prefix}-take{idx}.wav"
        audio_write(str(raw_wav), combined, sr, format="wav")

        # Clean vocal conditioning: trim leading/internal dead air without chopping explicit --beats-json pauses
        af_parts = [
            "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-45dB",
        ]
        max_explicit_pause = max((float(b.get("pause_after_sec") or 0.0) for b in beats), default=0.0)
        eff_max_sil = args.max_internal_silence
        if args.beats_json and max_explicit_pause > 0 and eff_max_sil and eff_max_sil <= max_explicit_pause:
            eff_max_sil = round(max_explicit_pause + 0.05, 2)
        if eff_max_sil and eff_max_sil > 0:
            af_parts.append(
                f"silenceremove=stop_periods=-1:stop_duration={eff_max_sil:.2f}:stop_threshold=-38dB"
            )
        af_parts.extend(
            [
                "highpass=f=85",
                "equalizer=f=2900:t=q:w=1.2:g=1.5",
            ]
        )
        if not args.skip_loudnorm:
            af_parts.append("loudnorm=I=-14:TP=-1.5:LRA=9")

        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(raw_wav),
                "-af",
                ",".join(af_parts),
                "-ar",
                "48000",
                "-ac",
                "2",
                str(clean_wav),
            ],
            check=True,
        )
        raw_wav.unlink(missing_ok=True)
        dur = float(
            subprocess.check_output(
                [ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(clean_wav)],
                text=True,
            ).strip()
        )
        ent_check = _verify_entities_with_whisper(clean_wav, entities)
        takes.append(
            {
                "take": idx,
                "seed": seed,
                "path": str(clean_wav),
                "duration_sec": round(dur, 2),
                "entity_check": ent_check,
            }
        )

    print(json.dumps({"ok": True, "model": args.model, "takes": takes}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
