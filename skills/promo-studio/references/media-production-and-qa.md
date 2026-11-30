# Multi-Format Media Production and Fail-Closed QA

Load this reference when producing master visual or video assets for an `opc-promo-pack/v1` campaign bundle and running mandatory visual/technical QA before distribution.

---

## 1. Match Asset Formats to the Topic & Enabled Channels

Produce only the formats that genuinely strengthen the chosen topic and serve the currently enabled channels:

| Asset Tier | Target Specs | Best Served Channels | Typical Use Case |
| --- | --- | --- | --- |
| **`video_9x16`** | `1080×1920 @ 30fps`, `15–45s`, H.264 `yuv420p` + AAC | YouTube Shorts, TikTok, X native video, Reddit native video, Pinterest Video Pin | Interactive 3D walkthroughs, photo-to-pattern transformations, live before/after comparisons |
| **`video_16x9`** | `1920×1080 @ 30fps`, `30s–8m`, H.264 `yuv420p` + AAC | YouTube standard searchable video (also clickable Related Video target for Shorts), X video, Reddit builder showcase | Full tutorials, multi-section walkthroughs, honest tool comparisons |
| **`pin_2x3`** | `1000×1500` crisp PNG | Pinterest Standard Pin, vertical social cover | Searchable visual guides, pattern showcases, before/after craft cards, venue comparison cards |
| **`stills`** | `1–4` uniform PNGs (`1600×1600`, `1080×1350`, or `1920×1080`) | X multi-image cards/threads, Reddit gallery carousels, YouTube Community Posts, TikTok Photo Mode | Crisp comparison tables, step-by-step grids, multi-angle screenshots |
| **`plan_only` / `blocked`** | Concrete beat-by-beat `shotlist` (`path` omitted/null, `qa_passed: false`) | Dry-run planning or environments without capture/render tooling | Never treated as publish-ready media |

---

## 2. Clean Capture & Audio Hygiene

When capturing footage or screenshots from a live web product:

- **Block analytics beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, etc.) during automated headless capture so demo recordings never pollute first-party analytics.
- **Wait for complete visual readiness:** zero loading spinners, zero skeleton placeholders, zero half-loaded WebGL/image canvases.
- **Strip distracting chrome** (cookie banners, floating debug badges, scrollbars) while keeping essential product affordances legible when teaching a workflow.
- **Caption-first & sound-off clarity:** 80%+ of mobile social feeds start muted — pair concise readable overlays with clean visuals; if using narration, normalize to `-14 LUFS`, trim dead silence, duck royalty-free/synthesized BGM underneath (`-16` to `-20 dB`), and never use uncleared commercial music.
- **Mark AI-modified media honestly:** set `ai_modified: true` on any asset that contains AI-generated imagery or AI voiceover so platforms with mandatory AI disclosure toggles (such as Pinterest and YouTube) disclose accurately.

---

## 3. Social Safe Zones (`1080×1920` Vertical)

For `9:16` videos shared across YouTube Shorts, TikTok, and Pinterest Video Pins:

- Keep top hooks/labels below `y = 120px` (ideal band `y = 140–320px`).
- Keep bottom captions and domain CTAs above `y = 1560px` (clear of mobile description overlays and audio bars).
- Keep all key labels left of `x = 940px` (leave `140px` right rail clear for like/comment/share icons) and maintain `≥ 48px` left padding.

---

## 4. Mandatory Fail-Closed QA Gate

Before marking any asset `qa_passed: true` in `pack.json`:

1. **Technical probe:**
   ```bash
   python3 scripts/promo_hub.py probe-media --file <asset-path> [--extract-frames <pack-dir>/qa-frames --count 6]
   ```
   Verify exact dimensions, aspect ratio, `h264`/`yuv420p` codec for MP4s, stable FPS, and valid duration.
2. **Mandatory visual inspection (`read_file`):**
   - Inspect **every** still/pin PNG and **every** extracted `qa-frames/frame-*.png`.
   - Confirm: zero spinners/blank frames, zero clipped/overlapping typography, safe-zone clearance, legible contrast at mobile thumbnail size, and 100% factual numeric match with `key_facts`.
3. **Fail-Closed Degradation Rule:**
   - If a video fails capture or visual QA, keep its rendered tier with `qa_passed: false` (or switch to `tier: "blocked"` and omit `path`) and **do not publish it anywhere**. `promo_hub.py validate-pack --strict-media`, `record-dispatch --status send-pending --pack-dir <dir>`, and platform linters (`--for-publish`) all enforce this gate deterministically.
   - If separate QA-passed stills (`stills` / `pin_2x3`) exist in the same pack, still-capable enabled channels (`x`, `pinterest`, `reddit`) may proceed while video-dependent channels (`youtube`, `tiktok`) skip cleanly with the concrete QA reason logged.
