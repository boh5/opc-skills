# Live discovery, thread vibe, and human-native comment voice

Load this reference when selecting subreddits, scanning live threads, checking discussion vibe, choosing a comment mode, drafting replies, or running the deterministic anti-AI linter and six-point compliance gate.

## Step 1: Build an interest profile from the account first

Before scanning broad subreddits, inspect what the signed-in account has actually joined (`/subreddits/mine/subscriber.json?limit=100` or the subscriptions UI) and its recent history:

1. Group joined subreddits into 2–4 genuine interest clusters (for example: engineering/dev, crafts/hobbies, gaming, music/events, everyday Q&A).
2. Prioritize **already-joined subreddits** first so comments extend the account's natural persona and avoid the spam signal of posting exclusively in unjoined communities.
3. Add 2–3 high-velocity, newcomer-friendly general discussion communities only after verifying their live `/about/rules.json` do not prohibit AI-assisted replies or low-karma accounts. Avoid bulk-joining multiple subreddits in the same minute right before posting — join gradually and let the account settle first.
4. Exclude any subreddit marked `banned`, `cooldown`, or `excluded` in the local ledger, or any community whose `/about.json` reports `restrict_commenting: true` or whose rules explicitly prohibit AI-generated/AI-assisted comments.

## Step 2: Scan live threads reliably via `old.reddit.com` HTML

Reddit's `.json` listing endpoints (`/r/<sub>/rising.json`, `/r/<sub>/new.json`) frequently return HTTP `403` even from a logged-in browser session. Use this resilient read order inside a temporary background tab of the signed-in browser:

1. **Account & rule metadata** (same-origin `fetch` on `www.reddit.com` or `old.reddit.com`, falling back to DOM if blocked):
   - `/api/me.json` → live username, `comment_karma`, `link_karma`, `is_suspended`, `has_verified_email`
   - `/subreddits/mine/subscriber.json?limit=100` → joined subreddit roster
   - `/user/<account>/comments.json?limit=15` → recent survival (`body !== "[ Removed by Reddit ]"`), live scores (catch `≤ -1` bleeders), recent subreddits, and rolling link/promotional ratio
   - `/message/inbox.json?limit=10` → moderator/AutoMod notices
   - `/r/<sub>/about.json` and `/r/<sub>/about/rules.json` → `restrict_commenting`, posting/commenting rules, and explicit no-AI/LLM bans
