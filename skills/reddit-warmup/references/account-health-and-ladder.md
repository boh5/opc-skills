# Account health, Karma ladder, and CQS discipline

Load this reference when diagnosing a Reddit account's standing, choosing a warmup phase, setting promotional boundaries, or responding to removals, bans, or suspensions.

## Why Comment Karma and CQS matter more than Post Karma

Reddit combines visible karma/age gates (often enforced by subreddit AutoModerator rules) with a hidden account-level trust signal called **Contributor Quality Score (CQS)** ranging from *Lowest* to *Highest*:

- **Comment Karma is the primary participation gate:** many active subreddits filter comments or posts based on Comment Karma and account age even when Post Karma is non-zero.
- **Dormant accounts act like high-risk accounts:** an older account with long inactivity followed by sudden outbound links, rapid bulk-joining right before commenting, or pricing/paid-plan talk closely resembles a purchased spam account. Sustained, varied, low-frequency non-promotional commenting is required to re-establish trust.
- **Removals and downvotes compound negatively:** repeated AutoModerator or Reddit site-wide filter removals (`[ Removed by Reddit ]`) push CQS downward, and unanswered pile-on downvotes (`score ≤ -1`) drain low Comment Karma directly. Delete dead `[ Removed by Reddit ]` stubs and negative-score warmup comments cleanly during authorized maintenance instead of leaving them to bleed karma (never delete-and-repost).
- **Technical stability matters:** verified email, a consistent residential/normal browser session, and avoiding sudden proxy/VPN hopping or multi-account overlap help protect baseline trust. Never link commercial landing pages in the profile bio while Comment Karma is still low.

## Approximate subreddit gate bands (planning estimates only)

Actual thresholds are private AutoModerator configs and change without notice; confirm by observed survival rather than assuming a gate is cleared:

| Subreddit size | Typical Comment Karma band | Typical account age |
| --- | --- | --- |
| Under 50K | Often none or low (`0–50`) | Often none |
| 50K – 500K | `50 – 200` | `7 – 30 days` |
| 500K – 5M | `200 – 500` | `14 – 30 days` |
| 5M+ | `500+` (or lenient on general Q&A subs) | `30+ days` |

## Karma-tiered promotional-ratio ladder

Earned Comment Karma governs what activity is safe. Never exceed the current tier because a thread looks tempting:

| Live Comment Karma | Max promotional / brand-adjacent share | Allowed link policy | Primary goal |
| --- | --- | --- | --- |
| `0 – 49` | **0% (strict warmup only)** | Zero links, zero product/brand mentions | Build clean, diverse human comment history and clear baseline CQS |
| `50 – 149` | **Up to 10%** (only when explicitly requested by user) | Zero raw external URLs; unlinked factual help only where sub rules allow | Cross `150–200` Comment Karma while keeping 90%+ pure community activity |
| `150 – 499` | **Up to 20%** | Rare, spaced (≥ 4–6 hours apart, max 1/day), strictly rule-compliant links with plain disclosure | Sustain trust (`≥ 80%` non-promotional) while participating in target topics |
| `500+` | **Up to 20% recommended** (hard ceiling well below 50%) | Rule-compliant, context-specific links only when they directly answer the thread | Long-term credible presence; keep non-promotional commenting permanent |

Note: Treat the ladder as an ongoing mix, not a temporary countdown. Dropping non-promotional participation once karma grows causes the profile to drift back into a commercial footprint.

## Hard anti-ban red lines

- **No karma-farming communities:** never participate in `r/FreeKarma4U` or upvote-exchange subs; many mainstream subreddits auto-ban any account with history there.
- **No `"DM me / PM me for the link"` bait:** widely matched by AutoModerator rules and downvoted/reported as spam or scam behavior.
- **No multi-account coordination or vote manipulation:** never use a second account to upvote, endorse, or evade bans; Reddit links accounts and can blacklist both accounts and associated domains.
- **No cold top-level posts during low-karma warmup:** comments carry much lower filter risk and directly raise Comment Karma.

