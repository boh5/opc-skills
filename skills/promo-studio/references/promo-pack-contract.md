# Promo Pack Contract (`opc-promo-pack/v1`), Channel Locks, and Schedule Staggering

Load this reference when writing `pack.json`, configuring cross-project shared channel locks, or staggering daily promotion schedules across multiple projects sharing the same social accounts.

---

## 1. Workspace Layout

Keep all mutable state and generated packs inside the caller's workspace (never inside the installed Skill directory, and keep both directories out of Git):

- **Project ledger:** `<workspace>/.promo-studio/<profile>/state.sqlite`
- **Confirmed per-channel account bindings (plain text, local-only):** `<workspace>/.promo-studio/<profile>/accounts.json`
- **Structured niche benchmark table (local-only):** `<workspace>/.promo-studio/<profile>/reference-hits.md` (3–5 genuinely viral native niche posts recording `duration_sec | frame_0_visual | vo_vs_text_only | audio_style | text_treatment | ending_type | why_people_commented`)
- **Optional shared account-level channel locks & pacing:** `<shared-dir>/.promo-channels.json` (passed via `--channel-locks <abs-path>` when multiple projects share the same browser accounts)
- **Dated campaign packs:** `<workspace>/.local/promo-packs/<YYYY-MM-DD>-<topic-slug>/`
  - `pack.json` — canonical `opc-promo-pack/v1` master brief & asset manifest
  - `assets/` — rendered videos, 2:3 pins, carousel slides, thumbnails
  - `qa-frames/` — extracted `0.1s/0.7s/1.3s/body/loop` storyboard frames + audio inspected during QA
  - `dispatches/` — platform-specific linted JSON drafts & publish receipts (`youtube.json`, `x.json`, `reddit.json`, `tiktok.json`, `pinterest.json`, `instagram.json`, `threads.json`, `xiaohongshu.json`)
  - `SUMMARY.md` — concise human-readable run summary rendered by `promo_hub.py render-summary`

---

## 2. Canonical `pack.json` Schema (`opc-promo-pack/v1`)

Run `python3 scripts/promo_hub.py schema` anytime to print the exact JSON template. Required and key fields:

- `schema`: must equal `"opc-promo-pack/v1"`
- `project`: lowercase slug (e.g., `craft-tool`, `venue-guide`)
- `brand_name`: public brand display name
- `search_brand`: optional domain-free, Google-unique short brand token for OCR-strict zero-domain channels (`tiktok`, `instagram`). Set `search_brand_serp_verified: true|false` honestly after checking whether the official site ranks top-3 on Google for `<search_brand>`.
- `topic_key`: lowercase slug used for cooldown deduplication
- `title`: human-readable campaign title
- `content_language`: primary audience language (`en`, `zh-CN`, `ja`, `ko`, `es`, etc.)
- `audience_locales`: optional array of language/market locales this topic genuinely serves (e.g., `["en"]`, `["zh-CN"]`, `["en", "zh-CN"]`). `validate-pack` blocks `xiaohongshu` in `target_channels` if `audience_locales` contains no `zh*` locale.
- `creative`: object capturing the Stage 1B winning pitch:
  - `archetype`: one of `visual-shock-loop | magic-moment-silent | debate-vs-proof | comment-reply | photo-save-guide | geo-explainer`
  - `visual_hook_0_1s`: exact Frame-0 visual shock/tension/transformation readable with sound OFF
  - `hook_angle`: 1 plain-speech human tension, surprise, or genuine trade-off (never a feature changelog)
  - `conversion_mode`: `in-ui-proof | comment-curiosity | related-video-bridge | self-reply-link | last-slide-credit | geo-search`
  - `persona`: natural peer / fan / hobbyist voice
- `review_language`: optional operator language (e.g., `zh-CN`; add verbatim review translations only in review/dry-run mode after drafting clean native copy)
- `rationale`: 1 sentence explaining why this topic has active demand today
- `verified_urls`: map of verified canonical (UTM-free) outbound URLs to HTTP status (`{"https://...": 200}`) — every entry must be `200`
- `primary_url`: canonical (UTM-free) landing page URL (must exist in `verified_urls` with status `200`)
- `key_facts`: array of 2–6 verified facts acting strictly as a **Fact Ceiling** (`0–2` everyday numbers naturally in short-form — NEVER recite all bullets)
- `disclosures`: object with `independence` and `limitations` — quarantined strictly to the bottom of YouTube descriptions and the website itself
- `media`:
  - `assets`: array of produced/planned media entries, each with `{id, role, tier, path?, width?, height?, duration_sec?, has_audio?, audio_mode?, ocr_domain_free?, qr_free?, locale?, qa_passed, qa_frames?, ai_modified?, ai_realistic_media?, notes?}`
    - Supported `tier`: `video_9x16`, `video_4x5`, `video_16x9`, `pin_2x3`, `stills`, `plan_only`, `blocked`
    - Supported `audio_mode`: `embedded` (default — real curated track / impact SFX / optional VO), `platform-native` (TikTok / IG Reels / Shorts attaching cleared platform sound on upload), `muted-native` (X / Threads muted-autoplay crisp visual clip)
    - Supported `role`: `primary_video`, `long_video`, `pin_vertical`, `comparison_still`, `gallery_slide`, `thumbnail`, `video_cover`, `shotlist_plan`
    - Honesty invariant: `plan_only` and `blocked` MUST have `qa_passed: false` and no `path`; rendered assets MUST have `path` and `qa_passed: true` before any live publish.
    - AI disclosure distinction: set `ai_modified: true` whenever AI imagery or AI voiceover is used, and set `ai_realistic_media: true` **only** when realistic synthetic scenes, people, or cloned voices appear. Authentic 3D/UI/craft captures with standard narration use `ai_modified: true, ai_realistic_media: false` (and zero-VO captures use `ai_modified: false, ai_realistic_media: false`).
  - `shotlist`: required non-empty array of beats when any asset uses `tier: "plan_only"`
