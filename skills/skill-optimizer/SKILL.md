---
name: skill-optimizer
description: >-
  Audit, deduplicate, slim, and refactor Agent Skills and repository guidance
  docs (AGENTS.md, CLAUDE.md, DESIGN.md, etc.) using deterministic inventory,
  overlap, link, lockfile, and bloat checks (scripts/audit_skills.py) plus
  progressive disclosure (thin SKILL.md + on-demand references/ + scripts/)
  without losing hard contracts. Use for skill hygiene, pruning overlapping
  third-party skills, or splitting fat SKILL.md/root docs; not for feature
  implementation (ship-flow) or architecture proposals (deep-proposal).
metadata:
  version: "0.1.0"
---

# Skill Optimizer

Keep Agent Skills and project guidance documents lean, high-signal, and structurally sound without erasing operational contracts or breaking cross-references.

## Core Boundaries

1. **Zero silent contract loss:** Never delete hard operational invariants, exact CLI commands or flags, credential/env boundaries, approval gates, or data/URL schemas while slimming. Keep core gates and commands in the thin `SKILL.md` skeleton and relocate detailed rules, provider specs, or historical case logs into linked `references/*.md` or `docs/*.md` files.
2. **Respect skill ownership boundaries:** Read `skills-lock.json` (or the workspace lockfile) before touching any skill.
   - **Project-local skills** (untracked in external lockfiles): refactor directly into thin `SKILL.md` + `references/` + deterministic `scripts/`.
   - **Externally locked third-party skills:** never patch locally; only uninstall redundant, broken, or unused packages cleanly (updating the lockfile and any repo doc inventory).
   - **First-party upstream skill repos:** route reusable improvements to the upstream repo, validate there, and re-sync through the standard package manager rather than hand-patching installed copies.
3. **Separate always-loaded from on-demand context:** Measure always-loaded budget (`AGENTS.md` / `CLAUDE.md` + all skill frontmatter descriptions) separately from on-demand `SKILL.md` bodies and conditional `references/`. Do not delete deterministic domain runbooks (release pipelines, asset uploaders, compliance checklists) just to reduce skill count—models cannot guess exact external infrastructure flags or platform rules from abstract principles alone.
4. **Audit before mutating unless authorized:** Default to running the deterministic audit and returning a concise prioritized plan. Apply edits only when the user authorizes refactoring, and never clobber unrelated dirty edits in the working tree.
5. **Verify before deleting runtime folders:** Before removing an orphaned skill directory or embedded `.venv` / `node_modules` / cache subtree, search the repo (`scripts/`, `src/`, `.agents/`, local automation configs) to confirm nothing active depends on it.
6. **Honor synthetic fixtures:** When invoked with a fixture or offline audit snapshot, analyze strictly from that fixture without running live commands or mutating workspace files.

## Sibling Division of Labor

- **`skill-optimizer` (this Skill):** Auditing, deduplicating, splitting, and structurally verifying Agent Skills, skill lockfiles, and project guidance docs (`AGENTS.md`, `DESIGN.md`, etc.).
- **`deep-proposal`:** Research-first product, UX, or codebase architecture proposals before feature implementation.
- **`ship-flow`:** End-to-end engineering delivery (code implementation, tests, browser QA, PR/release); it syncs project-local skills as a side effect of code changes rather than auditing the whole skill catalog.

## Workflow

Load [references/optimization-patterns.md](references/optimization-patterns.md) before refactoring to apply the size budgets, ownership matrix, progressive-disclosure templates, and overlap triage rules.

### Stage 1 — Deterministic Inventory & Baseline

Run the zero-dependency audit script against the target workspace (or skill repository) and save a JSON baseline when preparing a refactor:

```bash
python3 <skill-dir>/scripts/audit_skills.py \
  --root <repo-root> \
  [--skills-dir .agents/skills] \
  --format md \
  --out /tmp/skill-audit-before.json
```

