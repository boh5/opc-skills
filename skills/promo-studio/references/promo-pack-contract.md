# Promo Pack Contract (`opc-promo-pack/v1`), Channel Locks, and Schedule Staggering

Load this reference when writing `pack.json`, configuring cross-project shared channel locks, or staggering daily promotion schedules across multiple projects sharing the same social accounts.

---

## 1. Workspace Layout

Keep all mutable state and generated packs inside the caller's workspace (never inside the installed Skill directory, and keep both directories out of Git):

- **Project ledger:** `<workspace>/.promo-studio/<profile>/state.sqlite`
- **Optional shared account-level channel locks:** `<shared-dir>/.promo-channels.json` (passed via `--channel-locks <abs-path>` when multiple projects share the same browser accounts)
- **Dated campaign packs:** `<workspace>/.local/promo-packs/<YYYY-MM-DD>-<topic-slug>/`
  - `pack.json` — canonical `opc-promo-pack/v1` master brief & asset manifest
  - `assets/` — rendered videos, 2:3 pins, comparison stills, thumbnails
  - `qa-frames/` — extracted video storyboard frames inspected during visual QA
  - `dispatches/` — platform-specific linted JSON drafts & publish receipts (`youtube.json`, `x.json`, `reddit.json`, `tiktok.json`, `pinterest.json`)
  - `SUMMARY.md` — concise human-readable run summary rendered by `promo_hub.py render-summary`

---

## 2. Canonical `pack.json` Schema (`opc-promo-pack/v1`)

Run `python3 scripts/promo_hub.py schema` anytime to print the exact JSON template. Required and key fields:

- `schema`: must equal `"opc-promo-pack/v1"`
- `project`: lowercase slug (e.g., `meltdots`, `seatviewpoint`)
- `brand_name`: public brand display name
- `topic_key`: lowercase slug used for cooldown deduplication (e.g., `bts-arirang-singapore-2026`, `photo-to-printable-perler-pattern`)
- `title`: human-readable campaign title
- `content_language`: primary audience language (`en`, `ja`, `ko`, `zh-TW`, `es`, etc.)
- `review_language`: optional operator language (e.g., `zh-CN`; when it differs from `content_language`, platform Skills include verbatim review translations in dry-run/review mode)
- `rationale`: 1–2 sentences explaining why this topic is timely today
- `verified_urls`: map of verified outbound URLs to HTTP status (`{"https://...": 200}`) — every entry must be `200`
- `primary_url`: canonical landing page URL (must exist in `verified_urls` with status `200`)
- `key_facts`: array of 2–6 verified, concrete factual bullets (real numbers, dimensions, palettes, distances, free vs. account reality)
- `disclosures`: object with `independence` (e.g., unaffiliated tool notice) and `limitations` (honest caveats)
- `media`:
  - `assets`: array of produced/planned media entries, each with `{id, role, tier, path?, width?, height?, duration_sec?, qa_passed, qa_frames?, ai_modified?, notes?}`
    - Supported `tier`: `video_9x16`, `video_16x9`, `pin_2x3`, `stills`, `plan_only`, `blocked`
    - Supported `role`: `primary_video`, `long_video`, `pin_vertical`, `comparison_still`, `gallery_slide`, `thumbnail`, `video_cover`, `shotlist_plan`
    - Honesty invariant: `plan_only` and `blocked` MUST have `qa_passed: false` and no `path`; rendered assets MUST have `path` and `qa_passed: true` before any live publish.
  - `shotlist`: required non-empty array of beats when any asset uses `tier: "plan_only"`
- `listening_hints`: optional object guiding platform Skills that also run high-intent listening/replies in the same daily window (e.g., `{x_queries: [...], reddit_queries: [...], target_communities: [...]}`)
- `target_channels`: array of requested platform slugs (`youtube`, `x`, `reddit`, `tiktok`, `pinterest`); each platform Skill only executes if the channel is both in `target_channels` and effectively `enabled`.

---

## 3. Shared Account-Level Channel Locks (`--channel-locks`)

When one solo founder operates multiple projects (e.g., `perler` and `seatviewpoint`) using the **same logged-in Chrome accounts**, pass the same `--channel-locks <abs-path>` file (for example `/abs/path/to/opc/.promo-channels.json`) in every project's commands and schedules.

