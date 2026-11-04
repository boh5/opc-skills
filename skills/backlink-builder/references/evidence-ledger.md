# Submission and public-link evidence

Read when executing a batch, reconciling previous attempts or reporting counts. Reuse an existing project ledger rather than creating a second source of truth. The fields below are a compact recording contract, not a required software dependency or a demand to save files.

## Per opportunity

Record only what is needed to avoid duplicate actions and substantiate the result:

| Field | Record |
| --- | --- |
| Target | Product and canonical domain; approved contact identity reference, without credentials |
| Source | Discovery URL, competitor referring page or supplied record; actual observation date/time |
| Platform | Canonical platform/operator and submission URL; distinguish different services using the same form host |
| Qualification | Audience/category fit, current rules URL, actual price, reciprocal link, account or subscription conditions |
| Authority | Provider/metric, value or unknown, rated domain/subdomain, observation/data dates and source; keep historical claims labeled |
| Submission | `prepared`, `submitted`, `blocked`, `skipped`, `rejected` or `unknown_result`; timestamp, actual action, receipt/ID/PR and reason |
| Publication | `not_checked`, `pending`, `account_only`, `public_verified`, `removed` or `unknown`; destination URL and visibility evidence |
| Link | Exact anchor target, redirect destination if checked, observed `rel` tokens, placement type and check time; unknown stays unknown |
| Outcome | Separate indexing evidence/date, referral traffic window or conversions if actually available |
| Next action | Required owner step or later review, existing follow-up identifier when applicable; otherwise none |

`submitted` requires an actual receipt or equivalent confirmation. `public_verified` requires an independently opened public page containing the usable link. A past `public_verified` record is historical until rechecked; disappearance does not erase that earlier observation. Append transitions or preserve previous evidence when updating the latest status.

Optional local screenshot/HTML references can preserve an observation when writes are authorized. Otherwise quote the short relevant UI result and describe the checked link in the response. Never store passwords, session data, OAuth tokens or unrelated mailbox contents. Synthetic test records remain synthetic.

## Reconcile a batch

Report separate totals for:

1. New independently verified public placements, with attributes and provenance.
2. Newly verified referring domains versus additional pages on a previously linked domain, using the same domain definition as the baseline.
3. New successful submission receipts, and how many still await publication or email confirmation.
4. Prepared, blocked, skipped, rejected and unknown-result attempts, without adding them to successful submissions.
5. Actual spend; unknown charges must not be silently reported as zero.

A submitted application can later become a public placement, so these totals are separate views and must not be added together as “total backlinks.” A PR URL is a contribution receipt; a merge still needs the deployed page checked. A product's signed-in status page cannot establish anonymous access. A visible homepage URL may be plain text rather than a clickable anchor.

When exact `rel` inspection is unavailable, report the public link with attributes unknown. Google documents [`sponsored`, `ugc` and `nofollow`](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links); absence of these tokens is an observed attribute state, not a promise of search credit. [Ahrefs distinguishes domain-level DR from page-level UR](https://help.ahrefs.com/en/articles/1409408-what-is-domain-rating-dr); neither score verifies publication or search outcomes.
