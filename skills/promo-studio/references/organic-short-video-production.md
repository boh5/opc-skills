# Organic Short-Form Video Production (Remotion + Local TTS + Dual-Sensory QA)

Load this reference whenever a campaign includes a **`video_9x16`** (`1080×1920 @ 30fps`, `25–42s`) master video for YouTube Shorts, TikTok, X native video, Reddit native video, or Pinterest Video Pins.

The goal is **creator-native organic discovery**, never a corporate SaaS ad. Every pattern below is project-agnostic and applies equally to interactive 3D/map apps, creative/DIY tools, seasonal catalogs, SaaS utilities, and consumer web products.

---

## 1. Demand-First Topic Sourcing (Never Default to Generic "About My Site" Tours)

Viewers on TikTok, Shorts, and Pinterest do not search for your brand name first — they search for an **urgent upcoming event, seasonal project, comparison decision, or frustrating task happening right now**.

Before writing a script:

1. **Query the product's live public catalog / API / sitemap / seasonal hubs first** (in addition to `.agents/product-marketing.md`):
   - **Event / booking / venue / travel / sports products:** pull live upcoming items occurring in the next **3–21 days** (the peak ticket-buying, planning, and seat/route-checking search window). Prefer high-search-volume global events or multi-date runs with real visual contrast (e.g., unusual layouts, extreme angles, price-vs-experience traps).
   - **Creative / DIY / recipe / template / asset products:** pull live **seasonal / holiday collections** peaking this month (e.g., holiday crafts in December, Halloween in October, back-to-school in August) or viral trending subjects with concrete output specs (exact counts, dimensions, brand mappings, before/after transformations).
   - **SaaS / developer / utility tools:** target one concrete frustrating workflow users complain about right now, with an immediate raw-input → crisp-output visual reveal.
2. **Score candidates on three axes:**
   - **Active Search / Social Timing Window** (is someone searching this exact phrase *this week*?)
   - **Visual Contrast on a 5-Inch Phone Screen** (can a muted viewer understand the comparison or transformation in 2 seconds?)
   - **Overseas Audience Fit** (matches the target language/market and verified live HTTP `200` landing page).
3. **Ground every number in live product data:** capture exact live stats (distances, elevations, item counts, palette codes, dimensions, timing) directly from the live page or API before writing a single word of narration.

---

## 2. Organic Creator Script & Anti-Ad Rules (`25–42s`)

Reject corporate ad tropes completely:
- **Never** use announcer/commercial voiceovers, hype adjectives ("revolutionary", "game-changer"), fake mouse-cursor SaaS walkthroughs, neon dashboard frames, `"100% Free · No Login"` billboard end-cards, or static-card slideshows over buzzing pads.
- **Write like a real creator talking to a friend** (`80–115` spoken English words for `28–40s`).

### Proven 4-Beat Organic Structure

| Beat | Timing | Visual Job | Copy / Overlay Pattern |
| --- | --- | --- | --- |
| **1. Immediate Frame-0 Motion Hook** | `0–4.5s` | Full-bleed motion hero starting at **Frame 0** (live 3D sweep, blurry→crisp split wipe, or instant transformation — **never freeze `frames 0..5` on a static cover card**, which causes >70% immediate swipe-away in Shorts feeds; keep static covers strictly as separate Studio thumbnails!) | Two-piece native sticky-note sticker: compact colored context pill (e.g. `[EVENT · DATES]` or `[SEASONAL DIY]`) + bold white opinionated line (*"[Popular option] might actually be a trap."* / *"Stop squinting at blurry screenshots."*). |
| **2. Proof & Contrast Beats (2–3 scenes)** | `5–8s` each | Real captured motion, step-by-step animated build, zoom-in detail, or real before/after wipe | One clean top-left `NativeTag` (title + compact monospace live stat) + one candid reaction pill (*"fighting heads & phones"*, *"clean view right over..."*, *"exact codes counted"*). |
| **3. Multi-Way Stacked Showdown** | `3–5s` | 2-row or 3-row vertical split-stack comparing the exact options shown earlier | Highlight each row (`border` + brightness + scale) in exact sync as the narrator recaps Option A, B, and C. |
| **4. Comment-Bait + TikTok-Safe Brand-Search Close** | `4–6s` (incl. `1.2–1.6s` post-VO hold) | **Fade middle row's label/card to `opacity: 0`** before popping the centered white card | Question driving comments (*"A, B, or C? Comment yours next"*) + unmistakable **high-contrast dark brand-search pill** (`Search "BrandName"` / `• BrandName` + crisp right-side action chip like `Free 3D Views` / `Free Charts`). Mention **`BrandName`** (or `Search "BrandName"`) casually once in the closing 3s voiceover and keep a quiet top-left brand credit (`<Type> · BrandName`) throughout — **omit `.com`/TLD, `https://`, and `"link in bio"` in frames, captions, and speech** so ONE `9:16` MP4 master stays 100% safe for TikTok OCR/ASR AND converts mobile YouTube Shorts viewers via brand search (while YouTube Description Line 1 still holds the full `?utm_source=youtube` URL). Reserve a `• domain.com` pill strictly for non-TikTok-only cuts. |

