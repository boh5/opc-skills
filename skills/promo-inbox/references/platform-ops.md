# Platform Inbox Surfaces, Account Binding & Browser Ops

Load this reference **only** when executing live browser scans or authorized reply sends via `browse` MCP / Computer Use. Always open a temporary background tab (never hijack unrelated tabs, never activate the browser window) and close every tab you opened inside `finally`.

---

## 1. Universal Pre-Flight & Account Binding Rules

1. **Read-only verify the active account BEFORE reading private DMs or clicking Send.** Match the visible handle/ID against the registered project's `.promo-studio/<profile>/accounts.json`.
2. **Never bypass gates:** if a platform redirects to login, demands 2FA, displays a CAPTCHA/slider, or locks DMs behind an encrypted PIN/passcode, stop scanning that surface immediately, record `blocked:<reason>` in the run summary, and move on to other healthy channels.
3. **Never double-send:** always call `inbox_hub.py reserve-send` BEFORE clicking Submit, click Submit **once**, verify the reply appears in the live thread/conversation, and call `inbox_hub.py mark-sent`. If a click times out ambiguously, reload and inspect the thread BEFORE retrying.
4. **Natural pacing:** wait **15–40 seconds** between consecutive reply sends on the same platform. Stop immediately and run `inbox_hub.py pause <channel> --days 7 --reason "..."` on any anti-automation toast or rate-limit warning.

---

## 2. Platform-by-Platform Verified Surfaces

### YouTube (`youtube`) — Comments, Viewer Posts & Mentions (No DM surface)
- **URL pattern:** `https://studio.youtube.com/channel/<target_id>/comments/inbox`
  - Defaults to `Unresponded` (`COMMENT_CATEGORY_NOT_ENGAGED`) — ideal for clean incremental inbox triage.
  - Also check the `Mentions` (`提及`) tab if active.
- **Multi-channel Brand Account switching (critical):**
  - If Chrome's active YouTube Studio session is currently on Channel A, opening Channel B's `/channel/<target_id>/comments/inbox` shows `"Oops, you don't have permission / 糟糕，你无权查看此页面"`.
  - When `accounts.json` has `allow_switch_subchannel: true` under the same verified `login_account`, click **`Switch account` (`切换账号`)** (or visit `https://www.youtube.com/channel_switcher`), select ONLY the exact bound `target_id` / `target_handle`, then open `https://studio.youtube.com/channel/<target_id>/comments/inbox`.
  - Wait until Studio SPA renders comment containers or the empty-state message (`waitForFunction` up to 10–12s; do not treat a blank shell at 3s as empty).
- **Sending a reply:** prefer replying directly inside `studio.youtube.com/channel/<target_id>/comments/inbox` (which scopes identity to `<target_id>`): click `Reply` (`回复`) on the exact comment thread, type into the reply textarea, verify text, click `Reply` (`回复`), wait ~2–3s, and verify the posted reply renders under the parent comment with author handle matching `target_handle`. If ever replying on a `www.youtube.com/watch` page instead of Studio, **first open `#avatar-btn` on `www.youtube.com` to confirm the active `@handle` matches `target_handle`** (`www.youtube.com` can hold a different sibling sub-channel cookie from Studio), and delete + re-post immediately if read-back shows a sibling `@handle`.

### X (`x`) — Mentions, Replies & XChat DMs
- **Comments / Mentions:**
  - `https://x.com/notifications/mentions` (primary — catches direct replies and `@handle` mentions).
  - Optionally scan `https://x.com/notifications` for quote-tweets or replies to your own posts that might not list under Mentions.
  - Verify visible profile handle in the left sidebar matches `accounts.json` (`target_handle`).
- **DMs (XChat):**
  - `https://x.com/messages` redirects to **`https://x.com/i/chat`** on modern X web.
  - Wait 5–8s for XChat hydration. If XChat prompts for an encrypted chat **passcode / PIN** (`Enter your passcode` / `输入密码`), **do NOT guess or bypass** — mark `x:dm` as `blocked:pin_required` and report cleanly while still handling `x:mentions`.
- **Sending a reply (DraftJS URL paste guardrail):**
  - Open the specific `/status/<id>` permalink to read full parent context and confirm you haven't already replied.
  - Focus `[data-testid="tweetTextarea_0"]` first.
  - **Whenever the reply contains a URL**, dispatch a synthetic `ClipboardEvent('paste')` into the focused editor (DraftJS mangles `?utm_source=x` when typed character-by-character). Verify preview renders cleanly before clicking `[data-testid="tweetButtonInline"]` / `[data-testid="tweetButton"]`.
  - Circuit breaker: if replies begin folding behind `"Show probable spam"` or X shows a rate/anti-bot prompt, immediately pause `x` for 72h–7d.

### TikTok (`tiktok`) — Studio Comments & Messages
- **Comments:** **`https://www.tiktok.com/tiktokstudio/comment`**
  - Centralized comment inbox across all videos on the signed-in account. Displays commenter handle, relative age, comment body, parent video caption, and `Reply` (`回复`) action.
  - **SPA hydration wait:** wait via `waitForFunction` (up to 10–12s) until comment items or explicit empty-state text appear — TikTok Studio renders an empty body for the first 4–6 seconds.
