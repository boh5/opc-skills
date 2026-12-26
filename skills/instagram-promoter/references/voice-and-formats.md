# Instagram Voice, Formats, and Visual Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no Instagram Web DOM or account-ops clutter). Anchor visual style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** `≤ 2,200` chars (`≤ 125` chars on Line 1 before `...more`); **1–3 crisp human lines** (`40–180` chars) outperform mini-essays when visuals carry the story.
- **Brand & Links (Peer-First Line 1 + Google SERP Gate):** **0** raw `https://` URLs and **0** `.com`/TLD domains in captions, overlays, slides, alt text, or comments (`ocr_domain_free: true`); use a **Google-unique `SearchBrand` token** (`search_brand`) and verify live on Google (`search_brand_serp_verified`). **Keep Line 1 a pure peer/visual hook** — never stuff `(tool on my profile)` / `(on my profile)` promo syntax into Line 1. Mention `SearchBrand` naturally 1× in Line 2 or at the end of the caption (max `≤ 2`, never in `first_comment`). Only use `"Google <SearchBrand>"` / `"Search <SearchBrand> on Google"` when the official site already ranks top-3 on Google; otherwise keep the clean `SearchBrand` wordmark and put `Tool on my profile` cleanly on the final slide/closing hold only; mention `"link in bio"` ONLY when `bio_link_active: true`.
- **Hashtags & Alt Text:** `2–5` focused tags (hard cap `8`, zero `##`). Supply concrete descriptive `alt_texts` (`≤ 1,000` chars/slide, describing what's visually shown — never duplicating caption).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally, zero spec-sheet bullet walls, zero legal disclaimers.

---

## 2. Visual & Copy Craft

- **Carousels (`4:5` `1080×1350`, `2–6` uniform slides):**
  - Let real visuals/screenshots/collages fill `≥ 85%` of Slide 1 (no dark center modal box, no fake `1/5` corner badge, no dark Tailwind SaaS bento grids, no legal footers).
  - Make Slide 2 strong too (Instagram resurfaces Slide 2 to scrollers who passed Slide 1).
  - Put a clean, legible borderless plain **`SearchBrand`** wordmark (`≥ 28–34px` on `1080×1350`) on **Slide 1** (so scrollers who stop or save Slide 1 clearly read the brand) AND a clean **`Search "<SearchBrand>" on Google`** credit on the final slide corner (no `.com`, no QR, no dark box).
- **Reels (`9:16` `1080×1920`, `18–28s`, `has_audio: true`, `has_third_party_watermark: false`, `ocr_domain_free: true`):**
  - Frame-0 pure organic motion, hero centered inside the middle `4:5` grid crop, safe zone `y: 220–1500px`, mobile-legible (`36–44px`, `y ≥ 220px`) borderless **`SearchBrand`** wordmark revealed from `~2.5–3s` onward, natural mid-video (`~4–10s`) spoken mention, and a crisp **`2.2–2.8s`** closing hold (`Search "<SearchBrand>" on Google` when SERP-verified, or `Tool on my profile` otherwise).
- **Keep `first_comment` omitted on `cold` accounts** (no automated self-comments).

---

## 3. Clean `instagram.json` Example (for `scripts/check_instagram.py`)

```json
{
  "format": "carousel",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_name": "CraftGrid",
  "brand_domain": "example.test",
  "account_tier": "cold",
  "bio_link_active": false,
  "has_third_party_watermark": false,
  "media_paths": [
    "assets/ig-01-cover-4x5.png",
    "assets/ig-02-compare-4x5.png",
    "assets/ig-03-print-4x5.png"
  ],
  "media_qa_passed": true,
  "ai_modified": false,
  "ai_realistic_media": false,
  "caption": "Why photo-to-bead patterns blur on 1 board — swipe for 29x29 vs 52x52.\n\nMade free in CraftGrid.\n\n#craftpatterns #pixelart #diycrafts",
  "slide_texts": [
    "Same cat photo on 1 board vs 4 boards",
    "29x29 drops the face details; 52x52 keeps the eyes & nose sharp",
    "1:1 printable PDF slides right under a clear pegboard — CraftGrid"
  ],
  "alt_texts": [
    "Side-by-side comparison of an orange tabby cat bead grid pattern at 29x29 versus 52x52 beads.",
    "Close-up of the 52x52 bead grid showing clear eyes and pink nose detail.",
    "Printed 1:1 scale bead pattern sheet aligned underneath a clear pegboard."
  ],
  "review_translation": {
    "caption": "为什么单块拼豆板转照片总发糊——右滑看 29×29 和 52×52 的差别。\n\n用 CraftGrid 免费做的。\n\n#craftpatterns #pixelart #diycrafts"
  }
}
```
