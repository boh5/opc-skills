---
name: seo-page-refresh
description: >-
  Refresh existing underperforming pages (GSC striking-distance, low-CTR, evergreen decay) or draft high-intent organic/GEO pages (A vs B comparisons, vertical mini-tool pages, original data studies, /llms.txt entity specs) using live SERP gap checks, sitemap-verified internal links, deterministic QA, independent review, and 28-day ledger handback. Not for offline copyediting without GSC/SERP evidence, read-only GSC/drift patrols (site-seo-loop), off-site backlinks (backlink-builder), or keyword discovery (seo-idea-finder).
metadata:
  version: "0.2.0"
---

# SEO Page Refresh

Turn evidenced first-party search opportunities—from `site-seo-loop` audits or a direct page brief—into high-signal on-site refreshes and high-intent organic/GEO growth pages without mass AI-slop publishing, broken internal links, fabricated stats, or unmeasured edits.

## Core Boundaries

1. **Evidence-backed only:** Every refresh or new page must anchor to observed GSC queries, verified SERP gaps, or genuine first-party product/data facts. Never invent customer quotes, usage counts, third-party benchmarks, or citations.
2. **Draft / PR-first, never blind auto-publish:** Produce reviewable drafts or surgical codebase/CMS PR edits in small staged batches (typically `1–3` pages per batch). Never dump unverified programmatic pages into production sitemaps or auto-publish without owner approval.
3. **Honor `site-seo-loop` locks & decisions:** If `<workspace>/.local/site-seo-loop/ledger.json` exists, inspect active 28-day observation locks (`experiments` with `status: "observing"`) and rejected `decisions` before editing. Do not run ranking/CTR copy refreshes on locked URLs unless fixing an evidenced factual or technical error (and record the overlap explicitly).
4. **Preserve URL & working equity:** On page refreshes, keep the canonical URL, working internal/outbound links, valid structured data, and accurate existing facts intact unless a documented error requires removal.
5. **Works standalone or paired:** Consumes `site-seo-loop` summaries/ledgers cleanly when installed, and works independently from any user-supplied URL, GSC export snippet, or target topic brief. Never claim guaranteed ranking, click, or AI-citation lifts.
6. **Honor synthetic fixtures:** When invoked with a fixture or offline test input, analyze and draft strictly from that fixture without live browsing, network fetches, or workspace writes.

## Sibling Division of Labor

- **`seo-page-refresh` (this Skill):** Refreshing existing pages (`striking-distance`, `low-CTR`, `evergreen_decay`) and drafting/auditing bounded high-intent pages (`A vs B`, interactive mini-tools, original data studies, `/llms.txt` entity-fact specs) with deterministic QA (`scripts/check_page_draft.py`) and independent review.
- **`site-seo-loop`:** Read-only GSC 28d/90d telemetry, sitemap/HTML/robots/llms drift, bot logs, and the 28-day experiment ledger (`log-experiment`, `queue-index`, `check-edge-fresh`, `indexnow-submit`).
- **`serp-competition-auditor` / `keyword-demand-validator`:** Standalone query-level competition or search-demand validation before committing to a brand-new cluster.
- **`backlink-builder` / `open-mcp-asset`:** Off-site link acquisition, AI-cited listicle outreach, and open-source MCP asset distribution.
- **`ship-flow`:** Full engineering delivery (worktree, build/tests, browser QA, PR release) when shipping an interactive tool route or multi-file app change.

## Workflow

Load [references/page-archetypes.md](references/page-archetypes.md) before drafting to match the exact blueprint and anti-slop guardrails for the chosen job.

### Stage 1 — Pre-Flight Git Sync, Classify Job & Lock Gate

Before reading local source files or editing code (skip only for `fixture_only` offline tests or non-Git workspaces):
- **Sync against remote first:** Run `git fetch origin` (non-mutating on working tree) and check `HEAD` vs. `origin/<default-branch>` plus recent `origin/<default-branch>` commits (`git log -n 20 --oneline origin/<default-branch>`) so you never duplicate or overwrite recently merged SEO/UX changes.
- **Never edit on top of a stale checkout (`behind > 0`):** Prefer an isolated worktree/branch created directly from fresh `origin/<default-branch>` (e.g., via `ship-flow` or `git worktree add -b ... origin/<default-branch>`). Only run `git pull --ff-only` in place when explicitly editing on a clean default branch with zero conflicting local edits.

Identify the exact page job and bounded batch scope (default `1–3` pages):

