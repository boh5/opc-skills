# TikTok Formats, Safe Zones, Audio Pairing, and Studio Publishing

Load this reference when preparing TikTok `video` or `photo-mode` assets, checking captions, pairing music, or publishing via TikTok Studio.

---

## 1. Format Specs, Priority & Mandatory Audio Rules

**Format Priority:** default to **`video`** whenever a QA-passed `9:16` MP4 (`video_9x16`) is ready in the pack; fall back to audio-backed **`photo-mode`** only when no QA-passed video exists or the topic is inherently a static multi-card reference deck.

| Format | Dimensions / Length | Best Use Case | Key Rule |
| --- | --- | --- | --- |
| **`video`** *(Default when MP4 is ready)* | `1080×1920` (`9:16`), `30 fps`, H.264 `yuv420p` + AAC, `15–45s` | 3D walkthroughs, real-time tool demos, rapid before/after comparisons | Frame-0 motion + 0–2s visual/text/verbal hook; safe zone (`y: 120–1560px`, right `140px` clear); **OCR/ASR-clean visuals & VO** (`Search "BrandName"`, zero `.com`/TLD, zero `https://`, zero `link in bio` unless `bio_link_active: true`); `has_audio: true` with voiceover + clean original/royalty-free BGM (or subtle `5–10%` TikTok Commercial Sound; NEVER copyrighted songs!) |
| **`photo-mode`** *(Fallback when no video exists)* | `3–8` crisp `1080×1920` PNG slides + **native TikTok soundtrack** | High-save before/after guides, chart sets, spec breakdowns when no MP4 is available | Uniform `9:16` framing; readable bold headline on Slide 1; 1 concrete takeaway per slide; **plain brand name only across all slides** (zero URLs, zero bare domains, zero `link in bio` unless `bio_link_active: true`); **MUST attach a TikTok Commercial / royalty-free sound in Studio or mobile app** (never post silent slides!) |

---

## 2. Canonical `tiktok.json` Dispatch Schema (for `scripts/check_tiktok.py`)

```json
{
  "format": "video",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_domain": "example.test",
  "verified_urls": {
    "https://example.test/": 200
  },
  "bio_link_active": false,
  "has_audio": true,
  "duration_sec": 28,
  "media_paths": ["assets/demo-9x16.mp4"],
  "media_qa_passed": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "hook_0_3s": "Blurry screenshot vs crisp 1:1 printable grid",
  "on_screen_text": [
    "Blurry screenshot vs crisp 1:1 grid",
    "Search BrandName to try free"
  ],
  "caption": "Turn a pet photo into a 1:1 printable craft grid in 3 steps.\n\nConvert directly in your browser across 20 real palettes with exact color counts and auto-tiled pages — search BrandName to try it free.\n\n#CraftPatterns #DIYProjects #GridArt #HandmadeGifts",
  "first_comment": "Would you start with a pet photo or a pixel sprite?",
  "review_translation": {
    "caption": "Complete verbatim translation",
    "first_comment": "Complete verbatim translation"
  }
}
```
*(For `photo-mode`, set `"format": "photo-mode"`, include `"sound_track"` and `>= 2` slides in `"media_paths"` / `"slide_texts"`. Keep `caption`, `hook_0_3s`, `on_screen_text`, `slide_texts`, and `first_comment` strictly free of raw `https://` URLs, bare domains like `example.test`, malformed `##tags`, and `"link in bio"` unless `"bio_link_active": true` is verified on the account. Once clickable bio links are unlocked at ≥1,000 followers or verified Business Account, set `"bio_link_active": true` and `"bio_url": "https://example.test/?utm_source=tiktok"`.)*

---

## 3. TikTok Studio Upload Guardrails (Authorized Runs Only)

1. **Account pre-flight:** confirm non-empty bio, single-niche consistency, and active signed-in session at `https://www.tiktok.com/tiktokstudio/upload`.
2. If signed out, QR/phone-gated, or CAPTCHA-challenged, stop without bypassing, pause `tiktok` in local/shared channel locks, and report the blocker cleanly while healthy channels continue.
3. Require `media_qa_passed: true` before uploading (fail closed — never upload uninspected video/slides).
4. **Reserve `send-pending`** in the ledger, upload asset(s), and verify video or all Photo Mode slides render in exact order.
5. **Attach soundtrack (mandatory for `photo-mode`, optional subtle Commercial Sound layer for `video`):** click `Add sound` / `Edit` in TikTok Studio and select a cleared Commercial / non-copyrighted track fitting the niche mood (never leave Photo Mode silent, and never use copyrighted music that triggers muting/`isCopyrighted: true`).
6. **Enter caption and select every `#hashtag` via autocomplete:** paste the clean link-free caption body first, then type each `#tag` individually and **click the matching suggestion chip from TikTok Studio's autocomplete dropdown** so TikTok persists real tag entities (`challenges` / `textExtra`) instead of dead plain text. Verify rendered hashtag chips visually before clicking Post.
7. **Set AIGC toggle accurately:** enable TikTok's `"AI-generated content"` label **only** when `ai_realistic_media: true` (realistic synthetic scenes/people/cloned voices). Leave it OFF for authentic 3D/UI/craft renders and standard non-impersonating narration.
8. Submit once; check the signed-in profile grid before retrying any ambiguous click.
9. **Author comment hygiene (never self-comment a domain or URL):** never immediately self-comment a URL or bare domain (`.com`/TLD) after publishing — TikTok detects author-comment links as off-platform evasion and either silently hides the comment or suppresses video reach, while comments remain non-clickable anyway. If leaving an author first comment, keep it a **pure engagement question** (0 URLs, 0 bare domains, 0 `link in bio`), and reply with the plain brand name (`"It's BrandName — free in browser, just search BrandName"`) only when a real viewer asks what tool/site it is.
10. **Verify visibility + 24h audit + mobile fallback:** check signed-in creator view and independent logged-out view separately (closing temporary tabs immediately). Re-check at ~24h for `playCount`, `totalPlayTime > 0`, and search indexing; if web Studio uploads repeatedly stall `< 50` views or show `VQScore: 0`, switch to **manual mobile app upload** (`prepare-only`). Keep TikTok views/saves distinct from website traffic.
