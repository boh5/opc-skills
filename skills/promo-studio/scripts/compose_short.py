#!/usr/bin/env python3
"""Declarative high-impact short-form video composer for promo-studio.

Uses Python 3 standard library + ffmpeg/ffprobe only (zero npm, zero Remotion).
Eliminates ad-hoc 500-line static PNG overlay scripts and turns raw browser/3D/UI
captures into kinetic, viral-grade short videos with:
  - True 1:1 30fps speed-ramped frame remapping (zero framerate-filter blend ghosting)
  - Beat-synced scale punch-ins, impact recoil shake, and crisp luminance flash hits
  - Live animated before/after wipe reveals (wipe_reveal) & dynamic 2-panel slams (split_slam)
  - Punchy HDR/contrast feed color grading (concert-hdr / crisp-ui) without muddy dark curtains
  - Single-layer native TikTok/Reels/Shorts kinetic typography (ASS spring-pop stickers)
  - Built-in fail-closed Anti-Slop validation (blocks >2 overlapping text zones, ALL-CAPS
    multi-word corporate headers, >1.0s billboard outro holds, and dangling stop-word captions)

Usage:
  python3 scripts/compose_short.py --spec edit.json --out final-9x16.mp4 [--audio mix.wav]
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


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
ALL_CAPS_RUN_RE = re.compile(r"\b[A-Z]{2,}(?:\s+[A-Z]{2,}){2,}\b")
# Helvetica Neue / libass renders astral & color emoji codepoints as tofu boxes; keep symbols to crisp glyphs (✓ ✕ → ·)
UNSUPPORTED_EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u26FF\u2705\u274C\u2728\u2757\u2764\u2B50\uFE0F]")

GRADE_FILTERS = {
    "none": "",
    "concert-hdr": (
        "eq=contrast=1.13:brightness=0.025:saturation=1.22:gamma=1.04,"
        "unsharp=5:5:0.75:5:5:0.0"
    ),
    "crisp-ui": "eq=contrast=1.06:brightness=0.01:saturation=1.10,unsharp=3:3:0.55:3:3:0.0",
    "vibrant": "eq=contrast=1.10:brightness=0.015:saturation=1.18,unsharp=5:5:0.65:5:5:0.0",
}

XFADE_MAP = {
    "flash": "fadewhite",
    "whip_left": "slideleft",
    "whip_right": "slideright",
    "whip_up": "slideup",
    "whip_down": "slidedown",
    "zoom_in": "zoomin",
    "wipe_left": "wipeleft",
    "wipe_right": "wiperight",
    "dissolve": "fade",
}


def fail(msg: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def require_bin(name: str) -> str:
    found = shutil.which(name)
    if not found:
        fail(f"Required binary '{name}' not found on PATH")
    return found


def escape_filter_path(path: Path) -> str:
    """Escape a filesystem path for single-quoted FFmpeg filtergraph option values."""
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "'\\\\\\''")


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


def run_ffmpeg(ffmpeg_bin: str, args: list[str], label: str) -> None:
    proc = subprocess.run([ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    if proc.returncode != 0:
        fail(f"ffmpeg failed ({label}): {proc.stderr.strip()}")


def ease_value(kind: str, u: float) -> float:
    u = max(0.0, min(1.0, u))
    if kind == "fast_in_slow_out":
        # Cubic ease-out: rushes in fast, decelerates dramatically onto the subject
        return 1.0 - (1.0 - u) ** 3
    if kind == "slow_in_fast_out":
        # Cubic ease-in: holds tension then accelerates out
        return u ** 2.6
    if kind == "whip_dive":
        # S-curve with aggressive middle plunge
        return u * u * (3.0 - 2.0 * u) * 0.35 + (1.0 - (1.0 - u) ** 3.2) * 0.65
    if kind == "snap_hold":
        # Reaches 92% of move in first 45% of shot, settles crisply
        return min(1.0, 1.0 - math.exp(-5.2 * u) * (1.0 - u))
    return u


def resolve_path(base_dir: Path, raw: str) -> Path:
    p = Path(raw).expanduser()
    return p.resolve() if p.is_absolute() else (base_dir / p).resolve()


def list_frames(frames_dir: Path, pattern: str | None = None) -> list[Path]:
    if not frames_dir.is_dir():
        fail(f"frames_dir not found: {frames_dir}")
    if pattern:
        files = sorted(frames_dir.glob(pattern))
    else:
        files = sorted(p for p in frames_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not files:
        fail(f"No frame images found in {frames_dir}")
    return files


def materialize_ramped_frames(
    frames_dir: Path,
    out_dir: Path,
    *,
    out_frames: int,
    start_frame: int = 0,
    end_frame: int | None = None,
    speed_ramp: str = "linear",
    pattern: str | None = None,
) -> Path:
    """Create a 1:1 30fps symlink sequence using exact ease-remapped source frames (zero blend ghosting)."""
    all_frames = list_frames(frames_dir, pattern)
    total_src = len(all_frames)
    s0 = max(0, min(total_src - 1, start_frame))
    s1 = total_src - 1 if end_frame is None else max(0, min(total_src - 1, end_frame))
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ext = all_frames[0].suffix
    span = s1 - s0
    for i in range(out_frames):
        u = 0.0 if out_frames <= 1 else i / (out_frames - 1)
        eased = ease_value(speed_ramp, u)
        src_idx = int(round(s0 + span * eased))
        src_idx = max(0, min(total_src - 1, src_idx))
        link = out_dir / f"f-{i:04d}{ext}"
        link.symlink_to(all_frames[src_idx])
    return out_dir / f"f-%04d{ext}"


def build_source_input(
    clip_src: dict,
    base_dir: Path,
    tmp_dir: Path,
    tag: str,
    *,
    fps: int,
    out_frames: int,
) -> tuple[list[str], str]:
    """Return (ffmpeg input args, pre-trim/normalize filter chain) for a video or frames_dir source."""
    if "frames_dir" in clip_src and clip_src["frames_dir"]:
        fdir = resolve_path(base_dir, str(clip_src["frames_dir"]))
        seq_pattern = materialize_ramped_frames(
            fdir,
            tmp_dir / f"seq-{tag}",
            out_frames=out_frames,
            start_frame=int(clip_src.get("start_frame", 0)),
            end_frame=int(clip_src["end_frame"]) if clip_src.get("end_frame") is not None else None,
            speed_ramp=str(clip_src.get("speed_ramp", "linear")),
            pattern=clip_src.get("pattern"),
        )
        return ["-framerate", str(fps), "-start_number", "0", "-i", str(seq_pattern)], f"trim=end_frame={out_frames},setpts=PTS-STARTPTS"

    if "video" in clip_src and clip_src["video"]:
        vpath = resolve_path(base_dir, str(clip_src["video"]))
        if not vpath.is_file():
            fail(f"Input video not found: {vpath}")
        start_sec = float(clip_src.get("start_sec", 0.0))
        speed = float(clip_src.get("speed", 1.0))
        if speed <= 0:
            fail(f"Invalid clip speed: {speed}")
        dur_sec = out_frames / fps
        in_args = ["-ss", f"{start_sec:.3f}", "-i", str(vpath)]
        pts = f"setpts=(PTS-STARTPTS)/{speed:.4f}," if abs(speed - 1.0) > 1e-4 else "setpts=PTS-STARTPTS,"
        return in_args, f"{pts}fps={fps},trim=duration={dur_sec:.4f},setpts=PTS-STARTPTS"

    fail(f"Clip source '{tag}' must define 'frames_dir' or 'video'")
    return [], ""


def build_kinetic_crop_filter(
    w: int,
    h: int,
    *,
    fps: int,
    out_frames: int,
    zoom_start: float = 1.0,
    zoom_end: float = 1.0,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
    impact_punch: float = 0.0,
) -> str:
    """Smooth full-bleed cover scaling + dynamic zoom push + beat-hit scale slam & micro-recoil."""
    has_zoom = abs(zoom_start - 1.0) > 1e-4 or abs(zoom_end - 1.0) > 1e-4
    has_punch = impact_punch > 1e-4
    if not has_zoom and not has_punch:
        return f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"

    # Supersample to 1.45x canvas so dynamic crop-zoom & micro-shake stay razor-sharp without jitter
    max_z = max(1.0, zoom_start, zoom_end) + (0.16 * impact_punch) + 0.04
    sw = int(round((w * max_z) / 2.0)) * 2
    sh = int(round((h * max_z) / 2.0)) * 2
    n_den = max(1, out_frames - 1)

    # Ease-out cubic progress inside zoompan uses `on` (output frame index starting at 0)
    u_expr = f"min(1,on/{n_den})"
    ease_expr = f"(1-pow(1-{u_expr},3))"
    base_z = f"({zoom_start:.4f}+({zoom_end - zoom_start:.4f})*{ease_expr})"

    # Impact punch: crisp 6-frame scale slam (1 + 0.14*imp -> 1.0) + damped recoil shake
    if has_punch:
        punch_z = f"(if(lt(on,7),{0.14 * impact_punch:.4f}*pow(1-on/6,2.2),0))"
        z_expr = f"({base_z}+{punch_z})"
        shake_px = round(10.0 * impact_punch, 2)
        dx_expr = f"(if(lt(on,6),{shake_px}*sin(on*2.2)*pow(1-on/6,1.6),0))"
        dy_expr = f"(if(lt(on,6),{shake_px}*cos(on*2.5)*pow(1-on/6,1.6),0))"
    else:
        z_expr = base_z
        dx_expr = "0"
        dy_expr = "0"

    z_zp = f"max(1.0,{z_expr})"
    x_zp = f"max(0,min(iw-iw/zoom,(iw-iw/zoom)*{focus_x:.3f}+({dx_expr})))"
    y_zp = f"max(0,min(ih-ih/zoom,(ih-ih/zoom)*{focus_y:.3f}+({dy_expr})))"
    flash = (
        f",eq=brightness='if(lt(n,3),{0.16 * impact_punch:.3f}*(1-n/3),0)':eval=frame"
        if has_punch
        else ""
    )
    return (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={sw}:{sh},setsar=1,"
        f"zoompan=z='{z_zp}':x='{x_zp}':y='{y_zp}':d=1:s={w}x{h}:fps={fps}"
        f"{flash}"
    )


def render_wipe_reveal_clip(
    ffmpeg_bin: str,
    clip: dict,
    base_dir: Path,
    tmp_dir: Path,
    out_seg: Path,
    *,
    w: int,
    h: int,
    fps: int,
    grade: str,
) -> int:
    """Render a live 30fps animated split-wipe reveal comparing before vs after footage with glowing divider."""
    dur_sec = float(clip.get("duration_sec", 2.4))
    out_frames = max(6, int(round(dur_sec * fps)))
    before_in, before_pre = build_source_input(clip["before"], base_dir, tmp_dir, f"{out_seg.stem}-b", fps=fps, out_frames=out_frames)
    after_in, after_pre = build_source_input(clip["after"], base_dir, tmp_dir, f"{out_seg.stem}-a", fps=fps, out_frames=out_frames)

    direction = str(clip.get("direction", "left_to_right")).strip().lower()
    if direction not in ("left_to_right", "right_to_left", "bottom_to_top"):
        fail(f"wipe_reveal direction must be 'left_to_right', 'right_to_left', or 'bottom_to_top', got '{direction}'")
    hold_in = float(clip.get("hold_in_sec", 0.25))
    sweep_dur = max(0.35, float(clip.get("sweep_dur_sec", max(0.5, dur_sec - hold_in - 0.35))))
    bar_px = int(clip.get("divider_px", 7))
    grade_part = f",{grade}" if grade else ""

    if direction == "bottom_to_top":
        extra_tail = hold_in + sweep_dur
        bar_y = f"({h}*(1-clip((t-{hold_in:.3f})/{sweep_dur:.3f},0,1)))-{bar_px // 2}"
        fc = (
            f"[0:v]{before_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1{grade_part},"
            f"tpad=stop_mode=clone:stop_duration={extra_tail:.3f},fps={fps},settb=1/{fps}[b];"
            f"[1:v]{after_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1{grade_part},"
            f"tpad=stop_mode=clone:stop_duration={extra_tail:.3f},fps={fps},settb=1/{fps}[a];"
            f"[b][a]xfade=transition=wipeup:duration={sweep_dur:.3f}:offset={hold_in:.3f}[m];"
            f"color=c=white:s={w}x{bar_px}:r={fps}:d={dur_sec:.3f},format=yuva420p[bar];"
            f"[m][bar]overlay=x=0:y='{bar_y}':enable='between(t,{hold_in:.3f},{(hold_in + sweep_dur):.3f})':shortest=1,"
            f"trim=end_frame={out_frames},setpts=PTS-STARTPTS,format=yuv420p[v]"
        )
    else:
        # Horizontal wipe (left_to_right sweeps wiperight; right_to_left sweeps wipeleft) + live white bar
        xf_trans = "wiperight" if direction == "left_to_right" else "wipeleft"
        extra_tail = hold_in + sweep_dur
        prog = (
            f"clip((t-{hold_in:.3f})/{sweep_dur:.3f},0,1)"
            if direction == "left_to_right"
            else f"1-clip((t-{hold_in:.3f})/{sweep_dur:.3f},0,1)"
        )
        fc = (
            f"[0:v]{before_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1{grade_part},"
            f"tpad=stop_mode=clone:stop_duration={extra_tail:.3f},fps={fps},settb=1/{fps}[b];"
            f"[1:v]{after_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1{grade_part},"
            f"tpad=stop_mode=clone:stop_duration={extra_tail:.3f},fps={fps},settb=1/{fps}[a];"
            f"[b][a]xfade=transition={xf_trans}:duration={sweep_dur:.3f}:offset={hold_in:.3f}[m];"
            f"color=c=white:s={bar_px}x{h}:r={fps}:d={dur_sec:.3f},format=yuva420p[bar];"
            f"[m][bar]overlay=x='({w}*({prog}))-{bar_px // 2}':"
            f"y=0:enable='between(t,{hold_in:.3f},{(hold_in + sweep_dur):.3f})':shortest=1,"
            f"trim=end_frame={out_frames},setpts=PTS-STARTPTS,format=yuv420p[v]"
        )

    run_ffmpeg(
        ffmpeg_bin,
        [
            *before_in,
            *after_in,
            "-filter_complex",
            fc,
            "-map",
            "[v]",
            "-frames:v",
            str(out_frames),
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(out_seg),
        ],
        f"wipe_reveal:{out_seg.name}",
    )
    return out_frames


def render_split_slam_clip(
    ffmpeg_bin: str,
    clip: dict,
    base_dir: Path,
    tmp_dir: Path,
    out_seg: Path,
    *,
    w: int,
    h: int,
    fps: int,
    grade: str,
) -> int:
    """Render a dynamic 2-panel comparison where Panel B slams into the bottom half on beat."""
    dur_sec = float(clip.get("duration_sec", 2.2))
    out_frames = max(6, int(round(dur_sec * fps)))
    top_in, top_pre = build_source_input(clip["top"], base_dir, tmp_dir, f"{out_seg.stem}-t", fps=fps, out_frames=out_frames)
    bot_in, bot_pre = build_source_input(clip["bottom"], base_dir, tmp_dir, f"{out_seg.stem}-b", fps=fps, out_frames=out_frames)
    half_h = (h // 2) & ~1
    bot_h = h - half_h
    slam_sec = max(0.0, float(clip.get("slam_at_sec", 0.35)))
    slam_dur = max(0.10, float(clip.get("slam_dur_sec", 0.16)))
    grade_part = f",{grade}" if grade else ""
    bar_px = int(clip.get("divider_px", 6))

    top_crop_y = min(1.0, max(0.0, float(clip["top"].get("crop_y", 0.50))))
    bot_crop_y = min(1.0, max(0.0, float(clip["bottom"].get("crop_y", 0.50))))
    top_y_target = max(0, min(bot_h, int(round(h * top_crop_y - half_h / 2.0))))
    bot_y_src = max(0, min(h - bot_h, int(round(h * bot_crop_y - bot_h / 2.0))))

    # Bottom panel slides up rapidly from y=h -> y=half_h while top panel reframes smoothly to top_crop_y (even yuv420p split, zero black gap)
    u = f"clip((t-{slam_sec:.3f})/{slam_dur:.3f},0,1)"
    ease = f"(1-pow(1-{u},3))"
    y_top = f"-{top_y_target}*{ease}"
    y_bot = f"{half_h}+{bot_h}*pow(1-{u},3)"
    fc = (
        f"color=c=black:s={w}x{h}:r={fps}:d={dur_sec:.3f}[base];"
        f"[0:v]{top_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1{grade_part}[top_full];"
        f"[1:v]{bot_pre},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{bot_h}:0:{bot_y_src},setsar=1{grade_part}[bot];"
        f"color=c=white:s={w}x{bar_px}:r={fps}:d={dur_sec:.3f}[bar];"
        f"[base][top_full]overlay=x=0:y='{y_top}':shortest=1[t_pan];"
        f"[t_pan][bot]overlay=x=0:y='{y_bot}':shortest=1[m];"
        f"[m][bar]overlay=x=0:y='{y_bot}-{bar_px // 2}':enable='gte(t,{slam_sec:.3f})':shortest=1,"
        f"trim=end_frame={out_frames},setpts=PTS-STARTPTS,format=yuv420p[v]"
    )
    run_ffmpeg(
        ffmpeg_bin,
        [
            *top_in,
            *bot_in,
            "-filter_complex",
            fc,
            "-map",
            "[v]",
            "-frames:v",
            str(out_frames),
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(out_seg),
        ],
        f"split_slam:{out_seg.name}",
    )
    return out_frames


def render_shot_clip(
    ffmpeg_bin: str,
    clip: dict,
    base_dir: Path,
    tmp_dir: Path,
    out_seg: Path,
    *,
    w: int,
    h: int,
    fps: int,
    grade: str,
) -> int:
    dur_sec = float(clip.get("duration_sec", 2.0))
    out_frames = max(4, int(round(dur_sec * fps)))
    in_args, pre = build_source_input(clip, base_dir, tmp_dir, out_seg.stem, fps=fps, out_frames=out_frames)
    zoom = clip.get("crop_zoom") if isinstance(clip.get("crop_zoom"), dict) else {}
    imp = clip.get("impact_punch", 0.0)
    imp_val = 0.85 if imp is True else (0.0 if imp is False or imp is None else float(imp))
    kinetic = build_kinetic_crop_filter(
        w,
        h,
        fps=fps,
        out_frames=out_frames,
        zoom_start=float(zoom.get("start", 1.0)),
        zoom_end=float(zoom.get("end", 1.0)),
        focus_x=float(zoom.get("focus_x", 0.5)),
        focus_y=float(zoom.get("focus_y", 0.5)),
        impact_punch=imp_val,
    )
    grade_part = f",{grade}" if grade else ""
    vf = f"{pre},{kinetic}{grade_part},trim=end_frame={out_frames},setpts=PTS-STARTPTS,format=yuv420p"
    run_ffmpeg(
        ffmpeg_bin,
        [
            *in_args,
            "-vf",
            vf,
            "-frames:v",
            str(out_frames),
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(out_seg),
        ],
        f"shot:{out_seg.name}",
    )
    return out_frames


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    hh = cs // 360000
    mm = (cs % 360000) // 6000
    ss = (cs % 6000) // 100
    cc = cs % 100
    return f"{hh}:{mm:02d}:{ss:02d}.{cc:02d}"


def escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def validate_anti_slop(spec: dict) -> list[str]:
    errors: list[str] = []
    if spec.get("allow_slop"):
        return errors

    stickers = spec.get("stickers") or []
    captions = spec.get("caption_chunks") or spec.get("captionChunks") or []
    is_viral_short = str(spec.get("profile", "viral-short")).strip().lower() == "viral-short"

    # 1. Ban ALL-CAPS multi-word corporate headers and unsupported tofu-box emojis in stickers
    for idx, st in enumerate(stickers):
        txt = str(st.get("text") or "").strip()
        if ALL_CAPS_RUN_RE.search(txt):
            errors.append(f"stickers[{idx}] uses ALL-CAPS corporate slide header ('{txt}'); use natural sentence-case native copy")
        em = UNSUPPORTED_EMOJI_RE.search(txt)
        if em:
            errors.append(
                f"stickers[{idx}] contains color emoji '{em.group(0)}' which libass/Helvetica Neue renders as a tofu box; use crisp text or symbols (✓ ✕ → ·)"
            )
        if is_viral_short and str(st.get("role", "")).lower() in ("billboard", "outro_card"):
            dur = float(st.get("end", 0)) - float(st.get("start", 0))
            if dur > 1.0:
                errors.append(f"stickers[{idx}] closing billboard lasts {dur:.2f}s (> 1.0s kills viral completion & loop AVD)")

    # 2. Enforce max 2 simultaneous text zones at any moment (prevents 4-layer corporate chyron clutter)
    if not spec.get("allow_multi_layer"):
        intervals: list[tuple[float, float, str]] = []
        for idx, st in enumerate(stickers):
            intervals.append((float(st.get("start", 0)), float(st.get("end", 0)), f"sticker[{idx}]"))
        for idx, cc in enumerate(captions):
            intervals.append((float(cc.get("start", 0)), float(cc.get("end", 0)), f"caption[{idx}]"))
        check_points = sorted({t for s, e, _ in intervals for t in (s, (s + e) / 2.0) if e > s})
        for t in check_points:
            active = [name for s, e, name in intervals if s <= t < e]
            if len(active) > 2:
                errors.append(
                    f"Anti-slop text-zone cap violated at t={t:.2f}s: {len(active)} simultaneous text zones ({', '.join(active)}) > max 2"
                )
                break

    # 3. Ban dangling stop-word caption endings and unsupported tofu-box emojis
    for idx, cc in enumerate(captions):
        txt = str(cc.get("text") or "").strip()
        if not txt:
            continue
        em = UNSUPPORTED_EMOJI_RE.search(txt)
        if em:
            errors.append(
                f"caption_chunks[{idx}] contains color emoji '{em.group(0)}' which libass/Helvetica Neue renders as a tofu box"
            )
        words = [re.sub(r"[^A-Za-z']", "", w).lower() for w in txt.split()]
        words = [w for w in words if w]
        if len(words) >= 2 and words[-1] in DANGLING_STOP_WORDS and not txt.endswith((".", "?", "!")):
            errors.append(f"caption_chunks[{idx}] ends on dangling stop-word '{words[-1]}' ('{txt}'); rebalance chunk boundary")

    # 4. Enforce tight shot duration on viral-short profile
    if is_viral_short:
        for idx, cl in enumerate(spec.get("clips") or []):
            dur = float(cl.get("duration_sec", 0))
            if dur > 4.2 and not cl.get("continuous_interaction"):
                errors.append(
                    f"clips[{idx}] duration {dur:.2f}s > 4.2s on viral-short profile (break into punchier 1.0-2.5s visual beats or set continuous_interaction=true)"
                )

    return errors


def build_ass_file(spec: dict, out_ass: Path, *, w: int, h: int) -> bool:
    stickers = spec.get("stickers") or []
    captions = spec.get("caption_chunks") or spec.get("captionChunks") or []
    if not stickers and not captions:
        return False

    # Native TikTok / Reels / Shorts typography presets (clean sans, readable pill boxes, crisp stroke, spring pop)
    # ASS colors are &HAABBGGRR
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: PillLight,Helvetica Neue,56,&H00121418,&H00121418,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,-1,0,3,18,0,5,76,145,260,1
Style: PillDark,Helvetica Neue,52,&H00FFFFFF,&H00FFFFFF,&H2610131C,&H2610131C,-1,0,0,0,100,100,-1,0,3,16,0,5,76,145,260,1
Style: HookPunch,Helvetica Neue,70,&H00FFFFFF,&H0000FFFF,&H00090D16,&H80090D16,-1,0,0,0,100,100,-1,0,1,7,3,5,72,145,260,1
Style: VerdictBad,Helvetica Neue,50,&H00FFFFFF,&H00FFFFFF,&H102820D8,&H102820D8,-1,0,0,0,100,100,0,0,3,15,0,5,72,145,260,1
Style: VerdictGood,Helvetica Neue,50,&H000E1B12,&H000E1B12,&H106EE042,&H106EE042,-1,0,0,0,100,100,0,0,3,15,0,5,72,145,260,1
Style: QuestionBubble,Helvetica Neue,44,&H0014171F,&H0014171F,&H00F6F7F9,&H00F6F7F9,-1,0,0,0,100,100,0,0,3,22,0,5,90,155,280,1
Style: Caption,Helvetica Neue,64,&H00FFFFFF,&H0000FFFF,&H00090D16,&H80090D16,-1,0,0,0,100,100,-1,0,1,6,3,2,72,145,390,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    style_map = {
        "pill": "PillLight",
        "pill_light": "PillLight",
        "pill_dark": "PillDark",
        "hook_punch": "HookPunch",
        "verdict_bad": "VerdictBad",
        "verdict_good": "VerdictGood",
        "question_bubble": "QuestionBubble",
    }
    style_primary_bgr = {
        "PillLight": "121418",
        "PillDark": "FFFFFF",
        "HookPunch": "FFFFFF",
        "VerdictBad": "FFFFFF",
        "VerdictGood": "0E1B12",
        "QuestionBubble": "14171F",
    }
    lines: list[str] = []

    for st in stickers:
        start = float(st.get("start", 0.0))
        end = float(st.get("end", start + 1.5))
        if end <= start:
            continue
        style_name = style_map.get(str(st.get("style", "pill")).lower(), "PillLight")
        # Default safe zone positioning: centered horizontally (slightly left of right action rail on 9:16)
        default_x = int(w * (0.47 if h > w else 0.50))
        default_y = int(h * 0.24)
        x = int(st.get("x", default_x))
        y = int(st.get("y", default_y))
        font_size = st.get("font_size")
        fs_tag = f"\\fs{int(font_size)}" if font_size else ""
        # Kinetic spring-pop entrance: 82% -> 106% (0..90ms) -> 100% (90..150ms)
        pop_tag = (
            "\\fscx82\\fscy82\\t(0,90,\\fscx106\\fscy106)\\t(90,150,\\fscx100\\fscy100)"
            if st.get("pop", True)
            else ""
        )
        raw_txt = escape_ass_text(str(st.get("text", "")).strip())
        # Optional single accented substring — restore primary color ONLY (never \r, which kills \fs and \t pop)
        accent = str(st.get("accent_text") or "").strip()
        accent_color = str(st.get("accent_color") or "47E0FD").lstrip("#").upper()
        if accent and re.fullmatch(r"[0-9A-F]{6}", accent_color):
            bgr = accent_color[4:6] + accent_color[2:4] + accent_color[0:2]
            base_bgr = style_primary_bgr.get(style_name, "FFFFFF")
            esc_accent = escape_ass_text(accent)
            raw_txt = raw_txt.replace(esc_accent, f"{{\\1c&H{bgr}&}}{esc_accent}{{\\1c&H{base_bgr}&}}")
        lines.append(
            f"Dialogue: 1,{fmt_ass(start)},{fmt_ass(end)},{style_name},,0,0,0,,{{\\an5\\pos({x},{y}){fs_tag}{pop_tag}}}{raw_txt}"
        )

    for cc in captions:
        start = float(cc.get("start", 0.0))
        end = float(cc.get("end", start + 0.5))
        if end <= start:
            continue
        txt = escape_ass_text(str(cc.get("text", "")).strip())
        lines.append(
            f"Dialogue: 0,{fmt_ass(start)},{fmt_ass(end)},Caption,,0,0,0,,{{\\fscx92\\fscy92\\t(0,70,\\fscx102\\fscy102)\\t(70,120,\\fscx100\\fscy100)}}{txt}"
        )

    out_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return True


def main() -> None:
    p = argparse.ArgumentParser(description="Declarative high-impact short-form video composer for promo-studio")
    p.add_argument("--spec", required=True, help="Path to declarative edit.json")
    p.add_argument("--out", required=True, help="Output H.264 BT.709 MP4 path")
    p.add_argument("--audio", help="Optional mixed WAV/AAC audio path (omit for muted-native / platform-native video)")
    p.add_argument("--crf", type=int, default=20, help="libx264 CRF quality (default: 20)")
    p.add_argument("--maxrate", default="12M", help="libx264 max bitrate cap for web/social uploads (default: 12M)")
    args = p.parse_args()

    ffmpeg_bin = require_bin("ffmpeg")
    ffprobe_bin = require_bin("ffprobe")
    spec_path = Path(args.spec).expanduser().resolve()
    if not spec_path.is_file():
        fail(f"Edit spec not found: {spec_path}")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    base_dir = spec_path.parent

    clips = spec.get("clips")
    if not isinstance(clips, list) or not clips:
        fail("edit.json requires a non-empty 'clips' array")

    w = int(spec.get("width", 1080))
    h = int(spec.get("height", 1920))
    fps = int(spec.get("fps", 30))
    grade_key = str(spec.get("grade", "none")).strip().lower()
    if grade_key not in GRADE_FILTERS:
        fail(f"Unknown grade '{grade_key}'; expected one of {tuple(GRADE_FILTERS)}")
    grade = GRADE_FILTERS[grade_key]

    transitions = spec.get("transitions") or []
    slop_errors = validate_anti_slop(spec)
    if slop_errors:
        print(json.dumps({"ok": False, "anti_slop_errors": slop_errors}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="promo-compose-") as tmp:
        tmp_dir = Path(tmp)
        seg_paths: list[Path] = []
        seg_durs: list[float] = []

        for idx, clip in enumerate(clips):
            ctype = str(clip.get("type", "shot")).strip().lower()
            seg_out = tmp_dir / f"seg-{idx:02d}.mp4"
            if ctype == "wipe_reveal":
                render_wipe_reveal_clip(ffmpeg_bin, clip, base_dir, tmp_dir, seg_out, w=w, h=h, fps=fps, grade=grade)
            elif ctype == "split_slam":
                render_split_slam_clip(ffmpeg_bin, clip, base_dir, tmp_dir, seg_out, w=w, h=h, fps=fps, grade=grade)
            else:
                render_shot_clip(ffmpeg_bin, clip, base_dir, tmp_dir, seg_out, w=w, h=h, fps=fps, grade=grade)
            seg_paths.append(seg_out)
            seg_durs.append(probe_duration(ffprobe_bin, seg_out))

        # Join segments with optional kinetic xfade transitions (flash / whip / zoom_in) or hard beat cuts
        joined_video = tmp_dir / "joined.mp4"
        if len(seg_paths) == 1:
            shutil.copyfile(seg_paths[0], joined_video)
        else:
            has_xfade = any(
                idx < len(transitions)
                and isinstance(transitions[idx], dict)
                and str(transitions[idx].get("type", "hard")).lower() in XFADE_MAP
                for idx in range(len(seg_paths) - 1)
            )
            if not has_xfade:
                clist = tmp_dir / "concat.txt"
                clist.write_text(
                    "\n".join("file '" + str(sp).replace("'", "'\\''") + "'" for sp in seg_paths) + "\n",
                    encoding="utf-8",
                )
                run_ffmpeg(ffmpeg_bin, ["-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(joined_video)], "concat")
            else:
                # Chain xfade and hard concat transitions cleanly, preserving uniform 1/fps timebase after every join
                in_args: list[str] = []
                fc_parts: list[str] = []
                for i, sp in enumerate(seg_paths):
                    in_args.extend(["-i", str(sp)])
                    fc_parts.append(f"[{i}:v]settb=1/{fps},fps={fps}[s{i}]")
                cur_label = "[s0]"
                cur_dur = seg_durs[0]
                for i in range(len(seg_paths) - 1):
                    tr = transitions[i] if i < len(transitions) and isinstance(transitions[i], dict) else {}
                    tr_type = str(tr.get("type", "hard")).lower()
                    nxt_label = f"[x{i}]"
                    if tr_type in XFADE_MAP:
                        td = max(0.08, min(0.35, float(tr.get("duration_sec", 0.14)), cur_dur * 0.45, seg_durs[i + 1] * 0.45))
                        offset = max(0.02, cur_dur - td)
                        fc_parts.append(
                            f"{cur_label}[s{i + 1}]xfade=transition={XFADE_MAP[tr_type]}:duration={td:.3f}:offset={offset:.3f},settb=1/{fps},fps={fps}{nxt_label}"
                        )
                        cur_dur = offset + seg_durs[i + 1]
                    else:
                        # Hard join inside mixed chain via concat filter (must re-assert settb=1/fps so subsequent xfade matches)
                        fc_parts.append(f"{cur_label}[s{i + 1}]concat=n=2:v=1:a=0,settb=1/{fps},fps={fps}{nxt_label}")
                        cur_dur += seg_durs[i + 1]
                    cur_label = nxt_label
                run_ffmpeg(
                    ffmpeg_bin,
                    [
                        *in_args,
                        "-filter_complex",
                        ";".join(fc_parts),
                        "-map",
                        cur_label,
                        "-r",
                        str(fps),
                        "-c:v",
                        "libx264",
                        "-preset",
                        "fast",
                        "-crf",
                        "16",
                        "-pix_fmt",
                        "yuv420p",
                        str(joined_video),
                    ],
                    "xfade-chain",
                )

        # Burn native kinetic stickers/captions (ASS) and mux optional audio -> strict BT.709 +faststart MP4
        ass_path = tmp_dir / "overlays.ass"
        has_ass = build_ass_file(spec, ass_path, w=w, h=h)
        vf_final = f"ass=filename='{escape_filter_path(ass_path)}',format=yuv420p" if has_ass else "format=yuv420p"

        mux_args = ["-i", str(joined_video)]
        audio_path = args.audio or (str(resolve_path(base_dir, str(spec["audio"]))) if spec.get("audio") else None)
        if audio_path:
            ap = Path(audio_path).expanduser().resolve()
            if not ap.is_file():
                fail(f"Audio file not found: {ap}")
            mux_args.extend(["-i", str(ap), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest"])
        else:
            mux_args.extend(["-map", "0:v:0", "-an"])

        mux_args.extend(
            [
                "-vf",
                vf_final,
                "-r",
                str(fps),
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
                str(args.crf),
                "-maxrate",
                str(args.maxrate),
                "-bufsize",
                "24M",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(out_path),
            ]
        )
        run_ffmpeg(ffmpeg_bin, mux_args, "final-mux")

    probed_dur = float(
        subprocess.check_output(
            [ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(out_path)],
            text=True,
        ).strip()
    )
    print(
        json.dumps(
            {
                "ok": True,
                "out": str(out_path),
                "width": w,
                "height": h,
                "fps": fps,
                "grade": grade_key,
                "clip_count": len(clips),
                "duration_sec": round(probed_dur, 3),
                "has_audio": bool(audio_path),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
