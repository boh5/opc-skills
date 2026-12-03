# Publishing, Distribution & Verification

Read before executing Stage 4 (authorized external release) or planning downstream MCP directory distribution.

## Pre-publish gate

Do not create public repos or publish packages until all five checks pass locally:

1. **Data provenance audit:** zero scraped competitor files, zero unattributed third-party datasets, zero trademark misrepresentation.
2. **Security audit:** zero secrets, zero `.env` references, zero internal/authenticated admin MCP endpoints or private database schemas.
3. **Deterministic QA:** `python3 scripts/audit_asset.py <repo-dir> --strict` passes with exit code `0`.
4. **Functional tests:** package unit tests pass (`npm test`), and a local `stdio` smoke test confirms `initialize`, `tools/list`, and `tools/call` return valid JSON-RPC responses with zero stray logs on `stdout`.
5. **Explicit authorization:** owner explicitly approved creating/pushing the public GitHub repository, publishing to npm, and publishing to the Official MCP Registry.

## Publish sequence (order matters)

The Official MCP Registry verifies npm package ownership by fetching `package.json` from the public npm registry and checking `mcpName`. Always publish in this exact order:

### 1. Public GitHub repository
- Push the clean repository (with `LICENSE`, `LICENSE-DATA.md` if applicable, `SOURCES.md`, `server.json`, `README.md`, and optional `i18n/`).
- Set the GitHub repository **Website / Homepage** field to `https://<canonical-domain>/`.
- Set 10–20 accurate **Topics** (always include `mcp-server`, `model-context-protocol`, plus domain and data-format topics).
- **LobeHub 30-minute push window (zero OAuth):** LobeHub's automated crawler runs every 30 minutes at `:00` and `:30` (~40–60s past the mark) and ingests recently pushed GitHub MCP repos (`pushed_at` within the preceding ~30 min) rather than relying solely on the Official MCP Registry. Time the initial push (or a genuine README/doc polish commit if the initial release missed the tick) for **`:20–:27`** or **`:50–:57`**, then verify `https://market.lobehub.com/api/v1/plugins/<owner>-<repo>` and `curl -sL -A "Mozilla/5.0" "https://lobehub.com/mcp/<owner>-<repo>"` (Python `urllib` triggers HTTP `402` on `lobehub.com`). **Never authorize `lhm github connect` broad `repo`/`workflow`/`gist` GitHub write scopes.**

### 2. Public npm release
```bash
npm pack --dry-run      # verify only intended files ship (no .local, .env, or private scripts)
npm publish --access public
```
After npm propagation, verify cold execution from an empty temp directory:
```bash
npx -y <pkg-name>
```
(Send a minimal `initialize` JSON-RPC message over stdin and confirm clean startup.)

### 3. Official MCP Registry (`registry.modelcontextprotocol.io`)
Install or locate `mcp-publisher` (`brew install mcp-publisher` on macOS/Linux, or official binary), authenticate, and publish:
```bash
mcp-publisher login github
mcp-publisher publish
```
Verify the live registry entry independently:
- Check `https://registry.modelcontextprotocol.io/servers/<url-encoded-mcpName>` (or official registry search API) returns the published version and `websiteUrl`.
- Note: publishing under a GitHub organization namespace (`io.github.<org>/<name>`) requires org ownership or supported GitHub OIDC credentials.

## Downstream distribution (handoff to `backlink-builder`)

Publishing to GitHub + npm + Official MCP Registry triggers automatic crawling by many MCP/agent aggregators, though timing and coverage vary by host and are **never guaranteed**.

For proactive submission and verification on third-party directories, read [channel-radar.md](channel-radar.md) first (which separates recently verified `$0` / auto-indexed MCP channels from demoted dead, paid-only, forced-badge, and star-gated traps) and hand off to **`backlink-builder`** (so every submission follows deduplication, `$0`-free screening, anti-bot/CAPTCHA compliance, and ledger hygiene):

- **MCP & agent catalogs:** prioritize active `$0` / auto-indexed channels listed in [channel-radar.md](channel-radar.md) (such as LobeHub zero-OAuth push crawler, Glama auto-index, Grok Build Directory, MCP Servers, LibHunt, MCP.Directory, Agentalog) and re-verify live rules before submitting; skip demoted paid-only or shut-down sites unless their official terms change.
- **Curated GitHub lists** (e.g., `awesome-mcp-servers` or niche domain awesome-lists): per `backlink-builder`, inspect recent closed PR `merged_at` history and `CONTRIBUTING.md` before opening a PR so effort is not wasted on dead PR backlogs, forced reciprocal badges, or AI-agent star-gates.
- **Developer/craft/hobby communities:** share genuinely useful open data or tools only where community rules allow; never spam promotional links.

## Evidence & outcome boundaries

Keep each verification milestone strictly separate when reporting:

| Milestone | Required evidence | What it does NOT prove |
| --- | --- | --- |
| Local build & QA | `npm test` + `audit_asset.py --strict` pass output | Public availability or registry acceptance |
| GitHub / npm published | Live public repo URL and npm version URL | Official MCP Registry acceptance or downstream backlinks |
| Official MCP Registry live | Live `registry.modelcontextprotocol.io` record for `mcpName` | Automatic listing on every third-party MCP directory |
| Downstream directory / citation | Independently opened anonymous public page (HTML or zero-cookie rendered DOM) with checked `rel` and `noindex` status | Search indexing, DR gain, ranking lift, or referral traffic |
| SEO / GEO impact | First-party analytics, Search Console / Bing WMT backlink reports, or observed citations | Causal proof from the package alone |

## Maintenance & compounding

- Keep a repeatable `scripts/sync.*` helper to refresh static datasets from the main website's clean public data when coverage expands materially.
- Bump patch/minor versions cleanly across `package.json` and `server.json`, re-run tests + `audit_asset.py --strict`, publish to npm, and re-run `mcp-publisher publish` so registries stay current without spammy no-op churn.
