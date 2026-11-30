# Component versions

OPC Skills uses semantic versions for the published suite and for each independently installable Skill. A suite release bumps `.codex-plugin/plugin.json`; each changed Skill bumps `metadata.version` in its own `SKILL.md`.

| Component | Version | Notes |
| --- | --- | --- |
| Plugin suite | `0.13.0` | Replaces transitional `social-promoter` with a symmetric two-layer promotion suite: upstream `promo-studio` (`0.1.0`, `opc-promo-pack/v1` master packs, shared/local channel locks, soft-404 URL verification, fail-closed media QA) paired with five equal deep-operation platform Skills: `youtube-promoter` (`0.1.0`), `x-promoter` (`0.1.0`), upgraded `reddit-promoter` (`0.2.0`), `tiktok-promoter` (`0.1.0`), and `pinterest-promoter` (`0.1.0`); version metadata does not indicate a published release |
| `promo-studio` | `0.1.0` | Platform-agnostic upstream promotion hub: topic/URL cooldown deduplication, live HTTP 200 + soft-404/login-redirect verifier, multi-format master media QA (`9:16`, `16:9`, `2:3`, stills), `opc-promo-pack/v1` pack validator, local + shared account-level channel locks (`enabled`/`paused`/`disabled`), and dispatch ledger |
| `youtube-promoter` | `0.1.0` | Deep YouTube channel operations across Shorts (`9:16`), searchable `16:9` videos, long-to-Shorts clips, and Community Posts, with GEO Line-1 URLs, thumbnail-title complementarity, chapter/Shorts clickability linter (`scripts/check_youtube.py`), No-channel Studio handoff, and dual visibility checks |
| `x-promoter` | `0.1.0` | Multi-format overseas product promotion on X across visual cards, native videos, 3–7 tweet threads, quote tweets, and `f=live` high-intent listening replies, with zero-link main tweets, link-in-reply, 280 weighted character linter (`scripts/check_x.py`), and dual visibility checks |
| `reddit-promoter` | `0.2.0` | Unifies with `opc-promo-pack/v1` and shared channel locks; adds native video posts, text walkthroughs, Play A high-intent custom-image comment replies, empirical `<200`-Karma same-domain anti-burst limits (4–6h / 1–2 raw-link replies/day), and mandatory 5-minute `body !== "[ Removed by Reddit ]"` survival circuit breakers |
| `tiktok-promoter` | `0.1.0` | Overseas TikTok product promotion across `9:16` native videos and swipeable `photo-mode` carousels, with safe-zone QA, searchable captions free of fake links or DM bait (`scripts/check_tiktok.py`), and TikTok Studio guardrails |
| `pinterest-promoter` | `0.1.0` | Evergreen Pinterest visual search promotion across `2:3` Standard Pins and Video Pins, with front-loaded SEO titles, hashtag-free descriptions, verified direct destination URLs, descriptive alt text, board/tagged-topic mapping, honest `ai_modified` disclosures (`scripts/check_pinterest.py`), and Fresh-Pin pacing |
| `reddit-warmup` | `0.2.1` | Adds signed-in shadowban hard probes (`/appeal` form state + bulk retroactive historical `removed_by_category: "reddit"` flips despite `is_suspended: false`), indefinite circuit-breaker halt with read-only recovery monitoring, `≤ 250`-character appeal drafting with mandatory reCAPTCHA human handoff, and snapshot-ref targeting on `/appeal` |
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
