# Short-Form Video (TTS + Real Capture) & Native Visual Craft

Load this reference whenever producing `video_9x16` short videos or native social visuals (`4:5` / `3:4` / `16:9` stills) for an `opc-promo-pack/v1` campaign. Everything below is product-agnostic and applies equally to web tools, interactive 3D/map apps, creative/DIY catalogs, SaaS utilities, and consumer guides.

---

## 1. Anchor to Real Niche Feeds First (`reference-hits.md`)

Do not invent "marketing aesthetics" in a vacuum. Before locking a project's visual style:
- Inspect 3–5 genuinely high-performing native posts in the project's actual niche on target platforms and save short notes (cover style, typical copy length, framing) in `<workspace>/.promo-studio/<profile>/reference-hits.md`.
- Match the visual register real users trust in that niche — **never impose one hardcoded decorative CSS template across unrelated products**.

---

## 2. Upgraded TTS Short-Form Video (`18–28s`, Real Capture + Local TTS)

Real platform data confirms that **clean product motion + natural local TTS narration** consistently clears cold-start distribution when kept tight, human, and free of `.com` spam. What kills retention is bloating videos to `40s+` of stat recitation wrapped in SaaS UI chrome.

### Core Script & Pacing Rules
- **Target length: `18–28s` (`45–70` spoken words max).** One video = **one sharp tension or contrast** (e.g. Option A vs. Option B, raw broken output vs. clean fix, frustrating old step vs. instant result). Never pack 3 tiers + a second unrelated feature into one Short.
- **Fact Ceiling (≤ 2 everyday numbers):** translate technical specs into lived human experience (*"24 flat rows of heads"* instead of *"0° flat turf at 1.2 m eye height"*; *"11 threads you barely use"* instead of *"11 orphan skeins < 25 sts"*).
- **Ban infomercial openers & forced polls:** never start with *"Going to X?"* / *"Turning a photo into Y?"* and never end every clip with *"A, B, or C? Comment below!"*. Open directly inside the frustration, surprise, or contrast.
- **Visual-first composition & native transition craft (Hero Macro → Live Glide-In → Detail Proof):**
  - **Open Frame `0–3s` on the product's most visually impressive macro / hero view:** scrollers judge visual quality in the first 0.5 seconds before reading a caption. Start on a wide, luminous, high-craft establishing shot of the product (full interactive world/canvas/hero state) — **never** open on a cramped, dark, or visually cluttered close-up that makes the product look rough. Save cluttered/flawed close-ups for the contrast proof *after* the hero view has anchored quality and spatial context.
  - **Capture native in-app spatial/interactive transitions instead of hard-reload cuts:** when the product already has smooth camera glides, zoom-to-detail transitions, hover/click reveals, or interactive sliders, record those real transitions continuously inside a single live browser session (`macro hero → smooth glide/zoom into detail → pull back out to macro → dive into the next view`). Spatial continuity looks dramatically more polished and keeps viewers effortlessly oriented.
  - **Keep overlays sleek & closing motion alive:** use lightweight, crisp minimal typography (no bulky opaque dark cards crowding the center of the frame) so real product visuals fill `≥ 85–90%` of the screen, and prefer a smooth live pull-out or active motion behind the closing wordmark rather than a dead flat static end-screen.
- **Visual cleanliness (Zero Ad-Slop HUD — without hiding the brand):**
  - **NO** bulky opaque top-left SaaS/category pill (`• 3D Tool · ...`) stamped over the video.
  - **NO** bordered monospace telemetry boxes (`~103 m · 0° FLAT · 1.2 m HIGH`).
  - **NO** white modal popup dialog fading out the video at the end.
  - Use **full-bleed real product capture / screen recording / 3D motion** from **Frame 0**, **1 clean native-style text hook** in the upper safe zone (`y: 220–400px`, `≤ 9` words), and clean centered outlined captions (`2–4` words/chunk, `bottom: 370–430px`).
