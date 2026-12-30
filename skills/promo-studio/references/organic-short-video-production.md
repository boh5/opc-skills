# Viral-First Short Video, Visual Impact Craft & Native Stills

Load this reference whenever designing or producing short-form videos (`9:16`, `4:5`, `16:9` muted demos) or native carousels/stills for an `opc-promo-pack/v1` campaign. Every rule below is **100% product-agnostic** — equally valid for 3D/map apps, creative/DIY tools, SaaS utilities, dev tools, and consumer guides.

---

## 1. Benchmark Real Niche Hits Mechanically (`reference-hits.md`)

Loose notes like *"casual tone"* fail because models fall back to corporate explainers. Maintain a **structured table** of 3–5 genuinely viral native posts in `<workspace>/.promo-studio/<profile>/reference-hits.md`:

| Post / Link | `duration_sec` | `frame_0_visual` | `vo_vs_text_only` | `audio_style` | `text_treatment` | `ending_type` | `why_people_commented` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Example hit | `11s` | Eye-level blocked view / chaos | Text-only (0 VO) | Trending beat drop | 1 white TikTok pill | Hard loop (`0s` outro) | Debate over whether Option A or B is worth paying for |

Every Stage 1B pitch MUST name which observed hit mechanic it is executing.

---

## 2. Stage 1B: Tension Extraction & 4 Hard Viral Archetypes (Ban Feature Tours)

Never start from *"let's show features X, Y, and Z"*. Before writing `pack.json`, extract **1** universal human tension from the live product (**Costly Mistake / Expectation vs. Reality**, **1-Tap Magic Moment**, **Counter-Intuitive Myth-Buster**, **Genuine Trade-Off Debate**, or **Real Viewer Question**), pitch **3 contrasting archetypes**, kill any pitch that reads like a changelog or brochure, and lock **1** hard contract (rotate archetypes across runs):

| Archetype (`creative.archetype`) | Target Surfaces | Duration | Spoken Words | Frame `0.0s` Rule | Ending Rule |
| --- | --- | --- | --- | --- | --- |
| **`visual-shock-loop`** | TikTok, IG Reels, YT Shorts | **`7–13s`** | **`0` VO** (or `≤ 15` words) | Visceral pain/chaos OR instant visual reveal — **100% readable muted** | **Seamless loop (`0.0s` outro)** snapping cleanly back to Frame 0 |
| **`magic-moment-silent`** | **X `native-video` (default)**, Threads, Shorts | **`8–15s`** | **`0` VO** (`muted-native` on X) | **Strictly 1** live interaction turning chaos → clarity in `< 3s`, full-bleed UI/canvas | Crisp payoff hold (`≤ 0.6s`) or seamless loop; X puts URL in `self_reply` |
| **`debate-vs-proof`** | TikTok, YT Shorts, IG Reels | **`12–20s`** | `0–42` words (jump-cut VO or text-only) | Visual clash (`A` vs `B` real trade-off, never rigged strawman) | **Sentence-bridge loop** or crisp `≤ 0.6s` stop on verdict so viewers argue in comments |
| **`comment-reply`** | TikTok (Reply-with-Video), YT Shorts, Reels | **`12–22s`** | `20–50` words (direct human reply) | Native question bubble displaying a real user comment (`promo-inbox`) | Direct visual answer, `≤ 0.6s` tail, zero commercial outro |
| **`photo-save-guide`** | **TikTok Photo Mode & IG `4:5` Carousel (co-equal first-class)** | `4–7` slides | N/A (+ native sound on TikTok) | Full-bleed visual contrast/proof on Slide 1 with **0 brand logo** | Subtle soft brand credit on **final slide corner only** (zero retention penalty on savers) |

*(Quarantine **`geo-explainer`** — `60–180s` `16:9` multi-tier walkthroughs, `.srt` captions, chapters, and persistent `BrandDomain` wordmarks — **exclusively to YouTube `16:9`**, never to viral short feeds.)*

---

## 3. The 5 Visual Impact Laws (Model Real 100K–1.6M+ View Hits, Not Raw Screen Slideshows)

Technical 30fps smoothness alone does **NOT** create scroll-stopping visual punch. Flat 1× linear pans, muddy raw canvas colors, jagged rectangular FFmpeg/ASS subtitle boxes (`BorderStyle=3`), floating phone mockups on dark slide backgrounds, and sterile spec-sheet checklists get swiped away in `< 1.0s`. Default to `scripts/render_kinetic_video.mjs` (zero-npm HTML5/CSS3/SVG + system Chrome CDP 30fps studio motion-graphics engine — real condensed display typography, smooth rounded cards, hand-drawn animated SVG arrows/circles, Screen-Studio cursor dives, glassmorphic pills, and native Apple Color Emoji with zero tofu boxes) and fall back to `scripts/compose_short.py` only when headless Chrome is unavailable:

