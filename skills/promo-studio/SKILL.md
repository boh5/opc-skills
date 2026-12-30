---
name: promo-studio
description: >-
  Orchestrate cross-platform product promotion: toggle channel switches (enabled/paused/disabled), manage per-project account bindings and shared-account pacing, verify live URLs, and build/QA viral-first, high-impact non-duplicate master packs (opc-promo-pack/v1) for the 8 platform promoter Skills. Do not use for standalone platform copy/posting, personal X drafting (x-post-writer), Douyin explainers, or backlink submissions.
metadata:
  version: "0.19.0"
---

# Promo Studio

Create native feed hits that actually spread — **not 24-second corporate product commercials**. `promo-studio` separates **operations & safety** (`promo_hub.py`, channel locks, `accounts.json`, shared-account 72h pacing, live HTTP `200` verification, fail-closed media/anti-slop QA) from **viral-first creative authoring** (raw-material visual discovery → anti-ad pitch kill gate → kinetic high-impact visual cuts & platform-native audio).

## Stage 1 — Ops preflight, raw visual discovery & anti-ad pitch gate

Read the project's own source of truth (`.agents/product-marketing.md`, `AGENTS.md`, live `/llms.txt`, sitemap, or catalog). Never import another project's facts or fabricate claims.

1. **Check channel switches, bindings, and shared-account pacing first:**
   ```bash
   python3 scripts/promo_hub.py channels --workspace <abs-path> --profile <slug> [--channel-locks <shared-locks.json>]
   ```
   - Skip any `paused` or `disabled` channel (local OR shared lock). Pausing one channel never halts healthy channels.
   - Enforce confirmed `accounts.json` bindings (`promo_hub.py accounts` / `account-set`) before any live publish — never silently switch login accounts or auto-create channels.
   - When multiple projects share one personal account (`channel_mode: "shared-account"`), enforce combined cross-project caps via `promo_hub.py account-pacing-set` (staggered weekdays ≥ 72h apart; `send-pending` fails closed if cooling down).
   - **Protect account vertical purity on algorithmic short-form feeds (`TikTok`, `Instagram`):** dedicate one primary vertical per short-form account so mixed niches do not reset distribution into the 200-view pool.
2. **Stage 1A — Raw Material Discovery (verify truth + inspectable visual shock moments):**
   - Pick **1 high-intent, timely topic** anchored to the project's primary commercial vertical, enforcing an **Active-Demand Window** (`≤ 14` days of an event/launch or active presale/on-sale peak when applicable; skip major holiday dead-hours). Check cooldown via `promo_hub.py check-candidate --cooldown-days 14 [--format <fmt>]` (`--format` lets YouTube `shorts` bridge immediately to a newly published `16:9` `video` on the same URL).
   - Check `promo-inbox` (`inbox_hub.py feedback-report --days 14`) when present to prioritize recurring real viewer questions and TikTok Reply-with-Video candidates.
   - Route markets honestly via `audience_locales` (never force-translate irrelevant foreign topics into Xiaohongshu).
   - Verify URLs live (`promo_hub.py verify-urls <url1> ...`, HTTP `200`, canonical UTM-free in `pack.json`).
   - **Anchor to real niche hits (`reference-hits.md`):** maintain a structured benchmark table in `<workspace>/.promo-studio/<profile>/reference-hits.md` capturing `duration_sec | frame_0_visual | vo_vs_text_only | audio_style | text_treatment | ending_type | why_people_commented` from 3–5 genuinely viral native posts in the niche.
3. **Stage 1B — Creative Pitch & Anti-Ad Kill Gate (BEFORE writing `pack.json`):**
   - Reject feature-tour / changelog framing (*"show features A, B, and C"*). Extract **1** concrete human tension from the live product (costly mistake / expectation vs. reality, 1-tap magic moment, myth-buster, genuine trade-off debate, or real viewer question) and pitch **3 contrasting archetypes** grounded in real visual moments you can actually capture.
   - Kill whichever pitches read like a press release, spec sheet, or corporate demo. Lock **1** winning beat sheet (rotating archetypes so consecutive runs never repeat the same format) and cite which `reference-hits.md` pattern it executes.
