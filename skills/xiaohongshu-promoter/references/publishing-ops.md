# Xiaohongshu Creator Platform Ops & 7-Day Circuit Breaker

Load this reference **only** when authorized to publish or save drafts on `https://creator.xiaohongshu.com` or run 24h `小眼睛` health audits.

---

## 1. Account Pre-Flight & Shared-Account Pacing

1. Check `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel xiaohongshu`) and `promo_hub.py channels --channel-locks <json>` (confirming not cooling down under `72h / ≤ 2-per-7d` shared pacing). If unbound, read-only inspect `https://creator.xiaohongshu.com/new/home` (昵称 + `小红书账号`), confirm with the user, and save via `promo_hub.py account-set xiaohongshu ...`.
2. Require `check_xiaohongshu.py --for-publish` exit `0`, `media_qa_passed: true`, `has_qr_code: false`, and `has_third_party_watermark: false` before reserving `send-pending`.
3. Keep personal profile bio clean (hobby/maker intro only — 0 URLs, 0 `.com`, 0 WeChat/QQ IDs).

---

## 2. Creator Platform Upload Flow (`creator.xiaohongshu.com`)

1. **Open target tab directly via URL query (verified DOM gotcha):** navigate to `https://creator.xiaohongshu.com/publish/publish?target=image` (`上传图文`) or `?target=video` (`上传视频`) — do **not** blind-click `.creator-tab` (offscreen duplicate at `-9678, -9898` and nested `span.title`).
2. **Auth / verification gate:** if redirected to `/login` (`redirectReason=401`) or prompted for SMS / App QR / slide CAPTCHA, **stop immediately without bypassing**, pause `xiaohongshu` or hand off to the user.
3. Upload QR-free `3:4` assets via `input[type="file"]` (avoid `16:9` letterboxing); dismiss `"图片可以编辑啦，快来试试吧"` via **`我知道了`** if shown; verify mobile `笔记预览` / `封面预览`.
4. Enter **标题** (`≤ 20` chars) in `input[placeholder="填写标题会有更多赞哦"]` and **正文** in `div.tiptap.ProseMirror[contenteditable="true"]` (verify live `.../1000` counter).
5. **Bind real `#话题` chips:** type `#<tag>` sequentially in `.ProseMirror`, wait for `#creator-editor-topic-container .item`, click the matching suggestion, and verify `<a class="tiptap-topic">` renders (plain `#tag` text fails topic indexing).
6. Under **`内容设置` → `添加内容类型声明`**, enable **`笔记含AI合成内容`** when AI-generated artwork or synthetic voiceover requires disclosure.
7. Reserve `send-pending` (with `--channel-locks`), click **`发布`** once (or **`暂存离开`** when saving Draft Box for mobile handoff). Never retry before inspecting `https://creator.xiaohongshu.com/new/note-manager`.

---

## 3. Moderation Audit & 7-Day Cross-Project Circuit Breaker

- Confirm `审核中` → `正常展示` in `note-manager` before marking `published`. Run an independent logged-out check (closing temporary tab): mark `verified-public` (`--verified-logged-out 1`) ONLY if publicly visible logged-out; otherwise stay at `published` (`--verified-logged-out 0`).
- **7-day hard circuit breaker:** if Xiaohongshu EVER shows `违规通知`, `不适宜公开推荐`, `疑似站外导流`, `账号异常`, or **2 consecutive notes stay `< 50` `小眼睛` at 24h**, **stop immediately**, run `promo_hub.py channel-set xiaohongshu --state paused --scope both --reason "..."` for at least **7 days**, and inspect「笔记诊断」before resuming.
