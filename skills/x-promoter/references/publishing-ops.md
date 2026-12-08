# X Browser Publishing, DraftJS Hygiene, and Search Ban Ops

Load this reference **only** when authorized to publish on X or audit Search Ban / Reply Deboost health.

---

## 1. Account Binding & Pre-Flight (`accounts.json`)

1. Inspect `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel x`). If unbound, read-only check the signed-in `@handle`, confirm login/target handle and switch policy with the user, and run `promo_hub.py account-set x ...` first.
2. Verify the visible signed-in `@handle` matches `accounts.json`. If signed out, challenged, or on a different account with `allow_switch_login_account: false`, stop immediately, pause `x` cleanly, and hand off to the user.
3. Require `check_x.py --for-publish` exit `0` and `media_qa_passed: true` before reserving `send-pending` in `promo_hub.py` (always passing `--channel-locks` when configured).

---

## 2. X Web Composer Guardrails

1. **Main posts (`https://x.com/compose/post`):** upload media first and wait until thumbnail/video preview finishes loading. If copy ends with `#hashtag`, type a trailing space or press `Escape` to dismiss `[role="listbox"]` before clicking Post.
2. **Inline replies (`/status/<id>`):** focus `[data-testid="tweetTextarea_0"]` **first** so X expands the reply toolbar and binds `input[data-testid="fileInput"]` before attaching images.
3. **DraftJS URL paste hygiene (critical):** whenever posting text containing a URL (`self_reply` or `link_requested: true` reply), **never** use DraftJS `insertText` or simulated typing (DraftJS mangles `?utm_source=x`). Dispatch a synthetic **`ClipboardEvent('paste')`** into the focused editor, confirm the preview renders intact, and verify `entities.urls[0].expanded_url` via `https://cdn.syndication.twimg.com/tweet-result?id=<status_id>` after posting.
4. **No duplicate retries:** if clicking Post times out or redirects ambiguously, inspect `https://x.com/<handle>` before retrying.
5. **Self-reply link:** when `link_in_reply: true`, open the created `/status/<id>` permalink, post `self_reply` via `ClipboardEvent('paste')`, and record both `main_post_url` and `reply_url`.

---

## 3. Verification & Search Ban / Reply Deboost Circuit Breaker

- Verify signed-in author view AND an independent logged-out view (closing temporary tabs immediately). Because X often login-gates logged-out tabs, record `verified-public` (`--verified-logged-out 1`) ONLY when public access or Syndication/oEmbed confirms visibility; otherwise keep `published` (`--verified-logged-out 0`).
- Periodically check `from:<handle>` logged-out and inspect whether replies get folded behind `"Show probable spam"`. If Search Ban or Reply Deboost appears, pause `x` for **48–72 hours** (`promo_hub.py channel-set x --state paused --scope both --reason "X Search Ban / Reply Deboost cooldown"`) with zero automated posts or link replies until recovered.
