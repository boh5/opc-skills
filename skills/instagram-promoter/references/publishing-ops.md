# Instagram Web Publishing Ops & 7-Day Circuit Breaker

Load this reference **only** when explicitly authorized to upload via `https://www.instagram.com/` or Meta Business Suite.

---

## 1. Account Pre-Flight & Shared-Account Pacing

1. Check `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel instagram`) and `promo_hub.py channels --channel-locks <json>` (verifying shared `72h / ≤ 2-per-7d` pacing is clear). If unbound, read-only inspect the signed-in `@handle` on `instagram.com`, confirm with the user, and save via `promo_hub.py account-set instagram ...`.
2. Require `check_instagram.py --for-publish` exit `0`, `media_qa_passed: true`, `has_third_party_watermark: false`, and either `has_audio: true` (`audio_mode: "embedded"`) OR `audio_mode: "platform-native"` with `sound_track` (for mobile-app Reels native audio pairing) before reserving `send-pending`.
3. **Never automate Instagram engagement actions** (zero automated self-comments, likes, follows, DMs, or rapid account switching).

---

## 2. Instagram Web Upload Flow (Verified Live DOM Gotchas)

1. Navigate to `https://www.instagram.com/` and verify the active `@handle` matches `accounts.json`. If signed out, mismatched (`allow_switch_login_account: false`), or hit by 2FA / checkpoint / CAPTCHA, stop immediately and pause `instagram`.
2. **Left rail Create icon:** call `snapshot({ within: "body" })` (default `<main>` excludes the left rail; narrow viewports hide `"新建"`/`"Create"` text) and click visible `svg[aria-label="帖子"]` / `"New post"` / `"Create"` to open `dialog "创建新帖子"` / `"Create new post"`.
3. Upload the single `9:16` MP4 (auto-published as a Reel) or `2–10` uniform `4:5` PNGs (Carousel) via `input[type="file"]`.
4. **Dismiss Reels notice popup if shown:** uploading MP4 may pop `"视频帖现在会以 Reels 的形式分享"` → click **`确定` / `OK`** first.
5. **CRITICAL — Prevent forced `1:1` square auto-crop:** on the Crop (`裁剪`) step, click `svg[aria-label="选择“裁剪”"]` / `"Select crop"` and pick **`原版` / `Original`** or **`4:5`** (Carousel) / **`9:16`** (Reel). Visually verify every slide before clicking **`继续` / `Next`**.
6. On Step 2 (`编辑`), keep **`打开声音`** ON for Reels and optionally upload `cover_path` (`封面照片` → `从电脑中选择`).
7. On Step 3, fill caption (`[role="textbox"]`, verify `.../2200` counter), expand **`辅助功能` / `Accessibility`** to fill per-slide **`替代文字` / `Write alt text`** inputs, leave **`添加 AI 标签`** OFF unless `ai_realistic_media: true`, reserve `send-pending` (with `--channel-locks`), and click **`分享` / `Share`** once. If the submit response is ambiguous, inspect the profile grid / Reels tab before ever retrying.

---

## 3. Dual Verification & 7-Day Circuit Breaker

- Verify on signed-in profile grid/Reels tab first (`published`), then test permalink in an independent logged-out view (closing temporary tab): record `verified-public` (`--verified-logged-out 1`) ONLY if publicly rendered without login; otherwise keep `published` (`--verified-logged-out 0`).
- **7-day hard circuit breaker:** if Instagram EVER shows `"We suspect automated behavior"`, `"Try again later"`, unexpected phone/selfie verification, action block, or removal, **stop immediately without retrying**, run `promo_hub.py channel-set instagram --state paused --scope both --reason "..."` for at least **7 days**, and hand off to the user.
