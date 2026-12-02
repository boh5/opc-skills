# Browser Publishing, 5-Minute Survival Audit, Channel Locks, and Archiving

Load this reference when checking channel locks, interacting with Reddit's web composer in a signed-in browser, running the mandatory 5-minute silent-removal check, verifying dual visibility, or archiving records.

## Channel lock, CQS maturity gate, and human-click default

- **Check channel locks first:** when paired with `$promo-studio`, run `promo_hub.py channels` (passing `--channel-locks <shared-file>` if multiple projects share the Reddit account). If `reddit` is `paused` or `disabled`, stop immediately and do not open or write to Reddit.
- **Enforce CQS & Account Maturity Gate before any promotional write:** verify email is confirmed, IP is stable (no VPN hopping), account age is `≥ 21` days, `CQS >= Moderate`, and recent profile history keeps a **`≥ 5:1` non-promotional-to-promotional ratio**. If not met, halt promotional writes and hand off to `$reddit-warmup`.
- **Default to `prepare-only` human-click handoff:** because Reddit actively fingerprints browser-automation submits, default to preparing the verified target URL, custom PNG/media path, and exact copy (+ verbatim translation) so the human can paste and submit manually in their normal browser. Only drive the web composer to submit when the account is mature (`CQS >= Moderate`) AND automated submission is explicitly requested.
- Confirm the visible signed-in username (via profile menu or `/api/me.json` in the signed-in tab) before reading private stats or writing.
- If the browser is signed out, navigate to `https://www.reddit.com/login/`, pause `reddit` in the channel locks, and hand off to the user. Never request passwords in chat or bypass CAPTCHAs/security checks.
- Check live subreddit rules (`/about/rules.json`, `/about.json`) and recent feed position before composing.

## Reddit unified composer guardrails

Reddit's web composer uses nested Shadow DOM components (`r-post-composer-form`, `r-post-media-input`, `edit-gallery-modal`, `edit-image-modal`, `shreddit-composer`) with recurring pitfalls:

- **Avoid duplicate gallery uploads:** uploading to a hidden `<input type="file">` inside `r-post-media-input` while `input[name="type"]` is still `TEXT` can queue images without switching the post to `IMAGE`/`GALLERY`; a second upload via the visible toolbar then appends duplicates. Upload once through the active media toolbar input, then verify `postType` (`IMAGE`/`GALLERY` or `VIDEO`) and exact unique media count.
- **Native video uploads:** confirm video processing finishes cleanly in the composer preview (zero upload errors) before submitting.
- **Shadow DOM traversal:** when editing slide captions or outbound URLs inside `edit-gallery-modal` and `edit-image-modal`, traverse each custom element's `.shadowRoot` and save both the per-image modal and parent gallery modal.
- **Markdown body verification:** switch `shreddit-composer` to Markdown mode when using links or lists, verify non-zero textarea length before clicking Post, and visually inspect the filled composer.
- **Comment submit popover trap:** typing a URL into a comment box can open a floating link-edit toolbar that intercepts pointer clicks on Submit. Verify the comment text, trigger Submit cleanly, and wait for the new comment ID to appear in the post's JSON before reporting success.
- **Prevent double-posting:** reserve `send-pending` in the ledger first; if clicking Post times out or redirects ambiguously, **never click Post again** until you inspect `/user/<account>/submitted/` (or `/comments/`).
- **Gallery submitted with empty body:** if a gallery post submits without body text and Reddit does not expose Edit Post on gallery posts, keep the clean 0-link gallery main post intact and place the description + canonical link in the first OP top-level comment (verified separately).

## Mandatory 5-minute survival audit & shadowban circuit breaker

Roughly **5 minutes after** submitting an authorized post or Play A comment:

1. Re-read `/user/<account>/comments.json` (for replies) or `/user/<account>/submitted.json` (for posts) in the signed-in browser.
2. Explicitly check **`body !== "[ Removed by Reddit ]"`** (and `removed_by_category === null`, plus `media_metadata` status `"valid"` when an inline comment image was attached).
   - **Critical quirk:** Reddit's site-wide spam filter frequently replaces a comment's `body` with `"[ Removed by Reddit ]"` while leaving `removed_by_category: null`! Never judge survival from `removed_by_category` alone.
3. **If a site-wide `[ Removed by Reddit ]` hit occurs:**
   - **Halt all Reddit writes immediately — never delete-and-repost** (reposting or rapid edits during active site-wide filtering can trigger or deepen a full shadowban). Record `removed` in the ledger and stop any further Reddit posting/commenting in the run.
   - Run the read-only signed-in **shadowban hard probe** before touching anything: inspect `/user/<account>/submitted.json` for bulk retroactive `removed_by_category: "reddit"` flips on older unrelated posts AND check whether `https://www.reddit.com/appeal` renders an active spam/shadowban appeal form (remember `/api/me.json` still reports `is_suspended: false` while shadowbanned!).
   - Immediately set `reddit` to `paused` **both locally and in any configured `--channel-locks` shared file** (`promo_hub.py channel-set reddit --state paused --scope both --workspace <dir> --channel-locks <shared-file> --reason "site-wide [ Removed by Reddit ] / shadowban circuit breaker"`), stopping Reddit across all projects sharing that account while healthy platforms continue undisturbed. Only after the operator reviews the probe outcome (and only if the account is confirmed NOT shadowbanned) should any dead stub cleanup be considered.

## Dual visibility verification

Always separate signed-in author checks from independent public visibility:

1. **Signed-in author view:** open the published permalink and verify exact `postId`/comment ID, media/captions/body, clean canonical links (when an outbound URL was permitted), Brand Affiliate state, and absence of removal or pending-review banners.
2. **Independent logged-out view:** open the published permalink in an isolated logged-out/incognito tab without bypassing any security challenge, verify `loggedOut === true`, visible media/text, and absence of removal banners, then close the temporary tab immediately. If Reddit presents a network-security block or CAPTCHA, stop without bypassing it and mark `verifiedLoggedOut: false` with the concrete reason.

## Archiving and performance tracking

Preserve a reproducible record in the project's authorized workspace (such as `marketing/reddit/YYYY-MM-DD-<slug>/` or the `$promo-studio` campaign `dispatches/reddit.json`):

- Exact draft copy, media files, screenshots, and `publication.json` recording `account`, `community`, `format` (`gallery`, `native-video`, `text-walkthrough`, `play-a-reply`), `postId`, `url`, `state`, `authorViewVerified`, `fiveMinSurvivalChecked`, `bodyNotRemovedByReddit`, `verifiedLoggedOut`, `checkedAt`, and optional dated `insightsSnapshot`.
- Keep Reddit Post Insights strictly bounded to Reddit visibility and engagement; never claim website referral visits or conversions unless verified in separate first-party analytics.
