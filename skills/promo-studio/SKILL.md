---
name: promo-studio
description: >-
  Orchestrate cross-platform product promotion: toggle channel switches (enabled/paused/disabled), manage per-project account bindings and shared-account pacing, verify live URLs, and build/QA non-duplicate master packs (opc-promo-pack/v1) for the 7 platform promoter Skills. Do not use for standalone platform copy/posting, personal X drafting (x-post-writer), Douyin explainers, or backlink submissions.
metadata:
  version: "0.8.1"
---

# Promo Studio

Create once, adapt natively everywhere. `promo-studio` is the platform-agnostic upstream hub for repeatable product promotion: it selects one non-duplicate timely topic from a project's verified marketing facts, verifies every outbound URL returns live HTTP `200`, produces and visually QAs multi-format master assets, writes a standardized **`opc-promo-pack/v1`** handoff (`pack.json`), and maintains per-channel enable/pause/disable state (locally per project and optionally across a shared account-level lock file) so pausing a restricted channel (such as Reddit during a shadowban) immediately halts that channel without blocking healthy platforms.

## Recover project facts, channel switches, and confirmed account bindings first

Read the project's own marketing source of truth before picking topics (such as `.agents/product-marketing.md`, `AGENTS.md`, `README.md`, live `/llms.txt`, sitemap, or authorized project MCP/catalog):

- Establish canonical domain, verified capabilities, free vs. account/paid boundaries, independence/non-affiliation disclosures, and honest limitations.
- Never import another project's facts, assets, or URLs. Never fabricate metrics, testimonials, or unverified claims.
- Default to **overseas platforms and international audiences** (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`, `instagram` in `en` plus localized runs like `zh-TW`, `ja`, `ko`, `es` when the site supports them). Include **`xiaohongshu`** (`xiaohongshu-promoter`) only when explicitly requested or enabled in `target_channels` for Simplified Chinese / global Chinese-speaking audiences (`zh-CN` / `zh-TW` / `HK` / `SG` / `MY`), and never push raw unlocalized English-only assets onto Xiaohongshu.

Before creating assets or dispatching to platform Skills, inspect the project ledger and channel switches via `scripts/promo_hub.py`:

```bash
python3 scripts/promo_hub.py channels --workspace <project-abs-path> --profile <slug> [--channel-locks <shared-locks.json>]
```

- **Two-tier channel switches (`local` + optional `shared`) & Account Hygiene:**
  - Each channel (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`, `instagram`, `xiaohongshu`) resolves to `enabled`, `paused`, or `disabled`.
  - If **either** the project's local ledger OR the shared account-level lock file (`--channel-locks`, used when multiple projects share the same browser accounts) marks a channel `paused` or `disabled`, treat that channel as **blocked** and skip it completely.
  - When an operator pauses a channel (e.g., `promo_hub.py channel-set reddit --state paused --scope shared --reason "shadowban appeal pending"`) or a platform Skill triggers an automatic incident circuit breaker, **only that channel stops**; all other enabled channels continue normally.
  - **Account Isolation vs. Shared Personal Account Pacing (`cold` / `warming` / `established`):** dedicated niche accounts per project are preferred when available. When a solo founder shares ONE personal account (`channel_mode: "shared-account"`) across 2+ projects (e.g., on Instagram or Xiaohongshu), **never apply cold-start limits per-project independently** — configure a cross-project pacing policy in `--channel-locks` via `promo_hub.py account-pacing-set <channel> --channel-locks <shared-locks.json> --account <handle-or-id> --tier cold --min-gap-hours 72 --max-per-7d 2` so `promo_hub.py` mechanically tracks active dispatches across ALL projects, surfaces cooldown status in `channels`/`status`/`check-candidate`/`render-summary`, and **fails closed** on `send-pending` if any project violates the shared account's minimum gap or 7-day cap. Combine with staggered fixed weekday slots per project and one coherent personal-maker/hobbyist voice. On `cold` / new accounts, avoid raw links/domains in TikTok, Instagram, and Xiaohongshu captions & unsolicited replies (and zero QR codes/引流 cues on Xiaohongshu), keep X linkless-first, claim domains on Pinterest first, and prefer human-click / `prepare-only` submission on automation-sensitive platforms (default on Reddit, cold IG, and cold Xiaohongshu).
