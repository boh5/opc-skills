# YouTube Studio Upload & Channel-Binding Ops

Load this reference **only** when explicitly authorized to upload via `https://studio.youtube.com`.

---

## 1. Active Google Email + Channel Binding Gate (`accounts.json`)

1. Read `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel youtube`), then open `https://studio.youtube.com` and verify **BOTH** the active **Google login email** (`login_account`) AND the active **channel name / `@handle` / `channel_id`** (`target_id`).
2. **Strict boundaries (never improvise):**
   - **Unbound:** read-only inspect the `Switch account` list (all signed-in Google emails & Brand Accounts), confirm target email/channel/policies with the user, and save via `promo_hub.py account-set youtube ...` first.
   - **Different Google login email:** if `allow_switch_login_account` is `false` (default), stop immediately and report actual vs. bound email.
   - **Same Google login email, different Brand/sub-channel:** switch ONLY to the exact bound `target_id` / `target_handle` when `allow_switch_subchannel` is `true`, reload `https://studio.youtube.com/channel/<target_id>`, and re-verify header.
   - **"No channel" / Create-channel prompt:** stop immediately unless `allow_create_channel: true` for that exact email — never auto-create channels.

---

## 2. Studio Upload, Exact Visibility Selector & Verification

1. Require `check_youtube.py --for-publish` exit `0`, `media_qa_passed: true`, and either `has_audio: true` (`audio_mode: "embedded"`) OR `audio_mode: "platform-native"` with `sound_track` (on Shorts paired with mobile Shorts audio) before reserving `send-pending` (with `--channel-locks` when configured).
2. Upload MP4, fill exact Title & Description (verify Line-1 `?utm_source=youtube` URL), attach `cover_path` in Studio thumbnail picker, upload `.srt` captions (`captions_path`) in Studio's Subtitles step for `16:9` `video` (or verify auto-captions cleanly), set **`Related Video`** on `shorts` to link back to a matching `16:9` GEO video on the channel whenever one exists, set `Not made for kids` (unless kids content), and check **`Altered or synthetic content` ONLY when `ai_realistic_media: true`** (leave UNCHECKED for authentic 3D/UI/craft renders + standard non-impersonating TTS).
   - **Advanced Features & Brand-Account `Related Video` picker gotcha:** Check **Studio → Settings → Channel → Feature eligibility → 3. Advanced features** early (unlocks clickable external links in descriptions, `Related Video`, and pinned comments). When attaching `Related Video` to a Short on a Brand/sub-channel, open the Short's edit screen by clicking through `https://studio.youtube.com/channel/<target_id>/videos/short` (do NOT navigate directly to bare `/video/<id>/edit`, which can load an empty `ytcp-video-pick-dialog` under a sibling sub-channel cookie).
3. **Exact visibility selector (avoid localized substring bug):** never match `:has-text("公开")` (falsely matches `"不公开列出"` / Unlisted in zh-CN!). Always click **`tp-yt-paper-radio-button[name="PUBLIC"]`** (or `[name="UNLISTED"]` / `[name="PRIVATE"]`), verify `aria-checked="true"`, and confirm the submit button reads **`Publish` / `发布`** (not `Save` / `保存`).
4. Confirm `videoId` in Studio Content before retrying any ambiguous click.
5. **Watch-page commenter identity gate (CRITICAL before posting `pinned_comment` / first comment):** `studio.youtube.com/channel/<target_id>` scopes Studio to one Brand Account, **while `www.youtube.com` (the watch page) can still hold a different active sub-channel cookie under the same Google login**. Before typing or submitting any comment on `https://www.youtube.com/watch?v=<videoId>`:
   - Click the top-right avatar button (`#avatar-btn`) on `www.youtube.com` and verify the active **`@handle` strictly matches `accounts.json` (`target_handle`)**.
   - If drifted to a sibling sub-channel under the same `login_account`, switch via `Switch account` (`切换账号`) to the exact `target_handle`, reload the watch page, and confirm the comment-box avatar / `#avatar-btn` menu matches `target_handle` before posting.
   - Immediately after posting, **read back the rendered comment's author `@handle`** (and creator badge) to confirm it equals `target_handle`. If posted under the wrong sub-channel, **delete the misattributed comment immediately**, switch to `target_handle`, reload, and re-post before pinning.
6. Verify **signed-in creator view** AND **independent logged-out view** (oEmbed / watch page, closing temporary tab immediately). Keep YouTube views separate from bot-filtered Umami/GA4 clicks.
