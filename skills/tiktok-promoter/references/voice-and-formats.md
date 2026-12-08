# TikTok Voice, Formats, and OCR/ASR Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no TikTok Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** keep it ultra-short and human — **`1–2` lines (`8–30` words)** + `2–5` focused `#tags` (hard cap `≤ 8`, zero `##`). Never re-type the entire video script or dump bullet-point specs into a TikTok caption.
- **Zero Off-Platform Cues (OCR + ASR + Text + Comments):** **0** `http(s)://` URLs, **0** `.com`/TLD domains, **0** `"link in bio"` (unless `bio_link_active: true`), **0** `"DM me LINK"` / `"comment LINK"` bait.
- **Natural Brand Visibility:** casually include the **plain `BrandName`** once in the caption (`(checked on BrandName)` / `(made free in BrandName)`) + clear `2–3s` readable `BrandName` end credit in the video.
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally; **zero** legal/non-affiliation disclaimers inside TikTok captions.

---

## 2. Format Priority & What Actually Clears 200-View Jail

- **`video` (`1080×1920 @ 30fps`, `18–28s`, H.264 `yuv420p` + AAC — Strict Default):** Frame-0 motion + 1 plain-speech top-third hook sticker (`≤ 9` words) + tight TTS narration (`≤ 70` words) + clean `2–3s` `BrandName` close. No permanent top-left watermark pills, no monospace stat HUDs, no white modal popup end-card.
- **`photo-mode` (`3–8` `9:16` PNGs + mandatory TikTok sound — Fallback only):** use ONLY when no QA-passed video exists. Must attach a Commercial/royalty-free sound in Studio or mobile app (silent slides flop).
- **Author comment:** omit by default, or leave a short pure engagement line (strictly 0 URLs, 0 `.com`, 0 `link in bio`). Reply with plain `BrandName` when a real viewer asks what tool it is.

---

## 3. Clean `tiktok.json` Example (for `scripts/check_tiktok.py`)

```json
{
  "format": "video",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_domain": "example.test",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "bio_link_active": false,
  "has_audio": true,
  "duration_sec": 22,
  "media_paths": ["assets/demo-9x16.mp4"],
  "media_qa_passed": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "hook_0_3s": "Never blindly buying back floor seats again",
  "on_screen_text": [
    "POV: you bought floor seats",
    "Level 2 is actually 19m closer",
    "3D view: BrandName"
  ],
  "caption": "never blindly buying back floor seats again 💀 (checked in 3D on BrandName)\n\n#concertseats #seatview #livemusic",
  "review_translation": {
    "caption": "以后再也不瞎买内场后排了 💀（在 BrandName 用 3D 看的）\n\n#concertseats #seatview #livemusic"
  }
}
```