- **User-Confirmed Account Binding Contract (`accounts.json` — onboarding-first, fail-closed):**
  - Never hardcode or assume a user's multi-project account topology (whether they use one primary login with Brand/sub-channels per project, separate logins per brand, or one shared personal account). Instead, persist each user's explicit choices in plain text at `<workspace>/.promo-studio/<profile>/accounts.json` (gitignored, managed via `promo_hub.py accounts` / `account-set` / `account-clear`).
  - **First run / any unbound enabled channel:** before any live publish, read-only inspect the browser's signed-in login account(s) and available sub-channels/boards (never switching accounts, creating channels, or posting), present the exact detected identities (including top-level login email/handle) to the user, ask them to confirm the target `login_account`, target channel/handle/board (`target_handle`/`target_name`/`target_id`), and explicit boundaries (`allow_switch_login_account`, `allow_switch_subchannel`, `allow_create_channel` — all `false` by default), and persist the confirmed binding with `promo_hub.py account-set <channel> ...`.
  - **Every subsequent run:** read `accounts.json` (`promo_hub.py channels` / `accounts`), echo the confirmed login account and target channel in `SUMMARY.md` and review reports, and enforce fail-closed verification before publishing (`record-dispatch --status send-pending` mechanically blocks any unbound channel). Never switch top-level login accounts or create channels outside the confirmed `accounts.json` boundaries.
