---
name: promo-studio
description: >-
  Orchestrate cross-platform product promotion: toggle channel switches (enabled/paused/disabled), manage per-project account bindings and shared-account pacing, verify live URLs, and build/QA non-duplicate master packs (opc-promo-pack/v1) for the 8 platform promoter Skills. Do not use for standalone platform copy/posting, personal X drafting (x-post-writer), Douyin explainers, or backlink submissions.
metadata:
  version: "0.15.0"
---

# Promo Studio

Create once, adapt natively everywhere — **without sounding like an engineering report or corporate ad**. `promo-studio` separates **operations & safety** (`promo_hub.py`, channel locks, `accounts.json`, shared-account 72h pacing, live HTTP `200` verification, fail-closed media QA) from **creative authoring** (clean-context human writing + short punchy TTS videos & native visuals).

## Stage 1 — Ops preflight, market routing, and minimal brief

Read the project's own source of truth (`.agents/product-marketing.md`, `AGENTS.md`, live `/llms.txt`, sitemap, or catalog). Never import another project's facts or fabricate claims.

1. **Check channel switches, bindings, and shared-account pacing first:**
   ```bash
   python3 scripts/promo_hub.py channels --workspace <abs-path> --profile <slug> [--channel-locks <shared-locks.json>]
   ```
   - Skip any `paused` or `disabled` channel (local OR shared lock). Pausing one channel never halts healthy channels.
   - Enforce confirmed `accounts.json` bindings (`promo_hub.py accounts` / `account-set`) before any live publish — never silently switch login accounts or auto-create channels.
   - When multiple projects share one personal account (`channel_mode: "shared-account"`), enforce combined cross-project caps via `promo_hub.py account-pacing-set <ch> --channel-locks <json> --account <handle-or-id> --tier cold --min-gap-hours 72 --max-per-7d 2` (staggered weekdays ≥ 72h apart; `send-pending` fails closed automatically if cooling down).
2. **Pick 1 fixed primary topic per run + clean per-market language routing (`audience_locales`):**
   - Pick **1 high-intent, timely topic** anchored to the project's primary commercial vertical (as documented in `.agents/product-marketing.md` — never burn primary promo slots on secondary side features unless explicitly requested) and check cooldown with `promo_hub.py check-candidate --cooldown-days 14`.
   - **Prioritize real audience questions (`promo-inbox` feedback loop):** when a local or shared ops `promo-inbox` ledger exists, check `inbox_hub.py feedback-report --days 14` before inventing a topic from scratch — prioritize recurring real commenter questions, verified model-fix follow-ups, and TikTok Reply-with-Video comparison candidates that clear cooldown and data-truth gates.
   - **Never force-translate irrelevant local topics across markets:** set `audience_locales` honestly (e.g., `["en"]`, `["zh-CN"]`, or `["en", "zh-CN"]`). If a secondary-language channel (e.g., `xiaohongshu` on an English-first site, or overseas channels on a Chinese-first site) has weak audience fit for today's primary topic, **either pick 1 independent topic pack for that language market OR skip that channel cleanly**.
3. **Verify URLs live & calibrate against real native hits:**
   - Run `promo_hub.py verify-urls <url1> ...` (live HTTP `200`, no soft-404/`/login`); keep `pack.json` URLs canonical and UTM-free.
   - **Anchor to real feeds (`reference-hits.md`):** on first setup per project (and periodic refreshes), inspect 3–5 genuinely high-performing native posts in the project's niche and save brief notes on their cover style, copy length, and tone in `<workspace>/.promo-studio/<profile>/reference-hits.md` so creative output matches real peers instead of generic SaaS templates.
4. **Emit `pack.json` (`opc-promo-pack/v1`) as a Fact Ceiling, NOT a copy outline:**
   - Include `creative: { hook_angle, persona }` (1 plain-speech human problem/contrast + natural peer voice).
   - **`key_facts` is strictly a Fact Ceiling** — downstream copy/scripts may ONLY cite numbers present in `key_facts`, using **0–2 everyday numbers naturally**, and MUST NEVER recite every bullet like a benchmark report.
   - **Quarantine `disclosures`:** keep legal/non-affiliation caveats at the bottom of YouTube descriptions and on the website itself — never paste them into X, Threads, TikTok, Instagram, or Xiaohongshu captions or slide footers.

