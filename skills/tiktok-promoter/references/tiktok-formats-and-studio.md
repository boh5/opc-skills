# TikTok Formats, Safe Zones, Audio Pairing, and Studio Publishing

Load this reference when preparing TikTok `video` or `photo-mode` assets, checking captions, pairing music, or publishing via TikTok Studio.

---

## 1. Format Specs & Mandatory Audio Rules

| Format | Dimensions / Length | Best Use Case | Key Rule |
| --- | --- | --- | --- |
| **`video`** | `1080×1920` (`9:16`), `30 fps`, H.264 `yuv420p` + AAC, `15–45s` | 3D walkthroughs, real-time tool demos, rapid before/after comparisons | Frame-0 motion + 0–2s visual/text/verbal hook; captions inside safe zone (`y: 120–1560px`, right `140px` clear); `has_audio: true` with voiceover + clean original/royalty-free BGM (or subtle `5–10%` TikTok Commercial Sound; NEVER copyrighted songs!) |
| **`photo-mode`** | `3–8` crisp `1080×1920` PNG slides + **native TikTok soundtrack** | High-save before/after guides, chart sets, spec breakdowns | Uniform `9:16` framing; readable bold headline on Slide 1; 1 concrete takeaway per slide; plain brand name on last slide (no URLs/bare domains); **MUST attach a TikTok Commercial / royalty-free sound in Studio or mobile app** (never post silent slides!) |

---

## 2. Canonical `tiktok.json` Dispatch Schema (for `scripts/check_tiktok.py`)

```json
{
  "format": "photo-mode",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_domain": "example.test",
  "verified_urls": {
    "https://example.test/": 200
  },
  "bio_link_active": false,
  "sound_track": "TikTok Studio Commercial Sound — cozy acoustic / upbeat lo-fi",
  "media_paths": ["assets/slide-1.png", "assets/slide-2.png", "assets/slide-3.png", "assets/slide-4.png"],
  "media_qa_passed": true,
  "ai_modified": false,
  "ai_realistic_media": false,
  "caption": "Turn a pet photo into a 1:1 printable craft grid in 3 steps.\n\nConvert directly in your browser across 20 real palettes with exact color counts and auto-tiled pages — search BrandName to try it free.\n\n#CraftPatterns #DIYProjects #GridArt #HandmadeGifts",
  "review_translation": {
    "caption": "Complete verbatim translation"
  }
}
```
*(For `video`, include `"has_audio": true` and `"duration_sec"`. Keep `caption` strictly free of raw `https://` URLs, bare domains like `example.test`, malformed `##tags`, and `"link in bio"` unless `"bio_link_active": true` is verified on the account. Once clickable bio links are unlocked at ≥1,000 followers or verified Business Account, set `"bio_link_active": true` and `"bio_url": "https://example.test/?utm_source=tiktok"`.)*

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
9. **Verify visibility + 24h audit + mobile fallback:** check signed-in creator view and independent logged-out view separately (closing temporary tabs immediately). Re-check at ~24h for `playCount`, `totalPlayTime > 0`, and search indexing; if web Studio uploads repeatedly stall `< 50` views or show `VQScore: 0`, switch to **manual mobile app upload** (`prepare-only`). Keep TikTok views/saves distinct from website traffic.
