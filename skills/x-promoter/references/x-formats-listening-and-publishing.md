# X Formats, High-Intent Listening, and Browser Publishing

Load this reference when selecting X post shapes, writing multi-tweet threads, running live-search listening triage (`f=live`), or publishing through the X web composer.

---

## 1. Content Pillar & Format Rotation (Avoid Repetitive Daily Pitching)

Across a week of daily runs, rotate both **content pillars** and **formats** so the account reads like a useful maker rather than an automated promo feed:

| Format | Best Trigger | Structure |
| --- | --- | --- |
| **`visual-card`** (`1–4` PNGs) | Comparison tables, before/after conversions, chart previews | 1-line specific user problem + 1 concrete metric + `1–4` crisp PNGs + self-reply with canonical URL |
| **`native-video`** (`15–30s` MP4) | 3D sightline demos, live interactive UI workflows | Punchy 2-line setup + looping native video + self-reply with canonical + deep/compare URL |
| **`thread`** (`3–7` tweets) | Tutorials, honest tool comparisons, build-in-public teardowns | Tweet 1: sharp hook + visual (zero links). Tweets 2–N: one concrete step/fact per tweet. Final self-reply: verified canonical link. |
| **`quote-tweet`** | Tour announcements, craft challenges, relevant community showcases | Read full target tweet first; add concrete new value or comparison without hijacking or dunking |
| **`listening-reply`** (`1–2` replies/day) | Live users asking `"how are seats in section X?"` or `"best photo to perler converter?"` | 80% direct factual answer (with optional custom screenshot) + 1 casual honest builder line (`"I built a free browser tool for this..."`); max 1–2 replies per run, never copy-paste identical wording |

---

## 2. Daily High-Intent Listening Triage (`f=live`)

When including `listening-reply` in a daily run (signed-in browser, read-only scan before any authorized reply):

1. Open targeted live queries (`https://x.com/search?q=<exact-phrase>&f=live`) or a curated X List (`https://x.com/i/lists/<id>`).
2. Filter to posts from the **last 1–24 hours** (fresh replies get far more visibility and help the author before they decide).
3. Score candidates quickly (1–10):
   - **ICP & intent fit (2x):** explicitly asking a question, comparing options, or hitting a concrete frustration
   - **Actionable help (2x):** you can give specific real numbers, a custom screenshot, or a concrete tip
   - **Vibe & recency (1x):** genuine question (skip rants, spam bots, hostile dunks, or buried 500-reply megathreads)
4. Cap at **1–2 high-signal replies per run**, spaced cleanly, with freshly written wording every time. Always verify the target tweet URL and read existing replies first so you don't repeat what someone already answered.

---

## 3. Canonical `x.json` Dispatch Schema (for `scripts/check_x.py`)

```json
{
  "format": "visual-card",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "link_in_reply": true,
  "media_paths": ["assets/compare-card.png"],
  "media_qa_passed": true,
  "main_post": "Concrete hook with real numbers (<= 280 weighted chars, zero URLs/bare domains). Link in reply.",
  "self_reply": "Free browser tool (no login): https://example.test/tool?utm_source=x",
  "review_translation": {
    "main_post": "Complete verbatim translation",
    "self_reply": "Complete verbatim translation (https://example.test/tool?utm_source=x)"
  }
}
```
- Keep `verified_urls` on canonical UTM-free HTTP `200` URLs, and append `?utm_source=x` (or `&utm_source=x` when existing query params are present) on every outbound product URL in `self_reply`, `tweets`, `quote-tweet`, or `listening-reply`. Because X's mobile in-app browser drops `document.referrer` (`t.co`) when opening in Safari/Chrome, `utm_source=x` keeps first-party analytics (Umami/GA4) attributed to X without adding character cost (`t.co` wraps every URL to 23 weighted chars).
- For **`thread`**: pass `"tweets": ["Tweet 1 (no links)...", "Tweet 2...", "Tweet 3..."]` plus optional `"self_reply"` (and matching `"review_translation": {"tweets": [...], "self_reply": "..."}`).
- For **`quote-tweet`**: include `"target_tweet_url": "https://x.com/.../status/..."` and `"target_context": "..."`.
- For **`listening-reply`**: pass `"replies": [{"target_tweet_url": "...", "target_author": "@...", "target_summary": "...", "reply_text": "...", "review_translation": "..."}]`.

---

## 4. X Web Composer Publishing & Visibility Guardrails (Authorized Runs Only)

1. Confirm signed-in `@handle` first. If signed out, locked, or rate-limited, stop and pause `x` cleanly without bypassing any challenge.
2. Attach QA-passed media first and verify the uploaded thumbnail/video preview renders before entering text.
3. Reserve `send-pending` in the ledger before clicking Post. If submission redirects ambiguously or times out, inspect `https://x.com/<handle>` before retrying to prevent duplicate posts.
4. Immediately open the created `/status/<id>` permalink, post the self-reply with verified URL(s), and confirm the reply status ID attaches cleanly.
5. Check signed-in author view AND an independent incognito tab (closing the temporary tab right after). If incognito hits X's login wall, mark `verified_logged_out: false` explicitly rather than guessing.