```json
{
  "version": 1,
  "channels": {
    "reddit": {
      "state": "paused",
      "reason": "Account shadowban appeal pending",
      "until": null,
      "updated_at": "2026-11-30T08:00:00Z"
    }
  }
}
```

Resolution rule for any channel:
- If **either** the shared lock file OR the project's local SQLite ledger sets a channel to `disabled` or active `paused` (`until` is null or `today <= until`), the effective state is blocked (`disabled` > `paused` > `enabled`).
- Pausing a channel in one project with `--scope shared` immediately protects all other projects sharing that account, without affecting healthy channels.
- Later, if a project moves to dedicated brand accounts, simply point that project to its own lock file (or omit `--channel-locks`).

---

## 4. Multi-Project Schedule Staggering

When running direct-publish daily schedules across multiple projects on shared accounts:

1. **Put each project's schedule inside its own project** so each run naturally inherits its workspace, `.agents/product-marketing.md`, MCP tokens, and installed Skills.
2. **Stagger project schedules by at least 3–5 hours** (for example, Project A at `10:00` and Project B at `15:00` local time) so shared accounts never emit back-to-back bursts across projects.
3. **Pass the shared `--channel-locks` file** in both schedule prompts so any single-channel circuit breaker propagates immediately.
4. **Enforce Fail-Closed degradation inside every run:**
   - Check `promo_hub.py channels` first and skip any `paused`/`disabled` channel.
   - If a video fails rendering or visual QA, skip video-only channels (`youtube`, `tiktok`) for that run while still allowing QA-passed still-image channels (`x`, `pinterest`, `reddit`) to proceed if eligible.
   - If a browser session is signed out, missing a channel, or gated by CAPTCHA/2FA, pause ONLY that channel locally/shared and continue healthy channels.

---

## 5. `promo_hub.py` CLI Quick Reference

Global flags (`--workspace`, `--profile`, `--channel-locks`) may appear before or after any subcommand:

| Subcommand | Required / Key Flags | Purpose |
| --- | --- | --- |
| `init` | `--workspace <dir> --project <slug> --origin <https://...> [--profile <slug>]` | Create per-project SQLite ledger once |
| `channels` | `[--workspace <dir>] [--channel-locks <json>]` | Show resolved `enabled` / `paused` / `disabled` state for all 5 channels |
| `channel-set <ch>` | `--state enabled\|paused\|disabled --scope local\|shared\|both [--reason <txt>] [--until YYYY-MM-DD]` | Toggle one channel locally, across shared accounts, or both |
| `status` | `--workspace <dir> [--days 30]` | Inspect recent dispatches and channel switches |
| `check-candidate` | `--workspace <dir> --topic-key <slug> [--url <url>] [--channel <ch>] [--cooldown-days 14]` | Check 14-day publish cooldown (`send-pending`/`published`/`verified-public`) & channel lock |
| `verify-urls` | `<url1> [<url2> ...]` | Verify live HTTP `200` without soft-404 `<title>` or `/login` redirects |
| `probe-media` | `--file <path> [--extract-frames <qa-dir> --count 6]` | Probe PNG/JPEG/MP4 specs and extract QA frames |
| `validate-pack` | `--file <pack.json> [--strict-media]` | Validate `opc-promo-pack/v1` (`--strict-media` requires files on disk and `>= 1` `qa_passed: true` asset) |
| `record-dispatch` | `--workspace <dir> --dispatch-key <k> --topic-key <t> --channel <ch> --status <s> [--format <f> --canonical-url <u>] [--pack-dir <dir>] [--post-url <u>] [--verified-logged-out 0\|1]` | Record or advance dispatch state (`--format`/`--canonical-url` optional for `skipped`) |
| `render-summary` | `--file <pack.json> [--workspace <dir>] [--channel-locks <json>] [--out <SUMMARY.md>]` | Render concise campaign summary from `pack.json` + SQLite ledger |
| `schema` | *(none)* | Print canonical `opc-promo-pack/v1` template JSON |

Platform linters (`check_youtube.py`, `check_x.py`, `check_tiktok.py`, `check_pinterest.py`) accept `--file <dispatch.json>` and optional `--for-publish` (which enforces rendered `media_path(s)` and `media_qa_passed: true`; use `"synthetic": true` only in fixture tests with placeholder URLs).
