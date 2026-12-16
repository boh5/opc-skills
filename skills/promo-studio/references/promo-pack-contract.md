# Promo Pack Contract (`opc-promo-pack/v1`), Channel Locks, and Schedule Staggering

Load this reference when writing `pack.json`, configuring cross-project shared channel locks, or staggering daily promotion schedules across multiple projects sharing the same social accounts.

---

## 1. Workspace Layout

Keep all mutable state and generated packs inside the caller's workspace (never inside the installed Skill directory, and keep both directories out of Git):

- **Project ledger:** `<workspace>/.promo-studio/<profile>/state.sqlite`
- **Confirmed per-channel account bindings (plain text, local-only):** `<workspace>/.promo-studio/<profile>/accounts.json`
- **Optional niche benchmark notes (local-only):** `<workspace>/.promo-studio/<profile>/reference-hits.md` (3–5 real high-performing native posts in the project's niche used to anchor cover style and tone)
- **Optional shared account-level channel locks & pacing:** `<shared-dir>/.promo-channels.json` (passed via `--channel-locks <abs-path>` when multiple projects share the same browser accounts)
- **Dated campaign packs:** `<workspace>/.local/promo-packs/<YYYY-MM-DD>-<topic-slug>/`
  - `pack.json` — canonical `opc-promo-pack/v1` master brief & asset manifest
  - `assets/` — rendered videos, 2:3 pins, comparison stills, thumbnails
  - `qa-frames/` — extracted video storyboard frames inspected during visual QA
  - `dispatches/` — platform-specific linted JSON drafts & publish receipts (`youtube.json`, `x.json`, `reddit.json`, `tiktok.json`, `pinterest.json`, `instagram.json`, `threads.json`, `xiaohongshu.json`)
  - `SUMMARY.md` — concise human-readable run summary rendered by `promo_hub.py render-summary`

---

## 2. Canonical `pack.json` Schema (`opc-promo-pack/v1`)

Run `python3 scripts/promo_hub.py schema` anytime to print the exact JSON template. Required and key fields:

- `schema`: must equal `"opc-promo-pack/v1"`
- `project`: lowercase slug (e.g., `craft-tool`, `venue-guide`)
- `brand_name`: public brand display name
- `search_brand`: optional domain-free, Google-unique short brand token for OCR-strict zero-domain channels (`tiktok`, `instagram`). Omit or match `brand_name` when `brand_name` is already a unique coined word; set to the unambiguous domain-stem/short token (e.g., `StageVP` for `stagevp.example`, strictly zero `.com`/URLs) when `brand_name` is a generic multi-word phrase that looks like common words or leaks Google search traffic to competitors.
- `topic_key`: lowercase slug used for cooldown deduplication (e.g., `upcoming-event-walkthrough-2026`, `seasonal-diy-printable-guide`)
- `title`: human-readable campaign title
- `content_language`: primary audience language (`en`, `zh-CN`, `ja`, `ko`, `es`, etc.)
- `audience_locales`: optional array of language/market locales this topic genuinely serves (e.g., `["en"]`, `["zh-CN"]`, `["en", "zh-CN"]`). `validate-pack` blocks `xiaohongshu` in `target_channels` if `audience_locales` contains no `zh*` locale — run an independent Chinese-audience topic pack or skip Xiaohongshu instead of force-translating purely local foreign topics.
- `creative`: optional object `{hook_angle, persona}` defining 1 plain-speech human problem/contrast and peer voice for clean-context authoring.
- `review_language`: optional operator language (e.g., `zh-CN`; when it differs from `content_language`, add verbatim review translations only in review/dry-run mode after drafting clean native copy)
- `rationale`: 1 sentence explaining why this topic is timely today
- `verified_urls`: map of verified canonical (UTM-free) outbound URLs to HTTP status (`{"https://...": 200}`) — every entry must be `200`
- `primary_url`: canonical (UTM-free) landing page URL (must exist in `verified_urls` with status `200`)
- `key_facts`: array of 2–6 verified facts acting strictly as a **Fact Ceiling** (every number cited in copy/video must come from `key_facts`, using 0–2 everyday numbers naturally — NEVER recite all bullets into captions)
- `disclosures`: object with `independence` and `limitations` — quarantined to the bottom of YouTube descriptions and the website itself (never pasted into casual X, Threads, TikTok, Instagram, or Xiaohongshu captions or slide footers)
- `media`:
  - `assets`: array of produced/planned media entries, each with `{id, role, tier, path?, width?, height?, duration_sec?, has_audio?, ocr_domain_free?, qr_free?, locale?, qa_passed, qa_frames?, ai_modified?, ai_realistic_media?, notes?}`
    - Supported `tier`: `video_9x16`, `video_16x9`, `pin_2x3`, `stills`, `plan_only`, `blocked`
    - Supported `role`: `primary_video`, `long_video`, `pin_vertical`, `comparison_still`, `gallery_slide`, `thumbnail`, `video_cover`, `shotlist_plan`
    - Honesty invariant: `plan_only` and `blocked` MUST have `qa_passed: false` and no `path`; rendered assets MUST have `path` and `qa_passed: true` before any live publish.
    - AI disclosure distinction: set `ai_modified: true` whenever AI imagery or AI voiceover is used (relevant for Pinterest and honest provenance), and set `ai_realistic_media: true` **only** when realistic AI-generated/altered scenes, people, or cloned voices appear (the exact threshold for YouTube's `"Altered or synthetic content"` and TikTok's realistic AIGC toggles). Pure 3D/UI/craft captures with standard non-impersonating narration use `ai_modified: true, ai_realistic_media: false` so platforms do not over-flag authentic product footage.
  - `shotlist`: required non-empty array of beats when any asset uses `tier: "plan_only"`
- `listening_hints`: optional object guiding platform Skills that also run high-intent listening/replies in the same daily window (e.g., `{x_queries: [...], reddit_queries: [...], target_communities: [...]}`)
- `target_channels`: array of requested platform slugs (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`, `instagram`, `threads`, `xiaohongshu`); each platform Skill only executes if the channel is both in `target_channels` and effectively `enabled`. Keep `xiaohongshu` opt-in for Chinese-speaking campaigns rather than auto-enabling it on English-only runs.

---

## 3. Outbound UTM Attribution (`utm_source=<channel>`) & Conservative Link Hygiene

Mobile in-app browsers (`ios-webview` / Android WebViews in X, YouTube, Pinterest, and TikTok) routinely drop `document.referrer` when a user opens a link in Safari or Chrome, misclassifying real social traffic as `direct` in first-party analytics (Umami, GA4). However, UTM tags and outbound links carry **very different platform spam risk** — match link strategy to each channel's enforcement reality:

- **Keep `pack.json` and cooldown ledgers canonical (UTM-free):** `primary_url` and `verified_urls` store the clean verified HTTP `200` URLs. `promo_hub.py check-candidate` and `record-dispatch` automatically strip `utm_*` parameters when computing `normalized_url` so cross-channel deduplication stays exact.
- **Per-channel outbound URL & searchable brand visibility policy:**
  - `youtube-promoter` → clickable `?utm_source=youtube` on **Description Line 1** (plus clickable `pinned_comment` on long-form `video`; domain-allowed video pixels may display clean `BrandDomain` directly in persistent safe corner, thumbnails, and closing cards; Shorts bridges via `Related Video` to a `16:9` video)
  - `x-promoter` → **linkless `main_post` text naming `BrandName` naturally + clickable `?utm_source=x` link in `self_reply` comment by default** on product posts (proven highest real click conversion; attached `native-video`/`visual-card` pixels are domain-allowed and may display clean `BrandDomain` cleanly while tweet text stays linkless); also tag Bio & Pinned Tweet with `?utm_source=x`
  - `pinterest-promoter` → direct clickable `?utm_source=pinterest` in `destination_url` on a claimed domain (zero URL shorteners; clean `BrandDomain` corner credits allowed on pin art)
  - `reddit-promoter` → **clean unadorned canonical URLs (no `?utm_source=reddit`)** ONLY where subreddit rules allow links or a user asks
  - `tiktok-promoter` → **0 raw URLs / 0 `.com` bare domains / 0 unauthorized `"link in bio"`** across caption, frames (`ocr_domain_free: true`), VO, and comments — **AND mandatory pre-fold Line-1 `SearchBrand` / `Google "<SearchBrand>"`** + mobile-legible safe-zone persistent `SearchBrand` wordmark + unrushed `3–4s` `Search "<SearchBrand>" on Google` close (plus `?utm_source=tiktok` in Profile Bio once `bio_link_active: true`)
  - `instagram-promoter` → **0 raw URLs / 0 `.com`** in caption/overlays/comments (`ocr_domain_free: true`) — **AND mandatory 1× natural `SearchBrand` / `Google "<SearchBrand>"`** in caption + Slide-1 `SearchBrand` wordmark & final-slide/closing `Search "<SearchBrand>" on Google` credit (plus clickable `?utm_source=instagram` in Profile Bio & Story link stickers once active)
  - `threads-promoter` → **linkless `main_post` naming `BrandName` naturally (`≤ 500` chars, `0–1` native topic tag) + clickable `?utm_source=threads` link in `self_reply`** on `warming`/`established` product posts; on `cold` IG-linked accounts keep the first `2–3` posts link-free and default to `prepare-only` / mobile human-click posting
  - `xiaohongshu-promoter` → **0 raw URLs / 0 `.com` / 0 QR codes / 0 WeChat/DM redirect cues / 0 ad-law superlatives** — **AND natural 1× plain `BrandName` in body** + subtle last-slide corner `BrandName` (strictly `0` brand name in `title` and `0` in author `first_comment`; reply plain `BrandName` when readers ask)
- **Keep parameters minimal when used:** default to `utm_source=<channel>` alone (preserving any pre-existing verified non-UTM query parameters such as `?a=A1&b=105&utm_source=x`). Avoid `utm_medium` values starting with `p` or containing `organic`, which Umami misclassifies as paid or organicSearch traffic.
- **Platform linters verify both canonical membership and channel hygiene:** `check_x.py`, `check_youtube.py`, `check_pinterest.py`, `check_tiktok.py`, `check_instagram.py`, `check_threads.py`, and `check_xiaohongshu.py` enforce canonical URL verification, channel UTM rules, and anti-shadowban guardrails deterministically.
- **Post-publish first-party analytics bot-crawler filter (mandatory when reviewing UTM attribution):** never report top-level Umami or GA4 UTM counts as real human referrals without drilling down into **individual session timestamps, URLs, and device/OS/locale fingerprints**. Platforms routinely fire automated safety-scanner / link-preview fetches the exact second a post or video publishes (e.g., multiple UTM links hit within `< 1s` at publish time from identical `OS/browser/screen/locale` fingerprints or anomalous referrers). Exclude those automated probes explicitly and report confirmed human sessions separately from bot fetches.

---

## 4. Account Maturity Tiers, Niche Isolation & Shared Channel Locks (`--channel-locks`)

### Account Maturity Tiers (`cold` / `warming` / `established`) & 1 Niche = 1 Account

Before scaling daily cross-posting, classify each social account conservatively:

- **1 Niche = 1 Account on recommendation-graph platforms:** keep **TikTok, YouTube, Pinterest, Instagram, and Xiaohongshu** dedicated to a single coherent niche per account. Mixing unrelated products (e.g., craft tutorials and live sports/concert guides on one TikTok, Instagram, Xiaohongshu, or YouTube channel) confuses the audience classifier and suppresses organic distribution. A personal indie-maker **X** or **Threads** account can host multiple builder projects cleanly, though because Threads shares Meta moderation with its linked Instagram account, enforce conservative shared-account pacing on `cold` accounts.
- **`cold` (new / `< 100` followers / `< 21` days old / recovering from any filter hit):**
  - Lower frequency (`2–3×/week` Shorts/TikTok, `1` Pin every `2–3` days on a claimed domain, linkless X `main_post` with clickable `self_reply` link—pausing reply links only if Search Ban / Reply Deboost triggers).
  - Zero raw links or bare domains in TikTok captions and unsolicited replies; zero UTM links on Reddit.
  - Prefer **human-click / `prepare-only`** submission on automation-sensitive platforms (default on Reddit; also recommended via mobile app on TikTok if desktop web Studio uploads stall `< 50` views).
- **`warming` (clean search indexing, stable impressions, verified bio/domain):** gradually increase cadence while monitoring 24h search visibility (`from:<handle>` on X, TikTok search index, YouTube Shorts stay-vs-swipe rate, Reddit 5-minute survival).
- **`established` (verified audience engagement, claimed domains, healthy CQS/trust):** full multi-format rotation while keeping all platform anti-spam caps intact.

### Per-Project Confirmed Account Bindings (`accounts.json`)

Different operators legitimately organize social accounts differently (for example: one primary Google account hosting separate YouTube Brand Account sub-channels per project, separate dedicated login accounts per brand, or one shared personal maker account on platforms that do not support sub-channels). Rather than hardcoding one strategy inside a Skill, `promo-studio` persists the user's confirmed decision in plain text at `<workspace>/.promo-studio/<profile>/accounts.json` (gitignored so login emails never leak into Git):

```json
{
  "version": 1,
  "channels": {
    "youtube": {
      "login_account": "owner@example.com",
      "target_handle": "@projectchannel",
      "target_name": "Project Name",
      "target_id": "UCxxxxxxxxxxxxxxxxxxxxxx",
      "channel_mode": "subchannel",
      "allow_switch_login_account": false,
      "allow_switch_subchannel": true,
      "allow_create_channel": false,
      "confirmed_by_user": true,
      "notes": "Dedicated Brand Account sub-channel under primary Google account",
      "updated_at": "2026-12-05T15:30:00Z"
    }
  }
}
```

Enforcement contract:
- **First run / unbound channel:** inspect signed-in browser sessions read-only (never switching, creating, or posting), ask the user to choose the login account, target channel/handle/board, and policy flags, then save via `promo_hub.py account-set <channel> ...`.
- **Fail-closed publish gate:** `promo_hub.py record-dispatch --status send-pending` rejects any channel that lacks a valid `confirmed_by_user: true` binding in `accounts.json`.
- **Strict boundary adherence:** agents MUST verify both `login_account` and target identity before publishing, MUST NOT switch top-level login accounts when `allow_switch_login_account` is `false`, MUST NOT switch sub-channels when `allow_switch_subchannel` is `false`, and MUST NOT create channels when `allow_create_channel` is `false`.

### Shared Account-Level Channel Locks (`--channel-locks`)

When one solo founder operates multiple projects (e.g., `project-a` and `project-b`) using the **same logged-in Chrome accounts** (such as a shared personal maker X account or during transition before separating niche accounts), pass the same `--channel-locks <abs-path>` file (for example `/abs/path/to/shared/.promo-channels.json`) in every project's commands and schedules.

```json
{
  "version": 1,
  "channels": {
    "reddit": {
      "state": "paused",
      "reason": "Account shadowban appeal pending",
      "until": null,
      "updated_at": "2026-11-30T08:00:00Z"
    }
  },
  "shared_accounts": {
    "instagram:shared_handle": {
      "channel": "instagram",
      "account": "@shared_handle",
      "tier": "cold",
      "min_gap_hours": 72,
      "max_per_7d": 2,
      "notes": "Combined cap across Project A (Mon) & Project B (Fri)",
      "updated_at": "2026-12-07T15:00:00Z",
      "dispatches": []
    }
  }
}
```

Resolution rule for any channel & shared account:
- If **either** the shared lock file OR the project's local SQLite ledger sets a channel to `disabled` or active `paused` (`until` is null or `today <= until`), the effective state is blocked (`disabled` > `paused` > `enabled`).
- Pausing a channel in one project with `--scope shared` (or `--scope both`) immediately protects all other projects sharing that account, without affecting healthy channels.
- When multiple projects share one personal account (`channel_mode: "shared-account"`), configure a shared pacing policy via `promo_hub.py account-pacing-set <channel> --channel-locks <json> --account <handle-or-id> --tier cold --min-gap-hours 72 --max-per-7d 2`. Every `record-dispatch --channel-locks <json>` automatically syncs `send-pending`/`published`/`verified-public` activity across projects, releases slots on `failed`/`removed`, surfaces cooldown status in `channels`/`status`/`check-candidate`/`render-summary`, and **fails closed** on `send-pending` whenever either `min_gap_hours` or rolling `max_per_7d` would be violated across projects.
- Later, if a project moves to dedicated brand accounts, simply bind the new dedicated handle in `accounts.json` (or omit `--channel-locks`).

---

## 5. Multi-Project Schedule Staggering

When running direct-publish daily schedules across multiple projects on shared accounts:

1. **Put each project's schedule inside its own project** so each run naturally inherits its workspace, `.agents/product-marketing.md`, MCP tokens, and installed Skills.
2. **Stagger project schedules by at least 3–5 hours** (for example, Project A at `10:00` and Project B at `15:00` local time) so shared accounts never emit back-to-back bursts across projects.
3. **Pass the shared `--channel-locks` file** in both schedule prompts so any single-channel circuit breaker propagates immediately.
4. **Enforce Fail-Closed degradation inside every run:**
   - Check `promo_hub.py channels` first and skip any `paused`/`disabled` channel.
   - If a video fails rendering or visual QA, skip video-only dispatches (`youtube/shorts`, `tiktok/video`, `instagram/reels`, `threads/native-video`, `xiaohongshu/video-note`) for that run while still allowing QA-passed still-image or text formats (`x/visual-card`, `pinterest/standard-pin`, `instagram/carousel`, `threads/carousel`, `threads/visual-post`, `threads/text-post`, `xiaohongshu/image-note`, `reddit/gallery`) to proceed if eligible.
   - If a browser session is signed out, missing a channel, or gated by CAPTCHA/2FA, pause ONLY that channel locally/shared and continue healthy channels.

---

## 6. `promo_hub.py` CLI Quick Reference

Global flags (`--workspace`, `--profile`, `--channel-locks`) may appear before or after any subcommand:

| Subcommand | Required / Key Flags | Purpose |
| --- | --- | --- |
| `init` | `--workspace <dir> --project <slug> --origin <https://...> [--profile <slug>]` | Create per-project SQLite ledger once |
| `channels` | `[--workspace <dir>] [--channel-locks <json>]` | Show resolved `enabled` / `paused` / `disabled` state and `accounts.json` binding status for all 8 channels |
| `channel-set <ch>` | `--state enabled\|paused\|disabled --scope local\|shared\|both [--reason <txt>] [--until YYYY-MM-DD]` | Toggle one channel locally, across shared accounts, or both |
| `accounts` | `--workspace <dir> [--channel <ch>]` | Inspect user-confirmed login accounts, target channels/handles, and switch/create boundaries in `accounts.json` |
| `account-set <ch>` | `--workspace <dir> --login-account <id> [--target-handle <h>] [--target-name <n>] [--target-id <id>] [--channel-mode subchannel\|dedicated-account\|shared-account] [--allow-switch-login-account true\|false] [--allow-switch-subchannel true\|false] [--allow-create-channel true\|false]` | Persist a user-confirmed per-channel account binding in plain-text `accounts.json` (all switch/create flags default `false`) |
| `account-clear <ch>` | `--workspace <dir>` | Remove a channel's binding from `accounts.json` so onboarding confirms again |
| `account-pacing-set <ch>` | `--channel-locks <json> [--account <handle-or-id>] --tier cold\|warming\|established --min-gap-hours <h> --max-per-7d <n> [--notes <txt>]` | Set cross-project shared-account pacing limits (`min_gap_hours` + rolling 7-day cap) enforced fail-closed across all projects |
| `account-pacing-clear <ch>` | `--channel-locks <json> --account <handle-or-id>` | Remove a shared-account pacing policy from `--channel-locks` JSON |
| `status` | `--workspace <dir> [--days 30]` | Inspect recent dispatches and channel switches |
| `check-candidate` | `--workspace <dir> --topic-key <slug> [--url <url>] [--channel <ch>] [--cooldown-days 14]` | Check 14-day publish cooldown (stripping `utm_*`) & channel lock |
| `verify-urls` | `<url1> [<url2> ...]` | Verify live HTTP `200` without soft-404 `<title>` or `/login` redirects |
| `tag-url` | `--url <canonical-url> --channel <ch> [--campaign <slug>] [--medium <val>] [--content <val>]` | Append clean `utm_source=<channel>` (preserving existing non-UTM query params) |
| `probe-media` | `--file <path> [--extract-frames <qa-dir> --count 6] [--extract-audio <wav>]` | Probe PNG/JPEG/MP4 specs and extract QA frames & final mixed WAV audio |
| `validate-pack` | `--file <pack.json> [--strict-media]` | Validate `opc-promo-pack/v1` (`--strict-media` requires files on disk and `>= 1` `qa_passed: true` asset) |
| `record-dispatch` | `--workspace <dir> --dispatch-key <k> --topic-key <t> --channel <ch> --status <s> [--format <f> --canonical-url <u>] [--pack-dir <dir>] [--post-url <u>] [--verified-logged-out 0\|1]` | Record or advance dispatch state (`--format`/`--canonical-url` optional for `skipped`) |
| `render-summary` | `--file <pack.json> [--workspace <dir>] [--channel-locks <json>] [--out <SUMMARY.md>]` | Render concise campaign summary from `pack.json` + SQLite ledger |
| `schema` | *(none)* | Print canonical `opc-promo-pack/v1` template JSON |

Platform linters (`check_youtube.py`, `check_x.py`, `check_tiktok.py`, `check_pinterest.py`, `check_instagram.py`, `check_threads.py`, `check_xiaohongshu.py`) accept `--file <dispatch.json>` and optional `--for-publish` (which enforces rendered `media_path(s)` and `media_qa_passed: true`; use `"synthetic": true` only in fixture tests with placeholder URLs).
