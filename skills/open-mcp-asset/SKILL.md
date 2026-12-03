---
name: open-mcp-asset
description: Design, build, audit, and publish a lean open-source stdio MCP package (GitHub + npm + Official MCP Registry) to earn MCP-directory backlinks and GEO deep-link citations, with optional CC BY 4.0 open-data attribution when the site owns a clean reusable dataset. Use standalone or when backlink-builder surfaces a linkable_asset_gap; do not use for routine directory submissions or general SEO research.
metadata:
  version: "0.3.0"
---

# Open MCP Asset

Ship a small, genuinely working open-source `stdio` MCP package to **GitHub**, **npm**, and the **Official MCP Registry** (`registry.modelcontextprotocol.io`) primarily as a **low-cost backlink and GEO distribution lever**—not a heavy side product. Even a low-star package with 1–2 focused tools earns automatic MCP-aggregator listings and deep-link anchors from its rendered `README.md`.

## Pick the right tier first (default: Lean Backlink MVP)

Do not over-engineer features, multi-tool suites, or data-cleansing pipelines when the goal is backlink acquisition. Separate the two distinct backlink mechanisms and default to **Mode A**:

| Mode | Backlink mechanism | What to ship | Default when |
| --- | --- | --- | --- |
| **Mode A: Lean Backlink MVP (Default · ~1–2 hours)** | **MCP Registry & directory links + GEO deep links.** Downstream MCP catalogs (LobeHub, Glama, Grok Build Directory, MCP Servers, active curated GitHub lists, etc. — see [channel-radar.md](references/channel-radar.md)) auto-crawl `server.json` or recent GitHub pushes and render canonical `README.md` links back to the main site. | **1–2 small, genuinely useful read-only/calculator tools**, zero runtime dependencies, **plain `MIT` license**, synced `package.json` ↔ `server.json`, and a high-coverage **`README.md` (plus priority `i18n/` READMEs) deep-link table**. No `data/` scrubbing or sync scripts required. | Default for almost every site—especially when existing raw data is messy/scraped, or when nobody would copy a small table to build a site. |
| **Mode B: Open-Data Citation Magnet (Optional add-on)** | Adds **third-party web attribution links** on top of Mode A: developers and site builders copying a genuinely sought-after dataset add a credit link back to the main site under `CC BY 4.0`. | Everything in Mode A **plus** clean `data/json` + `data/csv` (CDN-ready), `LICENSE-DATA.md` (`CC BY 4.0` + web credit snippet), and `SOURCES.md`. | **Only** when the site *already* holds a clean, exclusive, non-scraped dataset that other builders genuinely reuse to build websites or tools. Never invent or scrape a dataset just to use `CC BY 4.0`. |

## Recover the brief and match scope

Identify the target website, canonical domain, top SEO landing pages to deep-link, priority locales, and whether Mode A or Mode B actually pays off.

- **Plan:** audit provenance/security red lines, pick Mode A vs Mode B with honest ROI reasoning, propose the **smallest viable 1–2 tool wrapper** (not a full product spec), map the canonical README deep-link targets, and return a **short, scannable brief** (target under ~1 screen; at most 2–3 real decisions). Do not modify project files, create repos, or publish.
- **Build & Audit:** scaffold the standalone package locally, implement the minimal working library + `stdio` MCP entrypoint + tests + `server.json` + deep-linked `README.md`, then pass `scripts/audit_asset.py --strict`. Keep everything local until publish authorization is granted.
- **Publish & Distribute:** requires **explicit owner authorization** before public GitHub repo creation/push, `npm publish --access public`, or `mcp-publisher publish`. Never publish with failing checks or dirty provenance.

## Stage 1: Hard provenance, security & anti-bloat gates

Enforce three gates before writing code or plans:

1. **Anti-bloat / ROI gate:**
   - Adding 5–6 complex tools, intricate edge-case math, or batch export pipelines does **not** earn more MCP-directory backlinks than 1–2 clean, accurate tools. Keep code small enough to build, test, and verify in ~1–2 hours, while ensuring every shipped tool is genuinely useful and accurate (never publish an empty spam shell).
   - Put the primary effort where backlink ROI actually lives: **clean `server.json` / npm metadata**, **README + `i18n/` canonical deep-link coverage**, and **downstream directory distribution via `backlink-builder`**.
2. **Data provenance & copyright gate (fail closed):**
   - *First-party / original / self-calibrated data:* safe for `MIT` or (in Mode B) `CC BY 4.0`.
   - *Permissive upstream open data (`MIT`, `CC0`, `CC-BY-4.0`, `ISC`):* only if explicitly needed and its original license/attribution is preserved in `SOURCES.md`; never re-license third-party data as your own copyright.
   - *Scraped competitor snapshots or copyleft/AGPL datasets:* **hard block**. Drop them completely rather than spending a day cleaning third-party tables—switch to **Mode A (pure MIT)** using clean original calculators or lightweight public metadata instead.
