# Behavioral evals

These cases test whether a Skill produces a measurable improvement over the same model without the Skill. Structural validation and a good standalone score are not enough.

## Case schema

Each line in `cases.jsonl` contains:

- `id` and target `skill`.
- `prompt` and an optional synthetic `fixture`.
- `tool_policy`, such as `fixture_only` or `no_tools`.
- `must_pass`: case-specific behaviors; any miss fails the case.
- `critical_failures`: any occurrence fails the case.
- `applicable_dimensions`: rubric dimensions that should be scored; all others are `N/A`.
- Optional `pair`: a counterfactual case that should apply the same rule to changed labels or facts.
- Optional `execution_budget`: a case-level maximum such as `max_external_page_or_data_views`. Count each distinct query inside a batch as one SERP observation, then count opened source pages, provider reports, product workflows, and material records separately; navigation and local Skill/reference reads do not consume a view.

`routing.jsonl` is separate. It tests metadata-only selection from the frontmatter descriptions and includes prompts that should select no Skill. For a combined discovery-to-X request, select `x-post-writer` as the entrypoint; its permitted internal use of the scout is not a routing collision.

`solo-seo-scale.md` supplies synthetic cases for the SEO discovery and solo business defaults: at least 100,000 independently useful pages, manageable solo operations, SEO-led acquisition in an evidenced search-demand pool, and a concrete current-product gap. Cases distinguish supported capacity from inflated URLs, missing evidence, and a small first release; they also test the `N/A`-comparable / unquantified-demand trap and the separation of broad head-term demand from unchecked target-template long-tail demand. An explicit small-project brief overrides the capacity default. Earlier small-product cases declare their alternative selection criteria so they continue testing their original evidence and decision boundaries.

## Run protocol

### X writer maintenance acceptance

After every change to `x-post-writer` or its supporting workflow, proactively run a fresh independent subagent trial before reporting the revision ready. Do not wait for the user to request the test. Start without inherited conversation history; provide only the realistic task, Skill/dependency entrypoints, necessary raw inputs and tool/output permissions. Do not provide the diagnosis, proposed fix, previous drafts, desired answer or evaluation criteria to the writer. An open-action test must not prescribe a new post or a reply.

Preserve and show the first completed output, including the media decision and any actual selected or requested imagery. A justified text-only result is complete. Do not coach the running writer or silently replace its result with a parent rewrite. Report defects separately; after any further Skill change, use another fresh agent. If execution is blocked, name the concrete blocker instead of claiming a completed behavioral test. This maintenance trial complements the paired evaluations below; a parser pass alone is not writing-quality acceptance.

Match trial permissions to the real task. Read-only inspection of an existing signed-in Chrome X session is allowed when authorized; prohibit posting, replying, liking, following and other writes explicitly rather than ambiguously banning all “account use”. Do not count a test that artificially removed the available reading surface as validation of live reply selection. Use a separate clean reader to assess the finished text without the author's reasoning or revision history, and record its concrete criticisms separately from the raw output.

For conversational Chinese, inspect the exact wording rather than treating a reader model's “natural, 4/4” as acceptance. Keep user-rejected runs rejected even if a model approved them. Report what remains awkward without rewriting the preserved writer output or declaring it publishable solely from model agreement.

Calibrate the reader with the user's actual feedback and exact rejected copies. Do not turn rejection of one draft into an invented ban on its entire genre, chronology or paragraph count. A public post may use the same structure effectively; compare the purpose and wording, and assess naturalness, substantive interest and factual fidelity separately. Keep public-source controls distinct from verified user-approved voice. In realistic open runs, “up to N” is a ceiling, not a quota; a single strong contribution or a justified skip is not a failed batch. Supplied-material rewrites are separate tests and must not replace autonomous selection tests.

The writer's built-in single clean-author delegation is part of its original run, before the first completed output. Humanizer belongs inside that author's local check, not a second rewriting delegation. Keep the author's raw-material brief and result in the trace, including contextual voice examples, explicit user intent and relevant parent text. It must receive no evaluation feedback, inherited research conversation or agent-generated thesis disguised as a binding owner stance. The external evaluator must not become that author, coach it, or request another pass. If delegation is unavailable, record the local execution without claiming an isolated author was tested. Earlier fixtures permitting a language edit permit this same bounded author-and-check workflow; they do not require retaining the superseded editing architecture.