## Moderation signal classification and response

Scan `/message/inbox.json` (or the inbox DOM) and recent comment survival before every active session, and classify each signal accurately:

| Signal | What it looks like | Required response |
| --- | --- | --- |
| **`banned`** | Explicit subreddit ban notice (temporary with end date, or permanent) | Mark subreddit `banned` in ledger immediately. Stop all activity there. Never post to "test" it or evade with another account. |
| **`removed` (subreddit / AutoMod)** | Comment deleted by moderator or AutoMod removal message | Do **not** assume a ban, and do **not** delete-and-repost in the same thread. Log the broken rule, set a `7-day` subreddit cooldown in the ledger, and stop the current run if it happened during this session. |
| **`removed` (site-wide Reddit filter)** | Comment `body` silently replaced with `"[ Removed by Reddit ]"` (often with `removed_by_category: null`) | **Immediate circuit breaker:** stop all remaining writes in this run (including when discovered during the startup audit of a subsequent scheduled run), record the incident as `removed`, activate `ledger.py pause`, pause link/brand activity completely, and review recent burst/link ratio before calling `resume`. |
| **`rule-note`** | Moderator comment or automated reminder without removal | Record rule constraint in the ledger for that subreddit and continue cautiously. |
| **`shadowbanned`** | `/api/me.json` still shows `is_suspended: false`, but `/user/<account>/submitted.json` shows historical unrelated posts retroactively flipped to `removed_by_category: "reddit"` and/or `https://www.reddit.com/appeal` opens an active spam/shadowban appeal form | **Immediate indefinite halt:** run `ledger.py pause --reason ...` (no `--until`), disable all posting schedules, perform zero writes (do not post, vote, join, or edit/delete), draft an appeal **strictly `≤ 250` characters**, hand off the reCAPTCHA-gated `/appeal` submission to the user, and allow only read-only recovery checks until confirmed lifted. |
| **`suspended`** | Account `is_suspended: true` or site-wide suspension banner | Halt **all** automation and posting immediately via `ledger.py pause` until recovery plus a cool-off window; never evade. |

## Signed-in shadowban hard probes and independent visibility checks

Do **not** treat `/api/me.json` `is_suspended: false` (or normal karma display) as proof that an account is not shadowbanned — site-wide shadowbans leave `is_suspended: false` while hiding the account's history across Reddit.

### 1. Signed-in shadowban hard probes (preferred whenever any site-wide removal occurs)

1. **`https://www.reddit.com/appeal` form state (via accessibility snapshot):**
   - Healthy account → page states the account is neither suspended nor restricted and cannot submit an appeal.
   - Shadowbanned / spam-filtered account → page renders an active appeal form for spam, fake activity, or ban evasion (`250`-character maximum text box + embedded Google reCAPTCHA Enterprise). **Never click Submit or bypass reCAPTCHA**; draft an honest appeal strictly `≤ 250` characters (and prefill the visible form textbox only if asked), then hand off submission to the user.
2. **Retroactive bulk post removal check (`/user/<account>/submitted.json?limit=15`):**
   - Multiple unrelated older posts (including aged, previously upvoted posts across distinct subreddits) newly showing `removed_by_category: "reddit"` is a decisive site-wide shadowban signature.

### 2. Independent logged-out visibility check

Periodically check `https://www.reddit.com/user/<account>/` or a recent comment permalink in a separate logged-out / incognito view (without bypassing any CAPTCHA or network-security wall):

- Profile loads and recent comments appear → public visibility verified.
- Profile shows "User not found" / 404 while logged-in view works → confirms shadowban; halt all activity, disable schedules, and direct the user to `https://www.reddit.com/appeal` (with a `≤ 250`-character draft).
- Anonymous request hits a Reddit network-security block or challenge → stop without bypassing it and report logged-out visibility as `unverified` (rely on the signed-in `/appeal` + `submitted.json` hard probes instead of guessing).
