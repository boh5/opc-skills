# YouTube Voice, Packaging, and Format Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no YouTube Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Title:** `≤ 70` chars ideal (hard cap `100`). Lead with a real human curiosity gap, contrast, or searchable job — **not** a dry spec-sheet title (`"Paid for floor seats and ended up behind 24 rows of heads"` beats `"3-Tier Sightline Calibration Guide"`).
- **Description Line 1:** **1 verified `?utm_source=youtube` URL** + plain 3–6 word label.
- **Adaptive Dual-Track Format Structure:**
  - **`video` (`16:9`, `60–180s` GEO explainer or `1–8m` deep dive — selective `≤ 1×/week` on flagship imminent/high-search topics during `< 100`-sub cold start once `≥ 1` live `16:9` exists; scales to majority `≥ 2×/week` once search/subscriber traction builds):** question- or task-shaped title matching a real user prompt + spoken answers phrased as complete, liftable sentences naming `BrandName` and entities aloud + legible persistent top-corner borderless **`BrandDomain`** wordmark (`30–36px`, clean domain without `https://`) + `BrandDomain` closing card + **external `.srt` soft captions** (`captions_path` or `transcript_verified: true`; do NOT burn hardcoded captions onto `16:9` frames so YouTube `CC` auto-translation works cleanly) + Line-1 `?utm_source=youtube` URL + bulleted text summary + `≥ 3` ascending sub-question chapters starting at `0:00` (`≥ 10s` apart, `< duration_sec`) + numbered summary with clickable `?utm_source=youtube` URL in `pinned_comment`.
  - **`shorts` (`9:16`, `18–28s` TTS MP4, `≤ 70` spoken words — primary discovery format during `< 100`-sub cold start once `≥ 1` live `16:9` video exists; feed bridge once established):** Frame `0–2.5s` pure hook + mobile-legible safe-zone (`y ≥ 220px`, `36–44px`) borderless **`BrandDomain`** wordmark revealed from `~2.5–3s` onward (domain-allowed variant; or Google-unique `SearchBrand` if sharing an OCR-strict cut) + mid-video (`~4–10s`) spoken mention + crisp **`2.2–2.8s`** closing hold; Line-1 URL + `2–3` plain human sentences (Fact Ceiling: `0–2` everyday numbers, **no forced chapter lists** on Shorts) + 1-line independence note at bottom + `3–5` hashtags (cap `≤ 8`). Never write `"tap/click the link in the Shorts description"`. Keep `pinned_comment` link-free (or omit) and set `related_video_url` pointing to a matching `16:9` GEO video on the channel whenever one exists.
- **Thumbnail + Title complementarity:** never repeat the title verbatim on the thumbnail; keep `thumbnail_text` to `2–4` punch words or stark visual contrast (upload custom Shorts cover ONLY in Studio cover picker — never freeze `frames 0..5` inside the MP4).

---

## 2. Clean `16:9` GEO `video` Example (`60–180s` Primary AI-Citable Explainer)

Models do not watch video frames — they index the **title, transcript/captions, chapters, description summary, and pinned comment**. Use this as the **primary YouTube format** (`≥ 2×/week` on 3×/week schedules, e.g., Mon & Wed; default on `1×/week` schedules; always ship at least one before publishing Shorts):

```json
{
  "format": "video",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/venues/metro-dome": 200
  },
  "duration_sec": 95,
  "media_path": "assets/metro-dome-16x9.mp4",
  "captions_path": "assets/metro-dome-en.srt",
  "transcript_verified": true,
  "cover_path": "assets/cover-16x9.png",
  "media_qa_passed": true,
  "has_audio": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "thumbnail_text": "Row 8 vs Floor C1",
  "title": "Metro Dome Best Concert Seats: Floor vs Lower Bowl (3D Comparison)",
  "description": "Compare Metro Dome sections in free 3D: https://example.test/venues/metro-dome?utm_source=youtube\n\nWondering whether floor seats or lower bowl are better at Metro Dome? Here is the 3D sightline comparison:\n- Front floor rows 1-10 win for closeness, but flat 0-degree ground blocks shorter viewers past row 15.\n- Lower bowl sections 205-208 sit 19m closer than rear floor with clear elevated angles over standing crowds.\n- Upper deck rows 1-5 keep the full stage and screens in view for budget tickets.\n\n0:00 Floor vs lower bowl at Metro Dome\n0:22 Why rear floor gets blocked when everyone stands\n0:50 Lower bowl vs upper deck elevation check\n1:18 How to compare your exact section free on StageView\n\nIndependent 3D geometry reference, no ticket sales.\n\n#ConcertSeats #SeatView #MetroDome",
  "pinned_comment": "Quick summary from the 3D check:\n1. Floor works best only in rows 1-10.\n2. Lower bowl rows 5-15 give the clearest elevated view.\n3. Compare two sections side by side free: https://example.test/venues/metro-dome?utm_source=youtube",
  "review_translation": {
    "title": "Metro Dome 演唱会最佳座位：内场 vs 下层看台 3D 实测对比",
    "description": "免费 3D 对比 Metro Dome 各分区：https://example.test/venues/metro-dome?utm_source=youtube\n\n内场和下层看台怎么选？3D 视线实测要点：\n- 内场前 10 排最近，但 15 排之后平地容易被前排站立挡头。\n- 下层看台 205-208 区比内场后排近 19 米且自带坡度。\n- 上层前 5 排适合预算党看全景舞美。\n\n0:00 Metro Dome 内场 vs 下层看台\n0:22 为什么内场后排起立后会挡视线\n0:50 下层看台与上层海拔视角对比\n1:18 怎么在 StageView 免费查具体区号\n\n独立 3D 几何参考，不售票。\n\n#ConcertSeats #SeatView #MetroDome",
    "pinned_comment": "3D 实测结论速览：\n1. 内场仅建议前 10 排。\n2. 下层看台 5-15 排视野最稳。\n3. 免费并排对比两个分区：https://example.test/venues/metro-dome?utm_source=youtube"
  }
}
```

---

## 3. Clean `shorts` Example (`18–28s` Secondary Feed Bridge, `≤ 1×/week`)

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
  "related_video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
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