---

## 3. Natural Voiceover (Local TTS) & Clean Royalty-Free Audio

### Step A — Check Host Capabilities & Generate Multi-Take Voiceover

Run the portable environment probe first:

```bash
python3 scripts/generate_local_tts.py --check-env
```

When local Apple Silicon MLX Qwen3-TTS (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16`) is available:
- **Match voice persona to the product vertical** via `--instruct` (never a commercial announcer):
  - *Events / sports / tech / travel:* relaxed 25-year-old conversational creator with dry humor and podcast intimacy.
  - *Crafts / DIY / hobbies / lifestyle:* warm, cheerful 24-year-old creator sharing a genuine tip with a friend.
- **Single-pass generation only:** generate the entire script in one pass per take (across 2 seeds such as `--seeds 42,88`) so voice timbre stays 100% consistent without jarring stitch seams.
- **Phonetic hygiene for TTS vs. clean display captions:** spell acronyms, model numbers, and brand names phonetically in the TTS input (`"G-A one"`, `"one-thirteen"`, `"Melt-Dots"`), while keeping crisp native notation (`"GA1"`, `"113"`, `"MeltDots"`) in the caption spec — and omit `"dot com"` on shared Shorts + TikTok masters so TikTok ASR hears the plain brand name rather than a domain redirect.
- **Audition every take by ear** (`read_file` on each generated WAV) and choose the most natural human delivery. Mark `ai_modified: true` and `ai_realistic_media: false` in `pack.json` when using non-impersonating AI TTS over authentic product captures (reserve `ai_realistic_media: true` only for realistic synthetic scenes, people, or cloned voices).

If local TTS is unavailable on the host, either use a user-supplied human voice recording, another authorized TTS provider, or produce a tight visual-caption-led clip with a clean royalty-free music bed (still audited by ear).

### Step B — Build Exact Pause-Aligned Timeline & Mobile Captions

Never rely on fragile remote Whisper downloads. Use `scripts/build_video_timeline.py`, which aligns directly against `ffmpeg silencedetect`:

```bash
# 1. Inspect detected silence gaps & speech islands on your chosen take
python3 scripts/build_video_timeline.py --vo ./audio/vo-take2.wav --detect-only

# 2. Build paced (-14 LUFS) voiceover + timeline.json + balanced 2-4 word captions
python3 scripts/build_video_timeline.py \
  --vo ./audio/vo-take2.wav \
  --phrases ./audio/phrases.json \
  --out-vo ./public/audio/vo.wav \
  --out-timeline ./public/audio/timeline.json \
  --tempo 1.10 \
  --end-hold 1.5
```

`build_video_timeline.py` guarantees:
- Scene cuts land cleanly inside natural silence gaps between phrases.
- Captions stay 2–4 words per chunk, **never cross sentence (`.?!`) or pause (`> 0.25s`) boundaries**, and rebalance `4+1` splits into `3+2` so zero 1-word orphan tails appear.

### Step C — Synthesize Clean Royalty-Free BGM & Subtle SFX

Never use harsh white-noise pads or cartoon slide-whistle tones. Use `scripts/generate_audio_bed.mjs` (zero npm deps):

```bash
node scripts/generate_audio_bed.mjs \
  --timeline ./public/audio/timeline.json \
  --out-music ./public/audio/music.wav \
  --out-sfx ./public/audio/sfx.wav \
  --mood chill-lofi   # chill-lofi | cozy-craft | upbeat-clean
```

In Remotion, duck `music.wav` gently beneath every `[start, end]` window in `timeline.voActiveWindows` (`0.22–0.24` open → `0.10–0.11` under speech, smooth `0.15s` ramps, `1.2s` fade-out at end).

---

## 4. Real Product Asset Capture & Offline-Proof Remotion Engineering

Keep temporary Remotion project scaffolds inside the campaign pack workspace (e.g., `<pack-dir>/remotion/` or a gitignored scratch build dir) — **never inside the installed Skill directory**.

### Clean Live Product Capture
- **Block all analytics beacons** (`google-analytics`, `googletagmanager`, `doubleclick`, `umami`, etc.) in CDP/Playwright before navigating so automated capture never pollutes production analytics.
- **Hide ALL non-canvas HUD overlays cleanly:** for full-bleed `1080×1920` WebGL/3D canvas captures, walk from `<canvas>` up to `#viewer` and hide every non-ancestor sibling node so zero stray floating dots, pills, or scrollbars leak into frames.
- **Wait for complete visual readiness:** wait `≥ 1.5s` after navigation before polling readiness flags (avoiding destroyed `about:blank` execution contexts), click Night/preferred visual themes before hiding HUD chrome, and verify canvas dimensions fill the full viewport.
- **Match clip durations to scene frames:** adjust `<Video playbackRate={...}>` gently (`0.70–1.0`) when needed so no video clip ever freezes on its last frame before a scene cut.
- **Use real structured product data whenever available:** when the product renders crisp data-driven artifacts (pixel grids, charts, diagrams, layouts), render them from the live product API/JSON at native `1080×1920` crispness rather than upscaling blurry thumbnails.

### Offline-Proof Remotion Composition Standards
1. **Zero remote font fetches inside renders:** never import `@remotion/google-fonts` in offline/proxied render pipelines (remote font CDN resets can stall or crash headless Chrome). Use clean local system typography stacks (`"SF Pro Display", "Helvetica Neue", -apple-system, BlinkMacSystemFont, sans-serif` and `"SF Mono", ui-monospace, Menlo, monospace`).
2. **Collision-free centered native captions:**
   - Container: `left: 110, right: 110`, positioned in safe lower band (`bottom: 370–430px` on `1080×1920`, keeping `≥ 110px` from left/right edges and clear of mobile bottom chrome).
   - Word spacing: `gap: "6px 22px"`, `letterSpacing: -0.5`, active speaking word `scale(1.05)` (not `>= 1.09` with tight negative tracking, which causes adjacent words to collide), crisp dark stroke (`WebkitTextStroke: "2.5px–2.8px rgba(0,0,0,0.9)"`, `paintOrder: "stroke fill"`).
   - Ensure a subtle bottom contrast gradient (`rgba(0,0,0,0.48–0.58)`) underneath captions on light/bright scenes.
3. **Zero bleed-through on stacked finale cards:**
   - When popping a centered closing card over a 3-row stacked comparison, fade out Row 2's text labels AND preview tiles (`opacity: 1 → 0`) right before the card enters (`8` frames earlier).
   - Make the closing white card symmetrically centered (`left: 60–68, right: 60–68`, `background: rgba(255,255,255,0.98)`) with the dark high-contrast **brand-search pill** (`#0b0d16`, glowing brand accent dot, bold `38–40px` `Search "BrandName"` or `BrandName`, compact right-side action badge — omitting `.com` on shared Shorts + TikTok masters so OCR never flags an off-platform domain).
   - Keep Row 3's subject clear of the caption band (offset `bottomOffset` or shift Row 3 content vertically so text never touches artwork).
4. **Standardized H.264 `yuv420p` BT.709 finalization pass:**
   - Remotion's default JPEG-frame H.264 encode can output `yuvj420p`, which triggers platform color-shift warnings. Always finalize with:
     ```bash
     ffmpeg -y -i raw.mp4 \
       -vf "format=yuv420p" -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
       -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
       -c:a copy -movflags +faststart \
       assets/<topic-slug>-9x16.mp4
     ```

---

## 5. Mandatory Dual-Sensory QA Gate (Visual + Auditory)

Before setting `qa_passed: true` on any rendered video:

1. **Run `promo_hub.py probe-media` with BOTH frame and audio extraction:**
   ```bash
   python3 scripts/promo_hub.py probe-media \
     --file <pack-dir>/assets/<video>.mp4 \
     --extract-frames <pack-dir>/qa-frames --count 6 \
     --extract-audio <pack-dir>/qa-frames/final-mix.wav
   ```
   Confirm `ok: true`, `warnings: []`, `width: 1080`, `height: 1920`, `fps: 30.0`, `video_codec: "h264"`, `pix_fmt: "yuv420p"`, `has_audio: true`, `audio_codec: "aac"`.
2. **Visually inspect EVERY extracted QA frame via `read_file`** (plus targeted scene/closing frames if any transition falls between evenly spaced samples):
   - Zero touching/colliding words in highlighted captions.
   - Zero background label/card bleed-through behind the closing brand card.
   - Zero stray HUD dots, loading spinners, or blank frames.
   - Safe-zone clearance and exact numeric match with `key_facts`.
   - Brand-search pill unmistakable at mobile thumbnail scale (with zero `.com`/URL/`link in bio` on shared TikTok masters).
3. **Audit the extracted final mixed audio (`final-mix.wav`) via `read_file`:**
   - Natural conversational human cadence (zero stiff commercial tone).
   - Clean pronunciation of brand name, domain, acronyms, and numbers.
   - Smooth music ducking under speech; zero clipping, white-noise buzz, or cartoon SFX artifacts.
4. **Fix any defect before proceeding** — never ship or mark `qa_passed: true` on uninspected or defective media.