1. **Open `0.0s` With Concrete Emotional/Price Shock or Editorial Contrast (NEVER a Sterile Establishing Overview):**
   - Scrollers decide in **`0.5–1.3s`** with sound **OFF**. Anchor to a real, verified live stake (*"$2,032 for THIS?!"*, *"POV: you dropped $2,032 on floor seats 😭"*, real messy before-state) — **never** abstract generic phrasing (*"Paid floor prices"*) or a slow CAD flyover.
   - Proven 100K–1.6M+ hit visual openings built into `render_kinetic_video.mjs`:
     - **`editorial_poster`** (SeatGeek 1.64M-view playbook): high-contrast color-block poster (`paper` `#F5F2EA` ↔ `coral` `#F06A5A` ↔ `obsidian` `#13151D`) + massive condensed display typography (`DIN Condensed` / `Avenir Next Condensed`) woven around a live rounded 3D/product video portal + animated hand-drawn SVG spin/pointer arrows + slamming `COOKED ✕` stamp recoil.
     - **`ticket_flip_pov`** (viral TikTok POV playbook): authentic Apple-Wallet/event pass card over blurred live motion snapping away with flash+recoil straight into the visual shock.
     - **`ui_cursor_dive`** (Screen Studio / live-app TikTok playbook): real live interactive product/map UI with a glossy animated cursor gliding, clicking with a glowing tap ripple, popping a frosted verdict pill, and elastic-zooming `2.5×` straight into the full-bleed payoff.
2. **Kill Linear 1× Robot Camera Speed — Use Hard Color-Block Flips, Speed-Ramps & Impact Inertia:**
   - Uniform linear browser pans feel lifeless. Alternate visual registers every `1.2–2.5s` (bright editorial poster → coral kinetic portal → live UI cursor click → full-bleed 3D live wipe → animated red SVG callout circle → split-screen debate) using `speed_ramp` (`fast_in_slow_out` / `whip_dive`), `impact_punch` scale-slam + damped camera recoil, and crisp `flash` / `whip_left` / `zoom_punch` transitions.
3. **Show Proof & Contrast Dynamically With `live_wipe`, `callout_zoom` & `split_verdict`:**
   - Use **`live_wipe`** (animated glowing divider + circular `◀▶` glass drag handle sweeping live across two moving 30fps captures), **`callout_zoom`** (animated hand-drawn red SVG ellipse + curved arrow circling the exact visual trap/payoff live on screen), and **`split_verdict`** (top shot smoothly reframing around its focal subject as bottom slams up with frosted price/verdict pills).
   - **Real product UI beats fake slides:** capture the live interactive map/UI cleanly (hiding/cropping any `.com` URL bars when targeting OCR-strict TikTok/IG feeds unless intentionally showing in-app context on X/YouTube).
4. **Punchy Feed Color Grade — Zero `1000px` Muddy Dark Gradient Curtains:**
   - Apply lightweight finishing (`grade: "concert-hdr"` for dark/lit 3D/venue footage, `"crisp-ui"` for bright web apps, `"vibrant"` for craft/visual media) plus subtle tactile film grain. **Ban** `480px` top + `520px` bottom opaque dark gradient curtains.
5. **Authentic Mobile-Native Typography (Rounded Bubbles, Frosted Glass & Real Emoji — Zero Jagged ASS Rectangles):**
   - Use **authentic TikTok fused rounded white speech-bubbles** (`style: "white_bubble"`), **clean thick-stroked TikTok Sans** (`style: "outline"`), or **frosted Apple glass pills** — rendered in HTML/CSS with real `border-radius`, soft shadows, and native `Apple Color Emoji` (never sharp-cornered ASS boxes or emoji tofu squares).
   - **Hard bans enforced by both `render_kinetic_video.mjs` & `compose_short.py`:** max `2` text zones, zero ALL-CAPS multi-word corporate slide headers, zero `> 1.0–1.2s` closing brand billboard end-cards — end cleanly on a **hard loop** or **debate split-verdict**.

---

## 4. De-Ad Conversion Strategy (High Reach + High Intent, Zero Billboards)

Do **not** stamp persistent `36–44px` wordmarks, mid-video spoken plugs, and `2.5–4s` closing billboards onto viral short-form clips — that kills swipe retention and loops. Convert viral reach organically instead:
1. **Diegetic In-UI Proof:** Show the real interactive tool/canvas working so viewers immediately feel *"I need to check MY seat / MY photo"*. On OCR-strict apps (`TikTok`, `Instagram`, `Xiaohongshu`), **crop/hide browser address bars** so zero `.com` leaks (`ocr_domain_free: true`).
2. **Comment Curiosity + Fast Pinned Q&A (`promo-inbox`):** Genuine visual surprises and fair trade-off debates trigger *"what site/app is this?"* comments — which **multiply algorithmic reach**. Reply naturally in hours 1–6 and **pin 1 crisp human Q&A reply** (respecting the live Google SERP gate `search_brand_serp_verified`: point to Profile when unverified, plain `SearchBrand` when verified top-3).
3. **Platform-Native Click Bridges:**
   - **X / warmed Threads:** `8–15s` muted-first `16:9` or `4:5` clip + linkless `main_post` + clickable `?utm_source=x|threads` in `self_reply`.
   - **YouTube Shorts:** seamless `10–18s` loop + clickable **`Related Video`** pill bridging straight to a matching `16:9` GEO video on the channel + Line-1 `?utm_source=youtube` URL.
   - **TikTok Photo Mode & IG Carousels:** zero logo on Slide 1; clean subtle soft credit on the **final slide corner only**.

