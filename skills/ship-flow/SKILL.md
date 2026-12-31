---
name: ship-flow
description: >-
  End-to-end engineering delivery from approved plan to verified handover: optional worktree isolation, root-cause implementation with required data/tests and self-authored skill sync, independent subagent review/fix loop, real-browser desktop+mobile UI/UX QA, and local preview or PR release with live verification (e.g. "用 ship-flow 做", "独立 review + 真实 QA + 发版"). Not for pre-approval proposals (deep-proposal) or marketing.
metadata:
  version: "0.1.3"
---

# Ship Flow

Execute a complete, verification-driven engineering delivery loop from approved plan to verified handover.

## 0. Determine delivery mode and isolation

Resolve two settings before touching files:

- **Ending mode:**
  - `release`: Only when the user explicitly authorizes shipping, merging, or deploying (e.g., "发版", "上线", "走 PR 合并"). Never deploy or merge to production without explicit authorization.
  - `preview` (default): When the user asks to implement and preview locally ("改吧", "做完给我看", or ending unspecified).
- **Fresh remote sync & worktree / branch isolation:**
  - Always sync remote refs first (`git fetch origin`, non-mutating on working tree) and inspect current git branch, lag vs. `origin/<default-branch>`, worktree status, and dirty state before reading code or branching. Never base new work on a stale local `HEAD` that lags behind `origin/<default-branch>`.
  - If already working inside a dedicated worktree or feature branch for this task, stay there (and rebase/merge fresh `origin/<default-branch>` if stale and clean, or flag conflicts before continuing).
  - Otherwise, for non-trivial changes, PR-bound work, or repositories with parallel active flows, isolate on a dedicated branch/worktree created directly from fresh `origin/<default-branch>` (via the host's worktree handoff/isolation feature with `startFromOrigin: true` or `git worktree add -b <branch> origin/<default-branch>`) instead of polluting the main checkout. Skip isolation only when the user explicitly asks to edit in place on a clean, fast-forwarded default branch (`git pull --ff-only`).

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
   - **Animations, `<canvas>`, or drag/touch widgets (only when present):** prefer CSS/Web Animations over main-thread `rAF` loops for routine DOM motion; scale `<canvas>` by `devicePixelRatio` (re-syncing on zoom/DPR change) and redraw immediately after resize to avoid blur or blank flashes; pause offscreen animations (`IntersectionObserver`) and respect `prefers-reduced-motion`; prevent interaction-triggered layout shifts and mobile gesture traps (`touch-action: manipulation` on tap controls, unblocked page scroll, `setPointerCapture` during drags).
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
