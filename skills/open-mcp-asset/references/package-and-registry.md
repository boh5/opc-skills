# Package, Licensing & MCP Registry Blueprint

Read during Stage 2 (architecture & scaffolding) to align `package.json`, `server.json`, dual licensing, provenance records, and README deep links.

## Recommended repository layout

```text
<package-name>/
├── bin/
│   └── <package-name>.js      # #!/usr/bin/env node — stdio MCP server entrypoint
├── data/
│   ├── json/*.json            # Clean structured datasets (CDN-ready via jsDelivr)
│   └── csv/*.csv              # Matching CSV exports for non-JS users
├── src/
│   ├── index.js               # Zero-dependency ESM library exports
│   ├── index.d.ts             # TypeScript declarations
│   └── mcp.js                 # MCP JSON-RPC 2.0 tool handlers (stdio)
├── i18n/                      # Optional localized READMEs for real target markets
│   └── README.<locale>.md
├── scripts/
│   └── sync.mjs               # Optional repeatable sync from main-site public data
├── test/
│   └── index.test.js          # Library + stdio MCP protocol tests (node --test)
├── package.json
├── server.json                # Official MCP Registry manifest
├── LICENSE                    # MIT (code)
├── LICENSE-DATA.md            # CC BY 4.0 (original compiled data + web credit snippet)
├── SOURCES.md                 # Per-dataset provenance, license & accuracy tier
└── README.md                  # Canonical deep-link table + JS/CDN/MCP quickstart
```

## `package.json` contract

Key requirements for npm + Official MCP Registry ownership verification:

```json
{
  "name": "<pkg-name>",
  "version": "1.0.0",
  "description": "<Concise factual summary of dataset, library, and MCP server>",
  "keywords": [
    "<domain-term-1>",
    "<domain-term-2>",
    "open-data",
    "mcp",
    "mcp-server"
  ],
  "homepage": "https://<canonical-domain>/",
  "repository": {
    "type": "git",
    "url": "git+https://github.com/<owner>/<repo>.git"
  },
  "bugs": {
    "url": "https://github.com/<owner>/<repo>/issues"
  },
  "license": "(MIT AND CC-BY-4.0)",
  "author": "<Brand Name> (https://<canonical-domain>)",
  "mcpName": "io.github.<owner>/<repo>",
  "type": "module",
  "main": "./src/index.js",
  "types": "./src/index.d.ts",
  "exports": {
    ".": {
      "types": "./src/index.d.ts",
      "default": "./src/index.js"
    },
    "./data/*": "./data/*",
    "./package.json": "./package.json"
  },
  "bin": {
    "<pkg-name>": "bin/<pkg-name>.js"
  },
  "files": [
    "bin",
    "src",
    "data",
    "LICENSE",
    "LICENSE-DATA.md",
    "SOURCES.md"
  ],
  "engines": {
    "node": ">=18"
  },
  "scripts": {
    "test": "node --test"
  }
}
```

Rules:
- `mcpName` **must** match `server.json` `"name"` byte-for-byte. When authenticating `mcp-publisher` via GitHub, use `io.github.<github-user-or-org>/<server-name>`.
- If the package ships code/calculators only (no `data/`), use `"license": "MIT"` and omit `LICENSE-DATA.md`.
- Keep runtime dependencies minimal (zero dependencies for pure data/calculators is ideal so `npx -y <pkg>` starts instantaneously without supply-chain bloat).

## `server.json` contract (Official MCP Registry)

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.<owner>/<repo>",
  "title": "<Human-Readable Package Title>",
  "description": "<Short action-oriented description of what tools the MCP server provides>",
  "websiteUrl": "https://<canonical-domain>/",
  "repository": {
    "url": "https://github.com/<owner>/<repo>",
    "source": "github"
  },
  "version": "1.0.0",
  "packages": [
    {
      "registryType": "npm",
      "identifier": "<pkg-name>",
      "version": "1.0.0",
      "transport": {
        "type": "stdio"
      }
    }
  ]
}
```

Rules:
- Keep `server.json` `"version"` and `packages[0].version` synced with `package.json` `"version"` on every release.
- Verify the current official schema URL if the MCP Registry publishes a newer stable schema revision before release.

## Dual-license & provenance templates

### `LICENSE-DATA.md` (only for original / self-calibrated data)

State clearly:
1. Original compiled data in `data/` is licensed under **CC BY 4.0** (`https://creativecommons.org/licenses/by/4.0/`).
2. Suggested web attribution snippet (short, natural, no spammy keyword stuffing):
   ```text
   Data: <package-name> by <Brand Name> (https://<canonical-domain>/)
   ```
   > Where attribution appears on a web page, link "<Brand Name>" to `https://<canonical-domain>/`.
3. **Explicit exceptions:** list every file derived from an upstream permissive dataset (e.g., MIT or CC0), note that CC BY 4.0 does not override upstream terms, and point to `SOURCES.md`.

### `SOURCES.md` & trust tiers

Every dataset entry should record its exact origin, license, verification date, and accuracy tier (such as `official`, `measured`, `cross-checked`, `calibrated`, `community`, or `approximate`), plus trademark disclaimers where brand names/codes belong to third parties.

**Hard red line:** never commit scraped competitor databases or copyrighted proprietary tables without verified redistribution rights.

## README deep-link & MCP tool design

### 1. Canonical deep-link table in `README.md`
Map each included dataset or calculator row to the matching canonical page on the main website:

| Dataset / Capability | Coverage | Raw Files | Interactive Tool / Reference |
| --- | --: | --- | --- |
| `<Topic / Spec A>` | `<N>` | `[JSON](data/json/a.json)` · `[CSV](data/csv/a.csv)` | `[Descriptive Tool Name](https://<domain>/<canonical-slug-a>)` |
| `<Topic / Spec B>` | `<N>` | `[JSON](data/json/b.json)` · `[CSV](data/csv/b.csv)` | `[Descriptive Tool Name](https://<domain>/<canonical-slug-b>)` |

- Include ready-to-copy CDN links (`https://cdn.jsdelivr.net/npm/<pkg>@1/data/json/...`), `npm install`, `claude mcp add <name> -- npx -y <pkg>`, and standard JSON `mcpServers` config for Claude Desktop / Cursor / VS Code.
- Never append `?utm_source=...` or tracking parameters to links inside open-source code, datasets, or `README.md`.

### 2. Minimal, high-signal MCP tools (3–6 focused tools)
Design tools around exact user/developer questions that LLMs get wrong from memory:
- `list_<entities>` / `search_<entities>`: discovery over the clean catalog.
- `get_<entity>`: exact lookup with normalized codes/aliases.
- `calculate_<metric>` / `convert_<unit>` / `compare_<pair>`: deterministic domain math returning structured values + **one canonical deep link** to the interactive tool or comparison page on the main site.
- Handle JSON-RPC 2.0 `initialize`, `notifications/initialized`, `tools/list`, and `tools/call` cleanly over `stdin`/`stdout` (write diagnostics only to `stderr`, never pollute `stdout`).
