---
name: deep-proposal
description: >-
  Research-first architecture, product, and optimization proposal workflow without mutating production code: inspects the codebase, benchmarks real competitors, stress-tests complex plans via multi-angle subagents, builds isolated visual demos/charts for UI or data trade-offs, and returns a 1-2-3 decision plan (e.g. "用 deep-proposal", "先给方案再动手"). Not for idea discovery, UX-only audits, or implementation (ship-flow).
metadata:
  version: "0.1.2"
---

# Deep Proposal

Deliver a verified, first-principles proposal ready for one-line approval. **Do not modify production code, configs, or live deployments during this Skill.**

## Boundaries and evidence discipline

- Stay strictly read-only on production code and live systems. The only permitted artifact edits are isolated, non-production visual mockups/demos or inline preview charts when visual or data choices require visual inspection.
- Separate observed codebase facts, verified first-party measurements, competitor/doc observations, and inferences. Never invent benchmark numbers, competitor capabilities, or guaranteed traffic/conversion/performance outcomes.
- Aim for structural root-cause solutions rather than symptom patches, dead fallbacks, compatibility shims, or over-engineered abstractions.

## 1. Evidence gathering (parallelize independent checks)

1. **Codebase, project principles, and current state:** Inspect the actual files, data schemas, configs, build/deploy constraints, durable project principles (`AGENTS.md`, `DESIGN.md`, etc.), and existing project skills relevant to the problem. Explicitly flag any conflict between the requested idea and durable project invariants.
2. **First-party empirical data (when accessible):** Pull real first-party observations before guessing—such as web analytics funnels/events (Umami/GA4), Search Console metrics, production logs, or live catalog coverage—to verify whether the problem is real and size its impact.
3. **Competitors and best practices:** Inspect real benchmark products, official documentation, or proven architectural patterns relevant to the problem—do not guess how competitors or platforms behave.
4. **Problem reframing:** Distinguish surface symptoms from the underlying structural cause and user goal.

## 2. Multi-angle subagent stress-test (for complex proposals)

Run this step for medium/high-complexity, architectural, or multi-option decisions (or whenever the user explicitly asks for multi-agent review); skip for simple, obvious proposals.

1. Launch 2–3 fresh, independent subagents with distinct review lenses matched to the proposal, such as:
   - **Architecture and simplicity:** Is this the cleanest root-cause design? What is over-engineered, brittle, or unnecessary?
   - **Product, UX, and growth/SEO:** Does it genuinely solve user pain and match or improve on real alternatives?
   - **Risk and edge cases:** Migrations, caching, rollback, performance, or cross-feature regressions.
2. Synthesize their critiques into the recommendation yourself. **Never dump raw multi-role transcripts** (no `PM: ... UI: ... Architect: ...` blocks).
3. If subagent delegation is unavailable in the host environment, disclose that plainly rather than claiming an independent review occurred.

## 3. Visual or data proof (when applicable)

- **UI, layout, color, typography, or visual direction choices:** Never ask the user to pick purely from prose. Render an inline visual mockup/comparison or build an isolated non-production demo that leaves existing production code untouched.
- **Metric or option comparisons:** Render a clean comparison chart when numbers or trends drive the decision.

## 4. Concise decision-ready output

Lead with the recommendation and keep the whole proposal scannable:

1. **Conclusion first:** State the recommended direction in 1–2 sentences and why it beats alternatives.
2. **Actionable plan (`1 / 2 / 3`):** Concrete changes, expected effect, and main trade-off or risk.
3. **Alternatives (only when meaningful):** At most 2–3 compact options if a genuine product or scope trade-off requires user input.
4. **Single approval question:** Close with one direct question so the user can approve and hand off cleanly to implementation (for example, via `ship-flow`).
