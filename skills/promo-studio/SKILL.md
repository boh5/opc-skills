---
name: promo-studio
description: Produce non-duplicate, verified multi-format product promotion master packs (opc-promo-pack/v1) and manage cross-platform channel switches (enabled, paused, disabled), URL verification, media QA, and dispatch ledgers for an existing website or product. Use as the upstream content hub before platform-specific promotion Skills (youtube-promoter, x-promoter, reddit-promoter, tiktok-promoter, pinterest-promoter), or to pause/enable a single channel (such as pausing Reddit during a shadowban) across one or multiple projects sharing the same accounts. Do not use for writing standalone platform copy or posting directly without the corresponding platform Skill, personal Chinese AI/tech X drafting (use x-post-writer), Chinese animated curiosity explainers (use everyday-human-explainer), or directory backlink submissions (use backlink-builder).
metadata:
  version: "0.3.0"
---

# Promo Studio

Create once, adapt natively everywhere. `promo-studio` is the platform-agnostic upstream hub for repeatable product promotion: it selects one non-duplicate timely topic from a project's verified marketing facts, verifies every outbound URL returns live HTTP `200`, produces and visually QAs multi-format master assets, writes a standardized **`opc-promo-pack/v1`** handoff (`pack.json`), and maintains per-channel enable/pause/disable state (locally per project and optionally across a shared account-level lock file) so pausing a restricted channel (such as Reddit during a shadowban) immediately halts that channel without blocking healthy platforms.

## Recover project facts and check channel switches first

Read the project's own marketing source of truth before picking topics (such as `.agents/product-marketing.md`, `AGENTS.md`, `README.md`, live `/llms.txt`, sitemap, or authorized project MCP/catalog):

- Establish canonical domain, verified capabilities, free vs. account/paid boundaries, independence/non-affiliation disclosures, and honest limitations.
- Never import another project's facts, assets, or URLs. Never fabricate metrics, testimonials, or unverified claims.
- Default to **overseas platforms and international audiences** (`en`, plus localized runs like `zh-TW`, `ja`, `ko`, `es` when the site supports them). Do not target mainland China domestic platforms unless explicitly requested.

Before creating assets or dispatching to platform Skills, inspect the project ledger and channel switches via `scripts/promo_hub.py`:

```bash
python3 scripts/promo_hub.py channels --workspace <project-abs-path> --profile <slug> [--channel-locks <shared-locks.json>]
```

- **Two-tier channel switches (`local` + optional `shared`):**
  - Each channel (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`) resolves to `enabled`, `paused`, or `disabled`.
  - If **either** the project's local ledger OR the shared account-level lock file (`--channel-locks`, used when multiple projects share the same browser accounts) marks a channel `paused` or `disabled`, treat that channel as **blocked** and skip it completely.
  - When an operator pauses a channel (e.g., `promo_hub.py channel-set reddit --state paused --scope shared --reason "shadowban appeal pending"`) or a platform Skill triggers an automatic incident circuit breaker, **only that channel stops**; all other enabled channels continue normally.
- **Authorization boundary:**
  - **Dry-run / pack-only (default):** produce and validate `opc-promo-pack/v1`, inspect media QA, and stop without invoking live browser publishing.
  - **Direct publish (only when explicitly authorized in the current prompt or a user-configured schedule):** after producing the QA-passed master pack, hand off to each **enabled** platform Skill (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`) to adapt natively, lint, publish directly, verify visibility, and record the dispatch outcome in `promo_hub.py`.

## Select a fresh topic and verify every URL live

1. **Initialize once per project workspace:**
   ```bash
   python3 scripts/promo_hub.py init --workspace <abs-path> --profile <slug> --project <slug> --origin <https://...>
   ```
   Keep `.promo-studio/` and `.local/promo-packs/` out of Git and distributed packages.
2. **Pick 1 demand-first, high-intent topic:** query the project's live public catalog/API/sitemap/seasonal hubs before picking a topic — prioritize timely active search peaks (upcoming events/releases in the next **3–21 days**, current-month seasonal/holiday collections, trending high-contrast comparisons, or real before/after transformations) over generic evergreen "what my site does" tours.
3. **Enforce cooldown deduplication:** run `promo_hub.py check-candidate --workspace <abs-path> --topic-key <slug> --url <canonical-url> --cooldown-days 14`. Do not repeat the same canonical URL or topic inside the cooldown window unless explicitly requested for a new locale or major feature update. Cooldown matching strips `utm_*` query parameters so channel-tagged outbound URLs still deduplicate against the same canonical page.
4. **Verify every outbound URL live and keep `pack.json` canonical:** run `promo_hub.py verify-urls <url1> [<url2> ...]`. Confirm every URL returns HTTP `200` without soft-404 `<title>` traps or unexpected `/login` redirects. Keep `primary_url` and `verified_urls` in `pack.json` **canonical and UTM-free**, and never include unverified URLs or guessed non-UTM query parameters.
5. **Tag outbound social URLs with clean `utm_source=<channel>`:** when platform Skills place clickable outbound product URLs (X, Reddit, YouTube, Pinterest, or TikTok profile bio), generate the attributed URL via `promo_hub.py tag-url --url <canonical-url> --channel <x|reddit|youtube|pinterest|tiktok>` (emitting `?utm_source=x`, `?utm_source=reddit`, `?utm_source=youtube`, `?utm_source=pinterest`, `?utm_source=tiktok`, preserving any existing verified query params). Mobile in-app browsers frequently strip `document.referrer` when handing off to Safari/Chrome; keeping a clean `utm_source` preserves first-party channel attribution (e.g., Umami/GA4) without bloated tracking parameters. Skip UTM tagging only when a verified destination explicitly rejects query strings or a strict community forbids raw links.