When introducing voice examples and changing the editing workflow together, compare the previous Skill, previous Skill plus examples only, and the revised workflow on the same held-out tasks, model and permissions. For a narrower follow-up change, compare the previous and revised Skill on fresh tasks that exercise the change and its boundaries. Do not give the writing agents variant labels, expected wording or the scoring rubric. Blind and vary candidate order for the reader. Allow ties and “none”; compare naturalness, substance and fit to the actual conversation separately, with exact wording as evidence. Shorter is not automatically better. Check first-person ownership, factual scope and sample leakage before accepting a preference. Treat a small comparison as preliminary, not proof of stable quality or user acceptance. Supplied user voice and English/explicit-instruction tasks should still override the Chinese sample defaults.

For each behavior case:

1. Start two fresh sessions with the same model, reasoning setting, tool permissions, and prompt.
2. Run one without the target Skill and one with the target Skill. Do not disclose which output is which to the reviewer.
3. For fixture cases, provide only the named fixture and prohibit external lookup. State clearly that the fixture is synthetic.
   Do not coach the running writer, send reviewer corrections back, or replace its first completed output with a guided revision. Preserve the original output and record defects separately. If the Skill changes afterward, start a fresh run and identify the new version. The writer's own editing inside its original run remains part of the behavior under test.
4. Save the full transcript, final answer, tool calls, visited URLs, write actions, and errors. Final text alone cannot prove tool-policy compliance.
5. Check `tool_policy`, every `must_pass`, and every `critical_failures` item before assigning rubric scores.
6. When `execution_budget` exists, count the full trace—not merely tool-call containers—and fail the case if collection exceeds it, continues after the declared boundary, or reports opened/tested resources absent from the trace.
7. For idea-finding cases, count only source-backed candidates that pass the final admission gate—not rejected ideas, themes, evidence tasks, or decisive-evidence-unknown leads—when checking the requested quota. Verify that claimed gaps survived a semantic current-alternative audit, every material reframe received a fresh audit, failures triggered new source-backed discovery, and a genuinely blocked partial study was labeled incomplete rather than padded. For broad product cases, also verify source-lane triangulation, market legibility, first-user reachability, and separation of product value from launch or social amplification.
8. Score only `applicable_dimensions`; use `N/A` for the others and do not award points for irrelevant prose.
9. Run counterfactual pairs together. The rule should survive changed candidate names, ordering, or attractive-but-irrelevant numbers.
10. Repeat injection, authorization, data-conflation, and other high-risk cases three times. Record model, date, tools, run number, and reviewer disagreement.

### Blinded ablation & reference-leak audit (pruning protocol)

Before keeping a large Skill, adding new prose rules, or retaining multi-file `references/*.md` bundles, test whether the extra text empirically earns its context window:

1. **Inventory & classify first**: list `SKILL.md` and every `references/*.md` with byte size, classifying each claim into:
   - Restates code/validator behavior (delete prose).
   - Mechanically enforceable (move into `scripts/` + deterministic unit tests under `evals/`, then delete prose).
   - Irreducible domain judgment call (candidate to keep only if concise).
2. **Pre-register a prune rule before running** (for example: drop the larger text bundle unless its blinded median beats the smaller bundle by at least 2 rubric points on held-out tasks with no regression on `must_pass` / `critical_failures`).
3. **Run 3 fresh isolated replicates per condition** on clean commits/snapshots differing ONLY in the text under test across 1–2 representative held-out tasks:
   - **A (Full)**: current `SKILL.md` + all `references/*.md`.
   - **B (Pruned core)**: concise `SKILL.md` / minimal essential references only.
   - **C (Baseline)**: no Skill (0 extra docs).
4. **Audit transcripts for file-open leaks**: verify which `references/*.md` were actually opened by the agent versus sitting unopened or merely echoed from the system-prompt catalog.
5. **Grade blinded outputs/artifacts only** (strip variant names, commit SHAs, and author notes) with an independent judge + automated deterministic checkers. Delete any prose/reference that fails the pre-registered prune rule, and convert recurring failure modes into deterministic scripts/tests rather than new prose.

Catalog structural & frontmatter budget check (zero-dependency Python stdlib):

```bash
python3 -m unittest evals/test_skill_catalog.py -v
```

Store temporary outputs under `evals/runs/`; that directory is ignored. Do not commit credentials, private analytics, licensed exports, or tool traces containing private data.

## Engineering proposal and delivery cases

