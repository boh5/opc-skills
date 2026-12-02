# Content, Multi-Format Packaging, and Play A Replies

Load this reference when choosing a Reddit format (gallery, native video, text walkthrough, or Play A comment reply), verifying visual/video quality, setting link density, or drafting community-native copy.

## Four value-first Reddit formats

Choose the format that fits the target community's culture and the available QA-passed assets (either from an upstream `opc-promo-pack/v1` bundle or standalone capture):

- **`gallery` (usable visual set):** `3–8` uniform-aspect PNGs (for example `1600×1600` or `2000×2000`) where Slide 1 is an editorial cover summarizing the set and Slides 2–N provide usable charts, templates, comparisons, or breakdowns.
- **`native-video` (15–45s native MP4):** upload directly to Reddit (`v.redd.it`) rather than dropping an external YouTube link. Works especially well in builder/engineering subs (`r/SideProject`, `r/IMadeThis`, `r/threejs`, `r/webdev` Showoff Saturday) with open disclosure, or as a **0-link pure visual comparison** in fan/hobby subs where commenters can ask for the tool link organically.
- **`text-walkthrough`:** concise, practical step-by-step comparison or benchmark using the community's real terminology, with low link density (`0–1` canonical HTTP `200` link).
- **`play-a-reply` (exact-question custom-image replies):** highest survival and GEO citation share in strict hobby/concert/city communities where cold top-level link posts get removed:
  1. Scout unlocked threads (`0–14` days old) using exact-phrase queries on `old.reddit.com/search?q="<Exact Entity>"+keyword&sort=new&t=month` (avoid unparenthesized `OR` chains, which Reddit parses loosely) or targeted sub searches.
  2. Check `/r/<sub>/about.json` (`allowed_media_in_comments` includes `"static"` for inline PNG upload) and `/r/<sub>/about/rules.json`.
  3. Capture or attach a **custom visual answering OP's exact question** (exact sections, exact dimensions/grid preview, exact comparison).
  4. Write **80% direct factual help** (real numbers, trade-offs, caveats) + **inline custom PNG** + **1 casual line of honest builder disclosure** (`"I built a free browser tool for this (no login): <clean-canonical-url>"` ONLY when the community allows links or OP asked for a tool). In strict zero-self-promo subs or unsolicited replies, attach the PNG + plain brand name with **zero raw URL**.

## Visual & video quality checks (Fail-Closed)

Inspect every rendered PNG or video QA frame before uploading:

- Keep all slides in a gallery at the exact same aspect ratio so Reddit's carousel does not crop inconsistently.
- Make Slide 1 (or video frame 1) legible at mobile feed thumbnail size: clear visual subject, generous margins, no tiny unreadable tables.
- Verify factual fidelity between image/video text, captions, and body copy (dimensions, counts, distances, units).
- Check for text overlap, clipped footers, loading spinners, or low-contrast labels. Never upload broken or uninspected media.
- For strict no-promotion communities (when explicitly sharing pure zero-link community contributions), remove brand watermarks and website text from the images as well as the body.

## Copycraft, link density, and anti-burst rules

Write like a real maker participating in that specific community:

- Use the target subreddit's native terminology and practical constraints; avoid marketing hype, exclamation spam, vague superlatives, or generic AI filler (`game-changing`, `revolutionary`, `Hope this helps!`).
- Disclose affiliation plainly (`I built ...`, `I run ...`) without apologizing or lecturing.
- Match link density to community sensitivity:
  - **Lowest risk (filter-sensitive niche communities):** pure gallery or native video main post with **0 links in the main post**, paired with **1 clean canonical link** in the first OP top-level comment (or only when commenters ask).
  - **Low risk (niche communities allowing light self-promo):** **1 canonical link** placed naturally near the end of the body.
  - **Showcase / builder communities:** optional Brand Affiliate toggle + direct verified links when each link adds real utility.
- **Anti-burst domain rate limit (empirical rule):**
  - Never post multiple comments with the same raw domain within minutes — posting the same domain **3 times in 3 minutes** from a `< 200` Karma account triggers Reddit's site-wide `[ Removed by Reddit ]` filter.
  - Space raw-link replies **at least 4–6 hours apart** (max **1–2 raw-link comments/day** while Comment Karma `< 200`); use custom PNG + brand name (zero URL) for any additional same-day replies.
- Verify every outbound URL returns live HTTP `200` before drafting or filling the composer.
- **Clean UTM-free canonical URLs by default (Conservative Anti-Bot Rule):** on Reddit, **omit `?utm_source=reddit` by default** and share unadorned canonical URLs (`https://example.com/page`) ONLY when links are explicitly allowed by the subreddit or requested by the user. Query-string UTM tags look like tracked marketing automation to Reddit moderators and AutoMod rules; track Reddit impact via Reddit Insights and brand/direct spikes instead (only attach `?utm_source=reddit` if an operator explicitly overrides this on a builder/showcase sub). Never add a URL in strict zero-link subs or past the `<200`-Karma daily burst limit.

## Review handoff and verbatim translation

When operating in review-first or draft mode before publication:

- State why the target subreddit/thread was selected (rules checked, spacing since the account's previous post, excluded risky/filtered subreddits).
- Show the exact target-language title, complete body, slide captions/links, and disclosure setting (`Brand Affiliate` on or off).
- If the conversation language differs from the post language, provide a **complete, line-by-line verbatim translation** of every field rather than a short summary.

## Organic follow-up replies

- Phrase OP resource comments freshly per post rather than copy-pasting identical text across threads.
- When real Redditors leave casual comments or compliments, reply warmly as a peer **without inserting promotional links** unless they explicitly ask. Never post unauthorized replies.
