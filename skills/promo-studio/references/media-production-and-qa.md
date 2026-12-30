# Multi-Format Media Production and Fail-Closed Anti-Slop QA

Load this reference when choosing asset formats for an `opc-promo-pack/v1` bundle and verifying technical, visual-impact, and auditory QA before publishing. For viral archetypes, the 5 visual-impact laws, and `render_kinetic_video.mjs` / `compose_short.py` / `mix_audio.py` usage, also load [organic-short-video-production.md](organic-short-video-production.md).

---

## 1. Match Asset Formats to Platform Physics (Two Tracks, Zero One-Size-Fits-All Spray)

Produce only the formats that serve the currently enabled, audience-matched channels:

| Asset Tier | Target Specs | Best Served Channels | Purpose & Branding Contract |
| --- | --- | --- | --- |
| **`video_9x16` (Viral Discovery Track)** | `1080×1920 @ 30fps`, **`7–20s`** (`visual-shock-loop`, `debate-vs-proof`, `comment-reply`), H.264 `yuv420p` BT.709 `+faststart`, `audio_mode: "embedded"` (`curated`/`studio-groove`/`sfx-impact`) OR `"platform-native"` | **TikTok**, **Instagram Reels**, **YouTube Shorts** (`Related Video` → `16:9` hub), **Xiaohongshu `video-note`** (localized `zh-CN`) | Frame `0.0s` visual shock/tension (readable muted in `≤ 1.3s`), kinetic `1.0–2.6s` cuts / speed-ramps / `editorial_poster` / `ui_cursor_dive` / `live_wipe`, punchy feed color grade, single-layer native bubbles/pills, **seamless loop (`0.0s` outro)**. **ZERO** floating corner logos, **ZERO** mid-video spoken plugs, **ZERO** `2–5s` ad billboards, **ZERO** `.com`/URLs (`ocr_domain_free: true`). |
| **`video_16x9` or `4:5` (Muted-First X / Threads Cut)** | `1920×1080` or `1080×1350 @ 30fps`, **`8–15s`** (`magic-moment-silent`), `audio_mode: "muted-native"` (or crisp SFX), H.264 BT.709 `+faststart` | **X `native-video`** (default), **Threads `native-video`** | 100% comprehensible **with sound OFF**, tight full-bleed UI/3D magic moment, minimal single-layer native labels, optional clean in-UI `BrandDomain` on X (`ocr_domain_free: false` allowed on X; `true` on Threads). Link goes in `self_reply`. |
| **`video_16x9` (Search & GEO Track)** | `1920×1080 @ 30fps`, **`60–180s`**, H.264 `yuv420p` BT.709 `+faststart` + AAC + external **`.srt`** soft captions (no burned captions) | **YouTube `video`** (`GEO` search/AI citations + `Related Video` hub target for Shorts) | Complete spoken Q&A naming `BrandName` & entities aloud, legible top-corner borderless **`BrandDomain`** (`30–36px`) + clean `BrandDomain` closing card (`Link Below`), `≥ 3` chapters, Line-1 + pinned-comment `?utm_source=youtube` links. |
| **`stills` (Save-Loop Carousels & Cards)** | `4–7` uniform PNGs (`1080×1920` TikTok Photo Mode, `1080×1350` IG/Threads `4:5`, `1080×1440` XHS `3:4`, or `16:9` X 2-panel) | **TikTok Photo Mode** (co-equal first-class with native sound), **Instagram Carousels**, **Threads**, **Xiaohongshu**, **X `visual-card`**, **Reddit galleries** | Full-bleed real visuals (`≥ 85%` frame), **ZERO Slide-1 logo** on TikTok/IG/XHS carousels, subtle soft brand credit on **final slide corner only** (respecting live `search_brand_serp_verified` gate), zero dark SaaS bento cards, zero fake `1/5` badges, zero QR/`.com`/legal footers. |
| **`pin_2x3`** | `1000×1500` crisp PNG | **Pinterest Standard Pin** | Searchable visual guides/comparisons; clean `BrandDomain` corner credit allowed. |
| **`plan_only` / `blocked`** | Concrete `shotlist` (`path` omitted/null, `qa_passed: false`) | Dry-run planning or environments without capture tooling | Never treated as publish-ready media. |

---

## 2. Capture Hygiene, Safe Zones & AI Provenance

