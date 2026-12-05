# X Formats, High-Intent Listening, and Browser Publishing

Load this reference when selecting X post shapes, writing multi-tweet threads, running live-search listening triage (`f=live`), or publishing through the X web composer.

---

## 1. Content Pillar & Format Rotation (Avoid Repetitive Daily Pitching)

Across a week of runs, rotate **content pillars** and **formats** so the account reads like a useful maker rather than an automated promo feed. **On cold/low-follower accounts (`< 500` followers), default each run to `1` concise `native-video` post whenever `pack.json` already has a QA-passed `video_9x16` or `video_16x9` MP4 (falling back to `visual-card` only when no QA-passed video exists or when deliberately rotating a static breakdown) paired with `2–3` fresh `listening-reply` drafts** (`dispatches/x_replies.json`), reserving multi-tweet `thread`s for genuinely deep teardowns instead of defaulting every run to a 4-tweet thread:

| Format | Best Trigger | Structure |
| --- | --- | --- |
| **`native-video`** (`15–45s` MP4) *(Default primary post whenever a QA-passed video exists in `pack.json`)* | 3D sightline demos, live interactive UI workflows, before/after reveals — reuses the pack's QA-passed `video_9x16` or `video_16x9` for stronger reach & click-through | Punchy 2-line setup + looping native video. Default **linkless** (`link_in_reply: false`, relying on Bio/Pinned Tweet) or selective `self_reply` link drop within weekly cap (`≤ 2–3×/week`). |
| **`visual-card`** (`1–4` PNGs) *(Fallback when no QA-passed video exists, or deliberate static spec rotation)* | Photo-only packs, comparison tables, static grid/spec breakdowns | 1-line specific user problem + 1 concrete metric + `1–4` crisp PNGs. Default **linkless** (`link_in_reply: false`); cap `self_reply` link drops to `≤ 2–3×/week`. |
| **`thread`** (`3–7` tweets) | Deep tutorials, honest tool comparisons, build-in-public teardowns (selective, not every run on tiny accounts) | Tweet 1: sharp hook + visual (zero links). Tweets 2–N: one concrete step/fact per tweet. Optional `self_reply` with verified link when `link_in_reply: true`. |
| **`quote-tweet`** | Event announcements, craft challenges, relevant community showcases | Read full target tweet first; add concrete new value or comparison without hijacking or dunking (linkless by default). |
| **`listening-reply`** (`2–3` replies/run; required companion on `< 500` accounts) | **Fresh `1–6h` (up to `24h` in sparse niches)** live users asking a concrete comparison or workflow question | Pure factual help (with custom screenshot when helpful) + **ZERO external URLs or bare domains unless the user explicitly asked for a tool/link (`link_requested: true`)**. Never copy-paste identical wording. |

---

## 2. High-Intent Listening Triage (`f=live`) — Core Low-Follower Growth Loop

Run a signed-in read-only scan on every promotion cycle for low-follower accounts (before any authorized reply) and save candidate replies to a dedicated dispatch file (e.g., `dispatches/x_replies.json`):

1. Open targeted live queries (`https://x.com/search?q=<exact-phrase>&f=live`) or a curated X List (`https://x.com/i/lists/<id>`).
2. **Prioritize posts from the last `1–6 hours`** (golden visibility window — avoid 2–3 day old threads where top replies already captured all attention). In lower-volume craft/niche verticals, expand up to **`24h`** when the question still has `0–2` replies.
3. Score candidates quickly (1–10):
   - **ICP & intent fit (2x):** explicitly asking a question, comparing options, or hitting a concrete frustration
   - **Actionable help (2x):** you can give specific real numbers, a custom screenshot, or a concrete tip
   - **Vibe & recency (1x):** genuine question (skip rants, spam bots, hostile dunks, or buried 500-reply megathreads)
4. Target **2–3 high-signal replies per run** (spaced cleanly across minutes, never rapid-fire bursts), with freshly written wording every time. Always verify the target tweet URL and read existing replies first so you don't repeat what someone already answered. Keep replies **100% link-free and bare-domain-free** unless the author explicitly asked for a tool or URL (`"link_requested": true`).

---

## 3. Canonical `x.json` Dispatch Schema (for `scripts/check_x.py`)