- `listening_hints`: optional object guiding high-intent listening/replies (`{x_queries, reddit_queries, target_communities}`)
- `target_channels`: array of requested platform slugs (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`, `instagram`, `threads`, `xiaohongshu`).

---

## 3. Outbound UTM Attribution (`utm_source=<channel>`) & Native Pull Funnel Policy

Keep `pack.json` and cooldown ledgers **canonical (UTM-free)**; append `?utm_source=<channel>` strictly inside platform dispatches where clickable links are permitted:

- **`youtube-promoter`:**
  - `video` (`16:9` `60–180s` GEO hub): clickable `?utm_source=youtube` on Description Line 1 + `pinned_comment`; clean top-corner `BrandDomain` wordmark + closing card + external `.srt` soft captions.
  - `shorts` (`9:16` `10–18s` viral loop): zero floating corner watermark & zero closing billboard; Line-1 `?utm_source=youtube` URL + clickable **`Related Video`** pill bridging to a matching `16:9` video on the channel.
- **`x-promoter`:** `8–15s` muted-first `16:9`/`4:5` `native-video` (`audio_mode: "muted-native"` allowed; optional subtle in-UI `BrandDomain`) + linkless `main_post` + clickable `?utm_source=x` link in `self_reply`.
- **`pinterest-promoter`:** direct clickable `?utm_source=pinterest` in `destination_url` on a claimed domain (zero shorteners; clean `BrandDomain` corner credit allowed).
- **`reddit-promoter`:** clean unadorned canonical URLs (no `?utm_source=reddit`) ONLY where subreddit rules allow links or a user asks.
- **`tiktok-promoter`:** strictly **0** raw URLs / **0** `.com` bare domains / **0** unauthorized `"link in bio"` (`ocr_domain_free: true`, crop browser URL bars). Co-equal formats: **`7–15s` seamless viral loop video** (zero floating logo / zero closing billboard; `embedded` curated/impact audio or `platform-native` Commercial/trending sound) AND **`4–7` slide Photo Mode** (zero Slide-1 logo, subtle final-slide soft credit + native sound). Convert via diegetic in-UI proof + comment curiosity + `promo-inbox` fast pinned Q&A reply (obeying `search_brand_serp_verified` gate) + Bio `?utm_source=tiktok` once active.
- **`instagram-promoter`:** strictly **0** raw URLs / **0** `.com` (`ocr_domain_free: true`). Co-equal **`7–15s` viral Reels** (zero watermark/billboard, `platform-native` mobile audio preferred) and **`4:5` Carousels** (zero Slide-1 logo, subtle final-slide soft credit only). Route clicks via Profile Bio `?utm_source=instagram`, Story link stickers, and `promo-inbox` Q&A.
- **`threads-promoter`:** `8–15s` `native-video` (`muted-native` allowed) or `4:5` carousel + linkless `main_post` (`≤ 500` chars, `0–1` topic tag) + clickable `?utm_source=threads` in `self_reply` on `warming`/`established` accounts (linkless on `cold` IG-linked accounts).
- **`xiaohongshu-promoter`:** strictly **0** URLs / `.com` / QR / redirect bait / ad-law superlatives (`ocr_domain_free: true`, `qr_free: true`); brandless title, 0 brand in author `first_comment`, 1× natural plain `BrandName` in body + subtle final-slide corner credit only.
- **Post-publish analytics bot filter:** always inspect individual session timestamps and device/OS fingerprints in Umami/GA4 to exclude publish-second safety crawlers before reporting human visits.

---

## 4. Account Maturity Tiers, Niche Isolation & Shared Channel Locks (`--channel-locks`)

- **1 Niche = 1 Account on algorithmic feeds:** keep TikTok, YouTube, Pinterest, Instagram, and Xiaohongshu dedicated to a single niche per handle.
- **`cold` / `warming` / `established` pacing:** protect `cold` handles with lower cadence (`2–3×/week`, `≥ 72h` gap & `≤ 2/7d` across shared accounts via `account-pacing-set`), mobile `prepare-only` submission on automation-sensitive apps, and linkless first `2–3` posts on cold IG/Threads.
- **Per-project confirmed bindings (`accounts.json`):** `record-dispatch --status send-pending` fails closed unless a valid `confirmed_by_user: true` binding exists in `accounts.json`. Never switch login accounts, sub-channels, or create channels outside explicit policy flags.
- **Shared locks (`--channel-locks`):** effective state resolves `disabled > paused > enabled` across local SQLite and shared JSON, immediately protecting all projects sharing an account when one channel circuit-breaks.

---

## 5. Multi-Project Schedule Staggering

1. Keep each project's schedule inside its own workspace so it inherits its own `.agents/product-marketing.md` and ledger.
2. Stagger shared-account schedules by `≥ 3–5` hours and pass the same `--channel-locks` file in every run.
3. Enforce fail-closed degradation: skip `paused`/`disabled` channels, never ship `qa_passed: false` assets, and let healthy channels continue if one channel hits auth/CAPTCHA.

---

## 6. `promo_hub.py` CLI Quick Reference

Global flags (`--workspace`, `--profile`, `--channel-locks`) may appear before or after any subcommand:

| Subcommand | Required / Key Flags | Purpose |
| --- | --- | --- |
| `init` | `--workspace <dir> --project <slug> --origin <https://...> [--profile <slug>]` | Create per-project SQLite ledger once |
| `channels` | `[--workspace <dir>] [--channel-locks <json>]` | Show resolved state and `accounts.json` binding status for all 8 channels |
| `channel-set <ch>` | `--state enabled\|paused\|disabled --scope local\|shared\|both [--reason <txt>] [--until YYYY-MM-DD]` | Toggle one channel locally, shared, or both |
| `accounts` / `account-set` / `account-clear` | `--workspace <dir> ...` | Inspect, persist, or clear confirmed per-channel account bindings |
| `account-pacing-set` / `account-pacing-clear` | `--channel-locks <json> --account <id> --tier ... --min-gap-hours <h> --max-per-7d <n>` | Configure cross-project shared-account pacing enforced fail-closed on `send-pending` |
| `status` | `--workspace <dir> [--days 30]` | Inspect recent dispatches and channel switches |
| `check-candidate` | `--workspace <dir> --topic-key <slug> [--url <url>] [--channel <ch>] [--format <fmt>] [--cooldown-days 14]` | Check cooldown (optionally format-scoped so Shorts can bridge to `16:9` on the same URL) & locks |
| `verify-urls` | `<url1> [<url2> ...]` | Verify live HTTP `200` without soft-404 `<title>` or `/login` redirects |
| `tag-url` | `--url <canonical-url> --channel <ch> [--campaign <slug>]` | Append clean `utm_source=<channel>` |
| `probe-media` | `--file <path> [--audio-mode embedded\|platform-native\|muted-native] [--continuous-shot] [--media-profile auto\|short\|long] [--extract-frames <qa-dir> --count 6] [--extract-audio <wav>]` | Probe specs, `motion_qa`, `pacing_qa`, `audio_qa`, and extract `0.1s/0.7s/1.3s/body/loop` QA frames & audio |
| `validate-pack` | `--file <pack.json> [--strict-media]` | Validate `opc-promo-pack/v1` (`--strict-media` requires files on disk and `>= 1` `qa_passed: true` asset) |
| `record-dispatch` | `--workspace <dir> --dispatch-key <k> --topic-key <t> --channel <ch> --status <s> [--format <f> --canonical-url <u>] [--pack-dir <dir>] [--post-url <u>]` | Record or advance dispatch state |
| `render-summary` | `--file <pack.json> [--workspace <dir>] [--channel-locks <json>] [--out <SUMMARY.md>]` | Render concise campaign summary |
| `schema` | *(none)* | Print canonical `opc-promo-pack/v1` template JSON |

Companion production scripts:
- `scripts/render_kinetic_video.mjs` — primary zero-npm studio HTML5/CSS3/SVG + Headless Chrome 30fps motion-graphics engine (`editorial_poster`, `ui_cursor_dive`, `live_wipe`, `callout_zoom`, `split_verdict`, `ticket_flip_pov`, real rounded TikTok bubbles & Apple Color Emoji, animated SVG arrows/circles, built-in anti-slop validation).
- `scripts/compose_short.py` — lightweight FFmpeg-only declarative video composer (`speed_ramp`, `impact_punch`, `crop_zoom`, `wipe_reveal`, `split_slam`, `concert-hdr`/`crisp-ui` grade, native ASS spring-pop stickers, built-in anti-slop validation).
- `scripts/mix_audio.py` — zero-muzak audio mixer (`muted-native`, `platform-native`, `curated` CC0 tracks aligned to beat drops, `studio-groove` / `sfx-impact` modern chord-stab house groove + tactile `click`/`stamp`/`whoosh`/`boom`/`riser` SFX, single-pass `-14 LUFS`).
- `scripts/generate_local_tts.py` — optional Apple Silicon MLX Qwen3-TTS (`--beats-json` energy control, internal silence trim, `--skip-loudnorm`, optional Whisper entity verification).
- `scripts/build_video_timeline.py` — phrase-aware caption & cut builder (zero dangling stop-word splits, `--end-hold 0.0` loop support).
