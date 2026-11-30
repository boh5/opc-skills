# Component versions

OPC Skills uses semantic versions for the published suite and for each independently installable Skill. A suite release bumps `.codex-plugin/plugin.json`; each changed Skill bumps `metadata.version` in its own `SKILL.md`.

| Component | Version | Notes |
| --- | --- | --- |
| Plugin suite | `0.12.0` | Adds `social-promoter` `0.1.0` for repeatable overseas multi-platform product promotion kits across YouTube (Shorts/Video), X (Twitter), and companion short-video/social channels with live HTTP 200 URL verification, visual/video QA, deterministic copy linting, SQLite topic/URL cooldown ledgers, and review-gated publishing boundaries; version metadata does not indicate a published release |
| `social-promoter` | `0.1.0` | Initial release: project-agnostic overseas product promotion workflow for YouTube Shorts/Video, X (native media + link-in-reply), and optional Threads/TikTok/Instagram Reels, backed by stdlib `scripts/promo_kit.py` (ledger, live URL checker, X weighted length & GEO/anti-AI linter, ffprobe/PNG media prober, Markdown kit renderer), verbatim review translations, and dual creator/logged-out verification |
| `reddit-warmup` | `0.2.1` | Adds signed-in shadowban hard probes (`/appeal` form state + bulk retroactive historical `removed_by_category: "reddit"` flips despite `is_suspended: false`), indefinite circuit-breaker halt with read-only recovery monitoring, `≤ 250`-character appeal drafting with mandatory reCAPTCHA human handoff, and snapshot-ref targeting on `/appeal` |
| `reddit-promoter` | `0.1.1` | Clarifies routing separation from `reddit-warmup`; plans, drafts, prepares and publishes authorized value-first Reddit posts with subreddit rule/pacing checks, verbatim review translations, browser composer guardrails and separate author/logged-out visibility verification |
| `reddit-inbox` | `0.1.1` | Verifies browser window mode, reuses a dedicated task window when requested and checks rendered Chat rows before reporting coverage |
| `backlink-builder` | `0.3.0` | Adds screening for GitHub awesome-list `merged_at` merge health, soft-paywall waitlists, forced third-party upvoting gates, mandatory newsletter-on-login, ID verification walls, proof-of-work challenges, multi-tier default plan verification, form-scoped submit hygiene and post-submit promote-token omission |
| `everyday-human-explainer` | `2.4.0` | Adds video-script-over-paper-report guardrails: require reading verbatim source/transcript before benchmarking or rewriting, strip paper-citation phrasing, keep visual causal bridges and concise 2–3 highlight details, and end cleanly without essay-style recap padding; preserves source-first adaptation, upper-caption defaults, series identity and audio-driven editing |
| `ai-tech-topic-scout` | `0.7.0` | Prioritizes material for sharp judgments, informative facts and worthwhile discoveries, preserving support and inference boundaries |
| `x-post-writer` | `0.31.0` | Drafts meaning directly with optional voice examples, checks reader comprehension and supports actual demos or experiments when they improve the post |
| `product-opportunity-finder` | `0.1.0` | Discovers understandable product opportunities from current social, community, product, and market signals, audits alternatives and success paths, and returns a ranked entry decision |
| `seo-idea-finder` | `1.1.0` | Sizes real search demand and comparable organic traffic before deep dataset audits; actively uses compliant available traffic/keyword surfaces, blocks unquantified evergreen demand and `N/A`-comparable false whitespace, and separates head-term demand from target-template queries |
| `site-opportunity-scout` | `0.3.0` | Checks accessible traffic surfaces before leaving traffic unknown, inspects organic share and seasonality, and refuses to cite `N/A`/tiny comparables as SEO demand proof |
| `keyword-demand-validator` | `0.3.0` | Checks accessible authorized or public demand surfaces before marking volume unquantified, separates head-term from target-page cluster demand, and treats `N/A`-traffic comparables as a warning rather than demand proof |
| `serp-competition-auditor` | `0.2.0` | Query-level SERP, operator, page, and entry-thesis audit |
| `solo-business-evaluator` | `1.2.0` | Requires evidenced search-demand scale before build/scale recommendations and keeps unquantified evergreen demand or `N/A`-only comparables out of `Build now` |

## Version policy

- Patch: wording, examples, or fixes that do not intentionally change the decision contract.
- Minor: new behavior, reference material, output fields, or compatible guardrails.
- Major: renamed Skills, removed behavior, incompatible inputs/outputs, or materially different decision semantics.

The Skills CLI can install from a branch or repository state without a GitHub tag. These versions document component behavior; release tags are still useful when users need a reproducible source revision.
