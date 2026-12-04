---
name: ship-flow
description: >-
  End-to-end engineering delivery workflow from approved plan to verified
  handover: optional isolated worktree/branch setup for parallel-safe work,
  root-cause implementation with required build/test/data steps and
  self-authored project-skill synchronization (never editing third-party
  installed skills), independent fresh-subagent code review and fix loop,
  real-browser desktop and mobile UI/UX QA and fix loop for visual changes, and
  final handover via either local preview (default) or PR-based release with
  live production verification. Use when the user approves a plan or asks to
  implement, review, QA, preview, or ship a change end-to-end (e.g. "用
  ship-flow 做", "改吧，独立 review + 真实 QA + 发版", "在独立 worktree
  做完给我看"). Do not use for read-only research or proposals before approval
  (use deep-proposal), UX-only design audits (use product-ux-design), or
  marketing, backlink, or social promotion.
metadata:
  version: "0.1.0"
---

# Ship Flow

Execute a complete, verification-driven engineering delivery loop from approved plan to verified handover.

## 0. Determine delivery mode and isolation

Resolve two settings before touching files:

- **Ending mode:**
  - `release`: Only when the user explicitly authorizes shipping, merging, or deploying (e.g., "发版", "上线", "走 PR 合并"). Never deploy or merge to production without explicit authorization.
  - `preview` (default): When the user asks to implement and preview locally ("改吧", "做完给我看", or ending unspecified).
- **Worktree / branch isolation:**
  - Inspect current git branch, worktree status, and dirty state first (using the host's worktree tools when available, otherwise `git status` and `git worktree list`).
  - If already working inside a dedicated worktree or feature branch for this task, stay there.
  - Otherwise, for non-trivial changes, PR-bound work, or repositories with parallel active flows, isolate on a dedicated branch/worktree (via the host's worktree handoff/isolation feature or `git worktree`) instead of polluting the main checkout. Skip isolation only when the user explicitly asks to edit in place.

## 1. Root-cause implementation, data, and own-skill sync

1. **Fix structurally:** Solve the root cause at the architecture level. Do not leave symptom patches, dead fallbacks, backward-compatibility shims, tombstone tests, or over-engineered/overfitted abstractions.
2. **Run local checks:** Execute the repo's build, typecheck, lint, and targeted tests covering the modified scope.
3. **Complete required data steps:** Run any schema migration, seed, content/index generation, or pipeline step required for the feature to work end-to-end (disclose concrete credential or permission blockers rather than silently skipping).
4. **Sync self-authored project skills:** Check whether code, CLI, or data-contract changes invalidate any **self-authored** project skill or runbook in the repository, and update it in the same change. **Never edit third-party installed skills** (such edits are overwritten on upgrade).

## 2. Independent subagent review -> fix loop

Do not self-certify a non-trivial diff.

1. Launch a fresh, independent subagent (no inherited implementation bias) with the git diff and task goal. Ask it to audit:
   - Correctness, edge cases, regressions, and architectural simplicity.
   - Dead code, unused fallbacks, compatibility shells, or over-engineering.
   - Missing data steps or drift in self-authored project skills.
2. Fix every valid finding directly (do not spawn a new subagent just for small edits).
3. Re-run relevant build/test checks. If fixes were substantial, run one follow-up independent review pass until no blocking findings remain.
4. If subagent delegation is unavailable in the host environment, disclose that honestly instead of claiming an independent review ran.

## 3. Real-browser UI/UX QA -> fix loop

Run whenever the change touches UI, pages, styling, routing, SEO markup, or user-visible flows (skip only for pure backend, CLI, or doc changes with no rendered surface).

1. Start or locate the local dev/preview server and open the affected routes in a **real browser** (using the host's integrated preview browser or browser automation tools).
2. Verify both **Desktop** and **Mobile** viewports:
   - Visual hierarchy, spacing, alignment, overflow/clipping, and light/dark contrast.
   - Real interactive paths (navigation, forms, filters, buttons, empty/loading/error states).
   - Browser console errors, uncaught runtime exceptions, and failed network requests.
3. Fix every UI/UX defect discovered and re-verify the fixed views in the browser.
4. Close temporary browser tabs opened solely for QA before finishing (keep the local server running in `preview` mode for user inspection).
5. Never claim visual or browser QA passed if no real browser inspection occurred; report any browser blocker explicitly.

## 4. Final delivery and concise handover

- **If `preview` mode:**
  - Confirm the local preview server is up and the target URL responds cleanly.
  - Report concisely: exact local URL(s) to review, 1-2-3 summary of what changed, and key issues caught and fixed during review/QA.
- **If `release` mode:**
  - Prefer a clean PR workflow so parallel worktrees do not collide, and link/report the PR URL. Follow any repo-specific release skill or runbook if present.
  - After deployment completes, run **live production verification** on the real public URL(s) (HTTP status, rendered content, core interaction/data behavior, zero regressions). Separate verified live checks from anything still propagating or blocked.
  - Report concisely: PR/release status, live URL(s), production verification results, and any follow-up action needed.
