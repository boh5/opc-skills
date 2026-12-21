# Find suitable referring pages

Read for new prospecting, a supplied social tip or a request to prioritize high-DR channels. Build on the user's niche and actual product rather than copying a fixed platform list. Check [channel-radar.md](channel-radar.md) before fresh prospecting to avoid repeating already-evidenced dead, paid-only, soft-paywall, badge-gated, or star-gated traps, while always re-verifying current live rules on every active candidate before submitting.

## Competitor backlink reverse-engineering & intersect

Identify functional alternatives from the real user task and split them into tiers before pulling backlinks—auditing only a decade-old giant often yields unreplicable press or mirror networks, while auditing only one tiny peer misses editorial guides:

1. **Direct indie / modern peers (1–2 sites):** closest in product stage and solo/web-tool DNA; highest hit rate for replicable niche directories, launchpads, MCP/agent registries and open-data/tool citations.
2. **Category leaders & regional peers (1–2 sites):** established market leaders (plus top local-language sites when targeting non-English markets); highest signal for **Link Intersect** editorial guides, deep-linked venue/topic references and vertical fan communities.

### Compliant data-source hierarchy

Use the strongest accessible source without requiring paid subscriptions or bypassing access controls:

1. **Authorized backlink export or connected API** (e.g., user-supplied CSV or authorized SEO connector).
2. **Already-authenticated first-party free webmaster tools** — in particular **Bing Webmaster Tools → Backlinks → Backlinks To Any Site** (*Similar sites*), which compares your site against up to two competitors side by side to compute a free **Link Intersect**, shows referring domain counts and anchor-text distributions, and drills down to exact `Source URL`, `Anchor text` and `Target URL` without a paid database. Remove any temporary comparison competitors afterward so the owner's dashboard stays clean.
3. **Public read-only link indexes & registries** when relevant — e.g., Wikipedia `exturlusage` API, GitHub code/repo search, and public MCP/plugin/alternative catalogs.
4. **Public web search queries** as a partial fallback when no backlink index is accessible (never report web search as a complete backlink audit):

```text
"<competitor name>" "resources"
"<competitor domain>" -site:<competitor domain>
"<user task>" "recommended tools"
"<niche>" "submit a resource"
"<niche>" "submit your project"
"<product category>" "suggest a tool"
```

Treat CAPTCHA/Turnstile-gated free third-party checkers (such as public web forms that trigger human-verification challenges) as blocked—never solve, wait out or bypass anti-bot gates.

### Five-bucket triage & Link Intersect priority

Raw competitor backlink exports typically contain **30–60% unreplicable or spam noise**. Classify every candidate domain before spending execution effort, and prioritize **Link Intersect** domains (referring to `≥ 2` distinct competitors, which signals proven willingness to cite third-party tools):

