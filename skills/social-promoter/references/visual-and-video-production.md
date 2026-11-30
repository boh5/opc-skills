# Visual & Short-Video Asset Production and QA

Load this reference when capturing live web-product footage, assembling 9:16 vertical Reels/Shorts or 16:9 walkthroughs, creating high-craft visual comparison stills, or verifying rendered media before handoff.

---

## 1. Choose the Right Media Tier

Select the highest-impact tier that genuinely fits the product and the tools available in the current environment. Always record `media.tier` (`video_9x16`, `video_16x9`, `stills`, `plan_only`, or `blocked`) and `media.qa_passed` accurately in `kit.json` (`plan_only` and `blocked` must keep `media.qa_passed: false` and `media.files: []`, and `plan_only` must include a concrete `shotlist`).

| Tier | Format | Best Use Cases | Minimum Tooling |
| --- | --- | --- | --- |
| **Tier 1: Short-Form Video** | `1080×1920 @ 30fps` H.264/AAC (`15–28s`) and/or `1920×1080 @ 30fps` | YouTube Shorts/Video, X native video, TikTok, Reels — interactive 3D tools, photo-to-pattern transformations, live calculators, before/after demos | Headless Chrome or screen/canvas capture + `ffmpeg`/`ffprobe` (optional Remotion & local TTS) |
| **Tier 2: Showcase / Comparison Stills** | `1–4` crisp PNGs (`1600×1600`, `1080×1350`, or `1920×1080`) | X multi-image posts, Threads, YouTube thumbnail, fast daily runs where static before/after or chart proof is clearer than motion | Browser screenshot / HTML-to-PNG / native product export |
| **Tier 3: Copy + Shotlist (`plan_only` / `blocked`)** | Verified copy + concrete beat-by-beat shotlist & asset spec | Dry-run planning, CI/text-only environments, or when browser/ffmpeg is unavailable | Standard text + URL verification only |

Never invent completed media paths or claim visual QA passed if files were not generated and actually inspected.

---

## 2. Reusable 5-Beat Short-Video Storyboard (`18–25s`)

Adapted from proven overseas short-form demos across interactive web apps:

1. **Beat 1 — Visual Hook (`0–3s`):** Start directly on the most compelling visual proof (an interactive 3D view, a finished pixel/bead pattern transforming from a real photo, or a stark side-by-side comparison). Never open with a blank page, login screen, or slow brand intro.
2. **Beat 2 — Context / Setup (`3–7s`):** Show the real starting point or user decision (the 2D seating map, the raw photo upload, the real tool inputs).
3. **Beat 3 — Core Proof / Split-Screen or Transformation (`7–15s`):** Demonstrate the product's decisive advantage directly (50/50 split comparison, real-time color/grid adjustment, exact measurements or counts updating live).
4. **Beat 4 — Practical Detail or Caveat (`15–20s`):** Deliver one honest, high-utility detail buyers care about (steep upper-deck elevation, restricted-view warning, 1:1 printable PDF tiling across A4/Letter with color legend, free no-login export).
5. **Beat 5 — Clean CTA Outro (`20–24s`):** Blurred or dimmed product backdrop + crisp readable domain (`example.com`) + 3–6 word utility cue (`Free · No login`).

---

## 3. Clean Capture Hygiene (Headless Chrome / Browser)

When capturing footage or stills from a live web app:

- **Block analytics & ad beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, etc.) during automated capture so demo recordings do not pollute first-party traffic metrics.
- **Wait for full asset & canvas readiness** (no skeleton placeholders, no loading spinners, no half-loaded WebGL/image canvases).
- **Strip or hide distracting chrome** when recording pure visual footage (cookie banners, floating debug badges, scrollbars, chat widgets), while keeping real product UI legible when demonstrating a UI workflow.
- **Deterministic frame timing:** prefer smooth constant-velocity camera pans/transitions or crisp cuts over jerky live scroll captures.
- **Audio hygiene (when producing narrated/music video):**
  - Normalize narration cleanly (`-14 LUFS`, silence-trimmed) and duck ambient BGM beneath speech (`-16` to `-20 dB` relative to voice) so narration stays crisp on phone speakers.
  - Use only **royalty-free, self-synthesized, or cleared audio** to avoid YouTube Content ID / TikTok / Reels copyright claims.
  - If local TTS is unavailable or mispronounces domain terms, ship crisp **caption-led visual motion** (or procedural ambient bed only) rather than broken/robotic audio.

---

## 4. Social Safe Zones (`1080×1920` Vertical)

YouTube Shorts, TikTok, and Instagram Reels overlay UI buttons along the bottom and right edges. Keep all essential text, badges, captions, and domain CTAs inside the safe rectangle:

- **Top margin:** keep text below `y = 120px` (clear of status bars and search icons); ideal hook band `y = 140–320px`.
- **Bottom margin:** keep kinetic captions and CTA cards above `y = 1560px` (clear of channel handle, description, and audio ticker).
- **Right rail:** keep essential labels left of `x = 940px` (leave `140px` clear on the right for like/comment/share buttons).
- **Left margin:** maintain at least `44–60px` breathing room.

---

## 5. Mandatory Visual & Technical QA Gate

Run QA **before** marking any kit `ready-for-review` or asking for publish approval:

1. **Technical media probe (videos):**
   ```bash
   python3 scripts/promo_kit.py probe-media --file <video.mp4> --extract-frames <out-dir>/qa-frames --count 6
   ```
   Confirm:
   - Video codec is `h264`, pixel format `yuv420p` (broad player & mobile compatibility).
   - Dimensions match target (`1080×1920` for vertical Shorts/Reels, `1920×1080` for landscape) and FPS is stable (`24–60`, default `30`).
   - Duration matches planned chapters (every YouTube chapter timestamp must be strictly less than `duration_sec`).
   - Audio stream (`aac`) is present when audio is claimed, and non-silent.
2. **Visual inspection (EVERY still & extracted QA frame):**
   - Open every rendered PNG still and every extracted `qa-frames/frame-*.png` with an image reader (`read_file`).
   - Check specifically for:
     - Zero loading spinners, broken images, or blank canvases
     - Zero overlapping or clipped typography / safe-zone collisions
     - Exact numeric match between on-screen labels and platform copy
     - Clean contrast on both light and dark regions
3. **Fail closed:** if any frame fails visual QA, fix and re-render before handoff; never deliver broken visuals or mark `qa_passed: true` without actually inspecting the images.
