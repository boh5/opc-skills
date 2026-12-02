# Pinterest Visual SEO, Fresh-Pin Pacing, and Publishing Guide

Load this reference when crafting Pinterest metadata, mapping boards and tagged topics, pacing fresh Pins, or operating Pinterest's Pin Creation Tool.

---

## 1. Format Specs

| Format | Target Specs | Best Use Cases |
| --- | --- | --- |
| **`standard-pin`** | `1000×1500` (`2:3` vertical) PNG/JPG | Bead/craft pattern collections, photo-to-pattern workflows, printable guides, venue 3D seating maps & section comparisons |
| **`video-pin`** | `2:3` (`1000×1500`) or `9:16` (`1080×1920`) MP4 (`6–35s`, H.264/AAC) + crisp `cover` PNG | Visual before/after transformations, 3D orbit/sightline demos, silent-friendly quick tutorials |

---

## 2. Domain Claim, Fresh-Pin & Visual-Search SEO Rules

- **Claim the website domain first (`domain_claimed: true`):** verify domain ownership in Pinterest Business Settings (HTML meta tag or DNS TXT record) before scaling Pins. Unclaimed new domains commonly trigger Pinterest's spam link block. If Pinterest rejects a URL as spam, pause `pinterest` locally immediately, claim the domain, and appeal cleanly via Pinterest Help Center — never route through URL shorteners (`bit.ly`, `tinyurl.com`, `t.co`, `linktr.ee`, etc., which `check_pinterest.py` blocks).
- **Front-load the search query:** the first `40` characters of `title` often display in Pinterest mobile feeds; place the concrete entity/craft/task up front (`Animal Craft Grid Patterns: Cat, Dog & Panda` or `Arena 360° 3D Concert Seat Views`).
- **No hashtag stuffing:** write natural keyword sentences in `description` (`150–450` chars) and supply `2–5` official Pinterest `tagged_topics` instead of `#hashtag` walls.
- **Direct deep links with clean UTM attribution:** Pinterest is a visual search engine whose core action is clicking through to the source page — always point `destination_url` to the exact relevant HTTP `200` tool, pattern theme, or event page on the claimed domain and append `?utm_source=pinterest` (or `&utm_source=pinterest` when verified query params exist) so mobile in-app browser handoffs preserve Pinterest attribution in first-party analytics (Umami/GA4). Keep `verified_urls` canonical (UTM-free).
- **Conservative Fresh-Pin pacing:** start new accounts at **1 Pin every `2–3` days**, never upload the exact same image twice, and space repeat pins to the same canonical (UTM-free) URL by at least **`14` days** using a freshly designed visual + distinct title/angle.
- **Prefer non-AI authentic visuals (`ai_modified: false`):** Pinterest surfaces an `"AI modified"` label on AI-generated/edited Pins and offers users a `"See fewer Gen AI Pins"` filter. Keep `standard-pin` grounded in authentic product UI / WebGL / deterministic chart captures (`ai_modified: false`) whenever possible, and disclose honestly whenever AI imagery or AI narration is included.

---

## 3. Canonical `pinterest.json` Dispatch Schema (for `scripts/check_pinterest.py`)

```json
{
  "format": "standard-pin",
  "content_language": "en",
  "review_language": "zh-CN",
  "domain_claimed": true,
  "verified_urls": {
    "https://example.test/photo-to-pattern": 200
  },
  "destination_url": "https://example.test/photo-to-pattern?utm_source=pinterest",
  "media_path": "assets/pin-2x3.png",
  "cover_path": null,
  "media_qa_passed": true,
  "board": "Craft Grid Patterns",
  "tagged_topics": ["Craft patterns", "DIY projects", "Pixel art", "Printable templates"],
  "ai_modified": false,
  "ai_disclosure_note": "No AI-generated imagery or voiceover; direct browser capture.",
  "title": "Photo to Craft Grid Pattern: Free 1:1 Printable PDF",
  "description": "Turn any pet or family photo into a 1:1 printable craft pattern directly in your browser. Choose from 20 real color palettes, adjust grid size from 16x16 to 128x128, edit colors, and export auto-tiled US Letter or A4 PDFs with exact counts for free without signing in.",
  "alt_text": "Side-by-side graphic showing a pet photo beside its converted 52 by 52 color grid and a tiled printable PDF chart with numbered legend.",
  "review_translation": {
    "title": "Verbatim title translation",
    "description": "Verbatim description translation",
    "alt_text": "Verbatim alt text translation"
  }
}
```

---

## 4. Pinterest Create Pin Guardrails (Authorized Runs Only)

1. Confirm `domain_claimed: true` in Pinterest Business Settings, open `https://www.pinterest.com/pin-creation-tool/` in the signed-in browser, and confirm the visible account.
2. If signed out, CAPTCHA-gated, restricted, or shown a domain spam-link block, stop without bypassing, pause `pinterest` in local/shared channel locks, and report cleanly while other channels proceed.
3. Require `media_qa_passed: true` (fail closed on missing or uninspected assets).
4. Reserve `send-pending` in the ledger, upload the Pin PNG (or Video Pin + cover), fill Title, Description, Destination Link (`destination_url`), Board (selecting the existing board or explicitly noting if a board is missing), Tagged Topics, Alt Text, and AI-modified setting.
5. Click Publish once; inspect the profile's Created Pins before retrying any ambiguous submit.
6. Verify the created `/pin/<id>/` permalink in signed-in view and an independent logged-out tab (closing temporary tabs immediately). Keep Pinterest impressions, saves, and outbound clicks separate from first-party website analytics.
