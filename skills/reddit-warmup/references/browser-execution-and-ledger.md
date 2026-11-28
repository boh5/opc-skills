# Browser execution, local ledger, survival audit, and scheduling

Load this reference when initializing or updating the local warmup ledger, submitting authorized comments in a signed-in browser, running the post-publish survival audit, or configuring a recurring schedule.

## Local ledger (`scripts/ledger.py`)

Run the bundled Python 3 helper from this Skill's installed path against one fixed, caller-chosen absolute workspace directory. Keep runtime state under `<workspace>/.reddit-warmup/<profile>/state.sqlite` and ensure `.reddit-warmup/` is excluded from Git and distribution.

```bash
python3 /path/to/reddit-warmup/scripts/ledger.py --workspace /abs/path/to/workspace --profile default COMMAND
```

### Key commands

- `init --account <username>`: initialize `<workspace>/.reddit-warmup/<profile>/state.sqlite` and bind it to one Reddit username (rejects account mismatches and symlinks).
- `status`: report bound account, active circuit breaker state, latest karma snapshot, rolling promotional and non-promotional shares (`recent_promo_share`, `recent_non_promo_share`), today's posted count (by `posted_at`), active cooldown/banned subreddits, recent removal/ban incidents, unresolved `send-pending` actions, and `posted` items awaiting survival audit.
- `pause --reason <text> [--until YYYY-MM-DD]` and `resume --reason <text>`: persist and clear an account-wide circuit breaker across scheduled runs (blocks new `send-pending` reservations until cleared or until the exclusive UTC `--until` date arrives).
- `snapshot --comment-karma <N> --link-karma <N> [--cqs <label>] [--notes <text>]`: record a dated karma/health reading (supports negative Comment Karma).
- `sub-set <subreddit> --status <eligible|cooldown|banned|excluded> [--joined 0|1] [--until YYYY-MM-DD] [--notes <text>]`: record live subreddit membership, bans, rule notes (`--notes ""` clears notes), or exclusive UTC cooldown end dates (the subreddit becomes eligible on the `--until` UTC date).
- `check-target <thread_id> [--subreddit <sub>]`: confirm whether a thread was already engaged or previously skipped, whether the circuit breaker is active, and whether its subreddit is eligible and under the 1-comment-per-UTC-day cap.
- `record-action --action-key <key> --thread-id <t3_id> --subreddit <sub> --mode <early-rising|top-comment|niche-help> --status <status> [--parent-id <t1_id>] [--url <permalink>] [--comment-id <t1_id>] [--promotional 0|1] [--evidence <text>]`:
  - Allowed transitions: `drafted` -> `drafted|skipped|send-pending`; `send-pending` -> `posted|removed|banned-incident`; `posted` -> `verified-alive|removed|banned-incident`; `verified-alive` -> `removed|banned-incident` (so late moderator removals stay auditable); `removed` and `banned-incident` are terminal.
  - Enforces immutable `(thread_id, subreddit, mode)` on updates, duplicate-thread checks, daily per-subreddit caps, circuit-breaker blocking, and blocking `--promotional 1` when the latest snapshot has `comment_karma < 50`.
  - Keep comment bodies, private messages, screenshots, and credentials out of the SQLite ledger.
- `resolve --action-key <key> --status <drafted|skipped> --evidence <text>`: clear an interrupted `send-pending` entry only after verifying in Reddit that the comment was not created.

## Signed-in browser execution guardrails

