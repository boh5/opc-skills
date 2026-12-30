# TikTok Voice, Viral Formats, and OCR/ASR Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no TikTok Studio DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Caption:** ultra-short, peer-native — **`1` punchy line (`6–24` words)** + `2–5` focused `#tags` (hard cap `≤ 8`, zero `##`). Never re-type the video script or dump feature specs.
- **Zero Off-Platform Cues (OCR + ASR + Text + Comments):** **0** `http(s)://` URLs, **0** `.com`/TLD domains (crop browser URL bars in captures!), **0** `"link in bio"` (unless `bio_link_active: true`), **0** `"DM me LINK"` / `"comment LINK"` bait.
- **De-Ad Conversion & Google SERP Gate:**
  - Keep **Line 1 a pure peer/curiosity hook** — zero `(on my profile)` / `(tool on my profile)` promo syntax in Line 1.
  - Set `conversion_mode` intentionally:
    - `"comment-curiosity"` / `"in-ui-proof"`: omit brand plug from the video & optionally from Line 1 so genuine viewers flood comments asking *"wait what app/site is this?"* (boosting FYP distribution — answer & pin 1 crisp human reply in hours 1–6 via `promo-inbox`).
    - `"profile-funnel"` / `"last-slide-credit"`: add plain `SearchBrand` casually at the end of the caption or on the **final slide only** of `photo-mode` (zero Slide-1 logos).
  - Only use `"Google <SearchBrand>"` / `"Search <SearchBrand> on Google"` when `search_brand_serp_verified: true` (official site verified top-3 on Google).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use `0–2` everyday numbers naturally; **zero** legal/non-affiliation disclaimers inside TikTok captions.

---

## 2. Two Co-Equal First-Class Formats That Actually Break Out of 200-View Jail

1. **`video` (`1080×1920 @ 30fps`, `ocr_domain_free: true`):**
   - **`visual-shock-loop` (`7–13s`, 0 VO or `≤ 15` words):** opens `0.0s` directly inside the visual shock/clash or 1-tap transformation, uses kinetic `1.0–2.4s` beat cuts / `wipe_reveal` / `impact_punch`, single-layer native TikTok pill text, real audio (`embedded` curated/impact OR `audio_mode: "platform-native"` + `sound_track`), and a **seamless `0.0s`-outro loop** targeting `> 120%` AVD.
   - **`debate-vs-proof` (`12–20s`) / `comment-reply` (`12–22s`, Reply-with-Video):** opens on a genuine trade-off clash or native viewer comment bubble, uses tight jump-cut pacing (`≤ 0.18s` pauses) and ends on a sentence-bridge loop or crisp verdict stop (`≤ 0.6s`, zero closing ad billboard).
   - **Hard bans:** zero persistent floating corner logos, zero mid-video spoken brand plugs, zero `2–5s` closing billboards, zero synthesized elevator Muzak, zero ALL-CAPS PowerPoint headers.
2. **`photo-mode` (`4–7` `9:16` full-bleed slides + mandatory native TikTok sound):**
   - Co-equal first-class format for comparisons, visual cheat sheets, and multi-step transformations that earn high **Saves** and **Shares** on cold accounts.
   - **Zero brand logo on Slide 1** (pure full-bleed visual contrast + native pill hook); put a subtle soft `SearchBrand` credit on the **final slide corner only** (where swipers are already high-intent).
- **Author comment:** omit automated immediate self-comments; pin 1 genuine human answer when a real viewer asks what tool it is.

---

## 3. Clean `tiktok.json` Example (for `scripts/check_tiktok.py`)

```json
{
  "format": "video",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_name": "Stage Viewpoint",
  "search_brand": "StageVP",
  "search_brand_serp_verified": false,
  "conversion_mode": "comment-curiosity",
  "brand_domain": "stagevp.example",
  "verified_urls": {
    "https://stagevp.example/tool": 200
  },
  "bio_link_active": false,
  "has_audio": false,
  "audio_mode": "platform-native",
  "sound_track": "TikTok Commercial upbeat bass-drop track synced to 2.2s wipe reveal",
  "duration_sec": 12,
  "media_paths": ["assets/demo-9x16-social.mp4"],
  "media_qa_passed": true,
  "ai_modified": false,
  "ai_realistic_media": false,
  "hook_0_3s": "Paid $450 for floor seats just to see THIS",
  "on_screen_text": [
    "Paid $450 for floor seats just to see THIS",
    "Back Floor 7 · behind standing heads ✕",
    "Sec 109 · 12m closer over the B-stage ✓"
  ],
  "caption": "Be honest — are you still picking floor over Sec 109 after seeing this? 💀\n\n#concertseats #seatview #livemusic",
  "review_translation": {
    "caption": "说实话，看完这个对比你还会选内场而不是 109 区吗？💀\n\n#concertseats #seatview #livemusic"
  }
}
```