```json
{
  "format": "native-video",
  "content_language": "en",
  "review_language": "zh-CN",
  "verified_urls": {
    "https://example.test/tool": 200
  },
  "link_in_reply": false,
  "media_path": "assets/demo-9x16.mp4",
  "media_qa_passed": true,
  "main_post": "Concrete hook with real numbers (<= 280 weighted chars, zero URLs/bare domains).",
  "review_translation": {
    "main_post": "Complete verbatim translation"
  }
}
```
- **Video-first primary format:** use `"format": "native-video"` with `"media_path"` pointing to a QA-passed `.mp4`/`.mov` whenever `pack.json` already provides a verified video asset; use `"format": "visual-card"` with `"media_paths"` (`1–4` `.png`/`.jpg`/`.webp` stills) when no QA-passed video exists or when deliberately rotating a static card.
- **Linkless-first default:** omitting `link_in_reply` (or setting `"link_in_reply": false`) allows clean link-free posts that convert via Bio + Pinned Tweet without triggering Reply Deboosting. On selective link days (`≤ 2–3×/week`), set `"link_in_reply": true` and include `"self_reply": "Free browser tool (no login): https://example.test/tool?utm_source=x"` (plus `review_translation.self_reply`).
- Keep `verified_urls` on canonical UTM-free HTTP `200` URLs, and append `?utm_source=x` (or `&utm_source=x` when existing query params are present) on every permitted outbound product URL. Because X's mobile in-app browser drops `document.referrer` (`t.co`) when opening in Safari/Chrome, `utm_source=x` keeps first-party analytics (Umami/GA4) attributed to X without adding character cost (`t.co` wraps every URL to 23 weighted chars).
- For **`thread`**: pass `"tweets": ["Tweet 1 (no links)...", "Tweet 2...", "Tweet 3..."]` plus optional `"link_in_reply": true` + `"self_reply"` (and matching `"review_translation": {"tweets": [...]}`).
- For **`quote-tweet`**: include `"target_tweet_url": "https://x.com/.../status/..."` and `"target_context": "..."`.
- For **`listening-reply`**: pass `"replies": [{"target_tweet_url": "...", "target_author": "@...", "target_summary": "...", "link_requested": false, "reply_text": "...", "review_translation": "..."}]`. (`check_x.py` blocks external URLs and bare domains whenever `link_requested` is not `true`.)

---

## 4. X Web Composer Publishing, Search Ban Audit & Cooldown Guardrails

1. Confirm signed-in `@handle` first. If signed out, locked, or rate-limited, stop and pause `x` cleanly without bypassing any challenge.
2. **Composer hygiene, hashtag dropdowns & inline-reply focus:** prefer `https://x.com/compose/post` for main posts; if the copy ends with a `#hashtag`, type a trailing space or press `Escape` so any hashtag autocomplete `[role="listbox"]` closes before clicking Post. For inline replies on a `/status/<id>` page, **focus `[data-testid="tweetTextarea_0"]` first** so X expands the reply composer toolbar and attaches `input[data-testid="fileInput"]` to the active reply box. Always attach QA-passed media and verify the uploaded thumbnail/video preview finishes rendering before clicking Post.
3. **DraftJS URL paste hygiene (prevent mangled links):** whenever composing a post, self-reply, or requested-link reply containing a URL, **never rely on DraftJS `insertText` or simulated character typing** — DraftJS frequently splits or corrupts query strings (`?utm_source=x`). Dispatch a synthetic **`ClipboardEvent('paste')`** with the exact plain-text payload into the focused editor, confirm the preview renders intact, and after publishing verify `entities.urls[0].expanded_url` via X's Syndication endpoint (`https://cdn.syndication.twimg.com/tweet-result?id=<status_id>`) or the live DOM anchor.
4. Reserve `send-pending` in the ledger before clicking Post. If submission redirects ambiguously or times out, inspect `https://x.com/<handle>` before retrying to prevent duplicate posts.
5. When `link_in_reply: true` is active, open the created `/status/<id>` permalink, post the self-reply via `ClipboardEvent('paste')` with verified URL(s), verify the published `expanded_url` via Syndication, and confirm the reply status ID attaches cleanly.
6. **Search Ban / Reply Deboost check:** periodically search `from:<handle>` in a logged-out browser (or inspect whether replies get collapsed under `"Show probable spam"`). If deboosting or a Search Ban appears, pause `x` for **48–72 hours** (`promo_hub.py channel-set x --state paused`) with zero automated posts or link replies before resuming with linkless engagement.
7. Check signed-in author view AND an independent incognito tab (closing the temporary tab right after). If incognito hits X's login wall, mark `verified_logged_out: false` explicitly rather than guessing.