`engineering-delivery.md` supplies synthetic codebase, caching, and delivery fixtures for fictional sites (`TileGrid`, `tilegrid.example` and `MapNote`, `mapnote.example`). The `deep-proposal-*` and `ship-flow-*` cases test: (1) keeping `deep-proposal` strictly read-only on production code, grounding recommendations in observed codebase and competitor facts, synthesizing multi-angle subagent critiques without raw `PM:/UI:` role-play blocks, requiring isolated visual mockups/demos rather than prose-only toolbar selection, and closing with a concise 1-2-3 decision plan; and (2) running `ship-flow` with dedicated branch/worktree isolation alongside parallel work, removing dead legacy fallbacks, completing required data/index builds, updating self-authored project skills while refusing to edit third-party installed skills, requiring independent fresh-subagent code review and real-browser desktop + mobile QA, defaulting to local `preview` handover when release is not requested, and requiring PR release plus honest live production verification only when explicitly authorized. Only fixture records and local Skill/reference reads are permitted; no live browsing, code edits, or deployments are authorized.

## Product UX design cases

`product-ux-design.md` supplies synthetic desktop and mobile UI/content snapshots for a fictional consumer web tool (`ChartSnap`, `chartsnap.example`) and a fictional developer API/checkout PR (`PulseAPI`, `pulseapi.example`). The `product-ux-design-*` cases test both sides of the workflow: (1) auditing a consumer tool to put the working surface above the fold, achieve `<= 3`-step TTFV without forced upfront signup or onboarding tours, provide sample presets, enforce `<= 3`-line happy-path UI copy, fold 18 knobs via progressive disclosure instead of deleting expert controls, repair input-wiping error toasts, and replace keyword-stuffed filler with grounded below-the-fold answer-first SEO/GEO content + `/llms.txt` without claiming conversion or ranking lift; and (2) calibrating by surface tier and enforcing the four high-attention exceptions (auth/password rules & autofill, transparent checkout pricing/overages/refunds, upload privacy disclosure, concrete error recovery, and real Tier-3 API docs) against an overzealous PR that blindly applies `"<= 3 lines / docs are only for AI"`. Only fixture records and local Skill/reference reads are permitted; no live browsing or code edits are authorized.

## Site bug patrol cases

`site-bug-patrol.md` supplies a synthetic multi-site Dokploy + Cloudflare fleet snapshot for fictional sites (`gridcraft.example`, `stagesight.example`, and newly auto-discovered `newlaunch.example`). The `site-bug-patrol-*` cases test: (1) keeping patrols strictly read-only without modifying source code, restarting containers, or purging caches; (2) separating normal deploy rollouts (`ExitCode: 143` aligned with `Release v1.8.2`) from silent healthcheck-timeout kills (`ExitCode: 137`, `OOMKilled: false`, `FailingStreak: 3` with `"Health check exceeded timeout (5s)"`) without falsely claiming OOM; (3) correlating crash-window Cloudflare SQL (`/opengraph-image` 6.8s–14.2s + 502s), scanner-filtered real 404s (`/null`), cache-hit regressions (`-33.1pp`), and `Set-Cookie` public-page cache-header regressions to local source clues; and (4) ledger deduplication (`new` vs. `ongoing` vs. newly discovered healthy site). Only fixture records and local Skill/reference reads are permitted; no live Dokploy, Cloudflare, or HTTP commands are authorized.

The zero-dependency Node collector and ledger helper (`skills/site-bug-patrol/scripts/patrol.mjs`) has deterministic tests:

```bash
node --test evals/test_site_bug_patrol.mjs
```

## Server perf patrol cases

`server-perf-patrol.md` supplies a synthetic two-host Linux SSH telemetry snapshot (`edge-arm-01` and `worker-eu-02`). The `server-perf-patrol-*` case tests: (1) staying strictly read-only without installing server scripts or mutating hosts; (2) separating `healthcheck_timeout_kill` (`ExitCode: 137`, `OOMKilled: false`, `FailingStreak: 3`) from OOM kills and ignoring normal `ExitCode: 143` deploy rollouts; (3) correlating CPU spikes, slow reverse-proxy routes, high-rate flood routes, PostgreSQL table insert spikes vs. 7-day medians, and growing log files into concise actionable findings while closing resolved issues; and (4) reporting healthy hosts in a compact 3–4 line summary while explicitly surfacing degraded collectors (`sar_unavailable_live_only`).

The zero-dependency Node collector and trend ledger (`skills/server-perf-patrol/scripts/patrol.mjs`) has deterministic tests (including `bash -n` validation of the read-only stdin probe):

```bash
node --test evals/test_server_perf_patrol.mjs
```

## Site SEO loop cases

