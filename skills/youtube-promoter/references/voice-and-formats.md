# YouTube Voice, Packaging, and Format Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no YouTube Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Title:** `≤ 70` chars ideal (hard cap `100`). Lead with a real human curiosity gap, contrast, or searchable job — **not** a dry spec-sheet title (`"Paid for floor seats and ended up behind 24 rows of heads"` beats `"3-Tier Sightline Calibration Guide"`).
- **Description Line 1:** **1 verified `?utm_source=youtube` URL** + plain 3–6 word label.
- **Shorts vs. Long-Form Structure:**
  - `shorts` (`18–28s` TTS MP4, `≤ 70` spoken words): Line-1 URL + `2–3` plain human sentences (Fact Ceiling: `0–2` everyday numbers, **no forced chapter lists** on Shorts) + 1-line independence note at bottom + `3–5` hashtags (cap `≤ 8`). Never write `"tap/click the link in the Shorts description"`. Keep `pinned_comment` link-free (or omit).
  - `video` (`16:9`, `1–8m`): Line-1 URL + concise summary + `≥ 3` ascending chapters starting at `0:00` (`≥ 10s` apart, `< duration_sec`) + clickable `?utm_source=youtube` URL in `pinned_comment`.
- **Thumbnail + Title complementarity:** never repeat the title verbatim on the thumbnail; keep `thumbnail_text` to `2–4` punch words or stark visual contrast (upload custom Shorts cover ONLY in Studio cover picker — never freeze `frames 0..5` inside the MP4).

---

## 2. Clean `youtube.json` Example (for `scripts/check_youtube.py`)

```json
{
  "format": "shorts",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "duration_sec": 22,
  "media_path": "assets/demo-9x16.mp4",
  "cover_path": "assets/cover-9x16.png",
  "media_qa_passed": true,
  "has_audio": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "thumbnail_text": "Floor vs Level 2",
  "title": "Paid for floor seats and ended up behind 24 rows of heads",
  "description": "Check your own seat in free 3D: https://example.test/tool?utm_source=youtube\n\nChecked Metro Dome in 3D before Saturday's show — back floor C1 sits behind 24 flat rows and the sound tent, while Level 2 (Sec 205) is actually 19m closer with the full runway open.\n\nSearch StageView in your browser to preview any section free. Independent 3D geometry reference, no ticket sales.\n\n#ConcertSeats #SeatView #Shorts",
  "pinned_comment": "Which section are you sitting in?",
  "review_translation": {
    "title": "花钱买了内场座，结果前面挡了 24 排人头",
    "description": "免费 3D 查你的座位：https://example.test/tool?utm_source=youtube\n\n周六开唱前用 3D 看了一眼 Metro Dome——内场 C1 后排挡在 24 排平地人头和控台棚后面，二层 205 反而近了 19 米、延伸台一览无余。\n\n浏览器搜 StageView 免费看全区视角。独立 3D 几何参考，不售票。\n\n#ConcertSeats #SeatView #Shorts",
    "pinned_comment": "你买的是哪一区？"
  }
}
```
