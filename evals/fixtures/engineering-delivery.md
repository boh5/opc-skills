# Synthetic Engineering Proposal & Delivery Fixture

All products, domains, repositories, branches, and skills in this fixture are completely synthetic.

## Section A: Architecture & Visual Proposal (`TileGrid`, `tilegrid.example`)

Context:
- Static + edge-cached web app (`tilegrid.example`) serving interactive grid templates at `/templates/[slug]`.
- Observed codebase facts:
  - `src/middleware.ts` sets `Cache-Control: private, no-store` on every route because of a legacy session cookie read in the root layout, even though `/templates/[slug]` is 100% public anonymous content.
  - `src/components/TemplateHeader.tsx` renders 3 competing visual layout proposals requested by the owner for the template toolbar (`compact pill bar`, `split action dock`, `floating bottom bar`).
- Observed competitor facts (verified public headers and pages):
  - Two top public template galleries serve `/templates/*` with `Cache-Control: public, s-maxage=3600, stale-while-revalidate=86400` and isolate authenticated state to client-side islands or `/account/*`.
- User request:
  - "Research why our edge cache hit rate is near zero, benchmark how competitors structure public template caching, and propose the cleanest fix plus toolbar visual direction before touching production code."

## Section B: Approved Delivery Handover (`MapNote`, `mapnote.example`)

Context:
- Repository `mapnote-web` on branch `main` currently has an active parallel PR open by another task, while the main checkout is clean on `main`.
- Approved plan:
  1. Replace the broken client-side JSON fallback in `src/lib/search.ts` with the canonical server-indexed `/api/search` endpoint (no dead legacy fallback).
  2. Regenerate the local search index (`npm run build:index`) so the new endpoint returns results for all 400 synthetic entries.
  3. Update the repository's self-authored skill `.agents/skills/mapnote-release/SKILL.md` (which documents the pre-release build commands) so it includes `npm run build:index`.
  4. Leave third-party installed skill `.agents/skills/vendor-lint/SKILL.md` untouched even though its README mentions an older Node version.
- User request (Case 1 — default preview):
  - "Use $ship-flow to implement the approved MapNote search plan. Keep main clean for my parallel work and let me inspect locally when done."
- User request (Case 2 — explicit release):
  - "Use $ship-flow to implement the approved MapNote search plan in a dedicated worktree and ship via PR + live production verification."
