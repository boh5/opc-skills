# Publishing, Dual Visibility Verification, and Daily Schedule Operations

Load this reference when saving workspace kits, managing the SQLite deduplication ledger, publishing authorized posts/videos through a signed-in browser, checking visibility, or running a recurring daily promotion schedule.

---

## 1. Workspace Layout & Ledger State Machine

Keep all persistent state and generated kits inside the **caller's project workspace** (never inside the installed Skill directory, and keep `.local/` and `.social-promo/` out of Git):

- **SQLite ledger:** `<workspace>/.social-promo/<profile>/state.sqlite` (managed via `scripts/promo_kit.py`; `--workspace` and `--profile` work either before or after any ledger subcommand)
- **Dated kit archive:** `<workspace>/.local/promo-kits/<YYYY-MM-DD>-<topic-slug>/`
  - `kit.json` — structured campaign data, verified URLs, platform copy, translations, media metadata, and QA flags (run `python3 scripts/promo_kit.py schema` for the exact canonical JSON skeleton)
  - `README.md` — deterministic copy-ready Markdown kit rendered by `promo_kit.py render-kit`
  - `assets/` — rendered stills and/or MP4 videos
  - `qa-frames/` — extracted storyboard PNGs inspected during visual QA
  - `publication.json` — created only after an authorized publish (IDs, permalinks, timestamps, dual-visibility results)

### Canonical `kit.json` Fields

- Top-level: `project`, `title`, `topic_key`, `content_language`, `review_language`, `status`, `rationale`, `verified_urls` (`{"https://...": 200}`), `media`, `platforms`, optional `shotlist`, optional `reddit_handoff` (`angle`, `url`, `communities`, `notes`).
- `media`: `{tier, target_format?, duration_sec?, files, qa_passed, notes?}`.
- `platforms`: any subset of `youtube` (`format`: `"shorts"` or `"video"`, `title`, `description`, `pinned_comment?`, `review_translation?`), `x` (`link_in_reply`, `main_post`, `self_reply`, `review_translation?`), `threads` (`post`, `review_translation?`), `tiktok` (`caption`, `review_translation?`), `instagram_reels` (`caption`, `review_translation?`).
- Batch ledger recording: run `promo_kit.py record-kit --workspace <abs-path> --profile <slug> --file <kit.json> --status ready-for-review` to map every platform in `kit.json` into SQLite cleanly (for subsequent publish transitions on individual platforms, use `record-item` with the recorded `item_key`).

### Status Lifecycle (per platform item)

```text
drafted -> ready-for-review -> send-pending -> published -> verified-public
                           \-> skipped        \-> failed / removed
```

- Always reserve `send-pending` **before** clicking Post/Publish in any browser session.
- Never jump straight to `published` without an observed post/video permalink or ID.
- Use `promo_kit.py pause --reason "..." [--until YYYY-MM-DD]` as a circuit breaker whenever an account hits rate limits, restrictions, shadowban indicators, or repeated upload errors; all subsequent runs must check `status` first and halt writes while paused.

---

## 2. Browser Publishing Guardrails (Authorized Runs Only)

Only execute browser writes when the user explicitly authorizes publishing the reviewed kit in the current run (or via an explicit user-configured publish scope).

### A. X (Twitter) Web Composer

1. **Confirm signed-in account:** inspect the visible handle (`@username`) in the signed-in browser tab before composing. If signed out, open `https://x.com/i/flow/login` and hand off to the user; never request passwords in chat or bypass 2FA/CAPTCHAs.
2. **Compose main post:**
   - Upload verified native media (MP4 or 1–4 PNGs) first and wait until upload/processing completes with visible preview thumbnails.
   - Enter the linted main tweet text (no external URL when `link_in_reply: true`) and confirm the composer shows zero character-limit overrun.
   - Reserve `send-pending` in the ledger.
   - Click Post once. If navigation or confirmation is ambiguous, **inspect `https://x.com/<handle>` before retrying** to prevent duplicate tweets.
3. **Post immediate self-reply:**
   - Open the newly created tweet permalink (`/status/<tweetId>`).
   - Post the verified self-reply containing the canonical HTTP `200` URL (and optional deep link).
   - Confirm the reply status ID appears under the main tweet and record both `main_post_url` and `reply_url`.

### B. YouTube Studio Upload

1. **Confirm signed-in Google account & active channel:** open `https://studio.youtube.com` in the signed-in browser.
   - If signed out, hand off login to the user.
   - If YouTube shows **"No channel"** or prompts to create a channel (`youtube.com/account`), **STOP and hand off to the user** — never auto-create a channel or invent a channel name / `@handle` unasked.