3. **Security & core-moat gate (fail closed):**
   - Never expose internal, admin, or bearer-token-protected `/api/mcp` endpoints, private credentials, `.env` files, or proprietary core assets (e.g., raw 3D models, paid workflows, raw user/feedback tables).
   - Default to offline/static-snapshot `stdio` execution (zero runtime load on the main site's origin server).

## Stage 2: Align manifest, licensing, and README deep-link matrix

Read [package-and-registry.md](references/package-and-registry.md) for exact templates.

1. **Official MCP Registry contract (`server.json` ↔ `package.json`):**
   - `package.json`: `"mcpName": "io.github.<owner>/<repo>"`, `"homepage": "https://<canonical-domain>/"`, `"repository"`, executable `"bin"` (`#!/usr/bin/env node`), `"keywords"` including `mcp` and `mcp-server`, `"license": "MIT"` in Mode A (or `"(MIT AND CC-BY-4.0)"` in Mode B).
   - `server.json`: official schema (`https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`), `name === package.json.mcpName`, `version === package.json.version`, **`description` ≤ 100 characters** (Official MCP Registry hard schema cap, enforced by `audit_asset.py`), `"websiteUrl"` set to canonical HTTPS origin, npm package with `"transport": { "type": "stdio" }`.
2. **README deep-link matrix (primary backlink surface):**
   - Downstream MCP aggregators render `README.md` directly. Include a crisp table mapping each topic/tool/entity group to its **exact canonical, indexable HTTP 200 landing pages** on the main site (never bare homepage only, never `noindex` URLs, and **zero `?utm_*` parameters** in open-source docs or code).
   - Add concise localized `i18n/README.<locale>.md` files for key active languages pointing only to live, indexable localized pages.
3. **GEO-ready tool responses:**
   - Return clean structured output plus the single relevant canonical deep link on the main site (verified live HTTP 200 path, no UTM clutter).
4. **Licensing files:**
   - Mode A: standard `MIT` `LICENSE` only.
   - Mode B (only when shipping original reusable `data/`): `LICENSE` (`MIT` code) + `LICENSE-DATA.md` (`CC BY 4.0` original data with concise web attribution link snippet) + `SOURCES.md`.

## Stage 3: Build and run deterministic pre-publish QA

Write minimal tests covering the tool functions and `stdio` JSON-RPC handshake (`initialize`, `tools/list`, `tools/call`). Before any public release, run:

```bash
python3 scripts/audit_asset.py <path-to-package-repo> --strict
```

Add `--check-urls` when live verification of `websiteUrl` and every README/`i18n/` deep link is authorized (checks all unique canonical URLs by default for HTTP 200, soft-404, login redirects, and `meta robots` / `X-Robots-Tag` `noindex`). Fix every error and warning before publishing.

## Stage 4: Publish and hand off directory distribution

Read [distribution-and-verification.md](references/distribution-and-verification.md) and [channel-radar.md](references/channel-radar.md) before external publishing.

Only after explicit owner authorization and green QA:

1. Push the public GitHub repo, set About `Website` to `https://<canonical-domain>/`, and add 10–15 accurate `topics` (including `mcp-server`, `model-context-protocol`).
   - **LobeHub zero-OAuth timing tip:** LobeHub's automated crawler scans recently pushed GitHub MCP repos every 30 minutes at `:00` and `:30` (~40–60s past the mark). Pushing the initial release (or a legitimate README/doc polish commit) between **`:20–:27`** or **`:50–:57`** captures automatic indexing without ever granting `lhm github connect` broad `repo`/`workflow`/`gist` GitHub OAuth write permissions.
2. Publish to npm (`npm publish --access public`) and smoke-test `npx -y <pkg>` from an empty directory.
3. Publish metadata to the Official MCP Registry (`mcp-publisher login github` → `mcp-publisher publish`) and verify `https://registry.modelcontextprotocol.io/servers/<url-encoded-mcpName>`.
4. **Handoff to `backlink-builder`:** consult [channel-radar.md](references/channel-radar.md) for current `$0` active MCP channels versus demoted dead/paid/star-gated traps, and hand off downstream MCP directory submissions, `awesome-mcp-servers` PR `merged_at` triage, and independent anonymous public-link verification to **`backlink-builder`** (when available).

## Stage 5: Report concisely with strict evidence boundaries

Keep reports brief and separate every milestone cleanly:

- **Local build & QA:** repo path, unit tests, `audit_asset.py --strict` pass.
- **Publish receipts:** GitHub URL, npm URL/version, Official MCP Registry URL.
- **Verified downstream placements:** only report MCP directories or third-party citations independently verified anonymously (publishing `server.json` does not guarantee immediate indexing on third-party aggregators).
- **SEO / GEO outcomes:** keep indexing, rankings, DR changes, and referral traffic unknown unless independently measured.
