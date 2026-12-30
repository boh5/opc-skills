# Instagram Voice, Viral Formats, and DM-Share Visual Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no Instagram Web DOM or account-ops clutter). Anchor visual style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** `≤ 2,200` chars (`≤ 125` chars on Line 1 before `...more`); **1–2 crisp human lines** (`40–160` chars) outperform mini-essays when visuals carry the story.
- **Zero Ad-Tells & Google SERP Gate:** **0** raw `https://` URLs and **0** `.com`/TLD domains in captions, overlays, slides, alt text, or comments (`ocr_domain_free: true`, crop browser URL bars!). Keep **Line 1 a pure peer/DM-share hook** — zero `(tool on my profile)` promo filler in Line 1. Mention plain `SearchBrand` at most `1×` naturally in Line 2/end (or let genuine *"what app?"* comments fuel reach and answer via `promo-inbox`). Only use `"Google <SearchBrand>"` / `"Search <SearchBrand> on Google"` when `search_brand_serp_verified: true`; mention `"link in bio"` ONLY when `bio_link_active: true`.
- **Hashtags & Alt Text:** `2–5` focused tags (hard cap `8`, zero `##`). Supply concrete descriptive `alt_texts` (`≤ 1,000` chars/slide, describing what's visually shown — never duplicating caption).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally, zero spec-sheet bullet walls, zero legal disclaimers.

---

## 2. Visual & Copy Craft Built for DM Sends & Saves

- **Carousels (`4:5` `1080×1350`, `4–7` uniform full-bleed slides):**
  - Let real visuals/3D views/before-after proofs fill `≥ 85–90%` of Slide 1 (zero dark center modal boxes, zero fake `1/5` badges, zero dark SaaS bento grids, zero legal footers).
  - **ZERO brand logo/wordmark on Slide 1** — keep Slide 1 100% pure shareable tension or proof so people DM it to friends without feeling like they're forwarding an ad.
  - Make Slide 2 strong too (Instagram resurfaces Slide 2 to scrollers who passed Slide 1).
  - Place a clean, subtle soft credit on the **final slide corner only** (`Search "<SearchBrand>" on Google` when `search_brand_serp_verified: true`, or plain `SearchBrand` / `Tool on my profile` otherwise — zero `.com`, zero QR, zero dark billboard).
- **Reels (`9:16` `1080×1920`, `7–20s`, `has_third_party_watermark: false`, `ocr_domain_free: true`):**
  - Frame `0.0s` visual shock/contrast or 1-tap transformation (readable muted in `≤ 1.3s`), kinetic `1.0–2.4s` cuts / `wipe_reveal` / `impact_punch`, single-layer native typography centered inside the middle `4:5` grid crop (`y: 220–1480px`), real audio (`audio_mode: "embedded"` OR `"platform-native"` + `sound_track` paired in the mobile app), and **seamless loop ending (`0.0s` closing billboard)**.
  - **ZERO** floating corner logos, **ZERO** mid-video spoken brand plugs, **ZERO** synthesized elevator Muzak, **ZERO** thick karaoke-caption ad templates.
- **Keep `first_comment` omitted on `cold` accounts** (no automated self-comments).

---

## 3. Clean `instagram.json` Example (for `scripts/check_instagram.py`)

```json
{
  "format": "carousel",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_name": "CraftGrid",
  "search_brand": "CraftGrid",
  "search_brand_serp_verified": true,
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
  "caption": "Why pet photos always turn into blurry blobs on a single pegboard — swipe for 29x29 vs 52x52 👀\n\nMade free in CraftGrid.\n\n#craftpatterns #pixelart #diycrafts",
  "slide_texts": [
    "Same cat photo: 1 pegboard vs 4 pegboards",
    "29x29 loses the face; 52x52 locks in the eyes & nose",
    "1:1 printable PDF slides right under a clear board · CraftGrid"
  ],
  "alt_texts": [
    "Side-by-side comparison of an orange tabby cat bead grid pattern at 29x29 versus 52x52 beads.",
    "Close-up of the 52x52 bead grid showing clear eyes and pink nose detail.",
    "Printed 1:1 scale bead pattern sheet aligned underneath a clear pegboard."
  ],
  "review_translation": {
    "caption": "为什么宠物照片在单块拼豆板上总变糊——右滑看 29×29 和 52×52 的差别 👀\n\n用 CraftGrid 免费做的。\n\n#craftpatterns #pixelart #diycrafts"
  }
}
```
