# Overseas Social & GEO Platform Playbooks

Platform-specific packaging rules for overseas web products and tools. Optimize simultaneously for **(1) high-intent human utility** (immediate visual proof before any click) and **(2) AI search & GEO citability** (verifiable canonical URLs and structured facts in ChatGPT, Perplexity, Claude, and Google AI Overviews).

---

## 1. YouTube Shorts & YouTube Video (Top GEO & Search Evergreen Signal)

- **Best Asset:**
  - **YouTube Shorts:** `9:16` vertical MP4 (`1080×1920`, `30 fps`, H.264 `yuv420p` + AAC audio, `15–58s`, sweet spot `18–28s`).
  - **Standard YouTube Video:** `16:9` landscape MP4 (`1920×1080`, `30 fps`, H.264 `yuv420p` + AAC audio, `30–180s` walkthrough or comparison).
- **Title Craft (`≤ 70` chars ideal, hard cap `100`):**
  - Pair the **exact searchable entity or user job** with a **concrete visual contrast or payoff**.
  - Examples of strong shapes:
    - `<Entity / Event> — <Concrete Comparison or Visual Payoff>`
    - `Turn Any Photo into a 1:1 Printable Bead Pattern (Free, No Login)`
    - `<Venue / Tour> 3D Seat Views: Floor vs Lower Bowl Before On-Sale`
  - Avoid vague hype titles (`You Won't Believe This Tool!`, `Best Free Website Ever`).
- **Description Architecture (GEO Critical):**
  - **Line 1 (Required):** Verified canonical HTTP `200` URL with a crisp 3–7 word label (e.g., `Try the free 3D seat map (no login): https://...` or `Free pattern converter (no login): https://...`). Putting the canonical URL on Line 1 ensures it sits above the fold for Google AI Overviews, Perplexity, search snippets, and desktop viewers.
  - **Line 2 (Optional):** Secondary deep link (e.g., direct `/compare` URL or specific printable pack / utility URL), also verified HTTP `200`.
  - **Body:** 1–2 plain factual sentences explaining what the viewer sees + **3–4 concrete factual bullet points** (real measurements, grid dimensions, palette counts, stage distances, elevation, or free-tier boundaries verified from the product).
  - **Chapter Timestamps** (when the video has clear sequential beats): start at `0:00`, strictly ascending, every timestamp strictly `< duration_sec` of the actual rendered video.
  - **Honest Disclosure / Limitations:** 1 short parenthetical line stating independence or realistic scope (e.g., independent tool not affiliated with third-party brands; geometric preview does not sell tickets; color matches are approximate).
  - **Hashtags:** `3–6` specific tags at the bottom (`#PerlerBeads`, `#FuseBeads`, `#SeatView`, etc.). Never stuff `> 8` tags.
- **Pinned Comment:**
  - Concise utility prompt + verified deep link (e.g., direct A/B comparison URL or specific free tool/template link).
