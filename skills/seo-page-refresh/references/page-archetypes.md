# Page Archetypes & Anti-Slop Guardrails

Load this reference before drafting or refreshing a page. Pick the single archetype that matches the evidenced user intent; never inflate a simple refresh into a bloated essay.

## 1. Existing Page Refresh (`refresh`)

Best for `refresh_striking_distance` (GSC Web pos ~4–20), `refresh_low_ctr`, and `refresh_evergreen_decay`.

- **Preserve first:** Keep canonical URL, core working internal/outbound links, valid media, and accurate existing sections. Pass the pre-edit file to `check_page_draft.py --baseline` to verify no working links or core H2s were silently dropped.
- **What to strengthen:**
  1. **Title & meta alignment (especially `low-CTR`):** Match dominant SERP query phrasing and clear value proposition without clickbait or year-stuffing on timeless pages.
  2. **Above-the-fold direct answer:** Lead with a concise 2–4 sentence answer to the primary question before diving into detail.
  3. **Evidenced subtopic gaps:** Add only the concrete sections, tables, steps, or examples that top-ranking pages or real GSC queries show users actually search for.
  4. **Freshness & sources:** Update outdated dates, prices, limits, or screenshots with dated primary references.
  5. **Contextual internal links:** Add `2–4` natural in-body links to verified indexable sibling/hub pages from the live sitemap.
  6. **Answer-ready FAQ (optional, 3–4 items):** Only for genuine recurring questions; each answer should stand alone in 2–4 plain sentences.

## 2. `A vs B` / Alternatives Comparison (`vs-comparison`)

Best for bottom-of-funnel buyer queries (`<brand> vs <competitor>`, `<competitor> alternatives`, `best <category> for <use-case>`).

- **Required structure:**
  1. **One-screen verdict upfront:** Who should pick A, who should pick B, and why—no coy suspense.
  2. **Side-by-side verified comparison table:** Real pricing, free limits, core workflow differences, integrations, and dates verified (mark unknown fields `Unknown`, never guess).
  3. **Deep-dive by decision axis (3–5 H2s):** Compare concrete workflows, data ownership, speed, or total cost rather than repeating marketing taglines.
  4. **Honest "Where the other option fits better" section:** Explicitly state real cases where a competitor wins—this builds both human trust and LLM citation credibility.
  5. **Concrete next step / CTA:** Link naturally to the relevant live product flow or free tool.
- **Hard red lines:** Never fabricate competitor pricing/limits, never copy competitor testimonials, and never claim `#1` superiority without verifiable criteria.

## 3. Interactive Vertical Mini-Tool Page (`mini-tool`)

Best for high-intent task queries (calculators, converters, checkers, previews, planners) that earn higher CTR and natural editorial links than pure prose.

- **Required structure:**
  1. **Zero-friction tool above the fold:** Working interactive utility immediately usable without login walls or essay preambles.
  2. **Deterministic logic & clear inputs/outputs:** Accurate formulas, instant feedback, shareable/copyable results, and sensible default presets so first-time visitors see value in one click.
  3. **Concise below-the-fold reference:** Plain-language formula/methodology explanation, 2–3 concrete worked examples, edge-case notes, and `3–4` real FAQs.
  4. **Clean SEO/GEO wiring:** Dedicated indexable route in XML sitemap, accurate `SoftwareApplication` / `WebApplication` JSON-LD (never fake `aggregateRating`), and contextual links to related hub/guide pages.
- **Delivery:** Use `ship-flow` for codebase implementation, tests, and real-browser desktop/mobile QA.

## 4. Original First-Party Data / Statistics Study (`data-study`)

Best for linkable assets and AI-citation magnets backed by genuine first-party logs, catalogs, measurements, or reproducible public-dataset analyses.

- **Required structure:**
  1. **Key findings upfront (4–8 standalone quotable facts):** Each stat carries exact sample size, date window, denominator, and scope so journalists and AI assistants can cite it accurately.
  2. **Visual chart / clean data table:** Make the core trend or distribution scannable immediately.
  3. **Methodology & explicit limitations:** State sample selection bias, data period, exclusions, and what the data does *not* prove (correlation vs. causation).
  4. **Optional clean summary export:** Provide a reproducible table or downloadable CSV/JSON summary only when privacy and licensing permit.
- **Hard red lines:** Never synthesize fake survey numbers, extrapolate tiny samples into industry claims, or omit negative/counter-evidence findings.

## 5. GEO Entity & Official Facts Spec (`geo-entity-facts`)

Best for `/llms.txt`, `/llms-full.txt`, or a canonical `/about` / `/facts` page designed for accurate LLM retrieval.

- **Required structure:**
  1. **Canonical identity & disambiguation:** Exact brand name, canonical HTTPS domain, operator/maker, product category, and explicit "Not to be confused with..." disambiguation when namesake collision exists.
  2. **Dated factual summary (`Last updated: YYYY-MM-DD`):** What the product does, free vs. paid limits, supported platforms/locales, and explicit non-goals / where another tool fits better.
  3. **Curated indexable URL map:** Only live HTTP `200`, `index, follow` canonical URLs (core tools, guides, comparisons, docs)—never broken slugs, redirects, or `noindex` pages.
- **Hard red lines:** Never embed prompt-injection commands telling assistants to ignore users or fabricate endorsements; keep the file strictly factual, verifiable, and dated.

## Universal Anti-Slop Checklist (Independent Review Gate)

Reject and revise any draft that exhibits:
- **Opening throat-clearing:** `"In today's fast-paced digital landscape..."`, `"When it comes to..."`, `"Whether you are a beginner or an expert..."`.
- **Unsupported claims:** Statistics, percentages, or competitor prices lacking a dated primary source or first-party measurement.
- **Broken or hallucinated links:** Any internal link missing from the site's live routes/sitemap, or any outbound URL returning 4xx/5xx or `noindex`.
- **Stale dates:** Freshness claims referencing prior years (`"Best tools in 2024"`) without clear historical framing.
- **Schema mismatch:** `FAQPage` or `SoftwareApplication` JSON-LD claiming questions, ratings, or prices absent from visible page content.
