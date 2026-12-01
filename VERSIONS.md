# Component versions

OPC Skills uses semantic versions for the published suite and for each independently installable Skill. A suite release bumps `.codex-plugin/plugin.json`; each changed Skill bumps `metadata.version` in its own `SKILL.md`.

| Component | Version | Notes |
| --- | --- | --- |
| Plugin suite | `0.15.0` | Upgrades `promo-studio` (`0.3.0`) with a generic, project-agnostic organic short-form video production workflow (demand-first live catalog/event/seasonal topic sourcing, anti-corporate creator storytelling, offline-proof Remotion standards, high-contrast native domain closing pills, portable `build_video_timeline.py`, `generate_audio_bed.mjs`, and optional local MLX `generate_local_tts.py`, plus dual-sensory visual + mixed-audio QA via `promo_hub.py probe-media --extract-audio`); version metadata does not indicate a published release |
| `promo-studio` | `0.3.0` | Adds project-agnostic organic short-form video production playbook (`references/organic-short-video-production.md`), portable audio/timeline helpers (`scripts/build_video_timeline.py`, `scripts/generate_audio_bed.mjs`, `scripts/generate_local_tts.py`), demand-first live catalog topic sourcing, prominent native domain closing cards, and mandatory dual-sensory QA (`promo_hub.py probe-media --extract-audio`) alongside existing channel locks, UTM attribution, soft-404 URL checks, and `opc-promo-pack/v1` validation |
| `youtube-promoter` | `0.2.0` | Enforces `utm_source=youtube` on outbound product URLs (Line 1, description, pinned comment, community posts; preserving internal YouTube URLs) while matching canonical `verified_urls` in `scripts/check_youtube.py`, alongside Shorts/16:9/long-to-Shorts/Community Post packaging, thumbnail-title checks, and Studio guardrails |
| `x-promoter` | `0.2.0` | Enforces `utm_source=x` on outbound product URLs in `self_reply`, thread tweets, quote-tweets, listening replies, and profile bio while matching canonical `verified_urls` in `scripts/check_x.py`, preserving zero-link main tweets, 280 weighted char linting, and dual visibility checks |
| `reddit-promoter` | `0.3.0` | Adds minimal `?utm_source=reddit` attribution on permitted outbound product URLs (for mobile WebView-to-Safari referrer drop protection) while warning against bloated multi-param marketing strings and preserving strict zero-URL rules, `<200`-Karma anti-burst limits, and 5-minute `[ Removed by Reddit ]` circuit breakers |
| `tiktok-promoter` | `0.2.0` | Adds `utm_source=tiktok` profile bio link attribution guidance and optional `bio_url` validation in `scripts/check_tiktok.py` while keeping captions free of raw clickable URLs and DM bait |
| `pinterest-promoter` | `0.2.0` | Enforces `utm_source=pinterest` on `destination_url` (and any description product URLs) while matching canonical `verified_urls` in `scripts/check_pinterest.py` and keeping Fresh-Pin 7–14d pacing deduplicated on canonical UTM-free URLs |
| `reddit-warmup` | `0.2.1` | Adds signed-in shadowban hard probes (`/appeal` form state + bulk retroactive historical `removed_by_category: "reddit"` flips despite `is_suspended: false`), indefinite circuit-breaker halt with read-only recovery monitoring, `≤ 250`-character appeal drafting with mandatory reCAPTCHA human handoff, and snapshot-ref targeting on `/appeal` |
| `reddit-inbox` | `0.1.1` | Verifies browser window mode, reuses a dedicated task window when requested and checks rendered Chat rows before reporting coverage |
| `backlink-builder` | `0.4.0` | Adds guardrails for late-stage hidden waitlist and karma-gated free tiers, incidental `noindex` onboarding profiles, broken static GET-reload forms (`unknown_result`), async live-site queue checks, OAuth callback completion before navigation, and interrupted-run tab/receipt recovery |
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