## Stage 2 — Clean-context creative authoring, media, and brand/link matrix

Load [organic-short-video-production.md](references/organic-short-video-production.md) and [media-production-and-qa.md](references/media-production-and-qa.md) when producing videos or stills.

- **Isolate writing from compliance clutter:** when drafting platform copy or video scripts (via a clean-context subagent when supported, or a separate clean pass), pass ONLY the compact brief (`creative`, `brand_name`, `fact_ceiling`, `reference-hits.md` notes) + each platform's concise voice guide & hard bounds — **zero `accounts.json`, zero DOM runbooks, zero CLI checklists, zero legal boilerplate**. Write pure human copy first; add `review_translation` only afterward in review mode.
- **Link & Platform-Split Brand Visibility Matrix (never over-hide the domain where allowed, and never leak generic names on OCR-strict apps):**
  - **Clickable-link & domain-allowed visual channels (`YouTube`, `X`, `Pinterest`, `Reddit`):**
    - **Links:** **YouTube** (Description Line 1 `?utm_source=youtube` + long-form `video` pinned comment), **X** (linkless `main_post` text naming `BrandName` + **clickable `?utm_source=x` link in `self_reply` comment** by default on product posts), **Pinterest** (`destination_url` with `?utm_source=pinterest`), **Reddit** (clean UTM-free canonical URL only where rules allow or requested).
    - **On-screen pixels (`YouTube 16:9`, `YouTube Shorts`, `X native-video` / `visual-card`, `Pinterest`):** these platforms do **NOT** suppress clean domains inside video frames or images. Display the clean **`BrandDomain`** (e.g. `example.com`, no `https://`) directly in the persistent safe-corner wordmark, covers, and closing card (`BrandDomain` + `Link Below` / `Link in Reply`) so viewers immediately recognize it is a website instead of mistaking a descriptive brand phrase for ordinary text.
  - **OCR-strict zero-URL / zero-`.com` channels (`TikTok`, `Instagram`, `Xiaohongshu`; plus `Threads` cold-IG warm-up):** strictly **0** `https://` URLs, **0** `.com` bare domains, **0** QR codes, **0** DM/WeChat redirect bait in frames, captions, or VO (`ocr_domain_free: true`). On **overseas zero-domain channels (`TikTok`, `Instagram`)**, pick a **Google-unique `SearchBrand` token** (`search_brand` in `pack.json`, matching the site's primary brand/domain stem without `.com`) **AND enforce a live Google SERP Gate (`search_brand_serp_verified`)**:
    - **If `<SearchBrand>` IS verified top-3 on Google for the official site (`search_brand_serp_verified: true`):** pair a **mobile-legible, borderless persistent `SearchBrand` wordmark** strictly inside the safe zone (`36–44px` bold white with crisp dark shadow at `y ≥ 220px` on `1080×1920`, zero bulky SaaS pill, zero `.com`), a natural mid-video spoken mention at the payoff pivot (`~4–10s`, keeping `0–4s` pure hook), an **unrushed `3–4s` closing hold** reading **`SearchBrand` · `Search "<SearchBrand>" on Google`**, and a natural Line-1 pre-fold `SearchBrand` / `Google "<SearchBrand>"` caption cue (plus legible Slide-1 `SearchBrand` wordmark + final-slide `Search "<SearchBrand>" on Google` credit on IG carousels).
    - **If `<SearchBrand>` is NOT yet verified top-3 on Google (`search_brand_serp_verified: false`, e.g. new brand or rebrand rollout):** **NEVER tell viewers `"Search <SearchBrand> on Google"`** (which leaks traffic straight to competitors). Keep the clean safe-zone `SearchBrand` wordmark, ensure the account's Profile Bio clearly displays the short domain (`example.com`), and use a natural profile pointer on the `3–4s` closing hold & Line-1 caption (**`SearchBrand · Tool on my profile`** / **`Check my profile`**, omitting `"link in bio"` while `bio_link_active: false`). Tag Bio/Story links with `?utm_source=instagram|tiktok` once active.
    - **Threads:** linkless `main_post` naming `BrandName` + `≤ 1` topic tag + clickable `?utm_source=threads` link in `self_reply` on `warming`/`established` product posts (keep early `cold` IG-linked posts linkless).
    - **Xiaohongshu (`zh-CN`):** keep titles brandless and omit search-engine redirect phrases; use 1× natural plain `BrandName` in body + subtle last-slide corner credit only.
- **GEO-Primary dual-track video craft (`16:9` primary for YouTube + dual-overlay `9:16` for domain-allowed vs. OCR-strict vertical feeds, fail-closed QA):**
  - On YouTube, treat **`16:9` GEO Explainer (`video_16x9`, `60–180s`, `format: "video"`) as the primary format**: on multi-run schedules (e.g., 3×/week Mon/Wed/Fri), allocate the **majority (`≥ 2×/week`, e.g., Mon & Wed) to `16:9` GEO `video`** with a question-shaped title, complete spoken Q&A + external `.srt` soft captions (do NOT burn hardcoded captions onto `16:9` so YouTube CC auto-translation works cleanly), a **legible persistent top-corner borderless `BrandDomain` wordmark (`30–36px`)** + closing `BrandDomain` / `Link Below` card, `≥ 3` sub-question chapters, structured description summary, and clickable pinned-comment summary + `?utm_source=youtube` link; cap YouTube **`shorts` at `≤ 1×/week` (e.g., Fri)** bridged via `Related Video` to an existing `16:9` video. On `1×/week` schedules, default YouTube to `16:9` GEO `video` (never Shorts-only, and never publish Shorts while a channel has `0` live `16:9` videos).
  - Keep vertical clips tight (`video_9x16`, `18–28s`, `≤ 70` spoken words, local TTS + real capture, 1 sharp contrast, Frame-0 motion, clean BGM, banning bulky SaaS HUD pills, monospace telemetry boxes, dark SaaS bento cards, and white modal popup end-cards). When a run enables **both** domain-allowed vertical channels (`X native-video`, secondary `YouTube Shorts`) and OCR-strict channels (`TikTok`, `Instagram Reels`), capture & mix audio **once** (domain-free VO) and export two lightweight overlay variants: a **domain-visible variant** (`ocr_domain_free: false`, showing `BrandDomain` in safe-zone wordmark + closing card for X / YouTube Shorts) and a **domain-free variant** (`ocr_domain_free: true`, showing `SearchBrand` + `Search "<SearchBrand>" on Google` for TikTok / IG Reels).
  - Probe every rendered asset with `promo_hub.py probe-media --extract-frames ... --extract-audio ...`, inspect frames + audio via `read_file`, and fail closed (`qa_passed: false`) on any defect.

## Stage 3 — Assembly, deterministic lint, and lazy-loaded publishing

Load [promo-pack-contract.md](references/promo-pack-contract.md) for the exact `pack.json` schema, shared locks, and CLI reference.

1. Validate `pack.json` with `promo_hub.py validate-pack --file <pack.json> [--strict-media]`.
2. Hand off to each enabled, audience-matched platform Skill (`youtube-promoter`, `x-promoter`, `reddit-promoter`, `tiktok-promoter`, `pinterest-promoter`, `instagram-promoter`, `threads-promoter`, `xiaohongshu-promoter`). Merge clean copy with verified metadata, run each platform linter (`check_*.py [--for-publish]`), and load browser publishing runbooks **only** when publishing is explicitly authorized.
3. Record every dispatch via `promo_hub.py record-dispatch` (always passing `--channel-locks` when configured), render `SUMMARY.md`, and keep review/chat reports compact.
4. **Post-publish analytics audit:** when checking UTM referrals in Umami/GA4, always drill into session timestamps and device/OS fingerprints to separate publish-second platform safety crawlers from real human sessions.
