# Threads Web Publishing Ops, IG-Linked Guards & 7-Day Circuit Breaker

Load this reference **only** when explicitly authorized to publish via `https://www.threads.com/` (or official Meta Threads Graph API).

---

## 1. Account Pre-Flight & IG-Linked Shared Pacing

1. Check `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel threads`) and `promo_hub.py channels --channel-locks <json>` (verifying shared pacing is clear). If unbound, read-only inspect the signed-in `@handle` on `https://www.threads.com/`, confirm with the user (noting the linked Instagram handle), and save via `promo_hub.py account-set threads ...`.
2. Require `check_threads.py --for-publish` exit `0`, `has_third_party_watermark: false`, and (for `native-video`, `carousel`, `visual-post`) `media_qa_passed: true` before reserving `send-pending`.
3. **Protect the linked Instagram account:** Meta shares backend identity and enforcement signals between Threads and Instagram. On `cold` accounts (`< 100` followers or `< 21` days active), prefer `prepare-only` / mobile human-click posting, keep combined shared-account pacing conservative (`≤ 2–3` posts/week, `≥ 48–72h` gap), and **NEVER automate likes, follows, reposts, bulk replies, or rapid account switching**.

---

## 2. Threads Web Composer Flow (`https://www.threads.com/`)

1. Open `https://www.threads.com/` in a temporary background tab and verify the visible signed-in `@handle` matches `accounts.json`. If signed out, mismatched (`allow_switch_login_account: false`), or hit by 2FA / checkpoint / CAPTCHA, stop immediately and pause `threads`.
2. Open the composer (**`Create` / `+` / `新建`** button or `"What's new?"` / `"有什么新鲜事？"` prompt).
3. **Upload media first** (if `native-video`, `carousel`, or `visual-post`): attach the verified `9:16` MP4 or `4:5` PNGs via `input[type="file"]` and wait until every thumbnail/video preview renders cleanly.
4. **Attach Alt Text BEFORE publishing (critical):** Threads web does not reliably allow adding missing Alt text after a post goes live. Click the **`Alt`** button / three-dot menu on each uploaded image/video preview and enter the exact descriptive `alt_text` / `alt_texts`.
5. **Enter post text & optional single Topic Tag:**
   - Paste or enter `main_post` (verify character counter stays within `500`).
   - If `topic_tag` is specified, click **`Add a topic` / `添加话题`** (or the topic pill field), enter the single tag cleanly (no `.` or `&`), and confirm it renders as one native tag pill — never append extra `#hashtags` in the body.
   - For `thread` format, click **`Add to thread` / `添加到串文`** for each subsequent item in `posts[1:]` before submitting so the chain publishes atomically.
6. **Reserve & submit once:** reserve `send-pending` via `promo_hub.py record-dispatch --channel threads ... --status send-pending` (always passing `--channel-locks` when configured), click **`Post` / `发布`** **once**, and wait for the permalink (`https://www.threads.com/@<handle>/post/<id>`). If the submit response is ambiguous, inspect `https://www.threads.com/@<handle>` BEFORE ever retrying.
7. **Self-reply clickable link (when `link_in_reply: true`):** open the created `/@<handle>/post/<id>` permalink, wait 5–10s, post `self_reply` containing the verified `?utm_source=threads` URL once, confirm the link preview/text renders intact, and record both `main_post_url` and `reply_url`.

---

## 3. Dual Verification & 7-Day IG-Linked Circuit Breaker

- Verify on signed-in profile (`https://www.threads.com/@<handle>`) first (`published`), then test the permalink in an independent logged-out view (closing temporary tabs in `finally`): record `verified-public` (`--verified-logged-out 1`) ONLY if publicly rendered without login; otherwise keep `published` (`--verified-logged-out 0`).
- **7-day hard circuit breaker:** if Threads EVER shows `"We suspect automated behavior"`, `"Try again later"`, `"You can't post right now"`, unexpected phone/selfie verification, action block, or silent removal, **stop immediately without retrying**, run `promo_hub.py channel-set threads --state paused --scope both --reason "..."` for at least **7 days**, alert the user to check the linked **Instagram** account's Account Status as well, and hand off cleanly.
