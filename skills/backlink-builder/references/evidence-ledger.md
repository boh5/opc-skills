# Submission and public-link evidence

Read when executing a batch, reconciling previous attempts or reporting counts. Reuse an existing project ledger rather than creating a second source of truth. The fields below are a compact recording contract, not a required software dependency or a demand to save files.

## Per opportunity

Record only what is needed to avoid duplicate actions and substantiate the result:

| Field | Record |
| --- | --- |
| Target | Product and canonical domain; approved contact identity reference, without credentials |
| Source | Discovery URL, competitor referring page (plus matched competitors, Link Intersect count, and triage lane: `self_serve_directory`, `editorial_outreach`, `linkable_asset_gap`, `community_deep_link`), or supplied record; actual observation date/time |
| Platform | Canonical platform/operator and submission URL; distinguish different services using the same form host |
| Qualification | Audience/category fit, current rules URL, actual price, reciprocal link, indexability/`noindex` or retention cap, human-only/anti-bot policy, account or subscription conditions |
| Authority | Provider/metric, value or unknown, rated domain/subdomain, observation/data dates and source; keep historical claims labeled |
| Submission | `prepared`, `submitted`, `blocked`, `skipped`, `rejected` or `unknown_result`; timestamp, actual action, receipt/ID/PR and reason (e.g., `human_only_policy`, `anti_bot_challenge`, `identity_verification_required`, `excessive_oauth_scope`, `broken_oauth_config`, `broken_submit_endpoint`, `paid_only`, `paid_indexing_wall`, `free_queue_soft_paywall`, `karma_engagement_gate_or_forced_badge`, `forced_reciprocal_badge`, `forced_third_party_voting_gate`, `forced_social_post_gate`, `forced_repo_star_gate`, `mandatory_newsletter_subscription`, `no_outbound_link`, `email_outreach_only`, `broken_static_get_form`, `unmerged_pr_backlog`, `noindex_ephemeral`, `hijacked_spam_domain`, `competitor_owned_network`, `spam_or_comment_farm`, `editorial_outreach_not_authorized`) |
| Publication | `not_checked`, `pending`, `account_only`, `unverifiable_bot_wall`, `tier2_repo_link_only`, `public_verified`, `removed` or `unknown`; destination URL and verification method (`anonymous_public_html`, `anonymous_browser_rendered`, `signed_in_only`, `unverifiable_bot_wall`) |
| Link | Exact anchor target, redirect destination if checked, observed `rel` tokens, `noindex` observation, placement type (`direct_anchor`, `tier2_repo_link_only`, `plain_text_mention`, `image_only`) and check time; unknown stays unknown |
| Outcome | Separate indexing evidence/date, referral traffic window or conversions if actually available |
| Next action | Required owner step or later review, existing follow-up identifier when applicable; otherwise none |

`submitted` requires an actual receipt or equivalent confirmation (verified after clearing any interstitial second-step upsell modals so the resulting dashboard/ticket status confirms creation, including an explicit `"already in the queue"` confirmation after an interrupted asynchronous check, or verified `2xx` submission API + success-only SPA form reset when a brief toast fades before capture—never a silent GET query-string form reload, a `<form action="mailto:...">` trigger, a post-submit 12-month or 2+-year private soft-paywall draft queue, a zero-selectable-slot calendar, a conditional `POOL FULL` badge gate, or an incomplete forced voting/review checklist). `public_verified` requires an independently opened anonymous public page (raw HTML or zero-cookie rendered browser DOM for client-rendered directories, discovered via direct URL or `/sitemap.xml` when hosts assign random slug suffixes) containing a usable clickable link directly to the target domain (or verified redirect destination when tracking redirects such as `/go/<slug>` are used); when a launchpad queues homepage voting years ahead yet publishes an anonymously verifiable, indexable product page immediately, verify that page anonymously and record both the live link and the long homepage launch queue transparently. Pages carrying `<meta name="robots" content="noindex,...">` (such as conditional engagement-gated launch boards, unclaimed AI-inferred quick-listings, or pending-handshake MCP pages that remain `noindex,follow` until verified), incidental `noindex` founder/account profiles auto-created during onboarding, `no_outbound_link` directory cards, and `tier2_repo_link_only` listings (which link only to a companion GitHub repository while rendering the target URL as unlinked plain text) must be kept outside indexable direct target-domain backlink and referring-root-domain counts until anonymous recheck confirms `noindex` is cleared. When anonymous checks hit a bot or Cloudflare challenge (`unverifiable_bot_wall`), keep that record separate from `public_verified` even if a signed-in page renders live. A past `public_verified` record is historical until rechecked; disappearance does not erase that earlier observation. Append transitions or preserve previous evidence when updating the latest status.

Optional local screenshot/HTML references can preserve an observation when writes are authorized. Otherwise quote the short relevant UI result and describe the checked link in the response. Never store passwords, session data, OAuth tokens, private edit links, signed progress or post-submit upsell/promote receipt URLs, API access tokens or unrelated mailbox contents. When two distinct root-domain directories appear to share the same operator or platform template, note that observation transparently alongside the distinct root-domain count. Synthetic test records remain synthetic.

## Reconcile a batch

Report separate totals for:

1. New independently verified anonymous public placements, with attributes, `noindex` status and provenance (separate newly promoted prior pending submissions from new current-batch placements).
2. Newly verified referring domains versus additional pages on a previously linked domain, using the same domain definition as the baseline.
3. Live signed-in-only or bot-wall-blocked placements (`account_only` / `unverifiable_bot_wall`) kept outside the independently verified anonymous count.
4. New successful submission receipts, and how many still await publication or email confirmation.
5. Prepared, blocked (including `human_only_policy` and CAPTCHA/math anti-bot gates), skipped (including `paid_only` and `noindex_ephemeral`), rejected and unknown-result attempts, without adding them to successful submissions.
6. Actual spend; unknown charges must not be silently reported as zero.

A submitted application can later become a public placement, so these totals are separate views and must not be added together as “total backlinks.” A PR URL is a contribution receipt; a merge still needs the deployed page checked. A product's signed-in status page cannot establish anonymous access. A visible homepage URL may be plain text rather than a clickable anchor.

When exact `rel` inspection is unavailable, report the public link with attributes unknown. Google documents [`sponsored`, `ugc` and `nofollow`](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links); absence of these tokens is an observed attribute state, not a promise of search credit. [Ahrefs distinguishes domain-level DR from page-level UR](https://help.ahrefs.com/en/articles/1409408-what-is-domain-rating-dr); neither score verifies publication or search outcomes.
