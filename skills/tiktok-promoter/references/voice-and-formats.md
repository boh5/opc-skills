# TikTok Voice, Formats, and OCR/ASR Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no TikTok Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** keep it ultra-short and human — **`1–2` lines (`8–30` words)** + `2–5` focused `#tags` (hard cap `≤ 8`, zero `##`). Never re-type the entire video script or dump bullet-point specs into a TikTok caption.
- **Zero Off-Platform Cues (OCR + ASR + Text + Comments):** **0** `http(s)://` URLs, **0** `.com`/TLD domains, **0** `"link in bio"` (unless `bio_link_active: true`), **0** `"DM me LINK"` / `"comment LINK"` bait.
- **Peer-First Caption & Google-Verified `SearchBrand` SERP Gate:** choose a **Google-unique `SearchBrand` token** (`search_brand` in `tiktok.json`) and check whether the official site already ranks top-3 on Google for it (`search_brand_serp_verified`). **Keep Line 1 a pure peer/viewer hook** — never wedge robotic `(on my profile)` / `(tool on my profile)` promo syntax into Line 1 (which tanks like rate and watch time). Place plain **`SearchBrand`** naturally at the end of the caption or on Line 2 (e.g., `(3D view: StageVP)` or `(made on CraftGrid)`). Inside the domain-free (`ocr_domain_free: true`) video, keep **Frame `0–2.5s` pure organic hook**, reveal the **mobile-legible borderless safe-zone `SearchBrand` wordmark (`36–44px` bold white with dark shadow on `1080×1920`, `y ≥ 220px`) from `~2.5–3s` onward**, add a casual mid-video spoken mention (`~4–10s`, at the payoff cut), and finish with a **crisp `2.2–2.8s` closing hold**:
  - **When `search_brand_serp_verified: true`:** close with **`SearchBrand` · `Search "<SearchBrand>" on Google`** (and optional natural `Google "<SearchBrand>"` at the end of the caption).
  - **When `search_brand_serp_verified: false` (not yet top-3 on Google):** **never tell viewers to Google the name** (avoids leaking traffic to competitors); put the short domain cleanly in Profile Bio and close the video with **`SearchBrand · Tool on my profile`** while keeping the caption organic (`(3D view: SearchBrand)`).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally; **zero** legal/non-affiliation disclaimers inside TikTok captions.

---

## 2. Format Priority & What Actually Clears 200-View Jail

- **`video` (`1080×1920 @ 30fps`, `18–28s`, H.264 `yuv420p` + AAC — Strict Default, `ocr_domain_free: true`):** Frame-0 pure organic motion + 1 plain-speech top-third hook (`≤ 9` words) + mobile-legible safe-zone (`y ≥ 220px`, `36–44px`) borderless **`SearchBrand`** wordmark revealed from `~2.5–3s` onward + tight TTS narration (`≤ 70` words, naming the brand naturally at the `~4–10s` payoff pivot, zero `"dot com"`) + crisp **`2.2–2.8s`** closing hold (`Search "<SearchBrand>" on Google` when SERP-verified, or `Tool on my profile` otherwise). No bulky SaaS watermark pills, no monospace stat HUDs, no white modal popup end-cards.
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
    "StageVP (42px borderless safe-zone wordmark from ~3s onward at y=224px)",
    "Level 2 is actually 19m closer",
    "StageVP · Search \"StageVP\" on Google (2.5s closing hold)"
  ],
  "caption": "Never blindly buying back floor seats again 💀 Level 2 is literally 19m closer (3D view: StageVP)\n\n#concertseats #seatview #livemusic",
  "review_translation": {
    "caption": "以后再也不瞎买内场后排了 💀 二层居然还近了 19 米（3D 视角：StageVP）\n\n#concertseats #seatview #livemusic"
  }
}
```
