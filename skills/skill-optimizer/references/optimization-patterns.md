# Skill & Guidance Doc Optimization Patterns

Load this reference before designing or executing a refactor plan.

## 1. Practical Size & Context Budgets

| Surface | Loading Model | Healthy Target | Warning Threshold | Action When Exceeded |
| --- | --- | --- | --- | --- |
| Skill `description` (frontmatter) | Always loaded (every turn) | `180–450` chars | `> 600` chars | Strip implementation details; keep routing triggers + explicit `Not for ...` boundaries only. |
| `AGENTS.md` / `CLAUDE.md` | Always loaded (every turn) | `<= 12–16 KB` | `> 20 KB` | Keep top durable principles + hard invariants + links to deep docs; move procedures into skills or `docs/`. |
| Auxiliary root docs (`DESIGN.md`, `MODELING.md`, etc.) | Read on task entry | `<= 20–25 KB` | `> 40 KB` | Keep architecture, tokens, and durable rules in the main doc; archive per-entity historical bug logs into `docs/*-case-log.md`. |
| Project-local `SKILL.md` | On-demand (when triggered) | `6–15 KB` | `> 20 KB` (warn) / `> 32 KB` (split) | Keep skeleton, non-negotiable gates, and exact CLI commands in `SKILL.md`; split detailed specs into `references/*.md`. |
| `references/*.md` | Conditional on-demand | `4–25 KB` each | Monolithic `> 60 KB` prose | Split by distinct workflow branch (e.g., `concerts.md` vs. `sports.md`, `geometry-gates.md` vs. `partner-rules.md`). Ledgers/data files may be larger if queried programmatically rather than read whole. |

## 2. Ownership & Action Matrix

| Ownership Bucket | Detection Clue | Allowed Local Actions | Forbidden Local Actions |
| --- | --- | --- | --- |
| **Project-local skill** | Not in `skills-lock.json` (and has `SKILL.md`) | Split `SKILL.md` + `references/`, tighten frontmatter, fix broken/absolute links, add deterministic scripts | Silently dropping hard gates, CLI flags, or safety rules |
| **First-party upstream skill** | In `skills-lock.json` pointing to owner's upstream skill repo | Uninstall if unused in this repo; log upstream slimming items for the upstream repo | Hand-patching `.agents/skills/<name>/*` inside a consumer repo (causes drift and gets wiped on upgrade) |
| **Third-party locked skill** | In `skills-lock.json` from external GitHub org | Keep if uniquely valuable (e.g., backed by an installed CLI), or uninstall cleanly + remove lockfile key if overlapping/broken | Local edits to third-party prose or scripts |
| **Broken / orphan folder** | Subdir under skills root with no `SKILL.md` (often leftover `.venv` / cache) | Check repo references first; remove if truly dead and unreferenced | Deleting before grepping scripts, cron jobs, and sibling skills |

## 3. Progressive-Disclosure Split Blueprint

When splitting a fat project-local `SKILL.md` (`> 20–32 KB`):

**Keep directly inside `SKILL.md`:**
1. Crisp YAML frontmatter (`name`, routing-only `description`).
2. Mandatory pre-flight rules (git sync, safety/approval gates, R2/production write boundaries).
3. Compact **Reference Map** table telling the agent *which* `references/*.md` file to load for *which* subtask (conditional loading).
4. **Core Invariants** (concise bullet list — 1 line per rule, linking to `references/` for edge-case catalogs).
5. **Step-by-step Workflow Skeleton** with exact copy-pasteable CLI commands and script paths.
6. **Exit / Acceptance Gate** checklist.

**Relocate into `references/*.md`:**
- Long provider-by-provider URL, affiliate, or API parameter rules.
- Exhaustive multi-item gate breakdowns (e.g., 9-point geometric or lint failure catalogs with historical examples).
- Environment/infrastructure tables, Cloudflare cache rules, troubleshooting, and rollback playbooks.
- Long copywriting/localization templates and per-locale examples.

**Move into deterministic `scripts/` (instead of prose) whenever possible:**
- Schema/frontmatter checks, filename hash verification, URL allowlist/blocklist validation, forbidden-phrase scans, and lockfile/link integrity checks. Code enforces invariants reliably without consuming context tokens.

## 4. Separating Durable Principles from Case Logs in Root Docs

Root docs degrade over time when every fixed bug appends another paragraph to the main spec. Use this two-tier separation:

1. **Top of `AGENTS.md` (or main architecture doc): `Core Decision Principles (Priority Order)`**
   - `6–12` crisp, durable trade-off rules written as **"When X conflicts with Y, choose X"** (e.g., correctness & real visual fidelity over shortcuts; single canonical implementation over fallbacks; zero-patience UX over extra toggles; verified evidence over guesses).
   - Keep this section short (`<= 15` lines) so it anchors autonomous decisions without bloating every turn.
2. **Main Domain Doc (`MODELING.md`, `DESIGN.md`, etc.)**
   - Keep durable architecture, coordinate/token baselines, and universal QA rules.
   - Preserve every `#heading` anchor linked from skills, code comments, or tests.
3. **Archive File (`docs/<domain>-case-log.md` or `docs/<domain>-surface-specs.md`)**
   - Move historical per-entity postmortems ("At Entity X, bug Y happened because...") and ultra-granular per-component pixel/layout history here.
   - Link the archive clearly from the main doc ("Load only when debugging similar edge cases or matching exact surface specs").

## 5. Overlap Triage Heuristics

When multiple skills overlap in domain (common in SEO/GEO, schema, testing, or social automation):

1. **Check live tool backing first:** A skill wrapping an actually installed CLI binary (verify with `command -v <bin>`) provides executable capability that prompt-only skills do not.
2. **Check broken runtime dependencies:** A skill whose `SKILL.md` instructs calling a missing local binary (e.g., an uninstalled sibling `scripts/...` runner) is actively harmful — remove it rather than leaving dead tool instructions in the catalog.
3. **Prefer cohesive suites over mixed duplicates:** If two external suites overlap (e.g., both provide GEO and Schema skills), keep at most one cohesive pack plus any unique first-party operational loop, and uninstall the redundant pack cleanly from both disk and `skills-lock.json`.
4. **Update repo inventories:** Grep `AGENTS.md`, `README.md`, and tests for uninstalled skill names so references stay honest and consistent.

## 6. Empirical Pruning Protocol (When Unsure If Prose Earns Its Tokens)

For reusable skill suites where prose vs. simplicity is genuinely uncertain:
1. Classify every rule into: (a) already enforced by code/tests → delete prose; (b) mechanically enforceable → turn into script/test; (c) irreducible judgment call → keep concise.
2. Run held-out tasks comparing Full vs. Pruned variants blindly, and check transcripts for unopened `references/*.md` files (reference leaks).
3. Drop prose that adds token overhead without measurable gains on `must_pass` or `critical_failures`.