1. **`refresh_striking_distance`:** Existing evergreen page ranking roughly Web pos `4–20` with meaningful impressions (e.g., `>= 100–500` in 28d) that misses subtopics, comparison clarity, or answer-ready structure.
2. **`refresh_low_ctr`:** Page ranking well (typically top `8`) whose CTR trails its position baseline—focus on `<title>`, meta description, above-the-fold answer alignment, and structured snippet clarity without clickbait.
3. **`refresh_evergreen_decay`:** Evergreen page (never expired `dated` or normal `seasonal` pages) losing clicks/impressions over 28d/90d—update stale facts/dates, missing follow-up queries, and internal links.
4. **`new_high_intent_page`:** High-leverage new page backed by real demand and product fit:
   - `A vs B` / alternatives comparison page (honest trade-offs + verifiable feature matrix)
   - Interactive vertical mini-tool page (calculator, converter, checker, visual previewer—pair with `ship-flow` for implementation and browser QA)
   - Original first-party data / statistics study (sourced, dated, copy-ready stats + methodology & explicit limits)
5. **`geo_entity_facts`:** Canonical `/llms.txt`, `/llms-full.txt`, or brand/entity fact & disambiguation page stating dated sourced facts, scope, pricing/limits, and "not to be confused with" disambiguation.

Check `.local/site-seo-loop/ledger.json` (when present) and capture the pre-change baseline (`beforeSnapshot`: `<title>`, `<h1>`, meta description, current links, and current 28d GSC clicks/impressions/position if available) so rollback values are never lost.

### Stage 2 — Live SERP Gap & Sitemap Evidence Pack

Before writing or editing copy:

1. **Inspect current SERP leaders:** Review the top live pages answering the target query cluster to identify concrete subtopics, tables, calculators, or user questions they answer that our page omits—and where they are thin, outdated, or generic.
2. **Collect verified sources:** Gather direct primary URLs (official docs, standards, first-party data, live product routes) for every non-trivial factual claim so citations are real and checkable.
3. **Ground internal links in live routes/sitemap:** Read the site's live XML sitemap (or codebase routes) to choose `2–5` real, indexable HTTP 200 internal links with natural contextual anchors. Never invent slugs or link to `noindex` pages.

### Stage 3 — Draft or Surgically Edit

Follow the matching blueprint in [references/page-archetypes.md](references/page-archetypes.md):

- Put a plain-language direct answer in the opening section (readable by both humans and answer engines).
- Ground claims in concrete first-party product behavior, real UI/data details, or dated external sources; state caveats and where another option fits better when writing comparisons.
- Add `3–4` genuine answer-ready FAQ items only when real user/SERP questions support them (never generic filler FAQs).
- Keep JSON-LD (`Article`, `FAQPage`, `SoftwareApplication`, `Dataset`, `Organization`) strictly consistent with visible page text—never add unsupported ratings, fake prices, or hidden FAQ text.
- On refreshes, edit surgically: keep the canonical URL and preserve working links/headings unless explicitly replacing a broken or obsolete item.

### Stage 4 — Dual-Gate QA (Deterministic Script + Independent Review)

Every draft or refreshed page must clear **both** gates before handback:

1. **Deterministic QA (`scripts/check_page_draft.py`):**
   ```bash
   python3 <skill-dir>/scripts/check_page_draft.py \
     --file <draft-path> \
     --origin https://<canonical-domain> \
     [--baseline <before-file>] \
     [--sitemap-urls <sitemap-urls.json>] \
     [--archetype refresh|vs-comparison|mini-tool|data-study|geo-entity-facts] \
     [--check-urls]
   ```
   Checks placeholder/TODO leaks, AI-fluff cliché density, stale-year freshness claims, heading hierarchy (duplicate/missing H1, skipped levels), JSON-LD syntax & `FAQPage` parity, preserved baseline links/headings (when `--baseline` is supplied), sitemap membership for same-origin links (when `--sitemap-urls` is supplied), and optional live HTTP `200` + `noindex` verification (`--check-urls`). Fix all `ERROR` items before moving on.
2. **Independent fresh-perspective review pass:**
   - Use a fresh subagent (when available) or an explicit adversarial checklist pass separate from drafting to audit: (a) every numeric/factual claim traces to a real source or first-party fact, (b) zero generic AI padding or unsupported superlatives, (c) honest trade-offs on comparisons, and (d) accurate brand voice and locale fit.
   - Allow at most **one** focused revision round to resolve review findings; do not loop endlessly.

### Stage 5 — Deliver, Stage & Hand Back to `site-seo-loop`

1. Deliver a concise review summary (`1–3` short bullets): target URL(s) and job type, exact SERP/GSC gaps closed, `check_page_draft.py` + independent-review status, and pre-change rollback snapshot.
2. Keep edits as drafts, local diffs, or PRs until the owner approves publishing (use `ship-flow` when shipping code/interactive tools).
3. After approved live deployment:
   - Log the change into `site-seo-loop` (`ledger log-experiment` with `beforeSnapshot` and 28-day observation lock) so future loops measure actual before/after GSC performance on the same query/page cohort.
   - Queue edge-freshness verification (`ledger queue-index` → `ledger check-edge-fresh`) before any authorized GSC UI submission or `ledger indexnow-submit` ping. Never report publication or crawl pings as proof of indexing or traffic growth.