---

## 5. Zero-Muzak Audio & Declarative Composition Pipeline

**Never** generate synthesized sine-wave elevator/Rhodes loops (`generate_audio_bed.mjs` is deleted). Choose one of 3 real audio paths via `scripts/mix_audio.py`:

### Path 1 — `muted-native` (Default for X `native-video` & Threads)
Skip audio completely; verify 100% of the hook, contrast, and payoff lands visually with sound OFF.

### Path 2 — `platform-native` (Top Choice for TikTok / IG Reels / Shorts Visual Loops)
Cut visuals tightly to a target BPM grid (`118–128 BPM` energetic or `96–108 BPM` moody), optionally add subtle tactile foley only, set `audio_mode: "platform-native"`, and attach a cleared native **TikTok Commercial Sound / IG Reels Audio / Shorts Sound** on upload (or mobile `prepare-only` handoff for personal accounts using trending General Music).

### Path 3 — `curated` / `studio-groove` (Standalone High-Impact Audio + Optional Expressive Creator VO)
```bash
# Option A: Real CC0 / royalty-free track aligned to the exact visual beat drop + tactile Foley SFX
python3 scripts/mix_audio.py \
  --mode curated --track /abs/path/to/cc0-beat.wav \
  --track-drop-sec 6.4 --align-drop-to 1.8 \
  --duration 12.2 --events ./work/sfx-events.json --loop \
  --out ./work/audio-mix.wav

# Option B: Modern sidechained chord-stab house/pop groove + punchy bass + tactile click/stamp/whoosh/boom SFX
python3 scripts/mix_audio.py \
  --mode studio-groove --pulse-bpm 124 --align-drop-to 1.8 \
  --duration 12.2 --events ./work/sfx-events.json --loop \
  --out ./work/audio-mix.wav
```
If adding **optional VO** (for `ticket_flip_pov`, `comment-reply`, `debate-vs-proof`, or `16:9` `geo-explainer`), keep **1 consistent speaker identity** by passing the full short script in a single `--text` + unified `--instruct` call when using Qwen3-TTS VoiceDesign:
```bash
<mlx-python> scripts/generate_local_tts.py \
  --text "Imagine dropping two thousand dollars on floor seats, just to stare at someone's ponytail..." \
  --instruct "Energetic, expressive young American creator, fast conversational pacing, crisp close studio mic" \
  --max-internal-silence 0.14 --skip-loudnorm \
  --out-dir ./work/audio --seeds 42
```
Then render the final BT.709 H.264 MP4 declaratively via **`scripts/render_kinetic_video.mjs`** (primary studio motion-graphics engine) or `scripts/compose_short.py` (FFmpeg-only fallback):
```bash
# Primary: Studio HTML5/CSS3/SVG + Headless Chrome 30fps Kinetic Engine
node scripts/render_kinetic_video.mjs \
  --spec ./work/kinetic-9x16.json \
  --audio ./work/audio-mix.wav \
  --out ./assets/<topic-slug>-9x16-social.mp4

# Fallback (headless environments without Chrome): pure Python + FFmpeg composer
python3 scripts/compose_short.py \
  --spec ./work/edit-9x16.json \
  --audio ./work/audio-mix.wav \
  --out ./assets/<topic-slug>-9x16-social.mp4
```

---

## 6. True 24–30 fps Capture Hygiene (Zero Stutter / Zero Blend Ghosting)

- Always block analytics beacons (`google-analytics`, `googletagmanager`, `umami`, `cloudflareinsights`, etc.) during headless capture and hide distracting UI chrome / URL bars.
- Capture **true 1:1 `24–30 fps`** sharp JPEG frames (`quality: 92–95`) for moving shots. Never stretch sparse `5–15 fps` captures with `ffmpeg`'s `framerate` linear alpha-blending filter (causes double-exposure ghosting). Use `render_kinetic_video.mjs` or `compose_short.py`'s `speed_ramp` to accelerate/decelerate across real sharp captured frames!

---

## 7. `16:9` YouTube GEO Explainer Track (`60–180s`, `1920×1080`)

Reserve long-form `16:9` strictly for YouTube search & AI citation (Google AI Overviews / Perplexity):
- Script `130–320` spoken words answering 1 real high-intent comparison or "how-to" query in complete, liftable sentences naming `BrandName` and target entities aloud (`--max-internal-silence 0` for natural relaxed cadence).
- Export clean external **`.srt` soft captions** (`captions_path` — do NOT burn hardcoded captions onto `16:9` frames so YouTube `CC` auto-translation works cleanly).
- Display a clean borderless top-corner **`BrandDomain`** wordmark (`30–36px`) + `BrandDomain` closing card (`Link Below`), `≥ 3` ascending chapters (`0:00` ...), Line-1 `?utm_source=youtube` URL + bulleted summary in description, and clickable `?utm_source=youtube` summary in `pinned_comment`.
