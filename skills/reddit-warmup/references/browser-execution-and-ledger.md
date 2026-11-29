# Browser execution, local ledger, survival audit, and scheduling

Load this reference when initializing or updating the local warmup ledger, running the deterministic `check-draft` linter, submitting authorized comments in a signed-in browser, cleaning up negative-score or removed comments, running the post-publish survival audit, or configuring a recurring schedule.

## Local ledger (`scripts/ledger.py`)

Run the bundled Python 3 helper from this Skill's installed path against one fixed, caller-chosen absolute workspace directory. Keep runtime state under `<workspace>/.reddit-warmup/<profile>/state.sqlite` and ensure `.reddit-warmup/` is excluded from Git and distribution.

```bash
python3 /path/to/reddit-warmup/scripts/ledger.py --workspace /abs/path/to/workspace --profile default COMMAND
```

### Key commands

- `check-draft [--text "<draft>" | stdin] [--max-chars 480] [--allow-links 0|1] [--allow-pricing 0|1]`: deterministic anti-AI-tell linter (`--workspace` optional; never stores draft text). Exits `0` when clean (`ok: true`) and `1` when any hard tell triggers (`em-dash`/`en-dash`, `"not X, it's Y"` antithesis frames, Markdown headings/bold labels/lists, emojis, disallowed URLs, DM bait, LLM buzzwords/openers/closers, pricing/plan talk during low-karma warmup, or excessive length). Also surfaces soft warnings (`Actually/Technically` know-it-all openers, rule-of-three parallel lists, stiff transitions).
- `init --account <username>`: initialize `<workspace>/.reddit-warmup/<profile>/state.sqlite` and bind it to one Reddit username (rejects account mismatches and symlinks).
- `status`: report bound account, active circuit breaker state, latest karma snapshot, rolling promotional and non-promotional shares (`recent_promo_share`, `recent_non_promo_share`), today's posted count (by `posted_at`), active cooldown/banned subreddits, recent removal/ban incidents, unresolved `send-pending` actions, and `posted` items awaiting survival audit.
- `pause --reason <text> [--until YYYY-MM-DD]` and `resume --reason <text>`: persist and clear an account-wide circuit breaker across scheduled runs (blocks new `send-pending` reservations until cleared or until the exclusive UTC `--until` date arrives).
- `snapshot --comment-karma <N> --link-karma <N> [--cqs <label>] [--notes <text>]`: record a dated karma/health reading (supports negative Comment Karma).
- `sub-set <subreddit> --status <eligible|cooldown|banned|excluded> [--joined 0|1] [--until YYYY-MM-DD] [--notes <text>]`: record live subreddit membership, bans, rule notes (`--notes ""` clears notes), or exclusive UTC cooldown end dates (the subreddit becomes eligible on the `--until` UTC date).
- `check-target <thread_id> [--subreddit <sub>]`: confirm whether a thread was already engaged or previously skipped, whether the circuit breaker is active, and whether its subreddit is eligible and under the 1-comment-per-UTC-day cap.
- `record-action --action-key <key> --thread-id <t3_id> --subreddit <sub> --mode <early-rising|top-comment|niche-help> --status <status> [--parent-id <t1_id>] [--url <permalink>] [--comment-id <t1_id>] [--promotional 0|1] [--evidence <text>]`:
  - Allowed transitions: `drafted` -> `drafted|skipped|send-pending`; `send-pending` -> `posted|removed|banned-incident`; `posted` -> `verified-alive|deleted-cleanup|removed|banned-incident`; `verified-alive` -> `deleted-cleanup|removed|banned-incident` (so late moderator removals and negative-score cleanups stay auditable); `deleted-cleanup`, `removed`, and `banned-incident` are terminal.
  - Enforces immutable `(thread_id, subreddit, mode)` on updates, duplicate-thread checks, daily per-subreddit caps, circuit-breaker blocking, and blocking `--promotional 1` when the latest snapshot has `comment_karma < 50`.
  - Keep comment bodies, private messages, screenshots, and credentials out of the SQLite ledger.
- `resolve --action-key <key> --status <drafted|skipped> --evidence <text>`: clear an interrupted `send-pending` entry only after verifying in Reddit that the comment was not created.

## Signed-in browser execution guardrails

- **Use background tabs and clean up:** work inside your own background browser tab in the user's signed-in browser profile (never hijack existing user/agent tabs, never steal OS foreground focus, and close every temporary tab you opened before finishing).
- **Verify identity first:** confirm the visible signed-in username via `/api/me.json` or the Reddit UI matches the ledger's bound account. If signed out or facing login/2FA/CAPTCHA, hand off to the user and stop without bypassing anything.
- **Reconcile pending sends and run profile cleanup before new writes:**
  1. If `ledger.py status` shows any `send-pending` action from an interrupted run, inspect `/user/<account>/comments/` first and mark it `posted` or `resolve` it before drafting or submitting anything new.
  2. When operating under an authorized warmup maintenance scope, inspect recent own comments on `/user/<account>/comments.json`:
     - Delete dead `[ Removed by Reddit ]` stubs via the UI so the public profile stays clean (preserve the `removed` incident in the ledger and never repost).
     - Delete own warmup comments whose live score dropped to **`≤ -1`** (or `≤ -2` on established `500+` accounts) to stop further Comment Karma bleed, mark them `deleted-cleanup` in the ledger with the observed score, and note what triggered the downvote (e.g., mismatched vibe or explainer tone) so later runs avoid repeating it.