## Produce multi-format master assets with fail-closed QA

Load [media-production-and-qa.md](references/media-production-and-qa.md) for format tiers and QA rules, and load [organic-short-video-production.md](references/organic-short-video-production.md) whenever producing a **`video_9x16`** creator-native short video (Remotion + local TTS via `scripts/generate_local_tts.py` + pause-aligned captions via `scripts/build_video_timeline.py` + royalty-free audio beds via `scripts/generate_audio_bed.mjs`).

Match asset formats to the topic and enabled channels — **never force every campaign into one format**:

- **`video_9x16`** (`1080×1920 @ 30fps`, `25–42s`, H.264 `yuv420p` BT.709 `+faststart` / AAC): creator-native vertical video (opinionated or audience-callout hook, real product footage or live data-driven motion, casual non-announcer voiceover, centered outlined captions, stacked comparison, comment-bait close with a high-contrast dark domain pill) feeding YouTube Shorts, TikTok, X native video, Reddit native video, and Pinterest Video Pins.
- **`video_16x9`** (`1920×1080 @ 30fps`, `30s–8m`, H.264/AAC): feeds YouTube standard tutorials/walkthroughs, X video, and Reddit showcase demos.
- **`pin_2x3`** (`1000×1500` PNG): feeds Pinterest Standard Pins and vertical visual cards.
- **`stills`** (`1–4` crisp `1600×1600` / `1080×1350` / `1920×1080` PNGs): feeds X visual cards/threads, Reddit galleries, YouTube Community Posts, and TikTok Photo Mode slides.
- **`plan_only` / `blocked`**: when rendering tools are unavailable or the run is strictly a copy/workflow dry run (`qa_passed` must remain `false`, `path` must be omitted/empty, and `plan_only` requires a concrete `shotlist`).

**Fail-Closed Dual-Sensory QA Gate (mandatory before any direct publish):**

1. Probe every rendered video or image with `promo_hub.py probe-media --file <path> [--extract-frames <qa-dir> --count 6 --extract-audio <qa-dir>/final-mix.wav]` and require zero codec/pixel-format warnings (`h264`, `yuv420p`, `aac`).
2. Visually inspect **every** rendered PNG still and **every** extracted `qa-frames/frame-*.png` with an image reader (`read_file`) to confirm zero loading spinners, zero blank/broken canvases, zero stray HUD dots, zero touching caption words, zero closing-card bleed-through, unmistakable domain legibility, safe-zone compliance, and exact numeric accuracy.
3. Audibly inspect **every** extracted `final-mix.wav` (and raw TTS takes before selection) with `read_file` to verify natural non-announcer pacing, accurate brand/domain/number pronunciation, clean music ducking, and zero buzzing pads or harsh SFX.
4. **Fail closed on broken media:** if a video fails rendering, visual QA, or audio QA, **never publish it** — either fix and re-verify, downgrade cleanly to QA-passed still-image channels (e.g., X visual card, Pinterest Standard Pin, Reddit gallery), or skip the video-dependent channels for that run and report the concrete QA failure.

## Emit `opc-promo-pack/v1` and coordinate platform Skills

Load [promo-pack-contract.md](references/promo-pack-contract.md) for the exact `pack.json` schema, shared channel-lock layout, and multi-project schedule staggering guidance.

1. Write `<workspace>/.local/promo-packs/<YYYY-MM-DD>-<topic-slug>/pack.json` (run `promo_hub.py schema` anytime to inspect the exact canonical JSON skeleton).
2. Validate deterministically with `promo_hub.py validate-pack --file <pack.json> [--strict-media]`.
3. Hand the validated `pack.json` path to each **enabled** platform Skill installed in the project (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`). Do not assume a platform Skill is installed unless present; report missing platform Skills honestly.
4. Record every platform dispatch via `promo_hub.py record-dispatch` (`drafted`, `ready-for-review`, `send-pending`, `published`, `verified-public`, `failed`, `removed`, or `skipped`) — `promo_hub.py` blocks active dispatches on paused/disabled channels, enforces fail-closed media QA when reserving `send-pending --pack-dir <dir>`, requires `--verified-logged-out 1` before advancing to `verified-public`, and only counts `send-pending`/`published`/`verified-public` toward the 14-day cooldown so dry-run `drafted` runs do not burn publish slots.
5. For recurring daily runs, render `SUMMARY.md` via `promo_hub.py render-summary` and return a **compact chat report** (10–15 lines: date, selected topic, verified URLs, media QA result, per-channel outcome including skipped/paused reasons, and local pack path).
