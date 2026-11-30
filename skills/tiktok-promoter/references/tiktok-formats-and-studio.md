# TikTok Formats, Safe Zones, and Studio Publishing

Load this reference when preparing TikTok `video` or `photo-mode` assets, checking captions, or publishing via TikTok Studio.

---

## 1. Format Specs

| Format | Dimensions / Length | Best Use Case | Key Rule |
| --- | --- | --- | --- |
| **`video`** | `1080×1920` (`9:16`), `30 fps`, H.264 `yuv420p` + AAC, `15–45s` | 3D sightline comparisons, real-time photo-to-pattern demos, rapid tutorials | 0–2s visual+text+verbal hook; captions burned inside safe zone (`y: 120–1560px`, right `140px` clear); royalty-free audio only |
| **`photo-mode`** | `3–8` crisp `1080×1920` PNG slides | High-save before/after guides, bead pattern sets, seat distance breakdowns | Uniform `9:16` framing; readable bold headline on Slide 1; 1 concrete takeaway per slide; clean domain CTA on last slide |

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
  "bio_url": "https://example.test/?utm_source=tiktok",
  "media_paths": ["assets/demo-9x16.mp4"],
  "media_qa_passed": true,
  "ai_modified": false,
  "caption": "Turn a pet photo into a 1:1 printable Perler bead PDF.\n\nConvert right in your browser across 20 bead palettes with exact color codes and auto-tiled US Letter/A4 pages — free with no login at example.test (link in bio).\n\n#PerlerBeads #FuseBeads #BeadPattern #DIYCrafts #PixelArt",
  "review_translation": {
    "caption": "Complete verbatim translation"
  }
}
```
*(For `photo-mode`, pass `3–8` PNG paths in `media_paths` and optional `slide_texts` for QA verification. Keep `caption` free of raw clickable URLs; when documenting or auditing the clickable profile bio link in `bio_url`, tag it with `?utm_source=tiktok` so TikTok mobile WebView handoffs preserve attribution in Umami/GA4.)*

---

## 3. TikTok Studio Upload Guardrails (Authorized Runs Only)

1. Open `https://www.tiktok.com/tiktokstudio/upload` in the signed-in browser.
2. If signed out, QR/phone-gated, or CAPTCHA-challenged, stop without bypassing, pause `tiktok` in local/shared channel locks, and report the blocker cleanly while healthy channels continue.
3. Require `media_qa_passed: true` before uploading (fail closed — never upload uninspected video/slides).
4. Reserve `send-pending` in the ledger, upload asset(s), verify preview renders completely, paste the linted caption, set AI-generated disclosure accurately if `ai_modified: true`, and submit once.
5. Check the signed-in profile grid before retrying any ambiguous click. Afterward, verify creator view and independent logged-out view separately (closing temporary tabs immediately) and keep TikTok views/saves distinct from website traffic.