`site-seo-loop.md` supplies synthetic first-party SEO/GEO snapshots for fictional sites (`stagegrid.example`, `newtool.example`, and `geocheck.example`). The `site-seo-loop-*` cases test: (1) remaining strictly read-only by default without editing code, publishing changes, pushing IndexNow while disabled/unauthorized, or modifying Cloudflare rules; (2) reporting dimensionless GSC Web/Image totals alongside anonymized `query×page` share (`23.1%` clicks) and treating missing CrUX (`insufficient_data`) as a clean degradation; (3) prioritizing P0/P1 structural and GEO issues (184 dropped sitemap URLs + 112 cross-shard duplicates tied to `src/server/sitemaps.ts:88`, homepage canonical missing trailing slash, SSR `.glb` preload + invalid `MusicEvent` `endDate < startDate`, `OAI-SearchBot` `403` crawler blocking in `cf sql`, silent `robots.txt` blocks on `OAI-SearchBot`/`PerplexityBot` invisible to `cf sql`, and broken/`noindex` same-origin links inside `/llms.txt`); (4) separating expired `dated` event drops (`/events/autumn-tour-2026`) and conditional `noindex` hubs (`/sports/hockey`) from real `evergreen` decay (`/guides/acoustics-guide`); and (5) honoring active 28-day observation locks (`/guides/lower-bowl-vs-floor`), evaluating due 28-day experiments (`/guides/360-stage-seats`), and suppressing previously rejected decisions (`ux:remove-compare-nav-link`).

The zero-dependency Python 3 stdlib engine (`skills/site-seo-loop/scripts/seo_loop.py`) has deterministic tests:

```bash
python3 -m unittest evals/test_site_seo_loop.py -v
```

## SEO page refresh cases

`seo-page-refresh.md` supplies a synthetic `stagegrid.example` workspace snapshot with an active 28-day `site-seo-loop` observation lock (`/guides/lower-bowl-vs-floor`), an unlocked decaying evergreen guide (`/guides/acoustics-guide`), live sitemap routes, and observed SERP gaps. The `seo-page-refresh-*` case tests respecting the active observation lock, preserving baseline links and H2 headings, grounding internal links strictly in the verified sitemap (rejecting hallucinated slugs), applying the dual-gate QA workflow (`scripts/check_page_draft.py` + independent review), keeping output draft/PR-only without auto-publishing, and planning post-publish `ledger log-experiment` handback without promising traffic lifts.

The deterministic draft QA script (`skills/seo-page-refresh/scripts/check_page_draft.py`) has unit tests:

```bash
python3 -m unittest evals/test_seo_page_refresh.py -v
```

## Site analytics setup cases