- **Submit via the real Reddit UI (prefer `old.reddit.com`):**
  1. Run `ledger.py check-draft` on the final text and confirm `ok: true` with zero errors.
  2. Reserve `send-pending` in the ledger first.
  3. Open the target thread on `old.reddit.com` (for a `top-comment` reply, open the parent comment's permalink and click its exact `reply` control; confirm the target author and text before typing).
  4. Enter the exact reviewed comment text, submit once, and wait for the rendered new comment (and its `t1_<id>` / permalink) to appear.
  5. If the click times out or the page reloads ambiguously, **never click submit again** until you check `/user/<account>/comments/` to confirm whether the comment was already created.
  6. Immediately record `posted` with the verified comment permalink and `comment-id` in the ledger.

## Adaptive Karma-tiered pacing and session caps

| Constraint | Cold Start (`Comment Karma < 50`) | Established Warmup (`Comment Karma 50–149`) | Mature (`Comment Karma ≥ 150`) |
| --- | --- | --- | --- |
| Comments per run | **`1`** (spread across separate windows) | `1–2` | `1–2` |
| Daily total warmup comments | **`2–3`** (spaced hours apart) | `3–6` | `3–6` (plus separate rule-compliant promo pacing if authorized) |
| Max per subreddit per UTC day | `1` | `1` | `1` |
| Minimum spacing between writes | **Several hours** across separate runs (avoid multi-comment sessions) | `≥ 3–5 min` between comments in distinct subs within a run | `≥ 3–5 min` between comments in distinct subs |
| External links & pricing/tier talk | `0` links, `0` pricing/plan phrases | `0` raw links | `0` in warmup slots; promo links follow the Karma ladder and `≥ 4–6h` domain spacing |

## Mandatory 5-minute survival audit and circuit breaker

Reddit's site-wide spam filter frequently removes comments **2–5 minutes after submission** by silently replacing `body` with `"[ Removed by Reddit ]"` while leaving `removed_by_category` as `null`.

1. Wait ~5 minutes after the comment posts (or audit comments from the prior run at the start of the next scheduled run when a short synchronous wait is impractical — report clearly whether the 5-minute check completed in-run or is queued for the next check).
2. Re-fetch `/user/<account>/comments.json?limit=15` or open the comment permalink in the signed-in tab and inspect **both** `removed_by_category` and the actual `body` string:
   - `body` matches the submitted text and is not `"[ Removed by Reddit ]"` / `"[removed]"` → mark `verified-alive` in the ledger.
   - `body` is `"[ Removed by Reddit ]"` or `"[removed]"`, or a removal banner appears → mark `removed` with the observed text, set a `7-day` subreddit cooldown (`sub-set <sub> --status cooldown --until ...`), activate the account circuit breaker (`ledger.py pause --reason ... --until <YYYY-MM-DD+1d>` or indefinite) for site-wide `[ Removed by Reddit ]` removals, and **abort any remaining writes in this run** (even when discovered during a next-run startup audit; never re-post the comment).
3. **Signed-in shadowban hard probe (after any site-wide removal anomaly or before resuming from a pause):**
   - Inspect `/user/<account>/submitted.json?limit=15` for retroactive bulk `removed_by_category: "reddit"` flips across unrelated historical posts, and open `https://www.reddit.com/appeal` in a temporary background tab to inspect its accessibility snapshot (an active spam/shadowban appeal form confirms account restriction even while `/api/me.json` shows `is_suspended: false`).
   - If shadowbanned: run `ledger.py pause --reason "..."` without `--until` (indefinite halt), disable active posting schedules, stop all writes (including profile deletions), prepare an honest appeal **strictly `≤ 250` characters**, and hand off submission to the human. When prefilling `https://www.reddit.com/appeal`, locate the visible editable appeal textbox via accessibility `snapshot()` + `ref(...)` rather than `textarea >> nth=0` (which hits the hidden Google reCAPTCHA textarea), and **never click Submit or bypass reCAPTCHA**.
4. Periodically (for example, once a week or after any anomaly) open `https://www.reddit.com/user/<account>/` or a recent permalink in an independent logged-out view to cross-check public visibility; close that tab afterward. If blocked by a network-security screen, do not bypass it — record logged-out visibility as `unverified` and rely on the signed-in `/appeal` + `submitted.json` hard probes.

## Recurring schedule hygiene

When a user configures a recurring schedule using this Skill:

- **Fix workspace, profile, and account:** pass the exact absolute `--workspace`, `--profile`, and expected Reddit username in the schedule prompt so manual and scheduled runs share one ledger.
- **State write authorization explicitly:** default unattended schedules to **discover + draft for review** unless the user explicitly authorizes unattended posting and profile cleanup in the schedule prompt and acknowledges Reddit's platform rules (including [Reddit Rules](https://redditinc.com/policies/reddit-rules), [Rule 8](https://support.reddithelp.com/hc/en-us/articles/360043512931-Don-t-break-the-site), and the [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy)) plus each target subreddit's rules. A local skill file or browser session does not override platform or subreddit rules.
- **Spread windows across the day:** prefer 2–3 well-spaced daily windows (for example morning, afternoon, evening local time) posting **1 comment per window** during `< 50` Comment Karma rather than bursting multiple comments back-to-back in a single run, and avoid bulk-joining several new subreddits right before posting.
- **Read-only recovery monitoring during shadowban:** if an account is shadowbanned, disable all warmup posting schedules and optionally configure a strictly read-only recovery monitor (checking `https://www.reddit.com/appeal`, `/user/<account>/submitted.json`, `/message/inbox.json`, `/message/messages.json`, and `/api/me.json`, recording a snapshot in the ledger, and alerting the user when lifted without auto-resuming writes).
- **Compact reporting:** report account karma delta, prior-run survival audit and any negative-score/stub cleanup performed, any moderation/circuit-breaker alerts, and the concise list of drafted or verified comments with permalinks.
