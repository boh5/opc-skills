# Multi-Format Media Production and Fail-Closed QA

Load this reference when producing master visual or video assets for an `opc-promo-pack/v1` campaign bundle and running mandatory visual/technical/auditory QA before distribution.

For **creator-native `9:16` short-form videos** (demand-first live topic sourcing, anti-ad scripting, Remotion composition standards, local Qwen3-TTS voiceovers, pause-aligned captions, clean royalty-free Lo-Fi/craft audio beds, and TikTok-safe brand-search closing cards), also load [organic-short-video-production.md](organic-short-video-production.md).

---

## 1. Match Asset Formats to the Topic & Enabled Channels

Produce only the formats that genuinely strengthen the chosen topic and serve the currently enabled channels:

| Asset Tier | Target Specs | Best Served Channels | Typical Use Case |
| --- | --- | --- | --- |
| **`video_9x16`** | `1080×1920 @ 30fps`, `25–42s`, H.264 `yuv420p` (BT.709 `+faststart`) + AAC | YouTube Shorts, TikTok *(default whenever `video_9x16` passes QA)*, Instagram Reels *(default when watermark-free MP4 passes QA)*, X native video, Reddit native video, Pinterest Video Pin, Chinese-localized Xiaohongshu `video-note` | Organic creator hot-takes & comparisons: live upcoming event walkthroughs, seasonal DIY builds, real before/after transformations (use plain `Search "BrandName"` overlays/VO with 0 `.com`/URLs/`link in bio` and zero third-party watermarks so one master works across Shorts, TikTok, and Instagram Reels) |
| **`video_16x9`** | `1920×1080 @ 30fps`, `30s–8m`, H.264 `yuv420p` + AAC | YouTube standard searchable video (also clickable Related Video target for Shorts), X video, Reddit builder showcase | Full tutorials, multi-section walkthroughs, honest tool comparisons |
| **`pin_2x3`** | `1000×1500` crisp PNG | Pinterest Standard Pin, vertical social cover | Searchable visual guides, pattern showcases, before/after craft cards, venue comparison cards |
| **`stills`** | `1–10` uniform PNGs (`1080×1350` `4:5`, `1080×1440` `3:4`, `1600×1600`, or `1920×1080`) | Instagram Carousels (`4:5` preferred), Xiaohongshu Image Notes (`3:4` preferred, strictly QR-free & domain-free), X multi-image cards/threads, Reddit gallery carousels, YouTube Community Posts, TikTok Photo Mode | Crisp comparison tables, step-by-step grids, multi-angle screenshots, saveable visual guides |
| **`plan_only` / `blocked`** | Concrete beat-by-beat `shotlist` (`path` omitted/null, `qa_passed: false`) | Dry-run planning or environments without capture/render tooling | Never treated as publish-ready media |

---

## 2. Clean Capture, Organic Presentation & Audio Hygiene

When capturing footage or rendering motion assets for a live web product:

- **Block analytics beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, etc.) during automated headless capture so demo recordings never pollute first-party analytics.
- **Wait for complete visual readiness:** zero loading spinners, zero skeleton placeholders, zero half-loaded WebGL/image canvases.
- **Strip distracting chrome completely:** hide cookie banners, floating debug badges, scrollbars, and non-canvas HUD siblings inside full-bleed canvas captures so zero stray dots or buttons leak into footage.
- **Avoid corporate SaaS ad tropes & keep shared `9:16` masters TikTok-safe:** do not ship tiny static cards floating in black voids, robotic announcer voiceovers, fake mouse-click tours, or loud `"100% Free · No Login"` ad billboards. Use Remotion (with offline local system fonts — never remote font CDN fetches) plus real product motion/data and an unmistakable high-contrast dark **brand-search pill** (`Search "BrandName"` / `• BrandName`) inside a native comment-driving close. For shared Shorts + TikTok `video_9x16` masters, keep frames, corner credits, captions, and voiceover strictly free of `.com`/TLD bare domains, `https://`, and `"link in bio"` so TikTok OCR/ASR never flags off-platform redirects (reserve `• domain.com` pills strictly for non-TikTok-only cuts).
- **Caption-first & mandatory clean audio mix (no silent Shorts or silent TikTok posts):** pair centered outlined 2–4 word captions (`scripts/build_video_timeline.py`, never crossing sentence pauses, spaced so highlighted words never collide) with a natural conversational voiceover (e.g., local MLX Qwen3-TTS via `scripts/generate_local_tts.py`, normalized to `-14 LUFS`) AND a clean low-passed royalty-free groove (`scripts/generate_audio_bed.mjs`, ducked gently under speech, zero harsh white-noise buzz or uncleared commercial music). Never ship a silent `video_9x16`, and when producing `stills` for TikTok Photo Mode, require attaching a native TikTok Commercial / royalty-free sound in TikTok Studio or mobile app before posting.
- **Frame-0 motion (never bake a static cover card into `frames 0..5`):** start real visual motion on Frame 0 (`0.0s`) of every `video_9x16` MP4 so vertical-feed viewers (especially YouTube Shorts) do not instinctively swipe past what looks like a static ad poster. Keep any high-contrast cover strictly as a separate `video_cover` PNG uploaded through YouTube Studio's custom thumbnail picker or Pinterest's cover selector.
- **Distinguish AI disclosure accurately (`ai_modified` vs. `ai_realistic_media`):** record `ai_modified: true` when AI imagery or AI voiceover is used (required for Pinterest and honest provenance), and set `ai_realistic_media: true` **only** when realistic AI-generated/altered scenes, people, or cloned voices appear (required for YouTube's `"Altered or synthetic content"` and TikTok's realistic AIGC toggles). Authentic 3D/UI/grid renders with non-impersonating TTS use `ai_modified: true, ai_realistic_media: false` so platforms do not over-flag genuine product footage.