- **Block analytics beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, `cloudflareinsights`, etc.) during headless capture so recordings never pollute production traffic.
- **Full visual readiness & zero stray chrome:** wait until all canvases/fonts/images finish loading; hide cookie banners, scrollbars, debug overlays, and **crop/hide browser URL bars** on OCR-strict assets (`TikTok`, `Instagram`, `Xiaohongshu`) so `.com` never leaks into frames.
- **True `24–30 fps` capture + dynamic visual choreography:** capture sharp `1:1` `24–30 fps` JPEG frames (`quality: 92–95`) and compose studio kinetic scenes (`editorial_poster`, `ui_cursor_dive`, `live_wipe`, `callout_zoom`, `split_verdict`, `ticket_flip_pov`) via `scripts/render_kinetic_video.mjs` (or FFmpeg-only speed-ramps / `wipe_reveal` / `split_slam` via `scripts/compose_short.py`). Never stretch sparse `5–15 fps` captures with `ffmpeg`'s `framerate` linear alpha-blending filter.
- **Social safe zones (`1080×1920`):** keep native stickers/text inside `y: 220–1480px`, clear of the right `140px` action rail, core subject centered inside the middle `4:5` (`1080×1350`) crop.
- **Asset metadata flags enforced by `promo_hub.py`:** set `audio_mode` honestly (`"embedded"`, `"platform-native"`, or `"muted-native"`), `has_audio` matching the file, `ocr_domain_free: true` on TikTok/IG/Xiaohongshu assets, `qr_free: true` and `locale: "zh-CN"` on Xiaohongshu assets, and accurate AI provenance (`ai_modified: true, ai_realistic_media: false` for standard TTS over authentic product captures; `ai_realistic_media: true` ONLY for realistic synthetic people/scenes/cloned voices).

---

## 3. Mandatory Fail-Closed Dual-Sensory + Anti-Slop QA Gate

Before marking any asset `qa_passed: true`, it MUST clear **BOTH** deterministic `probe-media` checks **AND** the multimodal Visual-Impact & Anti-Slop rubric:

### Step 1 — Deterministic Probe (`promo_hub.py probe-media`)
```bash
python3 scripts/promo_hub.py probe-media \
  --file <mp4> \
  --audio-mode <embedded|platform-native|muted-native> \
  --extract-frames <qa-dir> --count 6 \
  [--extract-audio <qa-dir>/final-mix.wav]
```
Require **`warnings: []`**:
- Codec/container: `h264`, `yuv420p`, `>= 23.9 fps`, valid audio matching `--audio-mode`.
- Motion cadence (`motion_qa`): zero dropped-frame stutter (`median_dup < 30%`) and zero `framerate`-filter linear-blend ghosting (`median_blend_osc < 1.95`).
- Visual cut rhythm (`pacing_qa`, short profile `<= 45s`): `max_shot_sec <= 4.2s`, `avg_shot_sec <= 3.5s`, `cut_count >= 1` (unless `--continuous-shot` is explicitly justified for a single live interaction).
- Audio dead-air & loudness (`audio_qa`, when audio embedded): `silence_ratio <= 22%`, `max_internal_silence_sec <= 0.55s`, `trailing_silence_sec <= 1.2s`.
- Note: for clips `<= 45s`, `probe-media` automatically samples **`t = 0.10s`, `0.70s`, `1.30s`**, mid-body frames, and **`t = dur - 0.25s`** so QA always inspects the real scroll-stop hook window and loop seam.

### Step 2 — Multimodal Visual-Impact & Anti-Slop Audit (`read_file` on EVERY extracted frame + audio)
Explicitly verify all **4 binary gates** (ANY `FAIL` sets `qa_passed: false` and blocks publish):

1. **1.3-Second Muted Scroll-Stop & Visual Impact (`0.1s`, `0.7s`, `1.3s` frames, sound OFF):**
   - Does Frame `0.1s` open straight inside real visual tension, contrast, or transformation (NOT a sterile macro overview, NOT a title card, NOT a tiny phone floating on a dark polka-dot slide)?
   - Are colors/lighting punchy, full-bleed (`≥ 90%` subject), and completely clear without hearing a single word?
2. **Single-Layer Native Typography Check:**
   - At most **1–2** native text zones visible at once (FAIL if corner wordmark + vertical neon bar chyron + subtitle + bottom captions stack together, or if ALL-CAPS multi-word corporate headers or `> 25%` dark gradient curtains appear).
3. **Ad-Radar Kill List (ANY hit on viral short-form = FAIL):**
   - Persistent corner brand watermark on TikTok/IG/Shorts discovery clips.
   - Mid-video spoken brand plug (*"I pulled this up on BrandName..."*) or brochure closer VO (*"Check X free on BrandName"*).
   - Standalone `> 1.0s` closing brand billboard end-card (`Search X on Google` / `Tool on my profile` slide) on a `9:16` discovery short.
   - Synthesized elevator/Rhodes Muzak or repetitive synthetic air-brush whooshes.
   - `.com` / raw URL / QR leak (including uncropped browser address bar) on OCR-strict channels.
4. **Loop Seam & Audio Naturalness (`dur - 0.25s` vs `0.10s` + full `final-mix.wav`):**
   - Does the clip snap cleanly back to Frame 0 (or land crisp on the payoff beat with zero dead tail)?
   - If audio/VO is present: punchy modern energy aligned to visual hits, zero mispronounced artist/venue/brand names, zero buzz/clipping, and every cited number grounded in `key_facts` (`≤ 2` numbers on shorts).

**Fail closed:** unfixed or uninspected media stays `qa_passed: false` and cannot enter `send-pending`. Still-capable channels may proceed if separate QA-passed stills exist.
