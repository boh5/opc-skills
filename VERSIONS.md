# Component versions

OPC Skills uses semantic versions for the published suite and for each independently installable Skill. A suite release bumps `.codex-plugin/plugin.json`; each changed Skill bumps `metadata.version` in its own `SKILL.md`.

| Component | Version | Notes |
| --- | --- | --- |
| Plugin suite | `0.8.0` | Adds Reddit inbox triage, reply drafts and verification of authorized sends; version metadata does not indicate a published release |
| `reddit-inbox` | `0.1.1` | Verifies browser window mode, reuses a dedicated task window when requested and checks rendered Chat rows before reporting coverage |
| `backlink-builder` | `0.1.0` | Qualifies social tips and competitor referring pages, deduplicates submissions, respects the authorized budget and separates receipts, public links and search outcomes |
| `everyday-human-explainer` | `2.3.0` | Adds reusable upper-caption typography, semantic pagination, sparse warm-color emphasis and stable composition avoidance; preserves source-first adaptation, series identity and audio-driven editing |
| `ai-tech-topic-scout` | `0.7.0` | Prioritizes material for sharp judgments, informative facts and worthwhile discoveries, preserving support and inference boundaries |
| `x-post-writer` | `0.31.0` | Drafts meaning directly with optional voice examples, checks reader comprehension and supports actual demos or experiments when they improve the post |
| `product-opportunity-finder` | `0.1.0` | Discovers understandable product opportunities from current social, community, product, and market signals, audits alternatives and success paths, and returns a ranked entry decision |
| `seo-idea-finder` | `1.0.0` | Defaults to solo-maintainable, SEO-led opportunities supporting at least 100,000 independently useful pages and a verified product gap; explicit selection criteria can override defaults |
| `site-opportunity-scout` | `0.2.0` | Site, operator, acquisition, and reproducibility audit |
| `keyword-demand-validator` | `0.2.0` | Demand, intent, trend, and metric-boundary validation |
| `serp-competition-auditor` | `0.2.0` | Query-level SERP, operator, page, and entry-thesis audit |
| `solo-business-evaluator` | `1.0.0` | Audits the 100,000-useful-page default, data/content capacity, and build, maintenance, acquisition labor and economics at target scale |

## Version policy

- Patch: wording, examples, or fixes that do not intentionally change the decision contract.
- Minor: new behavior, reference material, output fields, or compatible guardrails.
- Major: renamed Skills, removed behavior, incompatible inputs/outputs, or materially different decision semantics.

The Skills CLI can install from a branch or repository state without a GitHub tag. These versions document component behavior; release tags are still useful when users need a reproducible source revision.