Inspect every category reported by the script:
- **Always-loaded & root guidance docs:** byte/line counts, dense mega-paragraphs, and historical bug-diary bloat mixed into durable principles.
- **Skill catalog health:** ownership bucket, frontmatter description length (`<= 600` chars routing-only target), `SKILL.md` size (`> 20 KB` warn, `> 32 KB` split candidate), missing `references/` split, and embedded runtime bloat (`.venv`, `node_modules`, browser caches, `__pycache__`).
- **Structural integrity:** orphan directories missing `SKILL.md`, dangling `skills-lock.json` entries, `sourceType: "local"` drift, broken relative markdown links or `#heading` anchors, non-portable machine-local paths (`file:///...`, `/Users/...`), and missing local executables referenced in `SKILL.md`.
- **Routing overlap clusters:** multiple skills targeting overlapping domains/keywords (especially duplicated third-party packs).

### Stage 2 — Classify Actions (Zero-Loss Refactoring Plan)

Group findings into four surgical buckets and present them concisely (or execute directly if already authorized):

1. **Deduplicate & Clean Up:** Remove broken orphan skill directories, dead runtime caches (after confirming zero live references), and overlapping third-party skills. When choosing between overlapping external skills, prefer skills backed by an installed working CLI or integrated first-party workflow over duplicate prompt-only packs.
2. **Distill Root Guidance Docs:** Add or tighten a compact top-level **Core Decision Principles / Priority Order** block so durable trade-off rules stand out immediately; archive historical per-incident/per-entity bug diaries into `docs/<topic>-case-log.md` while keeping every referenced `#heading` anchor intact in the main doc.
3. **Split Fat Project-Local Skills:** Compress `SKILL.md` to a `~8–15 KB` execution skeleton (frontmatter routing + non-negotiable gates + step-by-step workflow + CLI entrypoints + explicit conditional links to `references/*.md`). Relocate dense checklists, provider-specific URL tables, and secondary troubleshooting into `references/`. Convert repeatable mechanical checks from prose into deterministic `scripts/` + tests whenever practical.
4. **Tighten Routing & Upstream Hygiene:** Trim bloated frontmatter descriptions to `<= 600` chars with clear positive and negative triggers (`Use for ... Not for ...`), update `skills-lock.json` and repo skill lists cleanly, and list any upstream-owned skill improvements separately instead of patching them locally.

### Stage 3 — Execute Surgical Refactoring

When authorized to apply changes:

- Preserve all unrelated uncommitted changes in the repository (edit `skills-lock.json` and root docs surgically—never overwrite or revert unrelated entries).
- Maintain every heading anchor (`#section-id`) referenced by sibling skills, scripts, or docs.
- Replace machine-specific absolute links (`file:///Users/...`) inside project-local skills with portable relative links.
- For large prose-vs-pruned decisions on reusable skill suites, apply empirical ablation (compare full vs. pruned on held-out tasks and check whether `references/*.md` files are actually opened) rather than guessing.

### Stage 4 — Before/After Verification & Regression Gate

After refactoring, run both deterministic verification and repository checks:

```bash
python3 <skill-dir>/scripts/audit_skills.py \
  --root <repo-root> \
  [--skills-dir .agents/skills] \
  --baseline /tmp/skill-audit-before.json \
  --strict
```

Confirm all gates pass before reporting completion:
1. **Zero structural errors under `--strict`:** `0` broken relative links or `#anchors`, `0` orphan skill folders, `0` dangling lockfile entries, `0` dead referenced executables, and valid frontmatter across all skills.
2. **Contract preservation spot-check:** Every CLI command, hard safety gate, credential path, and data boundary from the original skill/doc still exists either in the slimmed entry file or in a directly linked `references/` / `docs/` file.
3. **Repository validation:** Run the target repository's test suite / typecheck / linter (or `npx skills add . --list` and catalog tests for a skill repository) to ensure zero regressions.
4. **Concise report:** Present the before/after byte & skill-count delta table, removed duplicates/orphans, split files, and test results.