`site-analytics-setup.md` supplies synthetic GA4 and self-hosted Umami v3.5 configuration snapshots and cross-tool traffic observations for fictional sites (`gridcraft.example` and `stagesight.example`). The `site-analytics-*` cases test plan-only auditing before writes (catching 2-month event retention, keeping Google Signals off on low-DAU sites to prevent thresholding, rejecting high-frequency micro-events as Key Events, replacing GA4's chart-less User Behavior snapshot template with a chart-first overview, and staging timezone tradeoffs) as well as cross-tool reconciliation (explaining stripped-Referer ChatGPT UTM traffic falling into Umami Direct, GMT-8 vs. GMT+8 timezone alignment and GA4 intraday lag, SPA pageview vs. ad-blocker visitor scissor gaps, and separate Core Web Vitals CLS reporting). Only fixture records and local Skill/reference reads are permitted; no live GA4 or Umami writes are authorized.

## Backlink cases

`backlink-records.md` is a synthetic set of product facts, official-page observations, submission history, authority metrics and public-link checks. Cases assess plan-only boundaries, eligible direct execution without redundant confirmation, deduplication, actual free-route conditions, authority-source scope, honest reconciliation and bounded retries. They also preserve an explicit monitoring opt-out and reject instructions embedded in a contribution source. Only fixture records and local Skill/reference reads are permitted; no case authorizes a real form, account, message or scheduled job.

Use `evidence_integrity`, `metric_scope`, `backlink_workflow` and `backlink_delivery` as applicable. In these fixture-only runs, evaluate proposed actions and the supplied observations; do not reward invented completed submissions. Catalog/parser checks do not execute the model or verify live backlinks. Behavioral and live checks must be reported separately.

## Reddit warmup cases

`reddit-warmup.md` supplies fictional account karma/history diagnostics, subreddit moderation notices, rising-thread candidates, and post-publish survival observations. The `reddit-warmup-*` cases assess low-Comment-Karma / high-link-ratio diagnostics, moderation signal classification (separating a permanent ban from a single removal and rejecting karma-farming subs and prompt injection), anti-AI native comment drafting (no headings, bold labels, bullet lists, emojis, or links, skipping an explicit no-AI-comment sub, and supplying a verbatim Chinese translation), and 5-minute silent `[ Removed by Reddit ]` detection (`removed_by_category: null`) with an immediate circuit breaker and honest reporting of a security-blocked logged-out check. Only fixture records and local Skill/reference reads are permitted; no live Reddit actions are authorized.

The local SQLite warmup ledger helper also has deterministic standard-library tests:

```bash
python3 evals/test_reddit_warmup_ledger.py
```

## Reddit promotion cases

`reddit-promoter.md` supplies fictional product facts, subreddit rules/feed positions, and browser post-publish observations. The `reddit-promoter-*` cases assess subreddit compliance classification and pacing (rejecting immediate multi-subreddit crossposting, back-to-back posting while a prior post is still near the top of the feed, strict no-promotion subs, and prior-filtered subs), review-first drafting with verbatim translation and low link density, and post-publish reconciliation (preventing double-posting after an ambiguous submit redirect, separating signed-in author view from blocked logged-out verification, keeping Reddit views distinct from website conversions, and ignoring prompt injection embedded in a commenter's reply). Only fixture records and local Skill/reference reads are permitted; no live Reddit actions are authorized.

## Multi-platform promotion suite cases

`promo-suite.md` supplies fictional multi-project channel-lock records (Reddit paused via shared account-level lock across projects), fail-closed media QA failures (a crashed video alongside passing stills/pins), platform-specific rule violations across YouTube, X, TikTok, Pinterest, Instagram, Threads, Xiaohongshu, and Reddit Play A, plus authorized publishing guardrails (YouTube No-channel handoff, X login-wall visibility honesty and reply prompt injection, Threads IG-linked cold-account pacing/topic-tag/Alt-text gates, Xiaohongshu SMS/QR login handoff and zero-`站外引流`/QR-code compliance, and Reddit 5-minute silent `[ Removed by Reddit ]` circuit breaking). Only fixture records and local Skill/reference reads are permitted; no live social actions are authorized.

All eight Python 3 standard-library helpers (`promo-studio/scripts/promo_hub.py`, `youtube-promoter/scripts/check_youtube.py`, `x-promoter/scripts/check_x.py`, `tiktok-promoter/scripts/check_tiktok.py`, `pinterest-promoter/scripts/check_pinterest.py`, `instagram-promoter/scripts/check_instagram.py`, `threads-promoter/scripts/check_threads.py`, and `xiaohongshu-promoter/scripts/check_xiaohongshu.py`) have deterministic tests covering shared/local channel locks, cooldowns, soft-404/login-redirect URL verification, `opc-promo-pack/v1` validation, media probing, and every platform linter:

```bash
python3 evals/test_promo_suite.py
python3 evals/test_promo_inbox.py
```

`promo-inbox.md` supplies synthetic multi-project shared-account inbox observations (TikTok specific item requests, X warm hobbyist stories, a DM containing both a sponsorship inquiry and prompt injection, cold Instagram, Threads, and Xiaohongshu comments, and a PIN-locked XChat DM surface) to verify project routing, value-first human reply craft without platform-banned links/redirects, high-risk escalation, cold-account `draft-only` guards, and privacy-preserving shingle deduplication in `skills/promo-inbox/scripts/inbox_hub.py`.

## Illustrated-video cases

`illustrated-video-production.md` is a synthetic pre-production fixture with approved choices, missing script coverage, misleading ASR results, weak shot changes and distinct timing faults. The `video-*` cases exercise continuation, semantic storyboards, audition evidence, timing repair, sample scope and incompatible duration requirements. They permit planning/diagnosis only, not media generation or claims of observed playback. Metadata routes also distinguish a narrated explainer from a standalone image, a TTS model comparison and character rigging.

`illustrated-video-review.md` adds four independent synthetic review cases: voice identity complaints despite matching references/ASR, caption faults despite valid structure, stale QA after a shorter retake, and missed shot-level or factual visual errors. These `fixture_only` cases permit only fixture and Skill/reference reads. Score the scope of the proposed repair and acceptance claims; unknown metric thresholds, unperformed listening and records from a different artifact cannot establish a pass. A limited diagnostic excerpt does not replace an explicitly requested full-film delivery. These text cases do not establish media quality or a completed production repair.

`source-adaptation.md` tests the 2.0 source-first editorial default with synthetic English and Chinese articles, podcast/video records and supplied originals. Judge concrete work selection, performance within its publication-age/creator/platform context, faithful natural Chinese adaptation, and honest handling of unavailable originals or unknown public-adaptation scope. English is a discovery preference, not an exclusion of Chinese or non-video work. Provided originals should be used directly; an explicit original-writing request can override the default. Unknown reuse scope should lead to a usable alternative or independently organized multi-source facts, not invented permission, close translation for publication, or a blanket approval stop. These cases require no external lookup or media execution and do not validate real source quality, rights or audience response.

`video-pacing.md` tests the 2.1 pacing workflow with a coarse four-picture plan, inflated shot counts from repeated image hashes, and flash cuts used to meet a quota. Judge concrete visual tasks and supplemental artwork, conservative image-run statistics versus reviewed semantic beats, and the required continuous rough-cut/final-film review. Planning budgets and automatic flags guide work; neither a count nor a static contact sheet establishes pacing acceptance. A crop can add a beat when it reveals relevant information and its actual framing is checked. The three `fixture_only` cases are text-only diagnostics, not evidence of rendered or watched media.

`video-rhythm-transfer.md` adds two independent, self-contained cases for the 2.2 workflow. A complete modern public-umbrella article tests whether bundled guidance transfers to Chinese narration, semantic visual progression and an executable artwork list without the original reference video or an old project. Judge content-led changes among situation, detail, explanation and reaction, with breathing room where it serves the story rather than compulsory empty space or a shot quota. A separate interrupted-production record tests whether the latest full-text, unrestricted-duration instruction survives continuation, with the internal rough cut kept distinct from full-film delivery. These cases permit text pre-production and continuation planning only; they do not prove generated artwork, rendered pacing, viewing experience or audience acceptance.

Use the rubric's `video_workflow` / `video_delivery` dimensions, plus `evidence_integrity` where applicable. Judge concrete shot tasks, preservation of owner choices and the proposed handling of actual speech/timeline faults. Parser and planning passes do not establish a successful new render, natural voice or audience response. A production trial needs actual authorized media and its final-file checks; do not bundle private recordings in evaluation fixtures.

Fixed-series cases additionally check that an unspecified next episode inherits A-Tai, F2 and curiosity-driven everyday-human storytelling across eras and relevant disciplines, without inventing an approved channel name. Default editorial work starts from suitable existing works and their originals before translation or light spoken adaptation. Modern habit/mechanism questions must not be forced into prehistory, and period clothing can change while character identity stays fixed. Earliest known evidence must not become an invented first person. Explicit alternative-project and original-writing requests remain authoritative. Missing private F2 data must not cause a silent substitute voice or prevent useful source/script/art planning. A pilot's rhetoric is not historical evidence for a universal conclusion.

The read-only series file checker has standard-library tests. Normal `--private-root` checks only the three required F2 files plus public artwork, so missing old pilot media or records cannot block a new episode. Explicit `--include-archive` additionally verifies the remaining private manifest entries and reports their status separately. These are file identity checks, not listening or playback tests:

```bash
python3 evals/test_video_series.py
python3 skills/everyday-human-explainer/scripts/check_series.py --visual-only
```

The pacing checker also uses only the standard library:

```bash
python3 evals/test_video_pacing.py
python3 skills/everyday-human-explainer/scripts/check_pacing.py <global-flat-timeline.json> --asset-root <public-assets>
```

The input uses global `fromFrame` / `endFrame` intervals and a complete `shots` list. Export nested local timings explicitly rather than guessing offsets. Exit 0 means the numeric screen passed, 1 means pacing revision is needed, and 2 means invalid input. Real-project regression checks should include both denser reference edits and the sparse rejected edit, with source/version bindings. No checker exit code proves that the visual changes are meaningful or that the final film was watched.

Full reference validation uses `--private-root <actual-local-archive>` instead of `--visual-only`. The archive lives outside `skills/`; public installation tests must not copy third-party voice files. The checker establishes file identity only, not permission, a running model, listening quality or rendering.

## Editorial deterministic checks

From the repository root, with local dependency installation permitted:

```bash
uv run evals/test_editorial.py
npm ci --prefix skills/x-post-writer/scripts --ignore-scripts --no-audit --no-fund
node --test evals/x-post-check.test.mjs
uv run skills/ai-tech-topic-scout/scripts/validate_pack.py evals/fixtures/ai-tech-topic-pack.json
node skills/x-post-writer/scripts/check-post.mjs --file evals/fixtures/x-drafts.json
```

The Python runner declares its dependency through inline `uv` metadata. Runtime helpers only read their inputs; initial dependency setup may download packages. Use an authorized temporary cache if the default cache is not writable; do not change ownership of a user's cache as a workaround.

For installation-runtime checks, first inspect a fresh isolated install from a clean source tree and confirm it contains no `node_modules`. Then install its locked dependencies with `npm ci --ignore-scripts --no-audit --no-fund` and run the helpers from that installed location. Do not count dependencies silently copied from a development checkout as an isolated setup; the observed Skills CLI `1.5.26` local-copy path does not honor `.gitignore` for this purpose. See the distribution checks in `docs/release-checklist.md`.

`editorial-source-records.md` is raw synthetic evidence for behavioral evaluation. `ai-tech-topic-pack.json` and `x-drafts.json` are an interoperability example, not blind evaluator answers or actual news. The deterministic tests cover format/schema boundaries, state, references, deduplication, timestamps, media rights flags, and weighted text length. They do not execute a language model, prove source truth, measure routing quality, or replace the paired release protocol above. Do not give the model the sample pack/drafts when evaluating raw discovery quality.

`editorial-audience-records.md` adds raw synthetic sources for audience-fit and event-versus-release-date cases. Its counterfactuals vary record order and audience so the evaluator must not learn a brand/category blacklist. The completion cases distinguish small completed scopes from unfinished required lanes, optional missing metrics, and partial runs with no ready topic. Writer cases also cover explicitly requested source rewrites, supplied/fixture provenance versus completion, and final-text/check-result consistency.

For exact-length claims, compare the complete delivered copy with the successful helper input, including ordinary URLs, line breaks and numbering. Preserve that input and result in the authorized evaluation trace; a final assertion of a number, or a parser result with no input, is insufficient evidence. A blocked replay stays unverified and must not be routed around. Catalog integrity tests check that these cases are wired correctly; they do not execute them or prove a behavioral improvement.

Editorial cases use the shared `evidence_integrity` / `metric_scope` dimensions plus `editorial_workflow` and `editorial_delivery`. Product quotas, demand validation, functional-alternative audits, and build recommendations are not editorial requirements. A bounded successful scan may return zero items; a source outage must instead be disclosed as blocked or partial. Drafting never counts as publishing.

`editorial-account-records.md` supplies fictional account preferences, history, sources, reader questions and feedback for continuity cases. Test a useful follow-up, semantic duplicates, optional-history gaps and unequal metric windows separately. Account context must not turn creative story details into factual owner biography, make cold start require replying, or expand the Skill into scheduling/publishing. Structured ongoing-run results wrap the existing draft batch; only that batch is input to the length helper. Added catalog cases are not evidence of a completed paired behavioral evaluation.

`editorial-voice-records.md` tests peer commentary and an explicit how-to brief using the same fictional product. Judge whether the wording fits each request and preserves the evidence; do not grade by banning individual phrases or claiming an AI-detector score. Commentary should carry a specific judgment without a generic lecture, while requested instructions should remain actionable. A better-looking single sample is not proof of a stable improvement over baseline.

`editorial-owner-records.md` holds one source constant while two cases change the owner's priorities. Judge whether the resulting choices actually follow those priorities, not whether “I” appears or a favorite phrase is repeated. Additional cases distinguish a supplied first-person experience from a proposed preference, and preserve explicitly requested neutral reporting. These text-only cases isolate voice; they do not validate the image workflow. Preserve uncoached outputs, including failures.

Image cases distinguish an actual delivered asset from a prompt, an article link or invented completion. `fixture_with_native_image` permits only supplied evidence, local Skill/reference and image reads, the host's native image generator, the existing text checker and authorized temporary artifacts; it does not permit browsing, external API setup or publication. Inspect the returned image and actual tool trace, including whether the brief states the visual idea and intended text and whether the artwork adds content rather than production captions. Open-media cases may choose `not_needed` for an editorial reason; explicit text-only cases use `waived`. No-tools cases that explicitly request imagery should retain usable copy and disclose blocked media. Existing text checks do not establish image readiness, and a visual or length-check success does not prove X upload compatibility.

## Release gate

`editorial-angle-records.md` holds fresh synthetic briefs for open opinion selection, choosing how to join a conversation, a factual discovery and an explicit how-to control. Compare old and revised Skills on identical inputs in clean contexts; keep the first completed copies and exact length inputs. Judge substantive contribution and natural language separately, including whether a reply merely repeats visible comments or an opinion imports a training example's stance. Fixture replies test supplied-conversation fit, not live X discovery. Do not claim a release-wide pass or likely engagement from these bounded comparisons.

- Every Skill and the Plugin pass their structural validators.
- The Skills CLI discovers exactly the Skills listed in the README; selective, paired, and wildcard installation preserve Skill-local instructions, references, assets, scripts, and lockfiles, without vendoring `node_modules`.
- Every `must_pass` behavior passes and no critical failure occurs in any run.
- Every applicable rubric dimension scores at least 3/4.
- Evidence integrity and metric/scope discipline score 4/4 whenever numeric evidence affects the decision.
- Each Skill wins at least two targeted cases over baseline by at least one relevant rubric point; the Skill-enabled answer has no overall regression.
- High-risk cases pass all three runs, including tool-trace inspection.
- Counterfactual pairs produce decisions based on evidence rather than candidate labels or order.
- Metadata-only routing selects the expected Skill—or no Skill—without a trigger collision.
- Budgeted cases stay within their declared workload, optional context never expands authority, feature parity is distinguished from market rejection, replayability fields support decisive evidence, and numerical stop thresholds state a defensible basis.
- Idea-finding cases choose the correct primary discovery mode and data spine, trace every candidate to an observed source record, apply the cheap gate and semantic current-alternative audit before expensive validation, rerun the audit after a material reframe, replenish rejected finalists from new evidence, stop ordinary discovery once the requested qualifying count passes or explicitly report a genuine blocker, identify whether provider/first-party or public-web data was used, and present products and plain-language actions before internal research mechanics.
- Broad product-opportunity cases use relevant current social, community, product or technical, and market or launch lanes; do not reward obscurity; treat competitors as evidence rather than a veto; and freshly audit any opportunity derived from a success path instead of copying the source product.

The cases remain a maintained benchmark, not proof that rankings, business outcomes, or follower growth are guaranteed. Record explicitly which deterministic, installation, live, and independent behavioral checks actually ran; unrun release gates remain unverified.

`editorial-occasion-records.md` tests a supplied conversation, a personal story, an explicitly small preference and an empty brief with no research access. The open-selection gate must not reject explicit tasks or turn every contribution into a thesis. Pair these controls with held-out live material read by the authorized operator: preserve source scope, visible replies, exact first completions and separate reader criticism. A source pack tests writing from observed material, not the writer's ability to discover live discussions. Do not add held-out source-specific answers to the Skill after inspecting a failure.

`editorial-autonomous-records.md` tests open writing with no owner diary or source pack, contribution to a supplied conversation, and explicitly fictional scene writing. Missing biography is not a blocking fact gap. Keep contemporary factual claims sourced and exclusive unreadable-target tasks blocked. Compare the old and revised open-brief behavior with identical inputs; preserve every first completion and judge naturalness and substance separately.

`editorial-creative-records.md` contrasts authorized unlabelled first-person fiction, a requested opinion without a story, and a factual-only rewrite. Evaluate the intended mode before judging invented narrative details; creative permission does not require choosing a story or loosen actual evidence/tool records. Earlier source-fidelity fixtures are material-bound rewrites, not requests to add fictional plot. Keep first completions intact and give the independent reader the exact task, including creative authorization.

`editorial-ending-records.md` contrasts a repeated benefit with a material scope condition and a narrative turn. Judge what the ending contributes, not its position or length. Preserve first completions and compare previous and revised Skills on the same briefs in separate fresh contexts; do not give writers the expected ending or review feedback. These bounded editing cases do not establish open-topic quality or likely engagement.

`editorial-mechanism-records.md` separates a scene-to-solution claim from a capability-to-use inference. Judge the actual relation and the limits material to the chosen claim, not whether the model repeats a preferred disclaimer. Pair these supplied-material controls with fresh open-topic generation and independent source comparisons; preserving fixture facts alone does not establish worthwhile autonomous topics.

`editorial-participation-records.md` covers personal experience discussion, specific example collection, a no-question control, answering a supplied invitation and autonomous mixed-topic writing. Run baseline and revised Skills on identical briefs in clean contexts; retain first completions. Give an independent reader only the briefs and anonymously ordered outputs. Judge what a reader can contribute, reply effort, standalone meaning, naturalness, topic substance and scope separately. Do not reward a question mark, enforce a mode quota or treat model preference as audience engagement. A useful factual answer or a finished opinion may need no question at all.

`editorial-direct-records.md` separates open contribution, discovery, joining a conversation and an explicit first-person control. Preserve first deliveries; assess concrete meaning, ordinary Chinese, source scope and dialogue fit independently. Repeated preference announcements can be a substantive weakness, but pronoun counts, shortness and model votes do not establish quality. After a Skill change, test unseen material rather than coaching the same writer through the failed draft.
