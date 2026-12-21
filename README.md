# OPC Skills

OPC Skills is an open-source collection of agent Skills for one-person companies and small teams. It combines product-opportunity and SEO research with zero-friction product UX and dual-audience SEO/AI content design, research-first engineering proposals (`deep-proposal`) and verified end-to-end delivery (`ship-flow`), GA4 + self-hosted Umami site analytics standardization, backlink acquisition, source-backed AI/technology topic discovery, X writing, modular multi-platform product promotion (`promo-studio` + dedicated YouTube, X, Reddit, TikTok, Pinterest, Instagram, Threads, and Xiaohongshu promoters), Reddit account warmup, Reddit inbox triage, and illustrated explainer video production. A promising signal is not proof of a profitable market, and a popular headline is not proof of its claims.

[简体中文](README.zh-CN.md)

## Included skills

| Skill | Role |
| --- | --- |
| `product-opportunity-finder` | Broad entry point. Finds understandable differentiated products from current social, developer, community, launch, and product signals, then audits alternatives, success paths, execution, and distribution. |
| `seo-idea-finder` | Self-contained end-to-end entry point. Mines observed site, page, query, customer-job, or change records until the requested number of opportunities passes a practical admission gate. |
| `site-opportunity-scout` | Reverse-engineers small or growing sites without confusing estimated traffic, owner claims, and verified facts. |
| `keyword-demand-validator` | Validates keyword demand, trend, intent, and click potential while preserving metric boundaries. |
| `serp-competition-auditor` | Audits a live SERP at page and operator level instead of declaring a niche easy from a single score. |
| `solo-business-evaluator` | Tests whether an opportunity is realistic, defensible, and monetizable for a solo builder. |
| `product-ux-design` | Designs and audits zero-doc web UX (working entry above the fold, `<= 3`-step first value without forced upfront signup, defaults/examples, concise happy-path UI copy, progressive disclosure, real edge states, and explicit auth/payment/privacy/error exceptions) alongside below-the-fold or dedicated docs/FAQs/JSON-LD/`llms.txt` structured for SEO, AI retrieval (GEO/agents), and search-landing humans. |
| `deep-proposal` | Research-first architecture and product proposal workflow before coding: inspects actual repo state, studies real competitors and official best practices, stress-tests complex plans via 2–3 independent multi-angle subagents (synthesized without raw role-play transcripts), attaches isolated visual demos or comparison charts when applicable, and returns a concise 1-2-3 decision plan without modifying production code. |
| `ship-flow` | End-to-end engineering delivery workflow from approved plan to verified handover: optional isolated worktree setup, root-cause implementation with build/test/data steps and self-authored project-skill sync (never editing third-party installed skills), independent fresh-subagent code review and fix loop, real-browser desktop and mobile UI/UX QA and fix loop, and final handover via local preview (`preview`, default) or PR release with live production verification (`release`). |
| `site-analytics-setup` | Audits, standardizes, and visually/data-verifies GA4 and self-hosted Umami (v3+) setups (14-month retention, low-DAU thresholding guardrails, Search Console linkage, chart-first 11-card GA4 Reports Snapshot, Umami funnels/goals/ChatGPT-UTM segments, scalable multi-site Dashboard, single-site Boards) and diagnoses GA4-vs-Umami traffic/attribution discrepancies. |
| `site-bug-patrol` | Read-only multi-site production bug discovery across a Dokploy + Cloudflare fleet (`scripts/patrol.mjs`): auto-discovers live Dokploy apps, domains, and matching Cloudflare zones so newly launched sites are covered automatically; catches silent container crashes/healthcheck timeouts (separated from normal deploys), runtime log error clusters, Cloudflare `events.httpRequests` 5xx/grouped real-404/cache-hit/slow-origin regressions, and public HTTP `Set-Cookie`/`no-store` regressions; deduplicates via a local ledger and maps new bugs to local repos read-only. |
| `server-perf-patrol` | Generic read-only Linux server performance and capacity patrol over SSH (`scripts/patrol.mjs`, zero server-side scripts): auto-detects 24h `sysstat`/`sar` CPU/load/steal/iowait (with live `/proc/stat` fallback), cgroup container or top-process CPU/RAM, OOM vs. healthcheck-timeout container exits, disk/inode and watched log-file growth, auto-discovered PostgreSQL/Redis size and hot-table insert/bloat spikes, and Traefik/Caddy/Nginx JSON slow/flood route hotspots; compares against a 30-day local trend ledger to catch slow creep and deduplicate alerts. |
| `site-seo-loop` | Cadence-agnostic, API-first first-party SEO/GEO audit and offensive growth loop (`scripts/seo_loop.py`, zero-dependency Python 3 stdlib): pulls finalized 28d/90d GSC metrics (with anonymized-query coverage and per-search-type thresholds), audits RFC 9309 `robots.txt` AI-crawler rules and `/llms.txt` link health, runs sitemap cross-shard duplicate & run-to-run drop diffs, audits live HTML/canonical/schema/SSR-hygiene drift, caps URL Inspection, optionally layers GA4, CrUX, Umami AI referrers, and Cloudflare `cf sql` bot logs, supports gated `ledger indexnow-submit`, tracks 28-day experiments, and outputs 3 Outrank-style white-hat offensive growth proposals (SERP-gap refreshes, `A vs B`/mini-tool/data-study new pages, and AI-cited listicle targets). |
| `seo-page-refresh` | Turns evidenced GSC opportunities (`striking-distance`, `low-CTR`, `evergreen_decay`) or direct page briefs into surgical on-site refreshes and bounded high-intent organic/GEO pages (`A vs B` comparisons, vertical mini-tool pages, original data studies, `/llms.txt` entity-fact specs) with live SERP gap checks, sitemap-verified internal links, deterministic QA (`scripts/check_page_draft.py` checking placeholders, AI fluff, stale years, JSON-LD, baseline link preservation, and live URLs), an independent review pass, and 28-day ledger handback to `site-seo-loop`. |
| `ai-tech-topic-scout` | Finds current AI/technology news and discussion-worthy developments; verifies sources, dates, and useful editorial angles. |
| `x-post-writer` | Writes X opinions, topical ideas, experiences, replies and follow-ups from account context; checks missing factual premises through the topic scout. |
| `backlink-builder` | Finds high-signal backlink opportunities (competitor backlink intersect triage, white-hat AI-cited listicles, niche vertical catalogs, and high-trust `nofollow`/`ugc` ecosystem hubs while filtering out low-authority generic directory farms), completes authorized submissions, verifies public links and ongoing link retention separately from review receipts and search outcomes, and hands off `linkable_asset_gap` builds to `open-mcp-asset`. |
| `open-mcp-asset` | Ships lean, working `stdio` MCP packages (GitHub + npm + Official MCP Registry) as low-cost backlink and GEO levers—defaulting to 1–2 `MIT` tools + canonical README deep links, with optional `CC BY 4.0` open-data attribution when the site owns a clean high-reuse dataset, backed by `scripts/audit_asset.py`. |
| `promo-studio` | Platform-agnostic upstream promotion hub: selects 1 fresh primary-vertical topic per run with `audience_locales` market routing, verifies HTTP 200 URLs (blocking soft-404/login redirects), treats `key_facts` as a Fact Ceiling and quarantines disclosures, produces and QAs platform-split GEO-primary dual-track media (`60–180s` `16:9` YouTube GEO explainers with persistent top-corner `BrandDomain` wordmark + external `.srt` soft captions as YouTube primary, dual-overlay `18–28s` TTS `9:16` clips from 1 capture + 1 domain-free audio pass — `BrandDomain` for domain-allowed X/YouTube Shorts and Google-unique `SearchBrand` + `Search "<SearchBrand>" on Google` for OCR-strict TikTok/IG Reels — plus universal native stills anchored to `reference-hits.md`, `2:3`), persists user-confirmed per-project account bindings (`accounts.json`) and cross-project shared-account pacing, enforces strict format/audio/OCR/QR/locale media gates, emits `opc-promo-pack/v1` (with optional `search_brand`), and manages local + shared per-channel switches (`enabled`/`paused`/`disabled`). |
| `youtube-promoter` | Deep YouTube channel promotion defaulting to **`16:9` GEO search explainers (`60–180s` + persistent top-corner `BrandDomain` wordmark + `BrandDomain` outro/thumbnail + external `.srt` soft captions + `≥ 3` chapters + Line-1 & pinned-comment `?utm_source=youtube` links)** as the primary format (`≥ 2×/week` on 3×/week schedules, default on `1×/week` schedules, zero-`16:9` bootstrap guard), with `18–28s` Shorts (`≤ 1×/week`) as secondary feed teasers using mobile-legible safe-zone `BrandDomain` (or `SearchBrand`) closes and `Related Video` bridges, plus long-to-Shorts clips and Community Posts, separating clean-context authoring (`voice-and-formats.md`) from Studio DOM ops (`publishing-ops.md`), with Google login + channel binding (`accounts.json`), watch-page commenter identity verification, realistic-only AI disclosure, thumbnail-title complementarity, exact `PUBLIC` selector guardrails, and deterministic linting. |
| `x-promoter` | Multi-format overseas product promotion on X—defaulting primary posts to `18–28s` `native-video` (attaching the domain-visible `BrandDomain` overlay variant while keeping tweet text linkless) whenever a QA-passed video exists in `pack.json`, with `visual-card` fallback, threads, quote tweets, and optional `1–2` fresh `1–24h` `f=live` listening replies—separating clean-context authoring (`voice-and-formats.md`) from Web Composer ops (`publishing-ops.md`), pairing concise linkless `main_post` naming `BrandName` with default clickable `?utm_source=x` `self_reply` (zero unsolicited links in replies), DraftJS clipboard-paste URL & `#hashtag` dropdown safeguards, 280 weighted character linting, and Search Ban / Reply Deboost cooldown checks. |
| `reddit-promoter` | Value-first Reddit promotion across galleries, native videos, text walkthroughs, and Play A custom-image comment replies with clean-context Fact Ceiling and human peer tone, defaulting to `prepare-only` human-click submission, clean UTM-free canonical URLs, CQS/account maturity gates, channel-lock checks, subreddit pacing, same-domain anti-burst limits, 5-minute silent-removal circuit breakers, and dual visibility checks. |
| `tiktok-promoter` | Overseas TikTok product promotion prioritizing `18–28s` TTS `9:16` domain-free native short videos (`video` default over `photo-mode`, `ocr_domain_free: true`), separating clean-context authoring (`voice-and-formats.md`) from Studio ops (`publishing-ops.md`), pairing full-chain zero-URL/zero-bare-domain/`##`/unauthorized-bio-link gates with Google-unique `SearchBrand` multi-touch visibility (Line-1 pre-fold `SearchBrand`/`Google "<SearchBrand>"` captions checked via `search_brand` in `check_tiktok.py`, mobile-legible safe-zone borderless persistent wordmark, mid-video spoken mention, and unrushed `3–4s` `Search "<SearchBrand>" on Google` closing holds), mandatory Studio hashtag autocomplete selection, mandatory audio, realistic-only AIGC disclosure, mobile fallback, and 24h retention/search audits. |
| `pinterest-promoter` | Evergreen Pinterest visual-search promotion across `2:3` Standard Pins and Video Pins, with mandatory Domain Claim pre-flight checks, zero URL shorteners, front-loaded SEO titles, concise 1–3 sentence natural descriptions naming `BrandName`, verified direct `?utm_source=pinterest` destination URLs, alt text, board/tagged-topic mapping, non-AI visual preference, and conservative 14-day Fresh-Pin pacing. |
| `instagram-promoter` | Overseas Instagram product promotion across `4:5` portrait Carousels (default for saveable visual guides and comparisons) and watermark-free `18–28s` `9:16` Reels (`ocr_domain_free: true`), separating clean-context authoring (`voice-and-formats.md`) from Web publishing ops (`publishing-ops.md`), with `accounts.json` binding, shared-account pacing, verified IG Web `Original`/`4:5`/`9:16` crop guards, zero-URL caption hygiene paired with Google-unique `SearchBrand` (pre-fold Line-1 cue + Slide-1 wordmark & final-slide/closing `Search "<SearchBrand>" on Google` credits + Bio/Story `?utm_source=instagram` attribution), descriptive per-slide alt text, realistic-only AI disclosure, and `scripts/check_instagram.py`. |
| `threads-promoter` | Overseas Meta Threads (`threads.com`) product promotion across `4:5` Carousels, `visual-post`, watermark-free `18–28s` `9:16` `native-video`, conversational `text-post`, short `thread` chains, `quote-post`, and `listening-reply`, separating clean-context authoring (`voice-and-formats.md`) from Web publishing ops (`publishing-ops.md`), enforcing `≤ 500`-char + emoji UTF-8 byte budgets, strict `0–1` native topic tags (blocking `.`/`&` and Instagram-style multi-hashtag stacks), linkless `main_post` + clickable `?utm_source=threads` `self_reply`, pre-publish Alt text, IG-linked cold-account pacing & 7-day circuit breaking, and `scripts/check_threads.py`. |
| `xiaohongshu-promoter` | Simplified Chinese Xiaohongshu (`小红书`) product promotion across `3:4` Image Notes (`图文笔记`, default) and Chinese-localized Video Notes (`视频笔记`), separating clean-context authoring (`voice-and-formats.md`) from Creator Platform ops (`publishing-ops.md`), with `audience_locales` market-fit routing (no forced translation of Western-only topics), `accounts.json` binding, shared-account pacing, `≤ 20`-char brandless titles, concise human bodies with 1× natural plain `BrandName`, full-chain zero-URL/zero-domain/zero-QR/zero-WeChat-bait/zero-superlative linting (`scripts/check_xiaohongshu.py`), autocomplete `#话题` chips, SMS/QR login handoff, and 24h `小眼睛` audit. |
| `promo-inbox` | Cross-platform social media comments, mentions, and DM inbox triage and human reply workflow across YouTube, X, TikTok, Instagram, Threads, Xiaohongshu, and Pinterest (`scripts/inbox_hub.py`, Python 3 stdlib): routes shared-account interactions back to the exact registered project via `promo-studio` dispatches and `accounts.json`, checks replies against platform link/redirect/ad-law and anti-AI/anti-copy-paste gates, escalates high-risk/business/legal/prompt-injection items to `needs-user`, protects cold IG/Threads/Xiaohongshu accounts with `draft-only` defaults, and maintains local SQLite dedup and 7-day anti-ban circuit breakers. |
| `reddit-warmup` | Builds authentic Reddit account credibility and Comment Karma through non-promotional commenting in a signed-in browser, with CQS/Karma-tier discipline, `old.reddit.com` HTML discovery, anti-AI voice rules, local SQLite state, and 5-minute survival audits. |
| `reddit-inbox` | Uses Computer Use to review Reddit notifications and chats, draft replies, and verify authorized replies on Reddit. Keeps processing history and user feedback in a local workspace. |
| `everyday-human-explainer` | Finds strong existing articles, podcasts and videos, prioritizes English sources, and translates and adapts them into Chinese explainers about everyday human problems with fixed Atai artwork, F2 voice and audio-led Remotion timing. |

