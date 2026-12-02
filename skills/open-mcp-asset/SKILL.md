---
name: open-mcp-asset
description: Design, build, license, audit, and publish an open-source dataset, zero-dependency utility library, and stdio MCP server (GitHub + npm + Official MCP Registry) as a durable backlink and GEO asset for an existing website. Use standalone or when backlink-builder surfaces a linkable_asset_gap; do not use for routine directory form submissions or general SEO keyword research.
metadata:
  version: "0.1.0"
---

# Open MCP Asset

Turn an existing website's domain knowledge, calibrated reference data, or deterministic calculators into a small, independently useful open-source package + `stdio` MCP server published to **GitHub**, **npm**, and the **Official MCP Registry** (`registry.modelcontextprotocol.io`). Even a low-star repository can earn durable attribution links, automatic MCP-aggregator listings, and AI-agent deep-link citations (GEO) when it solves a real lookup/calculation need cleanly.

## Recover the brief and match scope

Use the conversation and project codebase to identify the target website, canonical domain, audience languages, candidate structured data or deterministic utilities, and authorization boundaries. Ask only for missing decisions that change the package or publication target.

Match the requested mode:

- **Plan:** audit the project's data provenance and security boundaries, choose the sharpest wedge, map canonical deep-link targets, and return a concrete package + MCP design. Do not create public repositories or publish anything.
- **Build & Audit:** scaffold or update the standalone package locally, implement data files, library functions, `stdio` MCP tools, dual-license files, `server.json`, `README.md`, and unit tests, then run `scripts/audit_asset.py` and the package's own tests. Keep everything local unless publishing was explicitly authorized.
- **Publish & Distribute:** requires **explicit owner authorization** for each external publishing step (public GitHub repo creation/push, `npm publish --access public`, `mcp-publisher publish`, or directory/PR submissions). Never publish with unverified credentials, dirty provenance, or failing deterministic checks.

## Stage 1: Select a defensible wedge and pass the provenance/security gate

Pick a narrow, zero-maintenance capability where LLMs frequently hallucinate or developers otherwise re-scrape messy tables:

- Calibrated reference tables (color palettes, unit/size charts, standardized specs, public catalog metadata).
- Deterministic domain calculators (conversion math, sizing/material estimators, sightline/distance/compatibility rules) paired with canonical deep links to the main website's interactive tools or entity pages.
- Single-package triple utility: raw `data/json` + `data/csv` (CDN-linkable via jsDelivr), zero-dependency JS/TS library, and `npx -y <pkg>` local `stdio` MCP server.

Enforce two hard gates **before** drafting code or data:

1. **Data provenance & copyright gate (fail closed):** classify every dataset source before including it:
   - *First-party / original / self-calibrated data:* eligible for `CC BY 4.0` attribution licensing in `LICENSE-DATA.md`.
   - *Permissive upstream open data (`MIT`, `CC0`, `CC-BY-4.0`, `ISC`):* allowed only when its original license and source attribution are preserved verbatim in `SOURCES.md` and `LICENSE-DATA.md`; never re-label third-party data as your own copyright.
   - *Scraped competitor snapshots or unverified third-party tables:* **hard block**. Exclude them from the open repository or replace them with cleanly sourced data before release. Never slap `CC BY 4.0` on scraped competitor data.
2. **Security & core-moat gate (fail closed):**
   - Never expose internal, admin, or bearer-token-protected `/api/mcp` endpoints, private credentials, `.env` values, or raw database dumps.
   - Do not give away proprietary core media/rendering assets or paid product moats; ship lightweight public metadata, reference specs, and deterministic calculators that naturally send users to the main website for interactive editing, visualization, or full catalogs.
   - Default to an offline/static-snapshot `stdio` MCP server (zero runtime load on the origin server). If a read-only public API endpoint is called optionally, enforce timeouts, clean User-Agent, and zero private tokens.

## Stage 2: Design the package, licensing, and deep-link architecture

Read [package-and-registry.md](references/package-and-registry.md) for exact file layouts, `server.json` / `package.json` contracts, dual-license text, and MCP tool patterns.

Every package must align four linked surfaces:

