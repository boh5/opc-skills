#!/usr/bin/env python3
"""Optional local Apple Silicon MLX Qwen3-TTS voiceover generator & environment checker for promo-studio.

Zero hardcoded machine paths or usernames. Discovers:
  - ffmpeg / ffprobe / node
  - Remotion CLI (via PATH or PROMO_REMOTION_DIR)
  - Local MLX Python interpreter (current python3, PROMO_MLX_PYTHON, or mlx_audio import)
  - Locally cached HuggingFace Qwen3-TTS VoiceDesign models (~/.cache/huggingface/hub)

Usage:
  1. Check local host capabilities:
     python3 scripts/generate_local_tts.py --check-env

  2. Generate single-pass natural voiceover takes (run with the MLX-enabled Python):
     <mlx-python> scripts/generate_local_tts.py \
       --text "Going to the show? ..." \
       --instruct "A relaxed, authentic 25-year-old American creator talking casually to a friend..." \
       --language English \
       --out-dir ./audio \
       --seeds 42,88
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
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

    remotion_dir = os.environ.get("PROMO_REMOTION_DIR")
    remotion_bin = shutil.which("remotion")
    if not remotion_bin and remotion_dir:
        cand = Path(remotion_dir) / "node_modules" / ".bin" / "remotion"
        if cand.is_file():
            remotion_bin = str(cand)

    return {
        "ok": True,
        "binaries": {
            "ffmpeg": shutil.which("ffmpeg"),
            "ffprobe": shutil.which("ffprobe"),
            "node": shutil.which("node"),
            "remotion": remotion_bin,
        },
        "tts": {
            "default_model": model_id,
            "current_python": sys.executable,
            "mlx_audio_in_current_python": mlx_in_current,
            "promo_mlx_python_env": mlx_python_env,
            "mlx_audio_in_env_python": mlx_in_env_py,
            "cached_qwen3_tts_models": cached_qwen,
            "ready": bool((mlx_in_current or mlx_in_env_py) and shutil.which("ffmpeg")),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Local MLX Qwen3-TTS voiceover generator and host capability probe")
    parser.add_argument("--check-env", action="store_true", help="Report local ffmpeg, node, Remotion, and MLX Qwen3-TTS readiness")
    parser.add_argument("--text", help="Inline TTS script text")
    parser.add_argument("--script-file", help="Path to plain-text TTS script file")
    parser.add_argument("--instruct", help="Natural creator voice-design prompt (avoid commercial announcer tone)")
    parser.add_argument("--language", default="English", help="TTS language (default: English)")
    parser.add_argument("--out-dir", help="Output directory for take WAV files")
    parser.add_argument("--prefix", default="vo", help="Output filename prefix (default: vo)")
    parser.add_argument("--seeds", default="42,88", help="Comma-separated random seeds for multi-take auditioning (default: 42,88)")
    parser.add_argument("--model", default=os.environ.get("PROMO_TTS_MODEL", DEFAULT_MODEL), help=f"HF model id (default: {DEFAULT_MODEL})")
    parser.add_argument("--temperature", type=float, default=0.72)
    parser.add_argument("--top-p", type=float, default=0.92)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    args = parser.parse_args()

    if args.check_env:
        print(json.dumps(check_env(args.model), indent=2, ensure_ascii=False))
        return

    text = args.text
    if args.script_file:
        sp = Path(args.script_file).expanduser().resolve()
        if not sp.is_file():
            fail(f"Script file not found: {sp}")
        text = sp.read_text(encoding="utf-8").strip()
    if not text or not args.instruct or not args.out_dir:
        fail("--text (or --script-file), --instruct, and --out-dir are required")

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

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    model = load_model(args.model)

    takes = []
    for idx, seed in enumerate(seeds, start=1):
        mx.random.seed(seed)
        chunks = []
        sr = None
        for seg in model.generate_voice_design(
            text=text,
            instruct=args.instruct,
            language=args.language,
            temperature=args.temperature,
            top_p=args.top_p,
            repetition_penalty=args.repetition_penalty,
        ):
            chunks.append(seg.audio)
            sr = int(seg.sample_rate)
        if not chunks or not sr:
            fail(f"TTS returned empty audio for seed={seed}")
        combined = mx.concatenate(chunks, axis=0) if len(chunks) > 1 else chunks[0]
        raw_wav = out_dir / f"{args.prefix}-take{idx}-raw.wav"
        clean_wav = out_dir / f"{args.prefix}-take{idx}.wav"
        audio_write(str(raw_wav), combined, sr, format="wav")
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
                (
                    "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,"
                    "highpass=f=80,"
                    "equalizer=f=2800:t=q:w=1.2:g=1.4,"
                    "acompressor=threshold=-18dB:ratio=2.2:attack=12:release=130,"
                    "loudnorm=I=-14:TP=-1.5:LRA=8"
                ),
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
        takes.append({"take": idx, "seed": seed, "path": str(clean_wav), "duration_sec": round(dur, 2)})

    print(json.dumps({"ok": True, "model": args.model, "takes": takes}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
