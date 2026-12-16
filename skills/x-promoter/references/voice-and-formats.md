# X Voice, Formats, and Listening Craft (Authoring Reference)

Load this reference during **clean-context creative drafting** (no browser DOM or account-ops clutter). Anchor style to the project's `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Length:** `≤ 280` weighted chars per tweet (ASCII=1, CJK/emoji=2, URL=23); `native-video` / `visual-card` main tweets read best at **15–45 words** (`2–3` plain lines).
- **Links & Brand:** keep `main_post` / `tweets[0]` **tweet text** free of raw URLs and `.com` domains while **naming `BrandName` naturally once**; put the clickable `?utm_source=x` URL in `self_reply` (`link_in_reply: true` default on product posts). Inside the attached `native-video` or `visual-card` pixels, clean **`BrandDomain`** wordmarks and closing credits are allowed and encouraged so scrollers immediately recognize it as a website.
- **Hashtags & Formatting:** `0` hashtags default in English (`1–2` max only for live events; `2–3` for `ja`/`ko`; hard cap `≤ 3`). Zero Markdown (`#`, `**bold**`).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use **0–2 everyday numbers naturally**, never dump all bullets or paste legal disclaimers into tweets.

---

## 2. What Actually Performs on X vs. What Dies

Real high-performing indie-tool tweets sound like a builder texting a friend — **short, blunt, zero ad-copy symmetry**:
- **Patterns that pull engagement & real clicks:**
  - *Frustration → what I built:* `"Got tired of [specific annoyance]. So I built BrandName — [1 concrete thing it does]."`
  - *Gap contrast:* `"Most [tools/guides] stop at X. So I built BrandName to show Y right in the browser."`
  - *Blunt visual surprise:* `"Always assumed X beat Y until I checked it on BrandName. [1 concrete contrast]."`
- **Patterns that flop (avoid completely):**
  - Ad-copy formulas (`"Struggling with X? Try Y — saves Z! 👇"`).
  - GitHub benchmark bullet dumps (`"Same 64x64 (4,096 sts): - 36 colors: 1,464 dots (-73%)..."`).
  - Parenthetical compliance boilerplate in `self_reply` (`"(no login, no ticket sales — independent reference tool)"` → instead write `"Free to check your own here: https://..."`).

---

## 3. Format Selection & Listening Triage (`f=live`)

1. **`native-video` (`18–28s` MP4 — Default when QA-passed video exists):** highest real click-through when paired with `self_reply` link.
2. **`visual-card` (`1–2` crisp PNGs — Fallback when no video exists):** clean 2-panel before/after or real UI screenshot (ban unreadable 3-column spec tables).
3. **`thread` (`3–6` tweets):** reserve for genuine engineering/workflow teardowns; Tweet 1 stays linkless.
4. **`quote-tweet`:** quote an active announcement/thread with real visual proof (read full parent tweet first).
5. **`listening-reply` (`1–2` replies/run):** scan `https://x.com/search?q=<query>&f=live` for fresh `1–6h` (up to `24h` in sparse niches) help questions with `0–2` replies. Give genuine factual help (attach custom PNG when useful). Keep unsolicited replies linkless; include `?utm_source=x` only when the author explicitly asked (`link_requested: true`).

---

## 4. Clean `x.json` Example (for `scripts/check_x.py`)

```json
{
  "format": "native-video",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "link_in_reply": true,
  "media_path": "assets/demo-9x16.mp4",
  "media_qa_passed": true,
  "main_post": "Got tired of converters locking printable grids behind paywalls and spitting out muddy colors.\n\nSo I built BrandName — runs free in the browser and exports 1:1 printable PDFs.",
  "self_reply": "Try it free here (no signup): https://example.test/tool?utm_source=x",
  "review_translation": {
    "main_post": "实在受够了那些导出打印图要付费、颜色还一团糊的转换工具。\n\n所以自己做了个免费网页版 BrandName，直接导出 1:1 可打印 PDF。",
    "self_reply": "免费免注册直接用：https://example.test/tool?utm_source=x"
  }
}
```
*(Add `review_translation` only after drafting clean native copy in review mode. For `thread` use `"tweets": [...]`; for `listening-reply` use `"replies": [{target_tweet_url, target_author, target_summary, link_requested, reply_text, review_translation}]`.)*