1. **Dual license + provenance transparency:**
   - Code under `MIT` (`LICENSE`) to keep adoption friction near zero.
   - Original compiled data under `CC BY 4.0` (`LICENSE-DATA.md`) with a short copy-ready web attribution snippet pointing to the canonical site URL, plus explicit exceptions for any third-party open data.
   - `SOURCES.md` documenting provenance and an honest trust/accuracy status per dataset (`official`, `measured`, `cross-checked`, `calibrated`, `community`, `approximate`).
2. **Official MCP Registry contract (`server.json` ↔ `package.json`):**
   - `package.json` declares `"mcpName": "io.github.<owner>/<repo>"` (or verified DNS namespace), `"homepage": "https://<canonical-domain>/"`, `"repository"`, `"bin"`, `"keywords"` (including `mcp` and `mcp-server`), and valid SPDX `"license"` (e.g. `"(MIT AND CC-BY-4.0)"`).
   - `server.json` uses the official schema (`https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`), matches `name === package.json.mcpName`, matches `version === package.json.version`, sets `"websiteUrl"` to the canonical HTTPS domain, and declares the npm package with `"transport": { "type": "stdio" }`.
3. **Canonical deep-link matrix in `README.md` (and optional `i18n/`):**
   - Downstream MCP aggregators render `README.md` verbatim. Include a clean table mapping each dataset/tool to its **exact canonical landing page** on the main site (category/tool/reference pages, not only the bare homepage) using descriptive, natural anchor text.
   - Add localized `i18n/README.<locale>.md` files only for real, maintained non-English markets where the website actually serves translated landing pages; link each localized README to its matching localized URLs.
   - Keep open-source code, JSON/CSV data, and README documentation **free of UTM/tracking query spam** (`?utm_source=...`).
4. **GEO-ready MCP tool outputs:**
   - Return concise, structured data plus the relevant canonical entity/tool URL on the main site (only live verified HTTP 200 URLs; never invent paths or marketing fluff).

## Stage 3: Build and pass deterministic pre-publish QA

Write clean unit tests for both the library functions and the `stdio` MCP protocol handshake/tool calls (`initialize`, `tools/list`, `tools/call`). Before any public push or registry publish, run the bundled deterministic auditor:

```bash
python3 scripts/audit_asset.py <path-to-package-repo>
```

Use `--strict` before publishing (treats warnings such as missing deep links or missing `SOURCES.md` as failures) and `--check-urls` when live HTTP 200 verification of `websiteUrl` / README links is authorized. Fix every failure (`mcpName`/version drift, missing executable shebang, missing license/provenance files, broken relative links, UTM clutter, or accidental secret/internal-API leaks) before proceeding.

## Stage 4: Publish and hand off distribution

Read [distribution-and-verification.md](references/distribution-and-verification.md) before executing external publish steps.

Only after explicit owner authorization and green QA checks:

1. Create/push the public GitHub repository, set the repository About `homepage` URL, and add 10–20 accurate GitHub `topics` (including `mcp-server`, `model-context-protocol`, and domain terms).
2. Publish to npm (`npm publish --access public`) and verify `npx -y <pkg>` runs cleanly outside the repo.
3. Authenticate and publish metadata to the Official MCP Registry (`mcp-publisher login github` → `mcp-publisher publish`), then verify the live registry record at `https://registry.modelcontextprotocol.io/servers/<mcpName>`.
4. **Handoff to `backlink-builder`:** once the repository and Official MCP Registry record are live, downstream MCP directory submissions (LobeHub, Glama, Smithery, MCP.so, PulseMCP, curated `awesome-mcp-servers` PRs with `merged_at` health checks) and independent anonymous public-link verification belong to the **`backlink-builder`** workflow (when available) so receipts, deduplication, and public-link evidence stay in one ledger.

## Stage 5: Compound and report with evidence boundaries

Separate every outcome cleanly in your report:

- **Built & audited locally:** package path, unit tests run, and `audit_asset.py` result.
- **Published receipts:** GitHub repo URL, npm package URL/version, Official MCP Registry URL.
- **Downstream listings & citations:** only report MCP directories or third-party sites actually verified anonymously (never assume publishing `server.json` guarantees immediate indexing on third-party aggregators).
- **SEO / GEO outcomes:** keep indexing, rankings, DR changes, AI-search citations, and referral visits unknown unless independently measured.

To compound cleanly over time, include a repeatable sync script (`scripts/sync.*`) so major main-site catalog updates can ship as honest patch releases (`1.0.x`), keeping data fresh and prompting registries to re-index legitimately.