2. **Thread listings and full thread context** (`old.reddit.com` HTML + `DOMParser` or live DOM):
   - Fetch `https://old.reddit.com/r/<sub>/rising/` (for high-traffic subs) or `https://old.reddit.com/r/<sub>/new/` (for smaller niche subs where `rising` is sparse).
   - Parse `#siteTable .thing.link`, skipping `.promoted`, `.stickied`, `.over18`, locked, and archived posts.
   - Open or fetch `https://old.reddit.com<permalink>?sort=top` (and when considering a second-level reply, open the parent comment's permalink to inspect **all direct replies beneath it**) before drafting. Never draft from a title alone, and never repeat an answer already given.

## Step 3: Filter candidates, check thread vibe, and choose a reply mode

### Disqualify red-flag threads and hostile sub-threads immediately

Skip any thread or parent comment that is:
- locked, archived, stickied, NSFW, or older than ~12 hours (unless an active niche help question with no solid answer yet),
- political, culture-war, rage-bait, trolling, medical/legal/crisis advice, or highly polarized debate,
- already hosting **bot/karma-farming accusations** or snarky pile-ons in the replies beneath the target parent comment (dropping a polished factual explainer into a cynical or joking sub-thread is a fast way to get downvoted as "AI / well-actually"),
- tagged `[Serious]` unless offering a strictly factual, earnest answer,
- already touched or skipped by this account in the ledger or live thread,
- from a subreddit that prohibits AI-assisted content or has a minimum karma/age gate above the account's live standing.

### Choose one of two high-leverage reply modes

| Mode | Best target shape | Target ID | Why it works |
| --- | --- | --- | --- |
| **Early rising / fresh help** (`early-rising` or `niche-help`) | `rising` or fresh `new` post, `< 6h` old, `< 20` comments, genuine help question or hobby/practical topic where peer experience is welcomed | Post (`t3_<id>`) | First-hour velocity dominates visibility; helpful hobby/peer answers consistently earn upvotes and rarely attract AI suspicion |
| **Top-comment second-level reply** (`top-comment`) | Fast-rising thread with a welcoming top comment (`score ≥ 50`, `< 10` direct replies, no snark/bot-accusation vibe) where a short, casual, relatable observation fits naturally | Comment (`t1_<id>`) | Rides existing reader flow without getting buried at the bottom of a crowded thread — keep it brief and conversational, never pedantic |

## Step 4: Write like a real participant (2026 anti-AI voice rules)

Redditors now downvote comments on sight when they detect **AI punctuation, symmetrical rhetoric, or know-it-all explainer tone**, even when the facts are right. Enforce these rules strictly:

- **Hard bans (checked mechanically by `scripts/ledger.py check-draft`):**
  - **Zero em-dashes (`—`), en-dashes (`–`), or spaced double-hyphens (` -- `).** In 2026 Reddit, an em-dash is the loudest single visual trigger for AI-suspicion downvotes. Use plain commas, periods, or parentheses instead.
  - **Zero `"not X, it's Y"` / `"wasn't for X, they did Y"` antithesis frames.** That contrast rhythm (`"It wasn't about A, it's really about B"`, `"It's not just X, it's Y"`) is one of the strongest LLM tells. State the point directly instead.
  - **Zero Markdown structure:** no headings (`#`), no bolded label prefixes (`**The problem:**`), no bullet lists, no numbered frameworks, no emojis.
  - **Zero hollow openers or wrap-up closers:** no `Great question!`, `Great point!`, `This is such an important...`, `Hope this helps!`, `Overall,`, `In summary,`, `That said,`, `It's worth noting`.
  - **Zero corporate/LLM vocabulary:** no `game-changing`, `seamless`, `leverage`, `delve`, `testament`, `tapestry`, `foster`, `navigate the`.
  - **Zero pricing/tier talk while `Comment Karma < 50`:** avoid `"$X/mo paid plan"`, `"pro tier"`, or vendor tier pitches even in non-promotional technical answers — site-wide spam filters can mistake them for shilling.
- **Anti-downvote editorial craft:**
  - **Drop the encyclopedia / "well actually" tone:** never barge into a casual thread with a crisp textbook correction starting with `"Actually,"`, `"Technically,"`, or `"Researchers actually..."`. Speak from ordinary experience (`"I ran into this..."`, `"Honestly the easiest fix is..."`, `"Same thing happened to me..."`) or make a brief, low-ego remark.
  - **Avoid rule-of-three symmetry:** skip tidy `"A, B, and C"` triplets and evenly balanced sentence lengths. Real comments are slightly uneven and stop as soon as the main point is out.
  - **Keep it short:** default to **1–3 plain sentences** (usually **80–360 characters**; hard cap ~450 characters during warmup). One or two crisp sentences beat a mini-essay almost every time.
  - **Vary length and energy across comments:**
    - *Short (~40%):* 1–2 casual sentences landing one relatable detail or practical tip.
    - *Standard (~45%):* 2–3 direct sentences answering a concrete question with one lived nuance.
    - *Extended (~15%):* 3–4 sentences (still one plain paragraph, `< 450` chars) only when a multi-part hobby or engineering question genuinely asks several concrete things.
  - **100% unique wording every time:** never reuse sentence skeletons across comments.

## Step 5: Deterministic linter + six-point compliance gate (two strikes, then skip)

1. **Run the deterministic draft linter first:**
   ```bash
   python3 /path/to/reddit-warmup/scripts/ledger.py check-draft --text "<draft>"
   ```
   Fix every reported error (em-dash, antithesis frame, AI phrase, list/emoji, pricing phrase, length) and resolve warnings (such as `"Actually,"` openers or rule-of-three lists) before continuing.
2. **Run the six-point editorial gate:**
   - **Subreddit rules:** verified against live `/about/rules.json`; no banned content types or AI-prohibition violations.
   - **Karma ladder & promo compliance:** strictly respects live Comment Karma tier (0% promo / zero links / zero brand mentions below 50 Comment Karma).
   - **Specificity, vibe fit, & non-duplication:** fits the emotional vibe of the thread/parent replies, references a real detail, and does not repeat an existing top comment.
   - **Authenticity (zero AI tells):** passed `check-draft` with zero errors, reads like a real person talking casually rather than lecturing.
   - **Community tone match:** matches how regulars in that specific subreddit talk.
   - **Spam-filter hygiene:** no URLs during warmup, no `"DM me"`, no cross-thread repetition, no burst pacing.

If a draft fails any check, rewrite it **once** against the exact failure and re-run `check-draft`. If the rewrite still fails, **skip the thread** — a skipped slot costs nothing, while a downvoted or removed comment damages Comment Karma and CQS.

## Verbatim review translation

When presenting drafts for user review and the conversation language differs from the comment language (for example, Chinese conversation with English Reddit drafts), include for every draft:
- the subreddit, post title, permalink, target mode (`early-rising`, `top-comment`, or `niche-help`), and parent comment excerpt (when replying to a comment),
- the exact target-language comment text (after passing `check-draft`),
- a faithful translation in the conversation language so the user can review the exact meaning before approving publication.