- **Use background tabs and clean up:** work inside your own background browser tab in the user's signed-in browser profile (never hijack existing user/agent tabs, never steal OS foreground focus, and close every temporary tab you opened before finishing).
- **Verify identity first:** confirm the visible signed-in username via `/api/me.json` or the Reddit UI matches the ledger's bound account. If signed out or facing login/2FA/CAPTCHA, hand off to the user and stop without bypassing anything.
- **Reconcile pending sends before new writes:** if `ledger.py status` shows any `send-pending` action from an interrupted run, inspect `/user/<account>/comments/` first and mark it `posted` or `resolve` it before drafting or submitting anything new.
- **Submit via the real Reddit UI (prefer `old.reddit.com`):**
  1. Reserve `send-pending` in the ledger first.
  2. Open the target thread on `old.reddit.com` (for a `top-comment` reply, open the parent comment's permalink or click its exact `reply` control; confirm the target author and text before typing).
  3. Enter the exact reviewed comment text, submit once, and wait for the rendered new comment (and its `t1_<id>` / permalink) to appear.
  4. If the click times out or the page reloads ambiguously, **never click submit again** until you check `/user/<account>/comments/` to confirm whether the comment was already created.
  5. Immediately record `posted` with the verified comment permalink and `comment-id` in the ledger.

## Pacing and session caps

| Constraint | Warmup (`Comment Karma < 150`) | Established (`Comment Karma ≥ 150`) |
| --- | --- | --- |
| Comments per run | `1–2` (hard max `3`) | `1–2` (hard max `3`) |
| Daily total warmup comments | `2–4` | `2–4` (plus separate rule-compliant promo pacing if authorized) |
| Max per subreddit per UTC day | `1` | `1` |
| Minimum spacing between writes in a run | Spread across separate runs when possible, or pause naturally (`≥ 2–5 min`) between comments in different subs — never fire comments seconds apart | Same |
| External links per warmup comment | `0` | `0` in warmup slots; promo links follow the Karma ladder and `≥ 4–6h` domain spacing |

## Mandatory 5-minute survival audit and circuit breaker

Reddit's site-wide spam filter frequently removes comments **2–5 minutes after submission** by silently replacing `body` with `"[ Removed by Reddit ]"` while leaving `removed_by_category` as `null`.

1. Wait ~5 minutes after the comment posts (or audit comments from the prior run at the start of the next scheduled run when a short synchronous wait is impractical — report clearly whether the 5-minute check completed in-run or is queued for the next check).
2. Re-fetch `/user/<account>/comments.json?limit=15` or open the comment permalink in the signed-in tab and inspect **both** `removed_by_category` and the actual `body` string:
   - `body` matches the submitted text and is not `"[ Removed by Reddit ]"` / `"[removed]"` → mark `verified-alive` in the ledger.
   - `body` is `"[ Removed by Reddit ]"` or `"[removed]"`, or a removal banner appears → mark `removed` with the observed text, set a `7-day` subreddit cooldown (`sub-set <sub> --status cooldown --until ...`), activate the account circuit breaker (`ledger.py pause --reason ...`) for site-wide `[ Removed by Reddit ]` removals, and **abort any remaining writes in this run** (even when discovered during a next-run startup audit; never re-post the comment).
3. Periodically (for example, once a week or after any anomaly) open `https://www.reddit.com/user/<account>/` or a recent permalink in an independent logged-out view to rule out silent shadowbanning; close that tab afterward. If blocked by a network-security screen, do not bypass it — record logged-out visibility as `unverified`.

## Recurring schedule hygiene

When a user configures a recurring schedule using this Skill:

- **Fix workspace, profile, and account:** pass the exact absolute `--workspace`, `--profile`, and expected Reddit username in the schedule prompt so manual and scheduled runs share one ledger.
- **State write authorization explicitly:** default unattended schedules to **discover + draft for review** unless the user explicitly authorizes unattended posting in the schedule prompt and acknowledges Reddit's platform rules (including [Reddit Rules](https://redditinc.com/policies/reddit-rules), [Rule 8](https://support.reddithelp.com/hc/en-us/articles/360043512931-Don-t-break-the-site), and the [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy)) plus each target subreddit's rules. A local skill file or browser session does not override platform or subreddit rules.
- **Keep each scheduled run bounded:** 1–2 comments max per run, spaced across 1–2 daily windows (for example, morning and evening local time aligned with active community hours) rather than one bursty batch.
- **Compact reporting:** report account karma delta, prior-run survival audit results, any moderation/circuit-breaker alerts, and the concise list of drafted or verified comments with permalinks.
