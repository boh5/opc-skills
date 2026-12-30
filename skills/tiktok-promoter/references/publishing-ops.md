# TikTok Studio Upload Ops & 24h Health Audit

Load this reference **only** when explicitly authorized to upload via `https://www.tiktok.com/tiktokstudio/upload`.

---

## 1. Account Binding & Pre-Flight (`accounts.json`)

1. Check `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel tiktok`). If unbound, read-only inspect the signed-in TikTok `@handle`, confirm login/target handle and switch policy with the user, and save via `promo_hub.py account-set tiktok ...`.
2. Open `https://www.tiktok.com/tiktokstudio/upload` and confirm the active `@handle` matches `accounts.json`. If signed out, mismatched (`allow_switch_login_account: false`), QR/phone-gated, or CAPTCHA-challenged, stop immediately, pause `tiktok` cleanly, and hand off to the user.
3. Require `check_tiktok.py --for-publish` exit `0`, `media_qa_passed: true`, and either `has_audio: true` (`audio_mode: "embedded"`) OR `audio_mode: "platform-native"` with a declared `sound_track` before reserving `send-pending`.

---

## 2. TikTok Studio Upload & Native Audio Guardrails

1. Reserve `send-pending` in `promo_hub.py` (passing `--channel-locks` when configured), upload MP4 or `photo-mode` slides, and verify visual preview cleanly.
2. **Native audio pairing (copyright-clean boundary):**
   - For **`photo-mode`** AND **`video` with `audio_mode: "platform-native"`**: attaching a cleared native track via Studio **`Add sound`** (Commercial Music Library on Business accounts / web Studio) or inside the **TikTok mobile app** (`prepare-only` for Personal/Creator accounts using platform-licensed trending General Music) is **mandatory**. Never upload uncleared copyrighted songs baked into local MP4s (`isCopyrighted: true`).
   - For `video` with `audio_mode: "embedded"` (real curated CC0 track or punchy SFX impact mix): verify preview audio plays cleanly without clipping; optional `5–10%` Commercial Sound layer only if it does not clash with beat cuts.
3. **Select EVERY `#hashtag` via Studio autocomplete dropdown (critical):** pasting `#Tag1 #Tag2` as raw plain text frequently publishes dead unindexed text (`challenges: []`). Type each `#tag` individually, wait for the autocomplete dropdown, click the suggestion chip, and verify styled hashtag chips render before posting.
4. **Accurate realistic-only AIGC toggle:** flip `"AI-generated content"` ON **only** when `ai_realistic_media: true` (realistic synthetic people/scenes/cloned voices). Leave OFF for authentic 3D/UI/craft renders and standard non-impersonating narration.
5. Submit once; check the profile grid before retrying any ambiguous click. Never self-comment a URL or bare domain after posting.

---

## 3. Visibility Check, Peak-Window Conversion & Mobile Fallback

- Verify signed-in creator view and an independent logged-out view separately (closing temporary tabs immediately).
- **Peak-window comment harvest (hours 1–6):** when a viral/comment-curiosity clip attracts *"what site/app is this?"* questions, answer naturally via `promo-inbox` and **pin 1 crisp human Q&A reply** (obeying `search_brand_serp_verified`).
- Check at ~24h (`playCount`, `totalPlayTime > 0`, average watch time / loop %, search index). If web Studio uploads repeatedly stall `< 50` views or show `VQScore: 0`, switch to **manual TikTok mobile app upload** (`prepare-only`). Keep TikTok views separate from first-party website analytics.