| Bucket / Lane | Signal | Action |
| --- | --- | --- |
| **1. `self_serve_directory`** | Strictly niche-relevant or high-trust catalogs: vertical/bilingual tool directories with real readers, major software-alternative hubs, MCP/agent registries, actively maintained curated GitHub lists | Screen out catch-all indie/SaaS launchpad farms (`low_authority_generic_directory`, even if `$0` and `dofollow`). Re-verify current live rules on qualifying submission pages—a competitor's older listing or a `/submit-free` URL does **not** prove it is still `$0` and badge-free today. Submit only if eligible under current scope. |
| **2. `editorial_outreach`** | Guides, tutorials, comparison articles, vertical blogs or portals (especially Link Intersect hosts linking to 2+ competitors) | Open the actual referring page, record what the competitor is cited for, the linked target (homepage vs. deep page) and your concrete differentiation. Prepare a tailored pitch packet; **do not email or submit contact forms unless outreach is explicitly authorized**. |
| **3. `linkable_asset_gap`** | Clustered citations triggered by a competitor's open dataset, OSS package, MCP server, calculator, embeddable widget or original research (visible via repeated anchor text or downstream tool footers) | Do not pretend generic directory forms can replicate this moat. Surface the exact mechanism and a concrete asset proposal in the plan/report; when the owner approves building an open-data + `stdio` MCP asset, hand off the design, provenance/licensing audit, build, and npm/MCP Registry release to the standalone `open-mcp-asset` Skill (when available), then resume `backlink-builder` to submit and independently verify downstream MCP directory listings. |
| **4. `community_deep_link`** | High-intent forums, Q&A threads, or regional UGC blogs (e.g., Reddit, Naver, Ameblo, HatenaBlog, DCInside, hobby forums) often deep-linking to specific entity/guide pages | Route to value-first community participation (not automated backlink blasting); respect subreddit/forum rules and never mass-drop links. |
| **5. Unreplicable, low-value generic, or toxic noise (skip)** | Low-authority generic "submit your startup/SaaS/tool" directory farms (`low_authority_generic_directory`, even when `dofollow`), competitor-owned localized ccTLD mirrors or sister-site footers (`competitor_owned_network`), B2B vendor/client embeds, WordPress blog-comment spam with generic person-name anchors on unrelated blogs (`spam_or_comment_farm`), or hacked/scraper domains | Skip immediately and record the skip reason; never copy spammy blog-comment placements or bulk-submit to generic directory farms (violates Google's link-spam policy and adds velocity noise on young domains). |

Open each surviving referring page before planning or pitching. Record what the competitor is recommended for, whether it has an outgoing anchor, the linked target and a concrete reason your site belongs. A tutorial may need a complete original project, useful images and attribution rather than a generic homepage pitch. A comparison page may have no open contribution route; do not treat finding its author's name or `/contact` page as permission to contact them.

## AI-cited listicle & roundup hunt (white-hat)

When a site targets competitive buyer-intent queries (`best <category>`, `<competitor> alternatives`, `top <niche> tools`), search-ranking listicles and roundups cited by AI assistants (ChatGPT, Perplexity, Google AI Overviews) are high-leverage `editorial_outreach` targets:

1. **Discover cited roundups:** Run 3–8 real buyer queries in web search (`"best <category> for <audience>"`, `"<competitor A>" "<competitor B>" "alternatives"`, `"top <niche> tools" <current year>`) and, when accessible without bypassing auth or anti-bot walls, note which roundup URLs AI answer engines actually cite for those same prompts.
2. **Qualify before pitching:** Open each candidate roundup and verify:
   - The page is indexable (`noindex: false`), recently maintained (visible publish/update date or active editorial changelog), and genuinely reviews functional peers rather than being a scraped AI spam farm.
   - Listed products receive clickable external links (skip `no_outbound_link` text-only lists or closed affiliate-only directories where non-affiliate tools cannot qualify).
   - The target product is currently omitted (or listed with outdated/incorrect facts) and has a concrete, verifiable differentiation worth adding.
3. **Preserve strict spam & authorization boundaries:**
   - Record provenance (`ai_cited_listicle`, observed prompt/query, assistant or search surface, observation date) and route to `editorial_outreach`.
   - Prepare a concise, fact-checked inclusion/correction packet for the owner; **do not email authors or submit editorial contact forms unless outreach is explicitly authorized**.
   - **Never** purchase undisclosed `#1`/`#2` listicle placements, offer undisclosed compensation for dofollow links, or enroll the site in automated cross-site reciprocal link-exchange networks—all violate Google's link-spam policy and risk site-wide manual or algorithmic demotion.

## Quality-first channel filter: reject low-authority generic directories, keep high-trust `nofollow`/`ugc`

Evaluate every candidate by **real audience/organic presence, topical fit, and platform trust** before inspecting its `rel` attribute:

| Tier | Channel profile | Link attribute stance | Action |
| --- | --- | --- | --- |
| **Tier 1 (Primary SEO + GEO leverage)** | Competitor Link Intersect editorial guides, vertical blogs, trade/city media, maintained AI-cited `"best X"` / `"alternatives"` listicles, and open-data/MCP/tool linkable assets (`open-mcp-asset`) | Strongest source of real editorial `dofollow` equity and high-trust AI entity citations | Prioritize first; route editorial pitches to `editorial_outreach` drafts unless outreach is explicitly authorized. |
| **Tier 2 (High-trust niche & ecosystem hubs)** | Major software-alternative catalogs with real buyer traffic (e.g., AlternativeTo, SaaSHub), strictly niche-relevant vertical showcases (e.g., WebGL/3D galleries for 3D tools, OSS alternative catalogs for open-source repos), active high-signal GitHub awesome-lists & curated tech newsletters, and value-first vertical communities | **Welcome `nofollow` / `ugc` alongside `dofollow`** — Google treats `nofollow`/`ugc` as hints, healthy link profiles require natural attribute diversity, AI answer engines cite authoritative web mentions regardless of `rel`, and these hubs drive real human visitors | Keep eligible whenever topical fit and live rules pass (respect `human_only_policy` and anti-bot gates). |
| **Demoted (`low_authority_generic_directory`)** | Catch-all "submit your startup / indie launch / SaaS / tool" directories and lookalike launchpad templates lacking niche topical alignment, editorial curation, or observable real readership | **Skip even when `$0`, badge-free, and `dofollow`** — Google's Link Spam Policy explicitly covers low-quality directory/bookmark links; SpamBrain discounts them, and bursty submissions on young domains (`< 6` months or sparse natural links) risk unnatural velocity/relevance noise with near-zero referral traffic | Skip by default and record `low_authority_generic_directory`. Never use generic launchpads to pad recurring batch quotas. Only touch if the owner explicitly requests a launchpad blitz after seeing the tradeoff. |

**Pacing & historical cleanup:**
- Prefer low-frequency quality schedules (e.g., weekly `2–4` high-signal editorial, AI-cited, competitor-intersect, or vertical ecosystem targets) over rapid bulk directory quotas (e.g., `10` generic directories every 48 hours).
- Do **not** advise submitting a Google Disavow file for a modest backlog of historical low-authority generic directory links unless Search Console reports a Manual Action or there is evidence of a large-scale paid/manipulative link attack. Per Google's disavow guidance, SpamBrain ignores routine low-quality directory links and unnecessary disavow files risk unintended harm—simply stop submitting to generic directories.

## Directories and launches

Use the platform's current public rules and final submission route. Check:

- Eligible product type and category: verify the directory's homepage scope in addition to its `/submit` route—a developer-tool directory does not accept every website built by a developer, and some AI-only directories expose a generic `/submit-tool/` form without stating the AI-only restriction on the submit page itself.
- Existing listing, pending review, prior PR, launch date, account and age requirements.
- Free tier limits, actual queue wait times (waiting for asynchronous slot-calendar hydration rather than trusting initial `"0/25"` placeholders, confirming selectable free slots exist inside capped 14-day to 26-week booking windows, and checking late-stage multi-step plan/scheduling screens that hide 12-month or 2+-year private draft queues even when `/pricing` and `llms.txt` omit the backlog, or post-submit publication screens hiding forced voting/review checklists or badge gates), interstitial second-step upsell modals (`"Last chance to upgrade"` / `"Continue without a pass"` — confirm the final dashboard/ticket receipt rather than assuming the first button submitted), karma or engagement-point requirements on the free tier (`karma_engagement_gate_or_forced_badge`), moderation delay, paid-only review, paid-indexing walls (`paid_indexing_wall`, where Google indexing itself is gated behind a paid tier), pre-selected paid/badge defaults (check whether a separate free, badge-free `nofollow` tier exists on the form), required reciprocal badge (including mandatory consent checkboxes at the bottom of the form whose fine print requires a reciprocal backlink despite marketing copy calling the badge optional, and conditional `POOL FULL · BADGE SUBMISSION` flips contradicting `pricing.md`/`llms.txt`/MCP tool docs), uploaded asset constraints (prefer PNG/JPG derivatives when a site ships only `.svg` logos or `.webp` covers), forced third-party voting/review/social-post gates, excessive OAuth permissions (`excessive_oauth_scope` — abort immediately if Google/GitHub OAuth requests Calendar, Contacts, Gmail, Drive, or repo write scopes), ID verification requirements, mandatory newsletter enrollment bundled into login/OAuth, and pre-checked third-party partner waitlist or cross-site account-creation checkboxes that may re-render across wizard steps.
- Explicit human-only / no-AI-agent submission policies, text or math anti-bot questions, client-side proof-of-work verification gates, `<form action="mailto:...">` pseudo-forms (`email_outreach_only` — not server-side self-serve forms), disguised checkout submit buttons (`"GO TO FINAL PAYPAL"`, `"$1.99 - Submit Product"`), broken OAuth configurations (`broken_oauth_config`, e.g., missing `client_id` or `AccessDenied` callback failures), broken submission endpoints (`broken_submit_endpoint`), broken static GET-reload forms that echo query parameters without confirming storage, header search inputs (`input[name="q"]`) colliding with generic single-field form selectors, and honeypot traps identified structurally (`aria-hidden="true"`, `tabindex="-1"`, offscreen CSS positioning such as `-left-[9999px]`/`-left-[10000px]`, hidden CMS inputs such as ACF `_validate_email` or Akismet `ak_hp_textarea`, duplicate-named honeypots repeated across sibling free/sponsor forms on the same page, and non-obvious names such as `ref_channel` alongside `website`/`company`/`botcheck`).
- For curated GitHub repositories or awesome-lists, recent closed-PR `merged_at` history (not just star count or `pushed_at`) and `CONTRIBUTING.md` rules to catch both unmerged PR backlogs and forced repository star-gates (`forced_repo_star_gate`, e.g., demanding `gh api --method PUT /user/starred/...` before opening a PR).
- Whether it creates a durable indexable public product page with a direct clickable anchor to the target domain — inspect one existing live listing before signing into unfamiliar catalogs to rule out `no_outbound_link` aggregators, interstitial `/redirect?url=...` wrappers, and multi-site badge-gated template clones (such as SubmitSaaS or MkDirs clones), verify anonymously when a launchpad queues homepage voting far ahead yet immediately publishes an indexable `/tool/<slug>` or `/products/<slug>` page, check `meta robots` anonymously on instant or quick-listed pages to catch conditional `<meta name="robots" content="noindex,follow"/>` walls (engagement-gated, unclaimed AI-inferred, or pending-handshake listings), and check `/sitemap.xml` during pending rechecks when directories append random suffixes or non-obvious path prefixes to slugs — versus a tier-2 companion-repo-only listing (`tier2_repo_link_only`), an ephemeral or `noindex` launch wall, an incidental `noindex` founder/account profile auto-created during onboarding, a private dashboard, a queued application or only an outbound tracking link, and whether multiple directories share the same operator/template across separate root domains.

Availability can change between a list, landing page and final form. Recheck a stale “free, no account” claim instead of repeatedly attempting the old route. A queue is not a live link. An estimated wait is the platform's claim, not a deadline guarantee.

## Social tips and authority scores

Extract the actual method and platform names from a readable post; include relevant corrections. Verify the decisive conditions on official pages. A social claim that a platform is “high DR” or “dofollow” does not establish the score's freshness, the new page's visibility or its actual link attributes.

Use an existing authorized provider when available. Do not require a paid subscription or invent a metric when none is available. For high-DR-only work, qualify the metric before counting a target as meeting the requested filter. If score verification is inaccessible, report that limitation and keep any useful unscored options separate.

Use qualitative priority unless the user supplies a scoring method: audience fit, specific recommendation value, credible page quality, accessible contribution route, cost/effort and evidence of maintenance. DR can break ties among suitable opportunities. A number alone cannot override eligibility, poor content or manipulative placement conditions.
