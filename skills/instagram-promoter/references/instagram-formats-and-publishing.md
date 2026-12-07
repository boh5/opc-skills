# Instagram Formats, Safe Zones, Alt Text, and Web Publishing

Load this reference when preparing Instagram `reels` or `carousel` assets, checking captions and link hygiene, or uploading via `instagram.com` / Meta Business Suite.

---

## 1. Format Specs, Priority & Visual Rules

**Format Priority:** default to **`carousel`** (`4:5` portrait slides) for saveable visual reference decks (craft pattern guides, color legends, seat comparisons, step-by-step checklists — Carousels win saves and benefit from Instagram's Slide-2 resurfacing in feeds); rotate **`reels`** (`9:16` watermark-free MP4) when motion/3D camera sweeps carry the proof or for top-of-funnel non-follower discovery reach.

| Format | Dimensions / Length | Best Use Case | Key Rule |
| --- | --- | --- | --- |
| **`carousel`** *(Default for saveable visual guides)* | `2–10` uniform PNG/JPG slides on desktop web (mobile up to `20`), strongly prefer **`4:5` (`1080×1350`)** | Saveable comparisons, numbered checklists, pattern previews, multi-angle stadium guides | Every slide MUST match Slide 1's aspect ratio (Instagram crops mismatched slides to Slide 1); on IG Web crop step ALWAYS switch from default `1:1` to **`原版` / `Original`** or **`4:5`**; make Slide 2 strong too (Slide-2 resurfacing); write descriptive `alt_text` (`≤ 1,000` chars per slide) |
| **`reels`** *(Motion & top-of-funnel discovery rotation)* | `1080×1920` (`9:16`), `30 fps`, H.264 `yuv420p` + AAC, `15–45s` (max `90s`) | 3D venue camera sweeps, real-time tool demos, before/after craft transformations | Frame-0 motion + 0–2s hook; **ZERO third-party watermarks** (never TikTok/CapCut exports); safe zone (`y: 220–1500px`, right `140px` clear, hero centered in middle `4:5` grid crop); `has_audio: true` with voiceover + original/royalty-free BGM; plain brand name only (`Search "BrandName"`, zero raw URLs) |

---

## 2. Canonical `instagram.json` Dispatch Schema (for `scripts/check_instagram.py`)

```json
{
  "format": "reels",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_domain": "example.test",
  "verified_urls": {
    "https://example.test/": 200,
    "https://example.test/tool": 200
  },
  "bio_link_active": true,
  "bio_url": "https://example.test/tool?utm_source=instagram",
  "has_audio": true,
  "has_third_party_watermark": false,
  "duration_sec": 32,
  "media_paths": ["assets/demo-9x16.mp4"],
  "cover_path": "assets/cover-9x16.png",
  "media_qa_passed": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "hook_0_3s": "36-color confetti trap vs clean 12-color DMC chart",
  "on_screen_text": [
    "36 colors + dither vs 12 clean DMC colors",
    "Search BrandName for free symbol PDF"
  ],
  "caption": "One default setting ruins photo-to-cross-stitch patterns.\n\nDropping from 36 dithered colors to 12 clean DMC shades cuts single-stitch confetti by 73% and removes 11 wasted skeins. Try it free in your browser — link in bio or search BrandName.\n\nSave this for your next hoop gift.\n\n#CrossStitchPattern #DMCEmbroidery #DIYCrafts #PixelArt",
  "first_comment": "Do you prefer stitching on 14ct or 18ct Aida?",
  "review_translation": {
    "caption": "一个默认设置会毁掉照片转十字绣图纸……",
    "first_comment": "你更喜欢用 14ct 还是 18ct 绣布？"
  }
}
```

*(For `carousel`, set `"format": "carousel"`, provide `2–10` uniform `4:5` image paths in `"media_paths"`, include `"slide_texts"` and descriptive `"alt_texts"` or `"alt_text"`, and omit `duration_sec`/`has_audio`. Keep `caption`, `hook_0_3s`, `on_screen_text`, `slide_texts`, and `first_comment` strictly free of raw `https://` URLs, bare domains, malformed `##tags`, DM/comment-link bait, and `"link in bio"` unless `"bio_link_active": true` is verified on the profile.)*

---

## 3. Instagram Web & Meta Business Suite Publishing Guardrails (Authorized Runs Only)

1. **Account pre-flight (`accounts.json`):** confirm `accounts.json` holds a user-confirmed `instagram` binding (`login_account`, `target_handle`, switch/create policies). Open `https://www.instagram.com/` and verify the signed-in `@handle` matches before any write action.
2. **Fail-closed on auth/security gates:** if signed out, mismatched `@handle` (with `allow_switch_login_account: false`), 2FA prompt, suspicious-login checkpoint, or CAPTCHA appears, stop immediately, pause `instagram` in channel locks, and hand off to the user.
3. **Fail-closed media gate:** require `media_qa_passed: true`, `has_third_party_watermark: false`, and `has_audio: true` (for `reels`) before reserving `send-pending`.
4. **Desktop upload on `instagram.com` (works for Personal, Creator, and Business accounts without requiring a linked Facebook Page — verified live on desktop web):**
   - Pass `within: "body"` to `snapshot()` (default `<main>` snapshots exclude the left rail; on collapsed viewports text spans like `"新建"` are hidden) and click the visible left-rail Create icon (`svg[aria-label="帖子"]` in zh-CN / `"New post"` or `"Create"` in EN) to open `dialog "创建新帖子"` / `"Create new post"`.
   - Upload the single `9:16` MP4 (Instagram Web publishes single video uploads as a **Reel**) or select `2–10` uniform `4:5` images (Carousel) via the modal's `input[type="file"]` (`multiple` enabled).
   - **Dismiss Reels notice overlay if shown:** uploading an MP4 can display a stacked notice modal (`"视频帖现在会以 Reels 的形式分享"` → click **`确定` / `OK`**) before the Crop controls become interactive.
   - **CRITICAL — Aspect Ratio Toggle on Crop (`裁剪`) Step:** Instagram Web defaults to **`1:1` Square** crop. Click the bottom-left aspect-ratio icon (`svg[aria-label="选择“裁剪”"]` / `"Select crop"`) and explicitly select **`原版` / `Original`** or **`9:16`** (Reels) / **`4:5`** (Carousels) so vertical Reels and `4:5` slides are NOT cropped into squares. Inspect every slide before clicking **`继续` / `Next`**.
   - For **Reels (Step 2 `编辑`)**: pick a clean cover frame or upload `cover_path` via **`封面照片` → `从电脑中选择`** (`input[type="file"]`), and verify **`打开声音`** (Sound ON) stays enabled.
   - For **Carousels (Step 3)**: expand **`辅助功能` / `Accessibility`** and fill each slide's **`替代文字` / `Write alt text`** input (`input[placeholder="替代文字"]` / `alt text`).
   - Paste the linted caption into `[role="textbox"]` (3–5 hashtags, zero raw URLs, verify live `.../2200` counter), leave **`添加 AI 标签`** OFF unless `ai_realistic_media: true` (Meta's UI explicitly specifies *"使用 AI 制作的逼真照片和视频必须添加这个标签"*), reserve `send-pending` in `promo_hub.py`, and click **`分享` / `Share`** once.
5. **Optional Meta Business Suite (`https://business.facebook.com/latest/composer`):** when the user binds a Professional/Business Instagram account linked to a Facebook Page and explicitly requests scheduling or Story link stickers (`story_link_url` tagged with `?utm_source=instagram`), Meta Business Suite supports scheduled Reels/Carousels and Stories. Never assume a Facebook Page link exists without verifying first.
6. **Post-publish verification & 24h Insights:**
   - Check the signed-in profile grid / Reels tab (`published`) before ever retrying an ambiguous submit.
   - Test the public permalink in an independent logged-out view and close the temporary tab. If Instagram redirects to a login wall, record `published` with `--verified-logged-out 0` honestly; only mark `verified-public` (`--verified-logged-out 1`) when the post renders publicly logged-out.
   - Re-check at ~24h in Instagram Insights (reach, plays, saves, shares, profile visits) and keep those platform metrics strictly separate from bot-filtered Umami/GA4 `utm_source=instagram` visits.