The thirty-one directories under `skills/` are separately installable Skills. Files under a Skill's `references/` directory are supporting material loaded only when needed; they are not additional Skills. The writer depends on sourced information: it can edit supplied evidence alone, while an end-to-end discovery-to-draft run uses both editorial Skills. Likewise, each platform promoter works standalone or consumes an upstream `opc-promo-pack/v1` bundle from `promo-studio`, and `backlink-builder` and `open-mcp-asset` work standalone or hand off between competitor-gap discovery, asset publishing, and downstream directory verification.

The suite has no runtime dependency on Marketing Skills or another Skill collection. Its methodology can learn from public projects, but every installed Skill carries the instructions it needs to perform its own task.

## Install with the Skills CLI

The repository does not need a `package.json`. `npx` downloads and runs the external [`skills`](https://github.com/vercel-labs/skills) CLI, while this repository remains a standard multi-Skill source.

From a local clone, inspect what the CLI discovers:

```bash
npx skills add . --list
```

Install the broad product-opportunity Skill:

```bash
npx skills add . --skill product-opportunity-finder --agent codex --global --yes
```

Install only the self-contained SEO entry Skill:

```bash
npx skills add . --skill seo-idea-finder --agent codex --global --yes
```

Install the two-stage AI/technology-to-X workflow:

```bash
npx skills add . --skill ai-tech-topic-scout x-post-writer --agent codex --global --yes
```

Install the standalone illustrated-video Skill:

```bash
npx skills add . --skill everyday-human-explainer --agent codex --global --yes
```

Install the backlink and open-data + MCP asset workflows:

```bash
npx skills add . --skill backlink-builder open-mcp-asset --agent codex --global --yes
```

Install the modular multi-platform promotion suite (`promo-studio` + eight platform Skills):

```bash
npx skills add . --skill promo-studio youtube-promoter x-promoter reddit-promoter tiktok-promoter pinterest-promoter instagram-promoter threads-promoter xiaohongshu-promoter --agent codex --yes
```

Install the cross-platform social inbox Skill:

```bash
npx skills add . --skill promo-inbox --agent codex --yes
```

Install the Reddit warmup Skill:

```bash
npx skills add . --skill reddit-warmup --agent codex --yes
```

Install the Reddit inbox Skill for this local clone:

```bash
npx skills add . --skill reddit-inbox --agent codex --yes
```

Install the zero-friction product UX and dual-audience content design Skill:

```bash
npx skills add . --skill product-ux-design --agent codex --yes
```

Install the GA4 + Umami site analytics setup Skill:

```bash
npx skills add . --skill site-analytics-setup --agent codex --global --yes
```

Install the multi-site Dokploy + Cloudflare bug-discovery patrol Skill:

```bash
npx skills add . --skill site-bug-patrol --agent antigravity --yes
```

Install the generic read-only Linux SSH server performance patrol Skill:

```bash
npx skills add . --skill server-perf-patrol --agent antigravity --yes
```

Install the API-first first-party SEO/GEO loop and page-refresh Skills:

```bash
npx skills add . --skill site-seo-loop seo-page-refresh --agent codex --yes
```

Install the research-first proposal and end-to-end delivery workflow Skills:

```bash
npx skills add . --skill deep-proposal ship-flow --agent antigravity --global --yes
```

Install all thirty-one Skills:

```bash
npx skills add . --skill '*' --agent codex --global --yes
```

Install directly from the public GitHub repository:

```bash
npx skills add boh5/opc-skills --skill product-opportunity-finder --agent codex --global --yes
npx skills add boh5/opc-skills --skill seo-idea-finder --agent codex --global --yes
npx skills add boh5/opc-skills --skill promo-studio youtube-promoter x-promoter reddit-promoter tiktok-promoter pinterest-promoter instagram-promoter threads-promoter xiaohongshu-promoter --agent codex --yes
npx skills add boh5/opc-skills --skill promo-inbox --agent codex --yes
npx skills add boh5/opc-skills --skill reddit-warmup --agent codex --yes
npx skills add boh5/opc-skills --skill reddit-inbox --agent codex --yes
npx skills add boh5/opc-skills --skill '*' --agent codex --global --yes
```

The `.codex-plugin/plugin.json` manifest also makes the whole suite packageable as one skill-only Codex Plugin. Plugin packaging and Skills CLI installation are complementary distribution paths. A public Plugins Directory submission additionally needs a verified developer or business identity, policy attestations, review cases, and successful skill scans. Website, support, privacy, and terms URLs are optional for a skills-only submission; if supplied, they must be real public HTTPS URLs that match the publisher. See the [release checklist](docs/release-checklist.md).

The suite's `0.7.0` version adds backlink discovery, authorized submissions and public-link verification alongside illustrated explainer production. Skill version `2.4.0` retains source-first adaptation, transferable storytelling rhythm and reusable upper-caption defaults, and adds video-script-over-paper-report narration guardrails (verbatim source reading before benchmarking, visual causal bridges, concise highlights and clean endings without recap padding). This metadata does not establish that a GitHub release or public Plugin release has been published.

Installing `product-opportunity-finder` gives a standalone non-SEO workflow. Installing only `seo-idea-finder` does not install or automatically invoke the four SEO specialists; that entry Skill performs a baseline version of their checks. Install the complete suite when you want both entry workflows and explicit, deeper SEO audits.

Installing only `x-post-writer` does not install the scout. For fresh discovery, install both using the paired command above; the host must make both Skills available. No dependency is encoded as a fake MCP tool, and neither Skill installs itself, creates a schedule, or publishes a post. The public-repository commands only include additions once those changes have been pushed.

## Use

Invoke the broad workflow for differentiation or an under-served direction:

```text
Use $product-opportunity-finder to find 3 understandable AI-agent product opportunities for a small team. Start from current X, Hacker News, GitHub, community, and product evidence; do not reject a market merely because competitors exist.
```

Invoke the full workflow when you need a decision:

```text
Use $seo-idea-finder to find 5 English-language utility-site ideas I can build alone in four weeks. Start from observed site, page, or query data; prioritize organic traffic, low ongoing operations, and US demand.
```

Invoke a specialist directly for a narrower job:

```text
Use $serp-competition-auditor to audit the US mobile SERP for "free invoice generator" and separate observed results from tool estimates.
```

No Skill guarantees rankings, traffic, revenue, or followers. Volatile claims must carry a source, relevant scope, and observation date.

## Research-first proposals & end-to-end delivery (`deep-proposal` & `ship-flow`)

`deep-proposal` and `ship-flow` separate thinking from shipping so solo builders can benchmark and decide fast without cluttering production code, then execute approved work through a repeatable verification gate:

- `deep-proposal` stays strictly read-only on production code, inspects actual repository state alongside real competitors and official best practices, runs 2–3 independent multi-angle subagents to stress-test complex trade-offs (synthesizing critiques cleanly instead of dumping `PM:/UI:` role transcripts), attaches isolated visual demos or charts for UI/data decisions, and outputs a concise 1-2-3 plan ready for approval.
- `ship-flow` takes an approved plan end-to-end: isolates work in a dedicated branch/worktree when appropriate, implements the structural root-cause fix without dead fallbacks or tombstone tests, runs required builds/tests/data steps, keeps **self-authored** project skills in sync (without touching third-party installed skills), runs an independent subagent review + fix loop, runs real-browser desktop and mobile UI/UX QA + fix loop for visual changes, and finishes with either a running local `preview` (default) or an authorized PR `release` plus live production verification.

```text
Use $deep-proposal to research how our caching and routing compare to top competitors, stress-test the trade-offs with independent subagents, and return a concise 1-2-3 plan without modifying production code.
```

```text
Use $ship-flow to implement the approved plan in an isolated worktree, complete required data and self-authored skill updates, run independent subagent review and real-browser desktop/mobile QA, and leave a local preview URL ready for my inspection.
```

## Product UX & dual-audience content design

`product-ux-design` encodes a clean two-surface model for solo-builder websites and interactive tools: keep the **interactive app surface (Surface A)** zero-doc and low-friction (working entry above the fold on desktop and mobile, `<= 3` steps to first value without forced signup walls, smart defaults and 1-click sample presets, unmistakable actions, concise happy-path copy, progressive disclosure, real empty/loading/error/localized states, and explicit detail at auth/password, payment/pricing, privacy, and error-recovery moments), while placing **docs, FAQs, guides, structured data, and `/llms.txt` (Surface B)** below the fold or on dedicated crawlable routes for SEO, AI retrieval/agents, and search-landing humans—without thin keyword filler.

```text
Use $product-ux-design to audit my product's landing page, interactive workspace, mobile flow, and below-the-fold FAQ/docs structure. Return prioritized P0/P1/P2 before-and-after fixes separating Surface A interactive UX from Surface B SEO/AI content.
```

## Site analytics setup (GA4 + Umami)

`site-analytics-setup` standardizes Google Analytics 4 and self-hosted Umami (v3+) across newly launched or existing solo-founder sites without guessing event names or mutating live settings before review. It separates dual-stack roles (Umami for real-time ops, 24h swings, funnels/goals, segments, heatmaps, replays, Core Web Vitals, and MCP queries; GA4 for AI-assistant attribution, Search Console linkage, and long-term history), enforces key guardrails (14-month event retention, keeping Google Signals off on low-DAU sites to prevent thresholding, replacing GA4's chart-less User Behavior snapshot template with a chart-first 11-card overview, and scalable vertical per-site Umami Dashboards), and reconciles cross-tool discrepancies (ChatGPT stripped-Referer UTM traffic, timezone offsets, GA4 intraday lag, and SPA pageview inflation).

```text
Use $site-analytics-setup to audit my site's GA4 and Umami configuration (real 7-day events, retention, timezone, Search Console link, funnels, goals, segments, and dashboards) and propose a concise standardized setup plan. Wait for my approval before applying changes, then verify visually and with live data.
```

## Site bug patrol (Dokploy + Cloudflare)

`site-bug-patrol` runs read-only production bug discovery across all sites deployed on a shared Dokploy + Cloudflare stack without setting up heavy monitoring servers or noisy real-time paging. Its zero-dependency Node collector (`scripts/patrol.mjs`) dynamically enumerates live Dokploy applications, domains, and matching Cloudflare zones (automatically covering newly launched sites), separates silent container crashes/healthcheck timeouts from normal deploy rollouts, correlates crash-window Cloudflare SQL traffic, clusters runtime log errors with secret redaction, groups real non-scanner 404/4xx and 5xx hotspots plus cache-hit and slow-origin regressions, probes public HTTP cache headers, deduplicates findings in a local workspace ledger, and traces new or worsened bugs read-only in mapped local repositories.

```text
Use $site-bug-patrol to run a read-only 24-hour bug patrol across all live Dokploy and Cloudflare sites, localize any new or worsened bugs in local repos without modifying code, and return a concise fleet table plus actionable bug report.
```

## Server perf patrol (Linux SSH + 30-day trend ledger)

`server-perf-patrol` runs generic read-only Linux server performance and capacity patrols over SSH without installing any scripts or agents on the target host. Its zero-dependency Node collector (`scripts/patrol.mjs`) streams a read-only probe over SSH stdin, auto-detects `sysstat`/`sar` 24h CPU & load history (falling back to live `/proc/stat`), measures multi-second cgroup container CPU and RSS (or host top processes on bare Linux), separates normal deploy stops from OOM or healthcheck-timeout kills, checks real mounts/inodes and watched log files, auto-discovers PostgreSQL/Redis instances for size, dead-tuple bloat, and 24h table insert spikes, summarizes Traefik/Caddy/Nginx JSON slow/flood hotspots in memory, and tracks 30-day history plus 7-day rolling-median drift and memory-creep trends in a local workspace ledger.

```text
Use $server-perf-patrol to run a read-only SSH performance patrol across configured Linux hosts, compare against the 30-day local trend ledger, and return a 10-second scan summary (3–4 lines if all green, or numbered culprits and next actions if any alert fired).
```

## Site SEO loop (GSC + GEO robots/llms + drift + gated IndexNow)

`site-seo-loop` is a cadence-agnostic, API-first, read-only-by-default SEO/GEO audit and optimization loop for owned websites. Its zero-dependency Python 3 engine (`scripts/seo_loop.py`) uses flock-protected OAuth refresh with strict per-site config isolation (`.local/site-seo-loop/config.json`), pulls finalized 28-day and 90-day GSC performance (handling anonymized-query gaps and separate Web/Image thresholds), parses `robots.txt` (RFC 9309) for silent `Googlebot` and AI retrieval-bot blocks, checks `/llms.txt` (and optional `/llms-full.txt`) substance and same-origin link health, diffs live sitemap shards for cross-shard duplicates and dropped URLs, parses HTML/canonical/schema/SSR-hygiene baseline drift, caps URL Inspection, optionally enriches with GA4, CrUX, Umami AI referrals, and read-only Cloudflare `cf sql` search/AI crawler logs, supports gated same-origin `ledger indexnow-submit`, and tracks 28-day experiments and dismissed decisions in a local JSON ledger.

```text
Use $site-seo-loop to run an API-first read-only SEO audit for this workspace, evaluate any due 28-day experiments in the local ledger, write the full report locally, and present a concise P0/P1/P2 decision summary.
```

## SEO page refresh & high-intent organic/GEO pages

`seo-page-refresh` closes the execution gap downstream of `site-seo-loop` without mass AI-slop auto-publishing. It refreshes evidenced striking-distance, low-CTR, or decaying evergreen pages (while honoring active 28-day observation locks) and drafts bounded high-intent pages (`A vs B` comparisons, vertical interactive mini-tool pages, original first-party data studies, and `/llms.txt` entity-fact specs). Every draft passes two gates—deterministic Python linting (`scripts/check_page_draft.py` for placeholders, AI-fluff clichés, stale years, JSON-LD syntax, baseline link preservation, sitemap link verification, and optional live URL checks) plus an independent fresh-perspective review pass—before staged PR approval and `site-seo-loop` experiment logging.

```text
Use $seo-page-refresh to refresh the top 2 striking-distance evergreen pages from our latest site-seo-loop report, check live SERP gaps and sitemap internal links, run scripts/check_page_draft.py plus an independent review pass, and prepare reviewable PR diffs without auto-publishing.
```

## Backlink acquisition

`backlink-builder` turns competitor referring pages, AI-cited roundups, niche resource lists, ecosystem registries and major software-alternative catalogs into qualified opportunities for an existing website—filtering out low-authority generic indie/SaaS directory farms (`low_authority_generic_directory`, even when `$0` and `dofollow`) while keeping high-trust, audience-relevant `nofollow`/`ugc` hubs eligible for natural link diversity, GEO citations and real referral visits. It checks actual platform rules and free routes, reuses submission history, prepares accurate product copy, and completes submissions when the task authorizes them. High-DR preferences retain their provider/date/scope; a host score cannot establish a new page's strength.

```text
Use $backlink-builder to find relevant free placements for my website. Start with competitors' resource recommendations and current directory rules, deduplicate previous attempts, and submit eligible entries directly using the approved public product facts and contact. Spend $0. Report confirmed public links separately from pending applications; do not start recurring monitoring.
```

For a plan-only task, supply the post or website and request recommendations without submission. The Skill works without a paid backlink provider or X login. A receipt is evidence of an application; a public link needs a separate page check. Link attributes, referring domains, indexing, referral traffic and conversions are recorded separately. Missing metrics remain unknown. Specific tool/account restrictions still apply; routine actions already authorized by the user do not need repeated confirmation.

## Reddit account warmup

`reddit-warmup` builds organic Reddit credibility and Comment Karma through non-promotional, community-native commenting in a signed-in browser. It diagnoses account standing (Comment Karma, outbound-link ratio, joined subreddits, and moderation signals), enforces a Comment-Karma promotional-ratio ladder, discovers live rising threads and high-score top-comment reply windows via `old.reddit.com` HTML/DOM, drafts comments without AI formatting tells through a six-point gate, persists deduplication and karma history in `<workspace>/.reddit-warmup/<profile>/state.sqlite` via Python 3, and audits authorized comments after 5 minutes for silent `[ Removed by Reddit ]` filtering with an automatic circuit breaker.

```text
Use $reddit-warmup to diagnose my signed-in Reddit account, scan eligible rising threads in a background browser tab, and draft 2–3 non-promotional human-style warmup comments with a Chinese translation for my review. Use /absolute/path/to/private-workspace for local state and do not publish yet.
```

Keep `.reddit-warmup/` private and ignored in Git. For standalone value-first product posts once the account is established, pair it with `reddit-promoter`; for ongoing replies and Reddit Chat follow-up, pair it with `reddit-inbox`.

## Reddit promotion

`reddit-promoter` plans, drafts, prepares, and—only after your explicit review and approval—publishes value-first promotional posts for an existing website or product on Reddit. It checks live subreddit rules, recent account history, and feed position to enforce anti-spam pacing, favors native rewrites with low link density over rapid multi-subreddit crossposting, provides a verbatim translation when the conversation and post languages differ, and verifies signed-in author view separately from independent logged-out visibility.

```text
Use $reddit-promoter to check my recent Reddit posts and eligible subreddit rules, prepare a value-first gallery post and low-link copy for my website, show me the draft with a Chinese translation, and wait for my approval before publishing.
```

After publication, it records dated drafts, screenshots, verification flags, comments, and Post Insights snapshots in the project's authorized archive (such as `marketing/reddit/`). Reddit views and upvotes remain distinct from website traffic or conversions unless separately measured in first-party analytics. For ongoing monitoring of incoming notifications, comment threads, and Reddit Chat across posts, pair it with `reddit-inbox`.

## Reddit inbox

`reddit-inbox` uses Computer Use in a browser signed in to the Reddit account you authorize. It checks Notifications, Chat, and Requests within the scope you give it, classifies new items, and drafts replies. When sending is authorized for the run, it verifies the outgoing reply in the original thread. The local state helper runs on Python 3.

After installing, invoke `$reddit-inbox`. In Codex opened on this clone, you can also ask it to follow [the Skill file](skills/reddit-inbox/SKILL.md) directly. For a first run, give it the account and a writable local workspace, start with review and drafts, and verify coverage on the live pages. If you later set up a desktop schedule, use the same workspace and profile for manual and scheduled runs.

```text
Use $reddit-inbox to review new Reddit notifications, chats, and requests for u/example. Use /absolute/path/to/private-workspace for local state. Draft replies for review.
```

The installed package carries reusable instructions and templates. Each installation keeps `state.sqlite`, `learn.MD`, and `cases.md` under its chosen workspace in `.reddit-inbox/<profile>/`. The default profile is `default`. Keep that directory private. This repository already ignores `.reddit-inbox/` in Git.

## Modular multi-platform promotion (`promo-studio` + platform promoters)

Product promotion uses a symmetric two-layer architecture so every platform gets deep, multi-format operations without repeating topic discovery or media QA:

1. **`promo-studio`** (upstream hub): checks local and optional shared account-level channel locks (`--channel-locks`, e.g., pausing `reddit` across all projects during a shadowban without blocking healthy platforms), selects demand-first timely topics from live product catalogs/events/seasonal hubs with 14-day cooldown deduplication (stripping `utm_*` for canonical dedupe), verifies live HTTP `200` URLs (blocking soft-404s and `/login` redirects), provides `promo_hub.py tag-url` for clean `utm_source=<channel>` attribution (preventing mobile in-app browser handoffs to Safari/Chrome from dropping `document.referrer` into `direct`), produces creator-native organic master assets (`9:16` Remotion short videos with local TTS, pause-aligned captions, clean royalty-free Lo-Fi/craft audio beds, and TikTok-safe plain brand-search closes, plus `16:9` video, `2:3` Pin, or comparison stills), enforces fail-closed dual-sensory QA (`probe-media --extract-frames --extract-audio`) and post-publish bot-crawler UTM filtering, and emits a validated `opc-promo-pack/v1` bundle (`pack.json`).
2. **Eight equal platform Skills** (each self-contained and standalone-usable, or fed by `opc-promo-pack/v1`):
   - `youtube-promoter` (Shorts, 16:9 searchable videos with thumbnail-title checks, long-to-Shorts clips, Community Posts; `?utm_source=youtube`)
   - `x-promoter` (visual cards, native videos, 3–7 tweet threads, quote tweets, `f=live` high-intent listening replies; `?utm_source=x`)
   - `reddit-promoter` (galleries, native videos, text walkthroughs, Play A custom-image replies with `<200`-Karma anti-burst limits, 5-minute `[ Removed by Reddit ]` circuit breakers, and clean UTM-free canonical URLs by default)
   - `tiktok-promoter` (9:16 videos, swipeable Photo Mode carousels, `?utm_source=tiktok` profile bio link while keeping captions/overlays/comments free of URLs and bare domains)
   - `pinterest-promoter` (2:3 Standard Pins, Video Pins with alt text, board/tagged topics, honest AI disclosure, and `?utm_source=pinterest` destination URLs on claimed domains)
   - `instagram-promoter` (watermark-free `9:16` Reels and `4:5` portrait Carousels with `Original`/`4:5` web crop guards, alt text, `3–5` hashtags, and `?utm_source=instagram` bio/Story links)
   - `threads-promoter` (conversational `≤ 500`-char posts, `4:5` carousels, watermark-free `9:16` videos, short chains, quote posts, and helpful replies with `≤ 1` native topic tag, `?utm_source=threads` self-reply links, pre-publish alt text, and IG-linked cold-account pacing)
   - `xiaohongshu-promoter` (opt-in Simplified Chinese `3:4` Image Notes and localized Video Notes with `≤ 20`-char titles, strict zero-URL/zero-domain/zero-QR-code/zero-redirect compliance, and `#话题` autocomplete chips)

```text
Use $promo-studio to check enabled channels (honoring our shared channel-locks file), select a fresh topic from .agents/product-marketing.md, verify all URLs return HTTP 200, produce and QA master assets, and hand off the opc-promo-pack/v1 bundle to each enabled platform promoter (youtube-promoter, x-promoter, reddit-promoter, tiktok-promoter, pinterest-promoter, instagram-promoter, threads-promoter, xiaohongshu-promoter). Keep this run dry-run only — do not publish.
```

Keep `.promo-studio/`, `.promo-inbox/`, `.promo-channels.json`, and `.local/promo-packs/` private and ignored in Git. When running recurring daily schedules across multiple projects sharing one set of browser accounts, place each publishing schedule in its own project (staggered by 3–5 hours) pointing to the same `--channel-locks` file, and run **one unified `promo-inbox` schedule** in a central ops workspace so shared accounts are scanned once and routed cleanly back to each project's product facts.

## Illustrated explainer videos

`everyday-human-explainer` defaults to a **Curiosity-driven Animated Explainer** series, with **Everyday Human Explainer** as its working positioning, not an approved channel name. Its central question is how humans solve everyday problems: how people handled things we now take for granted, and why today's habits formed. A concrete question may lead through prehistoric, ancient, recent, or modern life, using history, the human body, technology, social habits, and relevant psychological mechanisms as needed. Each episode connects that question to a human solution, mechanism, or origin rather than collecting unrelated trivia.

The default starts by finding strong existing articles, podcasts or videos, prioritizing English-language sources while keeping Chinese works eligible. It identifies specific works, checks observable performance separately from content quality, and retrieves the original text or transcript before drafting. English material is translated and checked, then moderately adapted for Chinese narration; Chinese material goes directly to narration adaptation. The agent finds sources when none are supplied, instead of asking the user to provide one for every episode or inventing a script from scratch. A supplied Chinese work does not require a replacement English source. Attribution, factual limits and permitted use stay attached to the source; an accessible work is not automatically available for full republication.

Six question families guide topic selection: before X existed; what people did when Y happened; how people achieved something; the earliest supporting evidence without inventing a first person; a day-in-the-life scenario; and why something still works that way today. The writing style uses conversational Chinese, suspense, light humor and second-person immersion when suitable, preserving the source's perspective, position, useful narrative structure and strength of evidence. Production keeps the approved Atai (阿苔) character, bold ink outlines and flat colors, F2 female voice with Qwen Base BF16, and a 1080 × 1920, 30 fps frame. Change these style and production choices only when the user explicitly requests it; individual topics can cross periods and disciplines without reopening the series identity.

The bundled [storytelling and rhythm standard](skills/everyday-human-explainer/references/storytelling-rhythm.md) transfers across topics: enter through a concrete situation, advance the question through actions and explanations, and shift visual focus with narration. Scenes, object close-ups, character reactions and simple diagrams each serve a purpose; both detailed environments and plain backgrounds are available. Actual speech and readability determine cuts, with pauses for complex relationships and payoffs. Shot counts, small zooms and changing labels cannot establish this viewing experience. Internal rough-cut checks continue into the requested full episode; numeric and still-frame checks remain separate from continuous playback review. No source video or transcript is bundled or required for applying this standard.

```text
Use $everyday-human-explainer to find a strong article, podcast or video for the next episode about everyday human life. Prioritize English sources, but consider Chinese works too; check the specific work and retrieve its original text. Translate and check English material, then adapt it for Chinese narration. Keep the Atai character, artwork, F2 voice and vertical format, build cuts and captions from the audio, and deliver a Remotion preview and MP4 export.
```

The Skill is independently installable and bundles its workflow, series settings, and approved original character references. Planning, writing, and artwork can run without private material. Reproducing F2 requires the separately held local voice assets through an explicit `private-root` configuration; the private pack is excluded from `skills/` and public distribution. Report missing F2 assets and continue only the unaffected work—never silently replace the fixed voice. Use the host's available production tools and report missing capabilities. Creating a video does not authorize account publication.

## AI/technology topics to X drafts

The writer bundles Humanizer 3.0.0 as an optional local reference. When native delegation is available and permitted, a clean author drafts directly from raw material using the short [author brief](skills/x-post-writer/references/author.md). Voice examples are loaded only when the user selects a reference or the current task needs one. The caller checks [reader comprehension](skills/x-post-writer/references/review.md) before source fidelity and final weighted length; Humanizer can address specific wording issues without a default full rewrite. Explicit user intent, factual scope and attribution remain binding. Public excerpts and synthetic exercises are labeled; they are not the owner's experiences or endorsed voice standards.

Open topic selection prioritizes sharp, reasoned judgments, informative facts and worthwhile discoveries, without a mandatory mix. Explicit requests for celebration, a small reaction or a tutorial retain their purpose. Replies respond to the actual conversation, using its shared context without automatically adding a critique, prescription or concluding lesson. The caller checks the finished copy's meaning and evidence rather than expanding it into a more complete essay.

Personal posts start with what the account owner wants to say: an opinion, approved experience, topical idea or real question. News is one option, not the required input for every post. For open briefs, independently develop a concrete judgment, counterexample, reaction or hypothetical scene from the account direction, or research relevant public discussions. Owner experiences and supplied stances are optional. Compare up to three candidates by their specific substance; this account authorizes invented first-person stories without mandatory hypothetical openings or public fiction labels. Write directly when the user supplies the point. The [angle contrasts](skills/x-post-writer/references/angles.md) teach content selection separately from voice examples. The writer verifies external factual premises without forcing a source recap, launch date or article link into every body; borrowed results and arguments still receive visible credit. Original opinions can use an empty source-URL array in structured output. Narrative fiction is not research or test evidence; factual-only rewrites and explicit recaps/tutorials retain their requested mode. See the [inspected Chinese X examples](skills/x-post-writer/references/chinese-x-patterns.md).

When the user leaves the action open, the writer chooses a new post, reply or quote by content and conversation fit. No route or posting ratio is mandatory. Reply/quote delivery includes the exact target and brief parent context outside the copy. Personal commentary defaults to no body URL; research links remain in review material. The prose must make sense without the private prompt or source page before it passes length validation.

Images are optional: add one when it contributes information, feeling or a visual joke; otherwise deliver the text alone. The running Agent reuses a suitable asset or creates and inspects an image with a concrete visual brief. Production notes stay outside the artwork, rather than becoming explanatory footers. Explicit image requests still require an actual asset or an honest blocker. See [image delivery](skills/x-post-writer/references/images.md).

Original illustrations default to normally colored, expressive doodles with theatrical absurdity through poses, expressions and scale. The Skill ships a visual reference and concrete generation directions; each post gets its own scene rather than copying the reference's props or composition. Explicit alternative styles, real screenshots and data charts retain their appropriate form.

For ongoing writing, supply the account brief, approved voice samples, public-use material, recent drafted/queued/published content and reader feedback. The writer can choose a new post, a substantive follow-up or a reply, or return a reason to skip. Supported contrarian takes can challenge a specific claim or common practice without inventing controversy or personal beliefs. Cases and explainers need not be recent news unless the brief requires it. History and feedback stay caller-managed; the Skill does not schedule runs, store account memory automatically or publish. See its [account-context reference](skills/x-post-writer/references/account-context.md) for the optional structured handoff.

```text
Use $x-post-writer to choose a worthwhile contribution around my AI/technology topic, using my stated interests and views. Decide whether it belongs in a new post or an existing discussion, then deliver Chinese copy and add an image if it serves the content. Check current discussion or missing facts with $ai-tech-topic-scout when needed. Return drafts only.
```

For topic selection without writing:

```text
Use $ai-tech-topic-scout to select up to five AI/technology topics from the last 48 hours, explaining the best angle, what changed, source dates, and the important caveat. Distinguish observed discussion from discussion potential.
```

The scout supplies an `opc-topic-pack/v1` handoff containing event IDs, source observations, supported claims, caveats, and freshness. The writer reuses a current pack instead of restarting discovery; missing or stale central facts receive a focused recheck. Missing access is reported, not replaced with invented news or engagement numbers. Neither stage needs private project material, a paid model API, or an X login for public-web work; X discussion itself remains unverified when inaccessible.

When discovery is needed, the scout defaults to a bounded 48-hour scan with up to five topics. The writer normally delivers the single best contribution, choosing a new post, reply or quote unless the user specifies the action or requests more drafts. Counts are maxima, not quotas. A successful zero-result scan and an access failure have different statuses. Posts include appropriate attribution, imagery when useful, and an honest length-check result. The optional X parser counts CJK, emoji, URLs, and thread numbering using `twitter-text`, rather than ordinary string length.

Version 0.2 of these two editorial Skills adds a separate audience-fit gate: official and recent is not enough without a supported reader payoff. Event dates do not establish every listed feature's release date. Completion follows the agreed scope, not a search count; unfinished mandatory work must not advance a successful-scan checkpoint. The optional checker also accepts JSON stdin without a temporary draft file, subject to host permissions, and any checked length must match the final copy exactly.

For a later recurring task, run acquisition and editing sequentially in the same task. Supply the audience, timezone/window, budget, and any explicitly authorized output/state path. A supplied pack can be passed inline without file writes. Persisted runs must retain exact run IDs and distinguish seen, drafted, and actually published events. These Skills define the workflow; they do not install a scheduler, run while the host is unavailable, or grant posting permission.

## Product and SEO research behavior

`seo-idea-finder` and `solo-business-evaluator` default to five selection criteria: one person can build and maintain the product; SEO is the primary acquisition channel without continuous manual marketing; the opportunity sits in an **evidenced, meaningful search-demand pool** (checked via comparable organic traffic and representative query volumes before deep dataset audits); the site can support **at least 100,000 independently useful pages**; and a concrete gap in current products survives inspection. Page capacity needs a deduplicated data/content inventory and distinct user tasks, not synonym or parameter combinations—and a large open dataset or small `N/A`-traffic competitors never prove search demand. Evaluate production, refresh, infrastructure, support, and maintenance labor at that scale. This is an opportunity filter, not a launch-page quota or ranking guarantee; explicit user or project criteria override the defaults.

- `product-opportunity-finder` starts from current pain, workaround, request, change, launch, issue, or adoption records. X, Hacker News, GitHub, Reddit, Product Hunt, Indie Hackers, V2EX, Linux.do, and relevant communities are discovery lanes, not proof of demand or success.
- Broad product candidates must be understandable to their intended users, complete a real workflow, survive a functional-alternative audit, name a first-user channel, and fit the builder's constraints. Obscurity is not treated as opportunity.
- Existing competitors are evidence of a market, not an automatic veto. Feature parity invalidates the claimed feature edge; a material segment, workflow, distribution, trust, data, service, speed, or economics thesis may still survive.
- When learning from a successful project, the Skill separates the product engine from social or platform amplification and distinguishes reusable methods from timing, audience, capital, proprietary resources, and luck. It derives and freshly audits adjacent opportunities instead of copying the product.
- For either entry Skill, the requested count is the delivery target. Rejected, duplicate, vague, and unverified research-only items do not fill slots; discovery continues until `N` pass or a genuine blocker is stated.

- The Skill first chooses one primary discovery mode: existing-site expansion, known-audience research, open-ended portfolio discovery, or an emerging-term sprint.
- Every candidate must trace to an observed first-party, site, page, query, customer-job, SERP, or dated change record. X, communities, reviews, and founder stories can generate leads but do not prove demand or low competition.
- Open-ended discovery starts from **proven search-demand pools**, not obscure datasets or small-sitemap niches. Before declaring demand unknown, the Skill checks available authorized sources, already signed-in browser sessions (without unauthorized logins), and compliant public domain-traffic overviews or free keyword-volume tools (without bypassing CAPTCHAs, paywalls, or Google's automated-query policy). Public-web research must name its records, separate head terms from target-template queries, keep truly unavailable metrics unknown, and never claim platform-backed or comprehensive keyword research.
- A cheap admission gate removes weak candidates before deep work. Candidates whose direct comparables all return `N/A`/negligible traffic without direct query-volume proof—or evergreen ideas with unquantified demand—cannot occupy a final qualifying slot. Before expensive validation, finalists are fingerprinted by user, input, transformation, output, workflow, ecosystem, and buying unit so equivalent current products with different names can be found on primary product surfaces.
- The requested count is the completion target. Rejected, duplicate, demand-and-SERP-unknown, and vague research-only candidates do not fill slots; the Skill mines another source-backed batch instead.
- If a user-supplied hard limit, exhausted source universe, missing authorization, or inaccessible required data blocks `N / N`, the result is explicitly incomplete rather than padded with weak candidates.
- `quick`, `standard`, and `deep` describe evidence depth. They no longer impose an arbitrary count-scaled candidate pool or external-observation formula. Public-web mode runs decisive parity checks early, abandons a dead framing before building a full dossier, and stops ordinary discovery when `N` candidates pass.
- User-facing results put the concrete products and first choice before evidence mechanics. Ledgers, query tallies, and tool traces are included only for requested diligence or reproducibility.
- Competitors are evidence, not a veto. If an incumbent already has the proposed feature, that feature advantage is invalidated, while the remaining product, segment, data, workflow, distribution, trust, support, speed, or economics thesis is reassessed. A material reframe gets a new functional fingerprint and a fresh alternative audit instead of inheriting the parent idea's result.
- A live URL alone is not a preserved observation. Decisive evidence records observation time, provider period, market/device, extraction method, supported claim, and limitation.
- Numerical stop thresholds require a baseline, statistical/sample goal, cost-and-return basis, or user-defined target. Otherwise the result provides a calibration period or formula.

Projects may optionally provide `.agents/opportunity-research.md` with stable factual constraints such as market, language, builder capacity, exclusions, and approved data sources. The file is never required, does not grant new permissions, and is not created or changed unless the user asks.

## Repository layout

```text
opc-skills/
├── .codex-plugin/plugin.json
├── CONTRIBUTING.md
├── VERSIONS.md
├── assets/
├── skills/
│   ├── seo-idea-finder/
│   ├── product-opportunity-finder/
│   ├── site-opportunity-scout/
│   ├── keyword-demand-validator/
│   ├── serp-competition-auditor/
│   ├── solo-business-evaluator/
│   ├── product-ux-design/
│   ├── deep-proposal/
│   ├── ship-flow/
│   ├── site-analytics-setup/
│   ├── site-bug-patrol/
│   ├── server-perf-patrol/
│   ├── site-seo-loop/
│   ├── seo-page-refresh/
│   ├── ai-tech-topic-scout/
│   ├── x-post-writer/
│   ├── backlink-builder/
│   ├── open-mcp-asset/
│   ├── promo-studio/
│   ├── youtube-promoter/
│   ├── x-promoter/
│   ├── reddit-promoter/
│   ├── tiktok-promoter/
│   ├── pinterest-promoter/
│   ├── reddit-warmup/
│   ├── reddit-inbox/
│   └── everyday-human-explainer/
├── evals/
│   ├── cases.jsonl
│   ├── fixtures/
│   └── rubric.md
└── docs/
    ├── release-checklist.md
    └── research-basis.md
```

`evals/` contains behavioral cases, synthetic fixtures, routing checks, and deterministic helper tests. The editorial Skills have local `scripts/` for topic-pack validation and weighted X text checking. The latter has its own locked npm dependencies; the repository still has no root npm application or mandatory crawler. Setup and test commands are in [evals/README.md](evals/README.md).

## Evidence rules

- Separate observed facts, first-party measurements, third-party estimates, owner claims, and inference.
- Keep keyword volume, trend index, SEO difficulty, ad competition, ranking position, site traffic, and revenue as different measures.
- Never add the volumes of synonyms unless the source defines a non-overlapping aggregate.
- Treat a localized SERP as a dated sample, not a stable national ranking.
- Consolidate domains owned by the same operator before judging SERP diversity.
- Treat communities and competitors as discovery evidence, not automatic validation or disqualification.
- Treat stars, likes, launch votes, traffic estimates, and founder stories as bounded signals, not substitutes for representative demand, retention, paying use, or reproducibility.
- Check current alternatives by functional fingerprint before calling an entrant differentiated; exact-name absence is not product absence, and parity invalidates the claimed edge rather than automatically rejecting the whole market.
- Preserve decisive observations with enough context to replay or audit the claim.
- Do not automate queries against Google unless Google grants permission or an official/authorized interface provides access; user permission does not waive Google's policy.
- For product/SEO studies, normally finish only when the requested number of source-backed candidates passes the admission gate; if a genuine blocker prevents that, report the partial count as incomplete rather than using rejected or unknown ideas as filler.
- End a completed product/SEO study with ranked products, a first choice, the surviving entry thesis, entry plan, investment and recurring-work assumptions, risks, and a stop line whose threshold has a stated basis. Editorial discovery instead selects up to the requested maximum without padding; it does not require a product thesis or SEO audit.

## Development

Run the portable repository checks before release:

```bash
npx skills add . --list
jq -c . evals/cases.jsonl >/dev/null
jq -c . evals/routing.jsonl >/dev/null
```

The OpenAI Skill Creator and Plugin Creator validators are optional development tools supplied with those Codex system Skills, not dependencies in this repository; they require a Python environment with PyYAML. Exact gates, the tested CLI path, and public-directory requirements are in the [release checklist](docs/release-checklist.md).

Then run the cases in `evals/cases.jsonl` with and without the target Skill and score them using `evals/rubric.md`. See [the research basis](docs/research-basis.md) for source and methodology boundaries, [VERSIONS.md](VERSIONS.md) for component versions, and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules.

## License

[MIT](LICENSE)
