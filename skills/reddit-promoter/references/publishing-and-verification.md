# Browser publishing, dual verification, and archiving

Load this reference when interacting with Reddit's web composer in a signed-in browser, verifying published posts or comments, or recording archival files and Post Insights.

## Browser session and login checks

- Confirm the visible signed-in username (for example via the profile menu or `/api/me.json` in the signed-in browser tab) before reading private post stats or writing.
- If the browser is signed out, navigate to `https://www.reddit.com/login/`, make the tab visible, and wait for the user to log in. Never request passwords in chat or bypass CAPTCHAs/security checks.
- Check live subreddit rules and feed position from the signed-in browser before preparing the composer.

## Reddit unified composer guardrails

Reddit's web composer uses nested Shadow DOM components (`r-post-composer-form`, `r-post-media-input`, `edit-gallery-modal`, `edit-image-modal`, `shreddit-composer`) with several recurring pitfalls:

- **Avoid duplicate gallery uploads:** uploading to a hidden `<input type="file">` inside `r-post-media-input` while `input[name="type"]` is still `TEXT` can queue images without switching the post to `IMAGE`/`GALLERY`; a second upload via the visible toolbar then appends duplicates. Upload once through the active gallery/media toolbar input, then verify `postType` is `IMAGE`/`GALLERY` and the unique preview image count equals the intended slide count.
- **Shadow DOM traversal:** when editing slide captions or outbound URLs inside `edit-gallery-modal` and `edit-image-modal`, traverse each custom element's `.shadowRoot` and explicitly save both the per-image modal and the parent gallery modal.
- **Markdown body verification:** if using Markdown links or lists, switch `shreddit-composer` to Markdown mode, verify the textarea actually received the full text (checking non-zero length before clicking Post), and visually inspect a screenshot of the filled composer before pausing for review or submitting.
- **Comment submit popover trap:** typing a URL into a comment box can open a floating link-edit toolbar that intercepts pointer clicks on the submit button. Verify the comment text, trigger the submit button cleanly, and wait for the new comment ID to appear in the post's JSON before reporting success.
- **Prevent double-posting:** if clicking Post times out or redirects to the subreddit feed rather than `/comments/<id>/`, **never click Post again** until you check `/user/<account>/submitted/` to see whether the post was already created.
- **Gallery submitted with empty body:** if a gallery post submits without body text and Reddit does not expose Edit Post on gallery posts, keep the clean 0-link gallery main post intact and place the reviewed description plus canonical link in the first OP top-level comment (then verify the comment separately).

## Dual visibility verification

Always separate signed-in author checks from independent public visibility:

1. **Signed-in author view:** open the published permalink (`/r/<sub>/comments/<postId>/...`) and verify:
   - exact `postId`, permalink, and `postType` (`gallery`, `image`, or `text`),
   - all expected slides, captions, body text, clickable links, and Brand Affiliate state,
   - absence of Reddit removal or pending-review notices (`removed_by_category === null`, no filter-removal or awaiting-moderator-approval banner).
2. **Independent logged-out view:** open the published post (and OP comment permalink when applicable) in a separate logged-out/incognito tab without bypassing any security challenge:
   - verify `loggedOut === true`, `postFound === true`, `removalBanner === null`, visible media, body/comment text, and clickable links,
   - close the temporary incognito tab before replying.
   - if Reddit presents a network-security block, CAPTCHA, or cache miss, stop without bypassing it and explicitly mark `verifiedLoggedOut: false` with the concrete reason.

## Archiving and performance tracking

When writing to an authorized project workspace (such as `marketing/reddit/YYYY-MM-DD-<slug>/`), preserve a reproducible record:

- `draft.json`, `title.txt`, `post.txt`, optional `comment.txt`
- rendered images and a composite `gallery-review.png` (plus `reddit-review.png` / `reddit-published.png` screenshots)
- `publication.json` recording:
  - `account`, `community`, `postId`, `title`, `url`, `state` (`published`, `filtered`, `deleted`)
  - `postType`, `imageCount`, `brandAffiliate`, `mainPostHasLinks`, `galleryCaptionsVerified`
  - `authorViewVerified`, `authorViewRemovalNotice`, `authorViewPendingReviewNotice`
  - `verifiedLoggedOut`, `loggedOutRemovalNotice`, `checkedAt`, `evidence`
  - `comment` and `replies` objects (IDs, URLs, verification timestamps, public visibility)
  - optional dated `insightsSnapshot` (`checkedAt`, `ageMinutes` or window, `views`, `score`, `upvoteRatio`, `comments`, `topCountries`)

Keep Reddit Post Insights strictly bounded to Reddit visibility and engagement. Do not claim website referral visits, signups, or revenue from Reddit views unless verified in separate first-party analytics.