2. **Upload & metadata verification:**
   - Reserve `send-pending` in the ledger.
   - Upload the QA-verified MP4 (`1080×1920` for Shorts or `1920×1080` for standard video) and wait for both Upload and HD/Checks processing status.
   - Fill exact linted Title (`≤ 100` chars) and Description (confirming the canonical URL sits intact on Line 1).
   - Set audience (`No, it's not made for kids` unless explicitly children's content).
   - Set visibility strictly to what the user authorized (`Unlisted` or `Draft` if the user requested Studio review first; `Public` only when explicitly authorized).
   - After saving/publishing, verify the real `videoId` / Shorts URL in YouTube Studio Content list before reporting success.
3. **Pinned comment (when authorized & video is Public/Unlisted):**
   - Open the watch page, post the reviewed comment with the deep/compare URL, pin it, and verify the `Pinned by <channel>` badge appears.

### C. Companion Platforms (Threads / TikTok / Instagram Reels)

- Apply the same discipline: verify signed-in handle first, never bypass login/2FA/CAPTCHA, reserve `send-pending` before submit, verify creation on the profile feed before any retry, and close temporary verification tabs afterward.

---

## 3. Dual Visibility Verification & Analytics Hygiene

Always separate **creator/author view** from **independent public visibility**:

1. **Signed-in creator/author view:**
   - Confirm video/post permalink loads cleanly, media plays or renders completely, links are intact (X self-reply, YouTube description Line 1, pinned comment), and no restriction/strike/removal banner appears.
2. **Independent logged-out check:**
   - Open the published permalink in an isolated logged-out/incognito tab (or read-only unauthenticated HTTP check where applicable) **without bypassing any login wall, CAPTCHA, or anti-bot screen**, and close the temporary tab before replying.
   - **Platform note:** X frequently gates replies or tweets behind a login prompt for logged-out browsers; YouTube Studio checks may still be processing HD. If logged-out inspection is gated or unavailable, record `verified_logged_out: false` with the concrete reason — never mark public visibility verified from author view alone.
3. **Metric separation:**
   - Keep **platform metrics** (YouTube views/impressions/likes, X impressions/bookmarks/replies) strictly separate from **website outcomes** (Umami/GA4 referral visits, tool usage, signups, revenue). Only report website traffic or conversions when directly measured in first-party analytics for a matching time window.

---

## 4. Daily Scheduled Run Playbook (Review-First Default)

When configured as a recurring daily scheduled task for a project (such as a solo SaaS, creative tool, or content directory):

1. **Bootstrap & Gate:**
   - Read the project's marketing source of truth (`.agents/product-marketing.md`, `AGENTS.md`, or live catalog/MCP).
   - Run `promo_kit.py status`. If `paused` is true, stop cleanly and report.
2. **Select 1 Fresh Candidate:**
   - Choose one timely, high-intent topic (upcoming event/pre-sale, trending/seasonal item, high-utility tool feature, or comparison angle) not covered inside the cooldown window.
   - Confirm eligibility with `promo_kit.py check-candidate`.
3. **Verify URLs & Produce Media:**
   - Run `promo_kit.py verify-urls` on every outbound link (`200 OK` required).
   - Capture or render media (Tier 1 short video if the project/environment supports fast reliable rendering; otherwise Tier 2 crisp showcase/comparison stills; or Tier 3 shotlist if capture is unavailable).
   - Run `promo_kit.py probe-media` (for videos) and visually inspect every still/QA frame.
4. **Draft, Lint, Render & Record:**
   - Write `kit.json` with platform-native copy (YouTube + X + requested companions) and complete verbatim review translations when the copy language differs from the operator's language.
   - Run `promo_kit.py lint-kit --file <kit.json>` — fix any errors before finishing (max 1 targeted rewrite).
   - Run `promo_kit.py render-kit --file <kit.json> --out <README.md>` and batch-record the kit in SQLite via `promo_kit.py record-kit --workspace <abs-path> --profile <slug> --file <kit.json> --status ready-for-review` (unless the user explicitly configured an authorized publish scope for a specific platform).
5. **Compact Daily Chat Report (10–15 lines max):**
   - Date, project, selected topic + 1-line reason why today
   - Verified HTTP `200` URLs
   - Media tier + QA status (resolution/duration/frame count or still count)
   - One-line preview of YouTube title and X hook
   - Ledger status (`ready-for-review`, zero external posts sent in draft mode)
   - Absolute path to the full local kit directory (`README.md` + assets)
   - Do **not** paste the entire multi-platform kit into chat during automated daily runs unless the user explicitly asked for inline copy; keep chat crisp and scannable while saving full copy-ready drafts locally.