- **Shorts Clickability Honesty Rule:**
  - Since August 2023, external URLs in YouTube Shorts descriptions and comments are typically **not clickable on mobile** (clickable links require YouTube's "Related Video" link pointing to a standard long-form video or the channel profile bio).
  - Keep the Line-1 canonical URL intact for **GEO indexing and desktop viewers**, show the clean domain (`example.com`) on screen inside the safe zone, and keep the channel bio link current.
  - Never tell mobile Shorts viewers `"tap/click the link in the description"` — and do **not** lecture viewers about YouTube's mobile UI policy inside the description; a natural one-line cue like `Try it free at example.com (also in our channel bio)` is cleaner and more native.

---

## 2. X (Twitter) (Native Media + Link-in-Reply)

- **Media First:**
  - Upload a native short video (`15–30s`, loops cleanly in feed) OR `1–4` high-contrast PNGs (e.g., before/after transformation, side-by-side comparison, step-by-step output card).
  - Text-only promotional tweets for visual web tools dramatically underperform native visual proof.
- **Link Placement (Anti-Suppression Default):**
  - Keep the **main tweet completely free of external URLs and bare domains** (such as `example.com`, which X automatically turns into a `t.co` link) when `link_in_reply: true`. X algorithmically downranks external-link posts in feeds.
  - Place the verified canonical URL (and optional deep/compare URL) in an **immediate self-reply** directly beneath the main tweet, pointing readers lightly (`Free tool link in the reply` / `Interactive map in the reply`).
  - Only place a URL in the main tweet when the user explicitly overrides `link_in_reply: false`.
- **Weighted Length Discipline (`≤ 280` weighted units):**
  - Standard X accounts enforce **280 weighted characters** (CJK/wide characters and most emojis count as `2`; ASCII counts as `1`; every URL counts as `23` via `t.co`). Validate both the main tweet and the self-reply with `scripts/promo_kit.py lint-kit`.
- **Voice & Hashtag Restraint:**
  - Lead with the user's real decision or visual surprise, backed by 1–2 concrete verified facts (`~12m vs ~45m`, `29×29 pegboard`, `20 bead palettes`, `no login`).
  - Avoid hype adjectives (`game-changing`, `revolutionary`, `insane`), emoji spam, and multi-bullet AI pitch templates.
  - **Hashtags by locale:**
    - English (`en`): `0–2` highly specific tags (or `0` when the copy already carries clear entity keywords — English X reads far more authentic without hashtag clutter).
    - Japanese (`ja`) / Korean (`ko`): `2–3` native domain/event tags (e.g., `#東京ドーム #座席予想`, `#고척스카이돔 #시야`, `#アイロンビーズ`) where tag search is active.
    - Never exceed `3` hashtags on X.

---

## 3. Companion Overseas Channels (Optional)

Include companion channels only when requested or clearly matched to the target market and available media:

- **Threads (`≤ 500` chars):**
  - Especially effective for **Taiwan (`zh-TW`)**, **Hong Kong**, and **US/global hobby or fandom** niches.
  - Direct links work cleanly in the main post — no need to split into a self-reply.
  - Attach the vertical video or `2–4` crisp stills; lead with a conversational 1-line hook + 2–3 concrete facts + verified canonical URL.
- **TikTok & Instagram Reels (`9:16` vertical MP4 required):**
  - Do not output TikTok/Reels ready-to-post blocks unless a `9:16` vertical video (or planned Tier-1 shotlist explicitly marked `plan_only`) exists.
  - First line of caption (`≤ 125` chars) must deliver the hook before the `...more` fold.
  - Include 1 concrete fact + clean domain pointer (`example.com` — never `"DM me 'LINK' and I'll send it"` engagement bait) + `4–6` targeted niche hashtags.

---

## 4. Reddit Coordination Boundary

- Do **not** draft, prepare, or publish Reddit community posts or comments inside `social-promoter`.
- Route standalone Reddit product promotion to **`$reddit-promoter`**, non-promotional account warmup to **`$reddit-warmup`**, and incoming Reddit replies/Chat to **`$reddit-inbox`**.
- When a user requests an all-channel campaign pack that mentions Reddit, add only a concise `reddit_handoff` pointer (chosen angle, verified canonical URL, and suggested community type) so `$reddit-promoter` can execute subreddit rule checks, pacing checks, and community-native packaging without conflicting rules.

---

## 5. Localization & Verbatim Review Translation

- Match the copy language to the target market and use the product's matching localized canonical URL (verified HTTP `200`) when available.
- Whenever the conversation language differs from the post language (for example, Chinese operator reviewing English, Japanese, or Korean copy), provide a **complete, line-by-line verbatim translation** of:
  - YouTube title, full description, and pinned comment
  - X main post and self-reply
  - Every included companion channel caption
- Never substitute a one-line gist for a verbatim translation before human review.
