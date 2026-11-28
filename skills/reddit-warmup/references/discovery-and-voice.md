# Live discovery, reply modes, and human-native comment voice

Load this reference when selecting subreddits, scanning live threads, choosing a comment mode, drafting replies, or running the six-point compliance gate.

## Step 1: Build an interest profile from the account first

Before scanning broad subreddits, inspect what the signed-in account has actually joined (`/subreddits/mine/subscriber.json?limit=100` or the subscriptions UI) and its recent history:

1. Group joined subreddits into 2–4 genuine interest clusters (for example: engineering/dev, crafts/hobbies, gaming, music/events, everyday Q&A).
2. Prioritize **already-joined subreddits** first so comments extend the account's natural persona and avoid the spam signal of posting exclusively in unjoined communities.
3. Add 2–3 high-velocity, newcomer-friendly general discussion communities (such as broad Q&A, everyday curiosity, or hobby help subs) only when they fit the account and are permitted by the user's scope — and join them naturally (with authorization) rather than repeatedly commenting as a drive-by visitor.
4. Exclude any subreddit marked `banned`, `cooldown`, or `excluded` in the local ledger, or any community whose `/about.json` reports `restrict_commenting: true` or whose rules explicitly prohibit AI-assisted replies or low-karma accounts.

## Step 2: Scan live threads reliably via `old.reddit.com` HTML

Reddit's `.json` listing endpoints (`/r/<sub>/rising.json`, `/r/<sub>/new.json`) frequently return HTTP `403` even from a logged-in browser session. Use this resilient read order inside a temporary background tab of the signed-in browser:

1. **Account & rule metadata** (same-origin `fetch` on `www.reddit.com` or `old.reddit.com`, falling back to DOM if blocked):
   - `/api/me.json` → live username, `comment_karma`, `link_karma`, `is_suspended`, `has_verified_email`
   - `/subreddits/mine/subscriber.json?limit=100` → joined subreddit roster
   - `/user/<account>/comments.json?limit=15` → recent survival (`body !== "[ Removed by Reddit ]"`), recent subreddits, and rolling link/promotional ratio
   - `/message/inbox.json?limit=10` → moderator/AutoMod notices
   - `/r/<sub>/about.json` and `/r/<sub>/about/rules.json` → `restrict_commenting`, posting/commenting rules, AI-content rules
2. **Thread listings and full thread context** (`old.reddit.com` HTML + `DOMParser` or live DOM):
   - Fetch `https://old.reddit.com/r/<sub>/rising/` (for high-traffic subs) or `https://old.reddit.com/r/<sub>/new/` (for smaller niche subs where `rising` is sparse).
   - Parse `#siteTable .thing.link`, skipping `.promoted`, `.stickied`, `.over18`, locked, and archived posts.
   - Open or fetch `https://old.reddit.com<permalink>?sort=top` for finalist candidates to read the **full post body and top 5–8 existing comments** before drafting. Never draft from a title alone, and never repeat an answer already given in the top comments.

## Step 3: Filter candidates and choose a reply mode

### Disqualify red-flag threads immediately

Skip any thread that is:
- locked, archived, stickied, NSFW, or older than ~12 hours (unless an active niche help question with no solid answer yet),
- political, culture-war, rage-bait, trolling, medical/legal/crisis advice, or highly polarized debate,
- tagged `[Serious]` unless offering a strictly factual, earnest answer,
- already touched by this account in the ledger or live thread,
- from a subreddit that prohibits AI-assisted content or has a minimum karma/age gate above the account's live standing.

### Choose one of two high-leverage reply modes

| Mode | Best target shape | Target ID | Why it works |
| --- | --- | --- | --- |
| **Early rising / fresh help** (`early-rising` or `niche-help`) | `rising` or fresh `new` post, `< 6h` old, `< 20` comments, concrete question or discussion you can genuinely answer | Post (`t3_<id>`) | First-hour vote velocity dominates visibility; an early helpful reply earns organic upvotes without competing against 500 comments |
| **Top-comment second-level reply** (`top-comment`) | Fast-rising thread already crowded at top level, containing a top comment with `score ≥ 50` and `< 10` direct replies where you can add a sharp detail, lived nuance, or relatable extension | Comment (`t1_<id>`) | Rides existing reader flow on a proven top thread while avoiding getting buried at the bottom of a 600-comment post |

## Step 4: Write like a participant (anti-AI voice rules)

Reddit readers and moderators spot generated comments on **formatting shape** before vocabulary. Follow these rules strictly:

- **Forbidden shapes in warmup comments:**
  - No Markdown headings (`#`, `##`, `###`).
  - No bolded label prefixes (`**The problem:**`, `**Tip 1:**`, `**Why this matters:**`).
  - No tidy bullet lists or numbered 1/2/3 frameworks.
  - No emojis anywhere.
  - No formulaic closing summaries (`Overall, ...`, `Hope this helps!`, `In short, ...`).
  - No hollow openers (`Great question!`, `This is such an important point!`, `As someone who...`) or marketing superlatives (`game-changing`, `seamless`, `leverage`, `revolutionary`).
- **Natural human patterns:**
  - Plain paragraphs only; use contractions (`don't`, `it's`, `you'd`) and natural cadence.
  - Answer or land the point in the first sentence.
  - Reference at least one concrete detail from the actual post or parent comment (a number, constraint, setting, or nuance the author mentioned).
  - Use honest hedging (`in my experience`, `usually`, `the version that bit me`) rather than lecturing.
  - **Vary length and energy across comments** so a session never looks uniform:
    - *Short (~30%):* 1–2 punchy sentences with one sharp observation or relatable detail.
    - *Standard (~50%):* 2–3 conversational sentences answering directly with one practical detail.
    - *Extended (~20%):* 4–5 sentences (still plain paragraphs, no bullets) only when a multi-part technical or craft question genuinely needs it.
  - **100% unique wording every time:** never reuse sentence skeletons across comments.

## Step 5: Six-point compliance gate (two strikes, then skip)

Audit every candidate comment before presenting or posting:

1. **Subreddit rules:** verified against live `/about/rules.json` and pinned/sidebar constraints; no banned content types or AI-prohibition violations.
2. **Karma ladder & promo compliance:** strictly respects the account's live Comment Karma tier (0% promo / zero links / zero brand mentions below 50 Comment Karma).
3. **Specificity & non-duplication:** directly addresses the actual post or parent comment and adds something not already stated by the top replies.
4. **Authenticity (zero AI tells):** zero forbidden formatting shapes, zero corporate/AI filler phrases, varied length/energy.
5. **Community tone match:** fits how regulars in that specific subreddit talk (casual in Q&A, practical in hobby/craft subs, precise in developer subs).
6. **Spam-filter hygiene:** no URLs during warmup, no `"DM me"`, no cross-thread repetition, no burst pacing.

If a draft fails any point, rewrite it **once** against the exact failure. If the rewrite still fails, **skip the thread** — a skipped slot costs nothing, while a removed comment damages CQS.

## Verbatim review translation

When presenting drafts for user review and the conversation language differs from the comment language (for example, Chinese conversation with English Reddit drafts), include for every draft:
- the subreddit, post title, permalink, target mode (`early-rising`, `top-comment`, or `niche-help`), and parent comment excerpt (when replying to a comment),
- the exact target-language comment text,
- a faithful translation in the conversation language so the user can review the exact meaning before approving publication.
