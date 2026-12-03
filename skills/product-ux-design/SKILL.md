---
name: product-ux-design
description: Design and audit web product UX, user flows, above-the-fold layouts, UI copy, and site documentation or content layout. Keeps interactive flows zero-doc and low-friction (working entry above the fold, first value in 3 steps or fewer, concise happy-path UI copy, progressive disclosure, and explicit auth/payment/privacy/error exceptions) while structuring guides, FAQs, docs, structured data, and llms.txt cleanly for SEO, AI retrieval (GEO/agents), and search-landing humans. Use when designing new pages or features, reviewing UX friction, simplifying flows, or separating product chrome from documentation and SEO content. Do not use for market/idea discovery, keyword or SERP research, analytics setup, or social promotion.
metadata:
  version: "0.1.0"
---

# Product UX Design

Design and review web products, tools, and landing pages around two practical realities:

1. **Zero-Budget Interactive Surface:** Treat visitors as impatient, memoryless, and unwilling to read instructions before seeing value (*Paradox of the Active User*, scanning rather than reading). The interface itself must be self-explanatory without documentation.
2. **Dual-Audience Content Surface:** Do not clutter active UI with prose or rely on docs to rescue confusing flows. Place guides, FAQs, comparisons, and docs below the interactive fold or on dedicated crawlable routes so they serve **SEO, AI search/agents (`llms.txt`, structured facts), and high-intent humans who land from search or get stuck**.

## Boundaries and restraint

- Stay grounded in observed screens, code, or supplied fixtures; separate observed facts from inferred user friction. Never claim guaranteed conversion, retention, SEO ranking, or AI citation lift.
- Respect the project's existing design system, brand voice, and `DESIGN.md` / `AGENTS.md`. Do not rewrite working choices for personal taste or impose rigid checklists where they do not fit.
- Adapt strictness to product type:
  - **Consumer tools, landing pages, and public catalogs:** Apply zero-friction rules strictly.
  - **Editors, workspaces, and interactive viewers:** Keep entry and common tasks effortless; keep expert power accessible via progressive disclosure rather than stripping capabilities away.
  - **Developer tools, APIs, and B2B workflows:** Keep first-run setup smooth, and keep full, accurate technical docs, examples, and error references intact.

## Operating modes

- **Design / Spec (before coding):** Define the `<= 3`-step path to first value, confirm what sits above the fold on desktop and mobile, specify defaults/examples and key edge states, and separate interactive UI from below-the-fold or dedicated SEO/AI content.
- **UX & Content Audit (reviewing pages, PRs, or specs):** Inspect desktop and mobile views (or supplied specs), call out only material friction and structural issues, and propose concrete `before -> after` fixes grouped by priority (`P0` / `P1` / `P2`).

## Interactive UI rules (Surface A)

1. **Working product first, above the fold:** On tool, catalog, and interactive pages, show the real entry point (upload, search, preview, live presets) immediately on desktop and mobile—do not bury it under marketing intros or "How it works" filler cards.
2. **First value in `<= 3` obvious steps:** Let visitors reach a tangible first result without forced upfront signup or setup surveys (use guest/local state and save-to-claim later). Do not cheat step count by cramming every control onto one screen; break genuinely complex post-value flows into clear single-decision steps.
3. **Absorb complexity with defaults and examples:** Avoid blank dead-end empty states. Pre-select sane defaults and offer 1-click sample inputs/presets so users can try the product immediately.
4. **Unmistakable controls, zero upfront tours:** Make one primary action obvious with clear verb+object labels and comfortable mobile tap targets (no icon-only mystery buttons for primary tasks). Never ship welcome modals, intro carousels, or coachmark tours to explain basic UI—fix the UI instead.
5. **Concise happy-path copy (`<= 3` lines):** Keep normal UI explanations, hints, and modal intros short and scannable. Say each idea once (cut subtitles that repeat headings) and use consistent terminology across the product.
6. **Progressive disclosure & real states:** Keep the common 80% visible and fold advanced options into clearly labeled secondary panels. Prefer instant `Undo` over nagging confirmation dialogs (reserve confirmation for truly irreversible or costly actions, naming what will be lost). Always account for empty, no-results, loading, error, and long/localized text states.
7. **Four high-attention exceptions (never oversimplify):** Users actively read at four moments—give clear, complete, colocated information:
   - **Auth & Passwords:** State requirements upfront, allow paste/autofill, clarify local vs. cloud saving.
   - **Pricing & Payment:** State total price, billing cadence, limits/overages, and cancel/refund terms plainly beside the action.
   - **Privacy & Sensitive Uploads:** State honestly where files/data are processed, stored, or deleted beside the trigger.
   - **Errors & Recovery:** Explain what failed in plain language next to the problem, **preserve valid user input**, and offer a concrete fix or retry.

## Content & docs rules (Surface B)

1. **Never patch broken UI with documentation:** If basic usage requires opening Help/Docs, simplify Surface A first.
2. **Separate cleanly from active chrome:** Put explanatory guides, spec tables, and FAQs below the interactive fold or on dedicated crawlable routes (`/guides`, `/faq`, `/compare`, `/docs`, `/about`).
3. **Structure for SEO, AI retrieval & agents:** Lead sections with direct 2–3 sentence answers, use real specs and comparison tables instead of hype, keep semantic HTML, canonical URLs, crawl hygiene, and visible-fact JSON-LD aligned, and maintain a concise `/llms.txt` index when appropriate.
4. **Stay People-First (no "bots-only" slop):** Never publish thin keyword-stuffed filler on the assumption that humans won't read it. Every guide or FAQ must genuinely answer a real question for search-landing humans or support cases, and include a direct 1-click bridge into the live tool or preset.

## Conditional reference

Read [references/review-patterns.md](references/review-patterns.md) only when you need concrete before-and-after examples or focused review prompts for a real audit or design spec.

## Output format

Keep reviews and specs short and actionable:
- **Path to First Value:** Current vs. target steps, and any blocker above the fold or before Step 1.
- **Prioritized Fixes (`P0` / `P1` / `P2`):** Observed issue, why it creates friction, and concrete `before -> after` change (separating UI fixes from SEO/AI content fixes).
- **Checks & Gaps:** Desktop + mobile status, key states checked, and what still needs live browser verification.