- **DMs:** **`https://www.tiktok.com/messages`**
  - Wait via `waitForFunction` until `"Loading..."` clears and the conversation pane mounts (up to 10–12s). Check both main inbox and Message Requests if present.
- **Sending a reply:**
  - Confirm text passed `check-reply` with **0 URLs, 0 `.com`, 0 off-platform cues**, and **`≤ 150` chars** on `comments` (TikTok Studio web reply input enforces a hard `maxlength=150` truncation).
  - Click `Reply` (`回复`) on the exact target comment row, fill the inline reply box, submit once, wait 3s, and verify the reply persists (refresh or inspect expanded thread).
  - Circuit breaker: immediately pause `tiktok` on CAPTCHA puzzle, `"Commenting too fast"`, or login challenge.

### Instagram (`instagram`) — Notifications, Post Comments & Direct Inbox
- **DMs & Message Requests:**
  - **`https://www.instagram.com/direct/inbox/`** (verify signed-in username matches `accounts.json`, check primary messages AND **`Requests` / `陌生消息`** at `/direct/requests/`).
- **Comments:**
  - Open `https://www.instagram.com/<target_handle>/` and inspect the left-rail **Notifications (`通知`)** drawer, plus open recent published post URLs from registered projects' `state.sqlite` when comment count > 0 (notifications drawer can hide older comment threads).
- **Cold-account safety boundary (`account_tier: "cold"`):**
  - Meta aggressively flags desktop-automated commenting and DMing on cold personal accounts (`< 100` followers or `< 21` days active).
  - Keep `instagram` in **`draft-only`** mode while cold unless the user explicitly opted into `allow_cold_auto`; on any `"Try again later"`, `"automated behavior"`, or checkpoint dialog, immediately run `inbox_hub.py pause instagram --days 7`.

### Threads (`threads`) — Activity (Replies & Mentions) & Web Messages
- **Replies & Mentions:**
  - **`https://www.threads.com/activity`** (check **Replies / 回复** and **Mentions / 提及** tabs; verify visible signed-in `@handle` matches `accounts.json`).
  - Also open recent published Threads post permalinks (`https://www.threads.com/@<handle>/post/<id>`) from registered projects' `state.sqlite` when reply count > 0 so older sub-threads are not missed.
- **DMs & Message Requests:**
  - **`https://www.threads.com/messages`** (check primary messages and Requests tab if available on the signed-in account; if web DMs are unavailable on that region/account, record `surface_limit:unavailable` cleanly).
- **IG-linked cold-account safety boundary (`account_tier: "cold"`):**
  - Threads shares Meta enforcement signals with its linked Instagram account. Keep `threads` in **`draft-only`** mode while cold (`max_per_run: 2`, `min_gap_sec: 30`) unless `allow_cold_auto` is explicitly enabled.
  - Keep unsolicited replies linkless; include a verified `?utm_source=threads` URL ONLY when `link_requested: true`, and never stack multiple `#hashtags`.
  - On any `"Try again later"`, `"automated behavior"`, `"You can't post right now"`, or checkpoint dialog, immediately run `inbox_hub.py pause threads --days 7` and alert the user to inspect linked Instagram Account Status too.

### Xiaohongshu (`xiaohongshu`) — Notifications, Comments & Messages
- **Comments & Mentions:** **`https://www.xiaohongshu.com/notification`**
  - Check the **`评论和@`** tab for comment replies/mentions (note: `creator.xiaohongshu.com/creator/comment` redirects to `/new/home` — use the main web `/notification` surface plus `https://creator.xiaohongshu.com/new/note-manager` for published note comment counts).
- **DMs / Messages:** click **`消息`** / chat icon in the main web header or check message panel on `xiaohongshu.com/notification` (if web restricts DMs to mobile app, report `surface_limit:mobile_only` honestly).
- **Cold-account & anti-redirect safety boundary:**
  - Verify signed-in account ID / nickname matches `accounts.json`.
  - Cold personal accounts default to **`draft-only`** for manual mobile reply. Never write URLs, `.com`, QR cues, `微信`/`V`/`私信`/`加我`/`扣1`, or ad-law superlatives in comments or DMs. On any violation alert or `操作频繁` toast, immediately pause `xiaohongshu` for 7 days.

### Pinterest (`pinterest`) — Notifications & Messages
- **Skip while paused** in `.promo-channels.json` or local policy.
- When enabled and domain claim is healthy: inspect `https://www.pinterest.com/notifications/` (comments/activity) and the header Messages drawer. Keep replies concise and domain-safe.

---

## 3. Circuit-Breaker Signal Reference

Trigger `inbox_hub.py pause <channel> --days 7 --reason "<observed text>"` immediately on any of:
- `automated behavior` / `suspicious activity` / `Try again later` / `Action blocked` / `We restrict certain activity`
- `Something went wrong` repeated twice on send, or sudden `429` / `rate limit exceeded`
- `操作频繁` / `评论频率过快` / `违反社区规范` / `账号存在异常`
- Unexpected CAPTCHA / slider puzzle / phone-verification challenge triggered by a send action
- Confirmed silent hiding (reply appears logged-in but disappears or hides under spam immediately after refresh)