4. **Stage 1C — Emit `pack.json` (`opc-promo-pack/v1`) around the winning beat sheet:**
   - Populate `creative: { archetype, visual_hook_0_1s, hook_angle, conversion_mode, persona }`.
   - **`key_facts` is strictly a Fact Ceiling** (`0–2` everyday numbers naturally in short-form; never recite bullets like a benchmark report).
   - **Quarantine `disclosures`:** bottom of YouTube descriptions and the website only — never inside X, Threads, TikTok, Instagram, or Xiaohongshu captions or slides.

## Stage 2 — Split-track media production (Viral Discovery vs. GEO Search) & fail-closed QA

Load [organic-short-video-production.md](references/organic-short-video-production.md) and [media-production-and-qa.md](references/media-production-and-qa.md) before capturing or editing media.

- **Isolate writing from compliance clutter:** pass ONLY the compact creative brief (`creative`, `brand_name`, `fact_ceiling`, `reference-hits.md` row) + each platform's concise voice guide — zero `accounts.json`, zero DOM runbooks, zero legal boilerplate. Add `review_translation` only afterward in review mode.
- **Stop spraying one 24-second corporate TTS ad across every feed — split by track and platform physics:**
  - **Track 1 — Viral Discovery Track (`TikTok`, `Instagram Reels`, `YouTube Shorts`, `X`, `Threads`):**
    - Choose an explicit hard-contract archetype (`visual-shock-loop` `7–13s`, `magic-moment-silent` `8–15s`, `debate-vs-proof` `12–20s`, `comment-reply` `12–22s`, or co-equal `photo-save-guide` `4–7` slides on TikTok Photo Mode & IG `4:5` Carousels).
    - **Zero ad-packaging on short discovery video:** **0** persistent corner logo chyrons, **0** scripted mid-video brand plugs, **0** `2–5s` closing brand billboards, **0** ALL-CAPS PowerPoint headers, **0** floating phone mockups on dark polka-dot slides, **0** `1000px` muddy dark gradient curtains, and **0** synthesized elevator Muzak.
    - **Mandatory Visual Impact Craft (rendered via `scripts/render_kinetic_video.mjs` for studio HTML5/CSS/SVG motion graphics, or `scripts/compose_short.py` for lightweight FFmpeg-only cuts):** open **Frame `0.0s`** directly inside concrete financial/emotional or visual shock (readable **100% muted** in `≤ 1.3s`); use **high-contrast editorial color-block posters with inline live rounded video portals & hand-drawn SVG arrows (`editorial_poster`)**, **real interactive product/map UI cursor-tap elastic zoom dives (`ui_cursor_dive`)**, **Apple-Wallet/pass POV flips (`ticket_flip_pov`)**, **glassmorphic before/after live wipe reveals (`live_wipe`)**, **animated hand-drawn SVG callout circles (`callout_zoom`)**, **authentic fused TikTok rounded speech-bubbles & native Color Emoji (`split_verdict`)**, and **seamless loop endings (`0.0s` dead tail)** so replay completion pushes past `100%`.
    - **Real Audio Architecture (`scripts/mix_audio.py`, zero elevator Muzak):** use `muted-native` for muted-autoplay feeds (**X / Threads** `8–15s` crisp `16:9` or `4:5` visual demos), `platform-native` for TikTok / IG Reels / Shorts clips pairing native Commercial/trending sound on upload, `curated` (real CC0/royalty-free track aligned to the visual drop), or `studio-groove` / `sfx-impact` (sidechained modern chord-stab house/pop groove + punchy bass + tactile UI `click`/`stamp`/`whoosh`/`boom`/`riser` Foley). When VO is used (`generate_local_tts.py`), keep a single consistent voice identity across beats (prefer one continuous `--text` pass with a unified `--instruct` when using VoiceDesign), trim internal dead air `≤ 0.18s`, avoid double compression, and verify proper-noun pronunciation.
    - **Native Pull Conversion (avoiding both ad-death AND empty viral views):**
      - **Diegetic in-UI proof:** let the real interactive product state be the climax (crop browser URL bars on OCR-strict TikTok/IG so zero `.com` leaks).
      - **X / warmed Threads:** linkless `main_post` + clickable `?utm_source=x|threads` in `self_reply` (attached video/image pixels on X may carry a clean subtle `BrandDomain` in-UI or final-beat cue).
      - **YouTube Shorts:** seamless loop + native **`Related Video`** pill bridging directly to a matching live `16:9` GEO video on the channel + Line-1 `?utm_source=youtube` description link.
      - **TikTok / IG Reels & Carousels:** zero `.com` / URLs / QR (`ocr_domain_free: true`); enforce live **Google SERP Gate (`search_brand_serp_verified`)** before any `"Search <SearchBrand> on Google"` cue; place soft brand credit on the **final slide only** of carousels (zero Slide-1 logos); drive curiosity into comments and convert peak hours 1–6 via `promo-inbox` fast reply + **1 pinned human Q&A reply** (plus Profile Bio `?utm_source=...` once active).
      - **Xiaohongshu (`zh-CN`):** brandless title, zero search-engine redirect cues, 1× natural plain `BrandName` in body + subtle final-slide corner credit only.
  - **Track 2 — Search & GEO Conversion Track (`YouTube 16:9` `60–180s` & `Pinterest 2:3`):**
    - Quarantine multi-feature walkthroughs, full tier comparisons, chapters, and explicit `BrandDomain` wordmarks (`30–36px` top safe corner + clean closing card) exclusively here where viewers have active search intent.
    - **Adaptive YouTube cadence:** ship `≥ 1` live `16:9` GEO `video` first (with external `.srt` soft captions, `≥ 3` chapters, Line-1 + pinned-comment `?utm_source=youtube` links); during `< 100`-sub cold start, lead with viral `shorts` bridged via `Related Video` to that `16:9` hub, then scale `16:9` back to majority once search/subscriber traction builds.
