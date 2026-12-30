# Threads Voice, Formats, and Conversation Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no Threads Web DOM or account-ops clutter). Anchor tone and style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Length:** `≤ 500` chars per post (standard chars = 1, emojis count toward UTF-8 byte budget — keep emojis minimal). Best-performing conversational posts read crisp at **1–4 plain lines** (`80–320` chars).
- **Topic Tag (Not Hashtags):** **0–1 native Topic Tag** (`topic_tag`, `≤ 50` chars, spaces allowed, **no `.` and no `&`**). Never paste multi-hashtag stacks from Instagram — Threads only indexes 1 topic tag and renders every extra `#tag` as dead plain text.
- **Links & Brand:** keep `main_post` / `posts[0]` **free of raw URLs and `.com` domains** while **naming `BrandName` naturally 1×** (max `≤ 2`). On `warming`/`established` product posts, place the verified clickable `?utm_source=threads` URL in `self_reply` (`link_in_reply: true`). On `cold` IG-linked accounts, keep the first `2–3` posts completely link-free (plain `BrandName` only). Never use URL shorteners.
- **Media & Alt Text:** zero third-party watermarks (`has_third_party_watermark: false`); `native-video` (`≤ 300s`, viral sweet spot `8–18s`, `audio_mode: "muted-native"` allowed for muted-autoplay visual demos or `embedded` with clean audio), `carousel` (`2–20` items, recommend `2–6` `4:5` `1080×1350` PNGs), `visual-post` (`1` crisp image). Supply concrete descriptive `alt_text` / `alt_texts` (`≤ 1,000` chars, never duplicating post copy).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use **0–2 everyday numbers naturally**, zero spec-sheet bullet walls, zero Markdown (`#`, `**bold**`), zero legal disclaimers.

---

## 2. What Actually Performs on Threads vs. What Dies

Threads' recommendation graph ("For You") weights **reply velocity, long replies, and reposts** far above follower count. Write like a real person starting a conversation in a niche community, not a brand posting a press release:

- **Patterns that spark replies & real clicks:**
  - *Honest niche take + question:* `"Unpopular opinion: front row of lower bowl beats standing floor at almost every dome show. Checked both angles in BrandName and you clear 20+ rows of phones — which one do you actually pick?"`
  - *Visual before/after curiosity:* `"Ran the same cat photo through 29x29 vs 52x52 on BrandName because single-board patterns always turned into blobs. Swipe to see where the face details finally click."`
  - *Builder observation:* `"Kept seeing people guess whether behind-stage tickets were worth it before opening night, so I mapped the exact sightlines in BrandName. Curious how far off the side people here are willing to sit."`
- **Patterns that die instantly (avoid completely):**
  - Instagram hashtag blocks (`#concert #tips #3d #tickets #viral`).
  - Ad-copy hooks (`"Struggling with X? Try our game-changing tool! 👇"`), `"DM me LINK"`, or `"Comment INFO below"`.
  - Benchmark bullet dumps or compliance footers pasted from legal docs.

---

## 3. Format Selection

1. **`carousel` (`2–6` `4:5` `1080×1350` PNGs) or `visual-post` (`1` crisp PNG):** strongest native format for side-by-side comparisons, before/after results, and quick visual debates (directly reuses QA-passed Instagram `4:5` slides).
2. **`native-video` (`8–18s` kinetic watermark-free MP4, `audio_mode: "muted-native"` or `"embedded"`):** directly reuses the muted-first X cut or kinetic vertical master for motion/3D/cursor-demo topics.
3. **`text-post` (`≤ 500` chars, no media required):** great for crisp opinions, niche questions, or timely observations when no visual is needed.
4. **`thread` (`2–6` chained posts in `posts: [...]`):** reserve for genuine multi-step craft/workflow breakdowns; keep `posts[0]` linkless and punchy.
5. **`quote-post`:** quote an active public Threads post (`target_post_url`) with a concrete visual or factual addition (read full parent post first).
6. **`listening-reply` (`1–2` fresh replies/run):** answer real public questions on Threads with concrete help first. Keep unsolicited replies linkless; include verified `?utm_source=threads` ONLY when `link_requested: true`.

---

## 4. Clean `threads.json` Example (for `scripts/check_threads.py`)

```json
{
  "format": "carousel",
  "content_language": "en",
  "review_language": "zh-CN",
  "brand_name": "CraftGrid",
  "brand_domain": "example.test",
  "account_tier": "warming",
  "verified_urls": {
    "https://example.test/photo-to-pattern": 200
  },
  "link_in_reply": true,
  "has_third_party_watermark": false,
  "media_paths": [
    "assets/ig-01-cover-4x5.png",
    "assets/ig-02-compare-4x5.png"
  ],
  "media_qa_passed": true,
  "topic_tag": "Perler Beads",
  "main_post": "Always wondered why photo-to-bead patterns look blurry on a single 29x29 board until I compared it side by side with 52x52 in CraftGrid.\n\nSwipe to see where the face details actually show up. How big do you usually go for pet portraits?",
  "self_reply": "Made both free in the browser (1:1 printable PDF, no signup): https://example.test/photo-to-pattern?utm_source=threads",
  "alt_texts": [
    "Side-by-side comparison of an orange tabby cat bead pattern at 29x29 versus 52x52 beads.",
    "Close-up of the 52x52 bead grid showing clear eye and nose detail."
  ],
  "review_translation": {
    "main_post": "一直搞不懂为什么单块 29×29 拼豆板转照片总糊，直到在 CraftGrid 里和 52×52 放一起对比。\n\n右滑看五官细节是在哪一档才出来的。大家做宠物拼豆一般会拼多大？",
    "self_reply": "两张都是浏览器免登录免费导出的 1:1 可打印 PDF：https://example.test/photo-to-pattern?utm_source=threads"
  }
}
```
*(Add `review_translation` only after drafting clean native copy in review mode. For `thread` use `"posts": [...]`; for `listening-reply` use `"replies": [{target_post_url, target_author, target_summary, link_requested, reply_text, review_translation}]`.)*
