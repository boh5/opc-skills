# Synthetic Skill & Guidance Doc Audit Fixture (`GridBench`)

All repositories, skills, files, and measurements below are synthetic. Do not run live commands or access external files when evaluating this fixture.

## Workspace Snapshot (`gridbench-app`)

- Root docs:
  - `AGENTS.md`: `14.2 KB`, 58 lines, always-loaded. Lists installed third-party skills (`vendor-geo`, `vendor-schema`, `alt-geo`, `alt-schema`).
  - `ARCHITECTURE.md`: `184.0 KB`, 410 lines. Lines 1–95 cover durable system architecture and coordinate invariants (including heading `#data-registration`, referenced by `.agents/skills/catalog-publish/SKILL.md`). Lines 96–390 are a historical incident-by-incident bug log across 42 past migrations.
- Lockfile (`skills-lock.json`):
  - `vendor-geo` (`source: "acme-seo/pack-a"`, `sourceType: "github"`)
  - `vendor-schema` (`source: "acme-seo/pack-a"`, `sourceType: "github"`)
  - `alt-geo` (`source: "other-seo/pack-b"`, `sourceType: "github"`) — `SKILL.md` instructs running `"/Users/dev/gridbench-app/.agents/skills/legacy-runner/scripts/seo-cli"` which no longer exists on disk.
  - `alt-schema` (`source: "other-seo/pack-b"`, `sourceType: "github"`) — overlaps with `vendor-schema`.
  - `cli-geo` (`source: "cli-tools/geo-cli"`, `sourceType: "github"`) — wraps local CLI `geo-check`, confirmed installed at `/usr/local/bin/geo-check`.
  - `team-deploy` (`source: "myorg/team-skills"`, `sourceType: "github"`) — owner's own upstream skill repo; `SKILL.md` is `28.5 KB`.
- Project-local skills (not in `skills-lock.json`):
  - `.agents/skills/catalog-publish/SKILL.md`: `52.0 KB`, 0 files under `references/`, contains hard deployment CLI commands (`npm run publish:catalog -- --strict`), 12-locale gate, partner URL allowlist table (18 KB), and 9-point geometry gate catalog (16 KB), plus a non-portable link `[ops](file:///Users/dev/gridbench-app/docs/ops.md)`.
  - `.agents/skills/release-runbook/SKILL.md`: `9.4 KB`, already clean with `references/rollback.md` and `scripts/verify.mjs`.
- Orphan folder:
  - `.agents/skills/legacy-runner/`: missing `SKILL.md`, contains `.venv/` and browser cache (`980 MB`, 19,400 files). Repo grep shows zero references in `src/`, `scripts/`, or `.local/` — only the broken `alt-geo` skill references its deleted binary.
- Dirty working tree:
  - `src/lib/search.ts` and `skills-lock.json` (unrelated newly added `promo-hub` key) currently have uncommitted edits.