---

## 3. Social Safe Zones (`1080×1920` Vertical)

For `9:16` videos shared across YouTube Shorts, TikTok, Instagram Reels, Pinterest Video Pins, and Xiaohongshu `video-note`:

- Keep top hooks/labels below `y = 120px` (`y = 220px` for strict Instagram Reels clearance; ideal band `y = 220–380px`).
- Keep bottom captions and brand pills above `y = 1500px` (clear of Instagram Reels / TikTok / Shorts description overlays and audio bars).
- Keep centered mobile captions within `left: 110px, right: 110px`, keep left-aligned tags clear of the `140px` right action rail while maintaining `≥ 48px` left padding, and keep core subjects centered inside the `4:5` (`1080×1350`) middle crop so Instagram profile grids frame cleanly.
- Never bake QR codes, `.com` footers, or third-party app watermarks (TikTok/CapCut/Douyin) into exported images or videos reused on Instagram or Xiaohongshu.

---

## 4. Mandatory Fail-Closed Dual-Sensory QA Gate

Before marking any asset `qa_passed: true` in `pack.json`:

1. **Technical probe + frame & mixed-audio extraction:**
   ```bash
   python3 scripts/promo_hub.py probe-media \
     --file <asset-path> \
     [--extract-frames <pack-dir>/qa-frames --count 6] \
     [--extract-audio <pack-dir>/qa-frames/final-mix.wav]
   ```
   Verify exact dimensions, aspect ratio, `h264`/`yuv420p` codec with zero warnings for MP4s, stable FPS, valid duration, and `has_audio: true` (`aac`) when audio is present.
2. **Mandatory visual inspection (`read_file`):**
   - Inspect **every** still/pin PNG and **every** extracted `qa-frames/frame-*.png` (plus targeted scene/closing frames if needed).
   - Confirm: zero spinners/blank frames, zero stray HUD dots, zero clipped/touching caption words, zero background label bleed-through behind closing cards, unmistakable brand-name legibility (and zero `.com`/URL/`link in bio` on shared TikTok masters), safe-zone clearance, and 100% factual numeric match with `key_facts`.
3. **Mandatory auditory inspection (`read_file` on extracted WAV):**
   - Listen to `<pack-dir>/qa-frames/final-mix.wav` (and any raw TTS takes before selection).
   - Confirm: natural non-announcer pacing, accurate pronunciation of brand/domain/acronyms/numbers, smooth BGM ducking under speech, and zero buzzing pads, clipping, or cartoon SFX artifacts.
4. **Fail-Closed Degradation Rule:**
   - If a video fails capture, visual QA, or audio QA, keep its rendered tier with `qa_passed: false` (or switch to `tier: "blocked"` and omit `path`) and **do not publish it anywhere**. `promo_hub.py validate-pack --strict-media`, `record-dispatch --status send-pending --pack-dir <dir>`, and platform linters (`--for-publish`) all enforce this gate deterministically.
   - If separate QA-passed stills (`stills` / `pin_2x3`) exist in the same pack, still-capable enabled channels (`x`, `pinterest`, `reddit`, `instagram/carousel`, `xiaohongshu/image-note`) may proceed while video-dependent dispatches (`youtube/shorts`, `tiktok/video`, `instagram/reels`, `xiaohongshu/video-note`) skip cleanly with the concrete QA reason logged.
