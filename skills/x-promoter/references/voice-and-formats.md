# X Voice, Muted-First Visual Craft, and Listening Playbook (Authoring Reference)

Load this reference during **clean-context creative drafting** (no browser DOM or account-ops clutter). Anchor style to `.promo-studio/<profile>/reference-hits.md` when present.

---

## 1. Hard Bounds Box (Keep in Mind While Writing)

- **Length:** `≤ 280` weighted chars per tweet (ASCII=1, CJK/emoji=2, URL=23); `native-video` / `visual-card` main tweets read best at **15–40 words** (`1–3` blunt lines).
- **Links & Brand:** keep `main_post` / `tweets[0]` **tweet text** free of raw URLs and `.com` domains while **naming `BrandName` naturally once**; put the clickable `?utm_source=x` URL in `self_reply` (`link_in_reply: true` default on product posts). Inside the attached `native-video` or `visual-card` pixels, clean subtle in-UI **`BrandDomain`** is allowed so scrollers know it is a web tool without looking like a heavy TV commercial.
- **Hashtags & Formatting:** `0` hashtags default in English (`1–2` max only for live events; `2–3` for `ja`/`ko`; hard cap `≤ 3`). Zero Markdown (`#`, `**bold**`).
- **Fact Ceiling:** every number cited must come from `pack.json`'s `key_facts` — use **0–2 everyday numbers naturally**, never dump bullets or paste legal disclaimers into tweets.

---

## 2. What Actually Goes Viral on X vs. What Dies

X autoplays video **muted** in the timeline and rewards visual craft, bookmarks, and blunt peer insight:
- **Patterns that pull bookmarks, reposts & clicks:**
  - *Muted-first visual stunner (`8–15s` `16:9` or `4:5`):* Frame `0.0s` opens directly on a jaw-dropping speed-ramped 3D dive, live animated `wipe_reveal`, or 1-tap UI transformation (`magic-moment-silent`, `audio_mode: "muted-native"` or crisp SFX — zero slow TikTok karaoke TTS).
  - *Frustration → what I built:* `"Got tired of [specific annoyance]. Built BrandName to do [1 concrete thing] right in the browser — watch this."`
  - *Blunt counter-intuitive proof:* `"People pay $450 for Back Floor 7 when Lower 109 is literally 12m closer over the B-stage. Pulled both angles on BrandName:"`
- **Patterns that flop (avoid completely):**
  - Recycled slow `24s` vertical TikTok TTS explainers with bouncing karaoke subtitles and `3s` logo end-cards.
  - Ad-copy formulas (`"Struggling with X? Try Y — saves Z! 👇"`).
  - GitHub benchmark bullet dumps or parenthetical legal disclaimers in `self_reply`.

---

## 3. Format Selection & Listening Triage (`f=live`)

1. **`native-video` (`8–15s` muted-first `16:9` or `4:5` MP4 — Default when QA-passed video exists):** highest bookmarks and real click-through when paired with `self_reply` link (`audio_mode: "muted-native"` or crisp SFX).
2. **`visual-card` (`1–2` crisp PNGs — Fallback when no video exists):** clean 2-panel before/after or real UI screenshot (ban unreadable 3-column spec tables).
3. **`thread` (`3–6` tweets):** reserve for genuine engineering/workflow teardowns; Tweet 1 stays linkless.
4. **`quote-tweet`:** quote an active announcement/thread with real visual proof (read full parent tweet first).
5. **`listening-reply` (`1–2` replies/run):** scan `https://x.com/search?q=<query>&f=live` for fresh `1–6h` (up to `24h` in sparse niches) help questions with `0–2` replies. Give genuine factual help (attach custom PNG when useful). Keep unsolicited replies linkless; include `?utm_source=x` only when `link_requested: true`.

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
  "audio_mode": "muted-native",
  "media_path": "assets/demo-16x9-x.mp4",
  "media_qa_passed": true,
  "main_post": "Got tired of converters locking printable grids behind paywalls and spitting out muddy colors.\n\nBuilt CraftGrid to run 100% free in the browser and export 1:1 printable PDFs.",
  "self_reply": "Try it free here (no signup): https://example.test/tool?utm_source=x",
  "review_translation": {
    "main_post": "实在受够了那些导出打印图要付费、颜色还一团糊的转换工具。\n\n自己做了个免费网页版 CraftGrid，直接导出 1:1 可打印 PDF。",
    "self_reply": "免费免注册直接用：https://example.test/tool?utm_source=x"
  }
}
```
*(Add `review_translation` only after drafting clean native copy in review mode. For `thread` use `"tweets": [...]`; for `listening-reply` use `"replies": [{target_tweet_url, target_author, target_summary, link_requested, reply_text, review_translation}]`.)*
