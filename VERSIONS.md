# Component versions

OPC Skills uses semantic versions for the published suite and for each independently installable Skill. A suite release bumps `.codex-plugin/plugin.json`; each changed Skill bumps `metadata.version` in its own `SKILL.md`.

| Component | Version | Notes |
| --- | --- | --- |
| Plugin suite | `0.32.2` | Patches `site-bug-patrol` (`0.1.2`) so normal Dokploy SIGTERM rollouts (`ExitCode: 143`, `FailingStreak: 0`, pre-stop probes `0`) are not misclassified when Docker marks stopped containers `unhealthy`, and expands default scanner-noise filters (`/application.env`, `/env.backup`, `/wp-config`, `/aws_credentials.ini`, `/buildspec.yml`, `/_netrc`); version metadata does not indicate a published release |
| `site-seo-loop` | `0.1.1` | Tightens routing-only `description` frontmatter; preserves API-first first-party SEO loop (`seo_loop.py`), GSC/sitemap/HTML/schema drift checks, optional GA4/CrUX/Umami/Cloudflare `cf sql` bot logs, and local 28-day ledger |
| `site-bug-patrol` | `0.1.2` | Fixes SIGTERM deploy rollout false positives when Docker marks stopped containers `unhealthy` with `FailingStreak: 0` and expands default credential/config scanner-noise filters (`/application.env`, `/env.backup`, `/wp-config`, `/aws_credentials.ini`, `/buildspec.yml`, `/_netrc`) |
| `deep-proposal` | `0.1.1` | Tightens routing-only `description` frontmatter; preserves research-first architecture and product proposal workflow without mutating production code |
| `ship-flow` | `0.1.1` | Tightens routing-only `description` frontmatter; preserves end-to-end engineering delivery workflow (worktree, root-cause fix, self-authored skill sync, independent review, real-browser QA, preview/PR release) |
| `product-ux-design` | `0.1.1` | Tightens routing-only `description` frontmatter; preserves zero-doc web product UX and dual-audience SEO/AI documentation design workflow |
| `site-analytics-setup` | `0.1.1` | Tightens routing-only `description` frontmatter; preserves GA4 and Umami v3+ setup standardization and cross-tool discrepancy reconciliation |
| `promo-studio` | `0.8.1` | Tightens routing-only `description` frontmatter; preserves cross-project shared-account pacing (`account-pacing-set`/`account-pacing-clear`), 7-channel orchestration, `accounts.json` bindings, `probe-media`, and dual-sensory QA |
| `instagram-promoter` | `0.2.2` | Tightens routing-only `description` frontmatter; preserves Shared Personal Account Protocol, anti-ban maturity pacing, `prepare-only`/human-click default, `4:5` Carousels, watermark-free `9:16` Reels, and `check_instagram.py` |
| `xiaohongshu-promoter` | `0.2.2` | Tightens routing-only `description` frontmatter; preserves Shared Personal Account Protocol, anti-ban maturity pacing, `prepare-only`/Draft Box default, `3:4` Image Notes, `check_xiaohongshu.py`, and full-chain zero-redirect compliance |
| `youtube-promoter` | `0.5.1` | Tightens routing-only `description` frontmatter; preserves onboarding-first Google login email + channel/Brand Account binding, Frame-0 hooks, brand-search CTAs, exact `PUBLIC` Studio selectors, and GEO Line-1 URLs |
| `x-promoter` | `0.5.2` | Tightens routing-only `description` frontmatter; preserves `accounts.json` `@handle` binding, `native-video` default, `visual-card` fallback, `listening-reply` outreach, DraftJS clipboard-paste URL, and Search Ban safeguards |
| `reddit-promoter` | `0.4.2` | Tightens routing-only `description` frontmatter; preserves `accounts.json` binding, `prepare-only` human-click default, CQS/account maturity gates, clean UTM-free canonical URLs, and 5-min silent-removal checks |
| `tiktok-promoter` | `0.4.2` | Tightens routing-only `description` frontmatter; preserves `accounts.json` binding, video-first `9:16` MP4 priority (`photo-mode` fallback), full-chain zero-URL/zero-domain gates in `check_tiktok.py`, and link-free comments |
| `pinterest-promoter` | `0.3.2` | Tightens routing-only `description` frontmatter; preserves `accounts.json` binding, mandatory Domain Claim pre-flight, URL-shortener blocking in `check_pinterest.py`, Fresh-Pin pacing, and authentic non-AI visual preference |
| `reddit-warmup` | `0.2.2` | Tightens routing-only `description` frontmatter; preserves signed-in shadowban hard probes, indefinite circuit-breaker halt, appeal drafting with reCAPTCHA handoff, and warmup ledger tracking |
| `reddit-inbox` | `0.1.1` | Verifies browser window mode, reuses a dedicated task window when requested and checks rendered Chat rows before reporting coverage |
| `backlink-builder` | `0.9.0` | Adds pre-OAuth live-listing outbound-link screening (`no_outbound_link`), consent-checkbox reciprocal-link fine-print checks contradicting optional-badge hero copy, Step-2 multi-year draft backlog checks undisclosed on `/pricing`/`llms.txt`, anonymous `meta robots` screening for conditional `noindex,follow` engagement-gated launch boards, paid-indexing-wall screening (`paid_indexing_wall`), and a refreshed `2026-12-06` [channel-radar.md](skills/backlink-builder/references/channel-radar.md) |
| `open-mcp-asset` | `0.3.0` | Adds dated [channel-radar.md](skills/open-mcp-asset/references/channel-radar.md) (active `$0` / auto-indexed MCP catalogs vs. demoted dead/paid/star-gated/badge-gated blacklist), documents LobeHub's verified 30-minute zero-OAuth GitHub push ingestion window (`:20–:27` / `:50–:57` + `market.lobehub.com` API & browser-UA verification without granting `repo`/`workflow` OAuth), and upgrades `scripts/audit_asset.py` to enforce the Official MCP Registry `<= 100`-character `server.json` `description` cap, remove the silent 25-URL truncation cap in `--check-urls`, and fail on `meta robots` / `X-Robots-Tag` `noindex` pages |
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