- **Platform-split multi-touch brand visibility (show `BrandDomain` where allowed; use Google-unique `SearchBrand` on OCR-strict apps):**
  - Short-form feeds drop `50–75%` of viewers before the ending, and viewers who only see a generic multi-word brand phrase often mistake it for plain English text or hit competitor search results. Match on-screen branding to each platform's real enforcement boundary instead of over-applying TikTok's zero-`.com` rule everywhere:
    - **Domain-allowed visual surfaces (`YouTube 16:9`, `YouTube Shorts`, `X native-video`, `X visual-card`, `Pinterest`, `Reddit`):** display the clean site domain (**`BrandDomain`**, e.g. `example.com`, no `https://`) directly in the persistent safe-zone wordmark, thumbnails, and closing card (`BrandDomain` + `Link Below` / `Link in Reply`). Showing the domain directly in video pixels makes it unmistakable that the product is a website and cuts friction to zero (while X `main_post` tweet *text* still stays linkless and puts the clickable `?utm_source=x` link in `self_reply`).
    - **OCR-strict zero-domain surfaces (`TikTok`, `Instagram`, `Xiaohongshu`):** keep every video frame, still slide, caption, and spoken VO strictly free of `.com`/TLDs and raw URLs (`ocr_domain_free: true`). On overseas OCR-strict platforms (`TikTok`, `Instagram`), choose a **Google-unique `SearchBrand` token** matching the site's primary brand/domain stem without `.com` **AND verify live on Google that the official site ranks top-3 for `<SearchBrand>` (`search_brand_serp_verified`)**:
      - **When `search_brand_serp_verified: true`:** use **`SearchBrand` · `Search "<SearchBrand>" on Google`** on the crisp `2.2–2.8s` closing hold and naturally at the end of the caption / Line 2 (keep Line 1 a pure peer hook).
      - **When `search_brand_serp_verified: false` (not yet top-3 on Google):** **NEVER send viewers to Google** (which leaks views to competitors), and **never stuff `(on my profile)` / `(tool on my profile)` promo syntax into Line 1 of captions**. Keep Line 1 an authentic peer hook with plain `SearchBrand` placed naturally at the end of the caption, keep the short domain in Profile Bio, and close the video with a crisp `2.2–2.8s` **`SearchBrand · Tool on my profile`** hold (omitting `"link in bio"` while `bio_link_active: false`).
    - **Dual-export `9:16` from 1 capture + 1 domain-free audio pass:** whenever a run targets BOTH domain-allowed vertical channels (`X native-video`, `YouTube Shorts`) and OCR-strict channels (`TikTok`, `Instagram Reels`), capture raw frames and render/mix audio once (keep spoken VO domain-free so one audio track fits both), then composite two lightweight overlay variants:
      - `assets/<topic-slug>-9x16-web.mp4` (`ocr_domain_free: false`, for X / YouTube Shorts): safe-zone `BrandDomain` wordmark from `~2.5–3s` onward + crisp `2.2–2.8s` `BrandDomain` closing hold.
      - `assets/<topic-slug>-9x16-social.mp4` (or `assets/<topic-slug>-9x16.mp4`, `ocr_domain_free: true`, for TikTok / IG Reels): safe-zone `SearchBrand` wordmark from `~2.5–3s` onward + crisp `2.2–2.8s` closing hold (**`SearchBrand · Search "<SearchBrand>" on Google`** when `search_brand_serp_verified: true`, or **`SearchBrand · Tool on my profile`** when `search_brand_serp_verified: false`).
  - Apply the 3 retention-safe touchpoints across both vertical variants:
    1. **Keep Frame `0–2.5s` pure organic hook, then reveal a mobile-legible borderless wordmark (`~2.5–3s` onward, strictly inside safe zone):** do **NOT** stamp a prominent brand wordmark on Frame 0 where feed scrollers instantly smell an ad and swipe away. Let the first `~2.5–3s` breathe as pure native visual tension, then fade/cut in a clean **borderless** plain-text wordmark (`BrandDomain` on X/YouTube; `SearchBrand` without `.com` on TikTok/IG — bold full-contrast white text `≥ 95%` opacity with crisp dark stroke/drop-shadow, zero opaque pill/border) at mobile-legible scale (`36–44px` on `1080×1920`) strictly **inside the safe zone (`y ≥ 220px`, clear of TikTok/Reels top `For You / Following` UI bars, right `140px` action rail, and bottom caption fold)** for the remaining `85%+` of the clip.
    2. **Early-mid spoken reveal (`~4–10s`, at the payoff/solution pivot — NOT second 0):** keep `0–4s` strictly on the human problem/hook to protect retention. Mention plain `BrandName` / `SearchBrand` casually in speech right when cutting to the reveal/fix/demo (*"Pulled this up on StageVP..."* / *"Loaded it into CraftGrid and..."*) so mid-video viewers hear the tool name before drop-off.
    3. **Crisp closing hold (`2.2–2.8s`, never abrupt and never a sluggish 4s billboard):** hold a clean, uncluttered closing card over active closing motion for **`2.2–2.8s`** (pad `--end-hold 1.0`–`1.5` after the final spoken word — long enough to read clearly, short enough to avoid triggering swipe-away before loop) showing **`BrandDomain`** (`Link in Reply` / `Link Below`) on the domain-allowed variant and **`SearchBrand` + `Search "<SearchBrand>" on Google`** (when `search_brand_serp_verified: true`) or **`SearchBrand · Tool on my profile`** (when `search_brand_serp_verified: false`) on the OCR-strict variant. Never speak `"dot com"` on any audio track shared with TikTok/IG.
  - On **Xiaohongshu**, omit `"Google"` / search-engine redirect phrases as well to comply with off-platform anti-redirect rules.