- **Fail-Closed Dual-Sensory + Anti-Slop QA Gate:**
  - Probe every rendered MP4 with `promo_hub.py probe-media --file <mp4> --audio-mode <mode> --extract-frames <qa-dir> --count 6 [--extract-audio <qa-dir>/final-mix.wav]`. Confirm `warnings: []` across codec/motion (`motion_qa`), cut rhythm (`pacing_qa`), and silence/loudness (`audio_qa`).
  - Visually audit the `0.1s / 0.7s / 1.3s / body / loop-seam` frames + full audio via `read_file` against the 4-point Anti-Slop & Visual-Impact rubric in [media-production-and-qa.md](references/media-production-and-qa.md). Fail closed (`qa_passed: false`) on any defect.

## Stage 3 — Assembly, deterministic lint, and lazy-loaded publishing

Load [promo-pack-contract.md](references/promo-pack-contract.md) for the exact `pack.json` schema, shared locks, and CLI reference.

1. Validate `pack.json` with `promo_hub.py validate-pack --file <pack.json> [--strict-media]`.
2. Hand off to each enabled, audience-matched platform Skill (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`, `instagram-promoter`, `threads-promoter`, `xiaohongshu-promoter`). Run each platform linter (`check_*.py [--for-publish]`), and load browser publishing runbooks **only** when publishing is explicitly authorized.
3. Record every dispatch via `promo_hub.py record-dispatch` (passing `--channel-locks` when configured), render `SUMMARY.md`, and keep chat reports compact.
4. **Post-publish analytics audit:** filter publish-second platform safety crawlers out of Umami/GA4 UTM counts before reporting human sessions.