- **Authorization boundary:**
  - **Dry-run / pack-only (default):** produce and validate `opc-promo-pack/v1`, inspect media QA, and stop without invoking live browser publishing.
  - **Direct publish (only when explicitly authorized in the current prompt or a user-configured schedule):** after producing the QA-passed master pack, hand off to each **enabled** platform Skill (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`, `instagram-promoter`, `xiaohongshu-promoter`) to adapt natively, lint, publish (or prepare for human click on high-risk channels), verify visibility, and record the dispatch outcome in `promo_hub.py`.

## Select a fresh topic and verify every URL live

1. **Initialize once per project workspace:**
   ```bash
   python3 scripts/promo_hub.py init --workspace <abs-path> --profile <slug> --project <slug> --origin <https://...>
   ```
   Keep `.promo-studio/` and `.local/promo-packs/` out of Git and distributed packages.
2. **Pick 1 demand-first, high-intent topic:** query the project's live public catalog/API/sitemap/seasonal hubs before picking a topic — prioritize timely active search peaks (upcoming events/releases in the next **3–21 days**, current-month seasonal/holiday collections, trending high-contrast comparisons, or real before/after transformations) over generic evergreen "what my site does" tours.
3. **Enforce cooldown deduplication:** run `promo_hub.py check-candidate --workspace <abs-path> --topic-key <slug> --url <canonical-url> --cooldown-days 14`. Do not repeat the same canonical URL or topic inside the cooldown window unless explicitly requested for a new locale or major feature update. Cooldown matching strips `utm_*` query parameters so channel-tagged outbound URLs still deduplicate against the same canonical page.
4. **Verify every outbound URL live and keep `pack.json` canonical:** run `promo_hub.py verify-urls <url1> [<url2> ...]`. Confirm every URL returns HTTP `200` without soft-404 `<title>` traps or unexpected `/login` redirects. Keep `primary_url` and `verified_urls` in `pack.json` **canonical and UTM-free**, and never include unverified URLs or guessed non-UTM query parameters.
5. **Apply channel-appropriate UTM attribution (`utm_source=<channel>`):** when placing permitted clickable outbound URLs on **YouTube, Pinterest, X, Instagram profile bio / Story link stickers, or an active TikTok profile bio (`bio_link_active: true`)**, generate the attributed URL via `promo_hub.py tag-url --url <canonical-url> --channel <youtube|pinterest|x|tiktok|instagram>` (preserving any existing verified query params). On **Reddit**, omit `?utm_source=reddit` by default and use clean unadorned canonical URLs only where links are explicitly permitted or requested. Never paste raw URLs or bare domains into TikTok captions or Instagram captions, and enforce **strictly zero URLs, zero bare domains, zero QR codes, and zero off-platform redirect cues (站外引流)** across every Xiaohongshu surface (title, body, images, covers, video frames, and comments).

## Produce multi-format master assets with fail-closed QA

Load [media-production-and-qa.md](references/media-production-and-qa.md) for format tiers, audio/frame-0 rules, and AI disclosure boundaries (`ai_modified` vs. `ai_realistic_media`), and load [organic-short-video-production.md](references/organic-short-video-production.md) whenever producing a **`video_9x16`** creator-native short video (Remotion + local TTS via `scripts/generate_local_tts.py` + pause-aligned captions via `scripts/build_video_timeline.py` + royalty-free audio beds via `scripts/generate_audio_bed.mjs`).

Match asset formats to the topic and enabled channels — **never force every campaign into one format**:

- **`video_9x16`** (`1080×1920 @ 30fps`, `25–42s`, H.264 `yuv420p` BT.709 `+faststart` / AAC): creator-native vertical video with **immediate Frame-0 motion** (never freeze `frames 0..5` on a static cover card), **mandatory clean audio** (conversational voiceover + ducked original/royalty-free BGM + soft SFX; zero copyrighted tracks), centered outlined captions, stacked comparison, and a **brand-search comment-bait close** (`Search "BrandName"` — zero `.com`/TLD, zero `https://`, and zero `"link in bio"` in frames, captions, or voiceover when shared with TikTok/Instagram so one clean watermark-free master works across YouTube Shorts, TikTok, and Instagram Reels, defaulting TikTok to `video` and X to `native-video` whenever `video_9x16` passes QA, while Instagram rotates Reels alongside `4:5` Carousels). Also feeds Reddit native video, Pinterest Video Pins, and Chinese-localized Xiaohongshu `video-note`.
- **`video_16x9`** (`1920×1080 @ 30fps`, `30s–8m`, H.264/AAC): feeds YouTube standard tutorials/walkthroughs, X video, and Reddit showcase demos.
- **`pin_2x3`** (`1000×1500` PNG): feeds Pinterest Standard Pins and vertical visual cards.
- **`stills`** (`1–10` crisp `1080×1350` `4:5` / `1080×1440` `3:4` / `1600×1600` / `1920×1080` PNGs): feeds Instagram `4:5` Carousels, Xiaohongshu `3:4` Image Notes (strictly QR-free and domain-free!), X visual cards/threads, Reddit galleries, YouTube Community Posts, and TikTok Photo Mode slides.
- **`plan_only` / `blocked`**: when rendering tools are unavailable or the run is strictly a copy/workflow dry run (`qa_passed` must remain `false`, `path` must be omitted/empty, and `plan_only` requires a concrete `shotlist`).

**Fail-Closed Dual-Sensory QA Gate (mandatory before any direct publish):**

1. Probe every rendered video or image with `promo_hub.py probe-media --file <path> [--extract-frames <qa-dir> --count 6 --extract-audio <qa-dir>/final-mix.wav]` and require zero codec/pixel-format warnings (`h264`, `yuv420p`, `aac`).
2. Visually inspect **every** rendered PNG still and **every** extracted `qa-frames/frame-*.png` with an image reader (`read_file`) to confirm zero loading spinners, zero blank/broken canvases, zero stray HUD dots, zero touching caption words, zero closing-card bleed-through, unmistakable brand-name legibility (and zero `.com`/URL/`link in bio` on shared TikTok masters), safe-zone compliance, and exact numeric accuracy.
3. Audibly inspect **every** extracted `final-mix.wav` (and raw TTS takes before selection) with `read_file` to verify natural non-announcer pacing, accurate brand/domain/number pronunciation, clean music ducking, and zero buzzing pads or harsh SFX.
4. **Fail closed on broken media:** if a video fails rendering, visual QA, or audio QA, **never publish it** — either fix and re-verify, downgrade cleanly to QA-passed still-image channels (e.g., X visual card, Pinterest Standard Pin, Reddit gallery), or skip the video-dependent channels for that run and report the concrete QA failure.

## Emit `opc-promo-pack/v1` and coordinate platform Skills

Load [promo-pack-contract.md](references/promo-pack-contract.md) for the exact `pack.json` schema, shared channel-lock layout, and multi-project schedule staggering guidance.

1. Write `<workspace>/.local/promo-packs/<YYYY-MM-DD>-<topic-slug>/pack.json` (run `promo_hub.py schema` anytime to inspect the exact canonical JSON skeleton).
2. Validate deterministically with `promo_hub.py validate-pack --file <pack.json> [--strict-media]`.
3. Hand the validated `pack.json` path to each **enabled** platform Skill installed in the project (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`, `instagram-promoter`, `xiaohongshu-promoter`). Do not assume a platform Skill is installed unless present; report missing platform Skills honestly.
4. Record every platform dispatch via `promo_hub.py record-dispatch` (`drafted`, `ready-for-review`, `send-pending`, `published`, `verified-public`, `failed`, `removed`, or `skipped`) — `promo_hub.py` blocks active dispatches on paused/disabled channels, enforces fail-closed account binding (`accounts.json`), fail-closed cross-project shared-account pacing (`--channel-locks` `shared_accounts`), AND fail-closed media QA when reserving `send-pending --pack-dir <dir>`, requires `--verified-logged-out 1` before advancing to `verified-public`, and only counts `send-pending`/`published`/`verified-public` toward cooldowns so dry-run `drafted`/`ready-for-review` runs do not burn publish slots.
5. For recurring daily runs, render `SUMMARY.md` via `promo_hub.py render-summary` and return a **compact chat report** (10–15 lines: date, selected topic, verified URLs, media QA result, per-channel outcome including skipped/paused reasons, and local pack path).
6. **Post-Publish First-Party Analytics Review (Bot-Crawler Filter):** whenever auditing campaign UTM traffic (`utm_source=youtube|x|pinterest|tiktok|instagram`) in Umami, GA4, or other first-party analytics, **never trust top-level UTM totals alone — always drill down into individual session timestamps and device/OS/locale fingerprints**. Strip publish-second platform safety-scanner / link-preview crawler bursts (millisecond-interval concurrent hits right at publish time, duplicate fingerprints hitting multiple URLs within `< 1s`, or anomalous referrers) before reporting human referrals or conversions.
