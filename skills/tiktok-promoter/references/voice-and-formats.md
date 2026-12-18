# TikTok Voice, Formats, and OCR/ASR Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no TikTok Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** keep it ultra-short and human — **`1–2` lines (`8–30` words)** + `2–5` focused `#tags` (hard cap `≤ 8`, zero `##`). Never re-type the entire video script or dump bullet-point specs into a TikTok caption.
- **Zero Off-Platform Cues (OCR + ASR + Text + Comments):** **0** `http(s)://` URLs, **0** `.com`/TLD domains, **0** `"link in bio"` (unless `bio_link_active: true`), **0** `"DM me LINK"` / `"comment LINK"` bait.
- **Pre-Fold Brand Visibility & Google-Verified `SearchBrand` SERP Gate:** choose a **Google-unique `SearchBrand` token** (`search_brand` in `tiktok.json`) and check whether the official site already ranks top-3 on Google for it (`search_brand_serp_verified`). Place plain **`SearchBrand`** naturally in **Line 1 of the caption (before the mobile ~90–100 char `...more` fold)** — never bury it on Line 3. Inside the domain-free (`ocr_domain_free: true`) video, pair a **mobile-legible borderless persistent `SearchBrand` wordmark (`36–44px` bold white with dark shadow on `1080×1920`, strictly inside `y ≥ 220px` safe zone)** + a casual mid-video spoken mention (`~4–10s`, at the payoff cut) + an **unrushed `3–4s` closing hold**:
  - **When `search_brand_serp_verified: true`:** close with **`SearchBrand` · `Search "<SearchBrand>" on Google`** and Line-1 `Google "<SearchBrand>"`.
  - **When `search_brand_serp_verified: false` (not yet top-3 on Google):** **never tell viewers to Google the name** (avoids leaking traffic to competitors); close with **`SearchBrand · Tool on my profile`** and Line-1 **`SearchBrand (on my profile)`** while the short domain sits cleanly in Profile Bio.
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally; **zero** legal/non-affiliation disclaimers inside TikTok captions.

---

## 2. Format Priority & What Actually Clears 200-View Jail

- **`video` (`1080×1920 @ 30fps`, `18–28s`, H.264 `yuv420p` + AAC — Strict Default, `ocr_domain_free: true`):** Frame-0 motion + 1 plain-speech top-third hook (`≤ 9` words) + mobile-legible safe-zone (`y ≥ 220px`, `36–44px`) borderless **`SearchBrand`** wordmark + tight TTS narration (`≤ 70` words, naming the brand naturally at the `~4–10s` payoff pivot, zero `"dot com"`) + unrushed **`3–4s`** **`Search "<SearchBrand>" on Google`** close. No bulky SaaS watermark pills, no monospace stat HUDs, no white modal popup end-cards.
- **`photo-mode` (`3–8` `9:16` PNGs + mandatory TikTok sound — Fallback only):** use ONLY when no QA-passed video exists. Must attach a Commercial/royalty-free sound in Studio or mobile app (silent slides flop).
- **Author comment:** omit by default, or leave a short pure engagement line (strictly 0 URLs, 0 `.com`, 0 `link in bio`). Reply with plain `BrandName` when a real viewer asks what tool it is.

---

## 3. Clean `tiktok.json` Example (for `scripts/check_tiktok.py`)

```json
{
  "format": "video",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_name": "Stage Viewpoint",
  "search_brand": "StageVP",
  "brand_domain": "stagevp.example",
  "verified_urls": {
    "https://stagevp.example/tool": 200
  },
  "bio_link_active": false,
  "has_audio": true,
  "duration_sec": 24,
  "media_paths": ["assets/demo-9x16-social.mp4"],
  "media_qa_passed": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "hook_0_3s": "Never blindly buying back floor seats again",
  "on_screen_text": [
    "POV: you bought floor seats",
    "StageVP (42px borderless safe-zone wordmark at y=224px)",
    "Level 2 is actually 19m closer",
    "StageVP · Search \"StageVP\" on Google (3.5s closing hold)"
  ],
  "caption": "Never blindly buying back floor seats again 💀 (Google \"StageVP\" for free 3D views)\n\n#concertseats #seatview #livemusic",
  "review_translation": {
    "caption": "以后再也不瞎买内场后排了 💀（Google 搜 \"StageVP\" 免费看 3D 视角）\n\n#concertseats #seatview #livemusic"
  }
}
```
