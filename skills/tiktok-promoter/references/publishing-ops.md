# TikTok Studio Upload Ops & 24h Health Audit

Load this reference **only** when explicitly authorized to upload via `https://www.tiktok.com/tiktokstudio/upload`.

---

## 1. Account Binding & Pre-Flight (`accounts.json`)

1. Check `<workspace>/.promo-studio/<profile>/accounts.json` (`promo_hub.py accounts --channel tiktok`). If unbound, read-only inspect the signed-in TikTok `@handle`, confirm login/target handle and switch policy with the user, and save via `promo_hub.py account-set tiktok ...`.
2. Open `https://www.tiktok.com/tiktokstudio/upload` and confirm the active `@handle` matches `accounts.json`. If signed out, mismatched (`allow_switch_login_account: false`), QR/phone-gated, or CAPTCHA-challenged, stop immediately, pause `tiktok` cleanly, and hand off to the user.
3. Require `check_tiktok.py --for-publish` exit `0`, `media_qa_passed: true`, and `has_audio: true` (for `video`) before reserving `send-pending`.

---

## 2. TikTok Studio Upload Guardrails

1. Reserve `send-pending` in `promo_hub.py` (passing `--channel-locks` when configured), upload MP4 or slides, and verify visual/audio preview cleanly.
2. **Audio pairing:** mandatory Commercial / royalty-free sound via `Add sound` for `photo-mode` (optional subtle `5–10%` Commercial Sound layer for `video`). Never use uncleared copyrighted tracks (`isCopyrighted: true`).
3. **Select EVERY `#hashtag` via Studio autocomplete dropdown (critical):** pasting `#Tag1 #Tag2` as raw plain text frequently publishes dead unindexed text (`challenges: []`). Type each `#tag` individually, wait for the autocomplete dropdown, click the suggestion chip, and verify styled hashtag chips render before posting.
4. **Accurate realistic-only AIGC toggle:** flip `"AI-generated content"` ON **only** when `ai_realistic_media: true` (realistic synthetic people/scenes/cloned voices). Leave OFF for authentic 3D/UI/craft renders and standard non-impersonating TTS.
5. Submit once; check the profile grid before retrying any ambiguous click. Never self-comment a URL or bare domain after posting.

---

## 3. Visibility Check, 24h Audit & Mobile Fallback

- Verify signed-in creator view and an independent logged-out view separately (closing temporary tabs immediately).
- Check at ~24h (`playCount`, `totalPlayTime > 0`, search index). If web Studio uploads repeatedly stall `< 50` views or show `VQScore: 0`, switch to **manual TikTok mobile app upload** (`prepare-only`). Keep TikTok views separate from first-party website analytics.
