# YouTube Formats, Thumbnail-Title Fit, and Studio Operations

Load this reference when selecting between Shorts, standard long-form videos, long-to-Shorts clips, or Community Posts, designing thumbnail-title pairs, or uploading through YouTube Studio.

---

## 1. Format Matrix & Retention Architecture

| Format | Aspect / Length | Core Job | Script & Visual Pattern |
| --- | --- | --- | --- |
| **`shorts`** | `9:16` (`1080×1920 @ 30fps`), `15–58s` (sweet spot `18–38s`) | Discovery reach, fast side-by-side proof, Shorts search + GEO | **Immediate Frame-0 motion** + visual/text/verbal hook (`0–2s`, **never freeze `frames 0..5` on a static poster**) → context (`2–6s`) → core proof/comparison (`6–20s`) → honest detail/caveat → clean safe-zone domain CTA. Mandatory clean audio (`has_audio: true`: voiceover + ducked royalty-free BGM). No channel intro. |
| **`video`** | `16:9` (`1920×1080 @ 30fps`), `1–8m` | Evergreen Google/YouTube Search, Perplexity/AI Overview citation, **Related Video target for Shorts** | Outcome preview (`0–15s`) → concrete steps/comparison with visual pattern interrupts every `15–25s` → honest edge cases → clean tool CTA. |
| **`long-to-shorts`** | `9:16` clips (`15–45s`) cut from a `16:9` demo | Multiply one long walkthrough into 2–5 standalone vertical hits | Pick self-contained proof moments (comparison, surprising number, before/after), reframe cleanly for 9:16 safe zones, write standalone Frame-0 hook & captions, link back via **Related Video**. |
| **`community-post`** | Image (`1:1` or `16:9`), poll, or short update | Lightweight daily touchpoint or Q&A when no video was rendered | 1 concrete question or visual contrast + verified canonical URL directly in post. |

---

## 2. Thumbnail + Title Complementarity (Standard Videos & Shorts Covers)

Never duplicate the exact same words on the thumbnail and the title:

- **Title (`≤ 70` chars ideal, hard cap `100`):** carries the **searchable entity + task** (e.g., `Turn Any Photo into a 1:1 Printable Craft Pattern (Free)` or `Arena 360° 3D Seat Views: Floor vs Upper Bowl`).
- **Thumbnail:** carries **2–4 punchy visual words OR a stark split comparison** that completes the curiosity gap (e.g., `PHOTO → 1:1 PDF` or `15m vs 105m` with clear before/after or split-screen sightlines). For Shorts, upload the static cover ONLY through YouTube Studio's custom thumbnail / cover selector — do **not** bake a static cover card into `frames 0..5` of the MP4 itself.
- **Mobile readability check:** inspect the rendered thumbnail scaled down to phone width (~160px wide); text must remain crisp, high-contrast, and clear of the bottom-right duration badge.

---

## 3. Canonical `youtube.json` Dispatch Schema (for `scripts/check_youtube.py`)

```json
{
  "format": "shorts",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "duration_sec": 24,
  "media_path": "assets/demo-9x16.mp4",
  "media_qa_passed": true,
  "has_audio": true,
  "ai_modified": true,
  "ai_realistic_media": false,
  "thumbnail_text": "15m vs 105m",
  "title": "Entity + Concrete Payoff (<= 70 chars ideal)",
  "description": "Free tool (no login): https://example.test/tool?utm_source=youtube\n\nConcrete facts...\n\n0:00 Hook\n0:06 Proof\n\n#Tag1 #Tag2 #Tag3",
  "pinned_comment": "Which option would you pick first — A, B, or C?",
  "related_video_url": null,
  "review_translation": {
    "title": "Verbatim translation",
    "description": "Complete verbatim translation (https://example.test/tool?utm_source=youtube)",
    "pinned_comment": "Complete verbatim translation"
  }
}
```
*(Keep `verified_urls` canonical/UTM-free and append `?utm_source=youtube` — or `&utm_source=youtube` if query params exist — on outbound product URLs in `description`, long-form `video` `pinned_comment`, and `community-post` so mobile app handoffs preserve YouTube attribution; never append UTM to `related_video_url` or internal YouTube URLs. For `shorts` on new/small channels, keep 1 clean URL on Line 1 of `description` and keep `pinned_comment` link-free to drive replies cleanly. For `community-post`, use `post_text` instead of `title`/`description`, and omit `duration_sec`.)*

---

## 4. YouTube Studio Upload & Visibility Guardrails (Authorized Runs Only)

1. **Channel Check First:** open `https://studio.youtube.com` in the signed-in browser.
   - Signed out → pause `youtube`, hand off login to the user.
   - Displays **"No channel"** or `Create a channel` prompt → **stop immediately**, pause `youtube` (in local and shared channel locks if configured), and report to the user without auto-creating a channel or inventing a `@handle`.
2. **Fail-Closed Media & Audio Gate:** refuse upload if `media_qa_passed` is not `true`, `has_audio` is `false`, or the video file is missing/corrupted.
3. **Upload & Metadata:**
   - Reserve `send-pending` in the ledger before clicking Upload/Publish.
   - Upload MP4, fill exact linted Title and Description (verifying Line-1 canonical URL), upload custom thumbnail (for `video` or Shorts custom cover without baking static frames into the MP4), set `Related Video` (for `shorts` when a matching long-form video exists), check `Altered or synthetic content` **ONLY** when `ai_realistic_media: true` (realistic synthetic scenes/people/cloned voices — leave unchecked for authentic 3D/UI/craft renders and standard non-impersonating TTS), and set `Not made for kids` (unless explicitly kids content).
   - Set visibility to `Public` only when explicitly authorized; use `Unlisted` or `Draft` if the user requested Studio review first.
   - Confirm the created `videoId` in YouTube Studio Content list before retrying any ambiguous click.
4. **Pinned Comment & Dual Verification:**
   - Post and pin the reviewed comment when authorized (link-free viewer question for `shorts` on new/small channels; verified URL allowed on long-form `video`); confirm `Pinned by <channel>` appears.
   - Verify **signed-in creator view** AND **independent logged-out view** (incognito tab closed immediately after; never bypass challenges).
   - Keep YouTube views, CTR, stay-vs-swipe %, average view duration, and subscribers strictly separate from website visits/conversions unless checked in first-party analytics.