### Rotate Across 3 Video Framing Setups (Avoid Repetitious-Content Filters)
1. **Macro Glide-In → A-vs-B Contrast (`18–28s`):** Frame-0 sweeping macro hero view gliding smoothly into the product (`0–4s`) → crisp reveal of the trap/bad default (`4–10s`) → clean cut or pull-out/dive-in to the clear winner with natural mid-video brand mention (`10–19s`) → `3.5–5s` 50/50 split motion or smooth macro pull-out with a crisp `2.2–2.8s` `BrandDomain` (X/YouTube) or `SearchBrand` (TikTok/IG) hold.
2. **Real Browser / Mobile Cursor Demo (`16–24s`):** Live captured screen recording (`390×844` mobile or zoomed desktop viewport) showing the actual hover, click, smooth transition, or instant output in real time + casual first-person voiceover naming the tool at the payoff + crisp closing hold.
3. **POV Friction-to-Payoff (`18–28s`):** Opens on an arresting visual contrast or hero reveal (`0–4s`), quick visual proof of the flaw, immediate glide/cut to the clean fix (`~5–10s`), finishing with a smooth pull-out and crisp closing hold.

### Adaptive YouTube Format Mix: Shorts-First Cold Start + `16:9` GEO Explainer (`60–180s`, `1920×1080`)
Shorts (`9:16`, `18–28s`) drive cold-start feed discovery, while `16:9` GEO explainers power Google Search and AI citations via the **text layer** (question-shaped title, verified `.srt` captions, `≥ 3` chapters, structured description summary, clickable pinned comment) and serve as `Related Video` bridge targets for Shorts:
- **Zero-`16:9` bootstrap:** always publish at least `1` live `16:9` GEO `video` first so search/AI indexing starts and Shorts have a clickable `Related Video` target.
- **Cold-start channels (`< 100` subscribers, once `≥ 1` live `16:9` video exists):** **lead with `shorts` (`9:16`, `18–28s`, bridged via `Related Video`)** across most slots so new channels actually reach viewers and unlock Studio Advanced Features (clickable links, `Related Video`, pinned comments). Reserve `16:9` GEO explainers selectively (`≤ 1×/week`) for flagship imminent-demand or high-search evergreen topics rather than pushing 2×/week `16:9` uploads to 0-sub feeds.
- **Established / search-traction channels (`≥ 100` subscribers or proven `16:9` search views):** scale `16:9` GEO `video` back to the majority (`≥ 2×/week` on 3×/week schedules; default on `1×/week` schedules) while keeping Shorts as a feed bridge.
- Script `130–320` spoken words answering 1 real high-intent comparison or "how to" query in complete, liftable sentences naming `BrandName` and target entities aloud.
- Reuse the same single-pass local TTS + real desktop `1920×1080` product capture + pause-aligned timeline pipeline, export BT.709 `yuv420p` + AAC `+faststart` (`assets/<topic-slug>-16x9.mp4`), and **also export a clean `.srt` subtitle file** (`captions_path`) so spoken brand names and numbers are indexed with zero auto-caption typos.
- **Keep `16:9` YouTube subtitles as external `.srt` soft captions (do NOT burn hardcoded captions onto `16:9` frames):** soft `.srt` captions let international YouTube viewers toggle `CC` auto-translation cleanly without double-caption overlap or colliding with lower-third chapter cards (whereas `9:16` vertical shorts still burn mobile captions).
- **Persistent `16:9` `BrandDomain` wordmark + clear closing CTA:** YouTube `16:9` is a domain-allowed surface — display a clean, **legible borderless `BrandDomain` wordmark (`30–36px` bold full-contrast white with dark shadow, switching to dark ink over bright/white app frames) in a clear top safe corner throughout `16:9` footage** (clear of lower-third chapter labels, app toolbars, and YouTube's bottom-right duration/controls bar), and pair the closing card (and thumbnail corner credit) with **`BrandDomain`** + `Link Below` (optionally alongside `BrandName` so viewers immediately recognize both the brand and exact URL).
- Structure `≥ 3` ascending chapters (`0:00` ...) matching sub-questions, restate the key findings as bullets in the description (under Line-1 `?utm_source=youtube` URL), and put a numbered summary + clickable `?utm_source=youtube` URL in `pinned_comment`.

---

## 3. Native Visual Principles for Stills, Carousels & Covers (`4:5`, `3:4`, `16:9`)

Instead of dark-mode Tailwind SaaS bento grids (which trigger instant ad blindness on Instagram, Xiaohongshu, and X), choose from three broad, product-agnostic native visual families — calibrated to the project's `reference-hits.md`:

1. **Real Product / Screen Capture:** Unobstructed real UI, before/after output, or mobile screenshot with 1 clear focal point (`≤ 15` words of annotation). Ideal for web tools, dev products, and X visual cards (2-panel max; ban unreadable 3-column spec matrices).
2. **Full-Bleed Visual Proof / Multi-View Collage:** Real photos, 3D views, or finished results filling `≥ 85%` of the frame with clean, high-contrast native headline typography (great for guides, comparisons, collections). Never block Slide 1 with an opaque dark box covering the middle of the image.
3. **Minimal Native Text / Note Card:** Clean light/pastel canvas (notebook, memo, whiteboard, or editorial card style matching the niche) carrying 1 punchy plain-speech line + a single accent highlight and optional small product visual. Ideal for indie-maker launch posts and tool discoveries.

**Hard Visual Bans Across All Stills & Carousels:**
- Zero `#0b0d16` dark-mode SaaS bento dashboards with neon borders and fake pill buttons (`[100 Sections]`).
- Zero fake `1/5` slide counters baked into corners (platforms render their own counters).
- Zero legal/non-affiliation footers (`不售票` / `Independent tool, not affiliated with...`) stamped onto social slides.
- Zero QR codes, `.com` export footers, or third-party watermarks (TikTok/CapCut/Douyin) on Instagram or Xiaohongshu images.
- On **overseas carousels (Instagram `4:5`):** add a clean, legible borderless plain **`SearchBrand`** wordmark (`≥ 28–34px` on `1080×1350`) on **Slide 1** (so viewers who save or stop at Slide 1 clearly read the brand) AND a clean **`Search "<SearchBrand>" on Google`** credit on the final slide corner (no `.com`, no QR, no dark box). On **Xiaohongshu (`3:4`)**, keep only a subtle plain **`BrandName`** on the final slide corner (no search-engine redirect cues). On **domain-allowed stills (`YouTube thumbnails`, `X visual-cards`, `Pinterest pins`)**, clean **`BrandDomain`** corner credits are encouraged.

---

## 4. Local TTS, Pause-Aligned Captions, BGM & Clean Render Pipeline

### Step A — Generate Single-Pass Natural Voiceover
```bash
python3 scripts/generate_local_tts.py --check-env
```
When local Apple Silicon MLX Qwen3-TTS (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16`) is available:
- Match `--instruct` to the vertical (relaxed conversational friend/creator — never a commercial announcer).
- Generate the entire `45–70` word script in **one pass** per seed (`--seeds 42,88`) so timbre stays uniform.
- Use phonetic spelling in TTS input (`"Craft-Grid"`, `"two-oh-five"`) while keeping crisp native spelling (`"CraftGrid"`, `"205"`) in captions. Never speak `"dot com"` on shared TikTok/IG masters.
- Audition every take via `read_file` and pick the most natural delivery. Set `ai_modified: true, ai_realistic_media: false` (non-impersonating narration over authentic product captures).

### Step B — Build Pause-Aligned Timeline & Clean Captions
```bash
python3 scripts/build_video_timeline.py --vo ./audio/vo-take2.wav --detect-only
python3 scripts/build_video_timeline.py \
  --vo ./audio/vo-take2.wav \
  --phrases ./audio/phrases.json \
  --out-vo ./public/audio/vo.wav \
  --out-timeline ./public/audio/timeline.json \
  --tempo 1.10 \
  --end-hold 1.2
```
Keep captions `2–4` words/chunk inside safe bounds (`left: 110, right: 110, bottom: 370–430px`), `gap: "6px 22px"`, `scale(1.05)` active word, dark stroke `2.5px rgba(0,0,0,0.9)` (`paintOrder: "stroke fill"`), and **offline local system fonts only** (never remote `@remotion/google-fonts` fetches). Use `--end-hold 1.0`–`1.5` so the closing hold (`BrandDomain` on X/YouTube; `SearchBrand` + `Search "<SearchBrand>" on Google` or `Tool on my profile` on TikTok/IG) stays cleanly readable for **`2.2–2.8s`** total without feeling like a sluggish 4-second billboard that kills replay/loop completion.

### Step C — True 24–30 fps Capture, Clean BGM & Standardized H.264 Export
```bash
node scripts/generate_audio_bed.mjs \
  --timeline ./public/audio/timeline.json \
  --out-music ./public/audio/music.wav \
  --out-sfx ./public/audio/sfx.wav \
  --mood chill-lofi   # chill-lofi | cozy-craft | upbeat-clean
```
Duck music smoothly under speech (`0.20` → `0.10`). Always block analytics beacons (`google-analytics`, `googletagmanager`, `umami`, etc.) during headless Playwright/CDP captures and hide distracting UI chrome.

**True `24–30 fps` motion capture hygiene (zero stutter / zero frame-blend ghosting):**
- **Capture `1:1` real frames (`duration_sec × 30` frames for `30 fps`, or `≥ 24 fps` native) for every moving shot.** Never capture sparse `5–15 fps` screenshots (e.g., `50–80` PNGs stretched across `8–12s`) and rely on `ffmpeg` to stretch them to `30 fps`.
- **Ban `ffmpeg`'s `framerate` filter for upsampling low-FPS captures:** `framerate=fps=30:interp_start=0:interp_end=255` performs linear pixel alpha-blending (cross-dissolving), which creates double-exposure ghosting and stepped motion judder rather than real motion. Avoid ping-pong reversing a short shot mid-clip just to fill narration duration.
- **Fast deterministic capture vs. real-time recording:** for deterministic headless browser motion (3D WebGL, canvas, SVG, or interactive web apps), capture `duration_sec × 30` stepped frames using high-quality JPEG (`format: "jpeg", quality: 92–95`, ~4–5× faster than lossless PNG per frame with zero dropped frames) and verify the browser renders every step cleanly before shooting. If using real-time `captureStream` / `MediaRecorder` / `recordVideo`, always verify actual unique frame count in `probe-media` — software VP9/WebM encoding under headless GPU load frequently drops to `15–20 fps`. For slow pans/zooms on static stills or vector maps, supersample `≥ 4×` before `zoompan` to eliminate integer pixel jitter.
- **CRF-first encoding without bitrate starvation:** finalize every MP4 to strict BT.709 `yuv420p` + AAC `+faststart` with CRF-first quality (`-crf 18`–`20`, avoiding overly tight `-maxrate` caps like `3100k` on detailed `1080p` motion footage):
```bash
ffmpeg -y -i raw.mp4 \
  -vf "format=yuv420p" -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a copy -movflags +faststart \
  assets/<topic-slug>-9x16.mp4
```

---

## 5. Mandatory Dual-Sensory QA Gate

Before setting `qa_passed: true`:
1. Run `promo_hub.py probe-media --file <mp4> --extract-frames <qa-dir> --count 6 --extract-audio <qa-dir>/final-mix.wav` (require `warnings: []`, `h264`, `yuv420p`, `aac`, `has_audio: true`, and clean `motion_qa` with zero duplicate-frame stutter or frame-blending ghosting warnings).
2. Inspect every still PNG and extracted QA frame with `read_file`: zero spinners/blank frames, zero colliding captions, zero stray HUD pills/watermark clutter, zero `.com`/QR leaks on OCR-strict assets (`TikTok`, `Instagram`, `Xiaohongshu`), clear safe-zone `BrandDomain` (YouTube/X) or `SearchBrand` + `Search "<SearchBrand>" on Google` (TikTok/IG) legibility from Frame 0 through the close, and every cited number grounded in `key_facts`.
3. Listen to `final-mix.wav` with `read_file`: natural casual delivery, accurate pronunciation, clean ducking, zero buzz/clipping.
4. Fail closed (`qa_passed: false`) on any unfixed defect.
