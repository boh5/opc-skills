# Backlink Channel Radar & Known-Pitfall Filter

**Last verified:** `2026-12-04`

> **Living lead radar — not a fixed submission list or authority claim.** Always re-verify current pricing, category eligibility, queue wait time, and `robots` / `rel` state on the official submission page before acting. Never store project-specific domains, accounts, receipts, or private outreach lists in this shared reference (keep those in each project's `.local/` ledger or a separate private repo).

## 1. Active `$0` Badge-Free General Web-Tool Leads (Verify Fit & Rules Live)

Qualify topical fit before using; these channels were independently verified as `$0`, badge-free, and publicly renderable (`noindex: false` unless noted):

| Channel | Submission URL | Type | Observed Link State (verify live) | Operational Notes |
| --- | --- | --- | --- | --- |
| **SaaSolution** | `https://saasolution.io/submit/` | General directory | `rel="noopener"` (unqualified / dofollow observed) | Moderation queue; verify live slug independently afterward. |
| **AGMAN** | `https://www.agman.app/submit` | General directory | `rel="noopener noreferrer"` (unqualified / dofollow observed) | Free submission; verify live page independently. |
| **PushMyProject** | `https://pushmyproject.com/submit` | General directory | `rel="noopener"` (unqualified / dofollow observed) | Instant publish via read-only GitHub OAuth; no badge required (badge/upvotes optional). Explicit AI-assistant guidance—leave optional Founder note empty unless user supplies it, and leave optional newsletter unchecked. |
| **JunkStartups** | `https://junkstartups.com/submit` | Launch directory | `rel="noopener noreferrer"` (unqualified / dofollow observed) | Instant publish via Google/GitHub OAuth on `$0` Free tier after completing logo + short description (`Go live`). |
| **Startups Town** | `https://startups.town/` | General directory | `rel="noopener"` (unqualified / dofollow observed) | Free moderation queue; appends a random 4-char slug suffix (`/startup/<slug>-xxxx`), so check `/sitemap.xml` during pending rechecks. |
| **GigaTools.app** | `https://gigatools.app/submit` | General directory | `rel="noopener noreferrer"` (unqualified / dofollow observed) | Google OAuth; select `$0` Free tier (`activePlan="free"`), short auto-publish queue. |
| **ToolIndex** *(niche: MCP / open tools)* | `https://github.com/OpenRootdev/toolindex` | PR-based directory (`toolindex.org`) | `rel=""` (unqualified / dofollow observed) | Schema-validated JSON PR (`data/listings/<slug>.json`); verify deployed `toolindex.org/tools/<slug>/` anonymously after merge. |
| **CurlShip** | `https://curlship.com/` | General / bot-friendly directory | `rel="noopener nofollow"` | Instant publish; explicitly switch `<select id="tier">` from pre-selected paid Featured tier to `$0` `Free` (badge optional for dofollow). Lookup live `/l/<id>` via `/api/listings?q=...`. |
| **DevHunt** *(niche: developer / MCP tools)* | `https://devhunt.org/account/tools/new` | Dev-tool launchpad | `rel="nofollow noopener"` | Immediately publishes an indexable anonymous `/tool/<slug>` page even though free homepage launch voting queues years ahead; uncheck optional AI auto-replies and disclose the launch queue transparently. |
| **出海栈 (bbs.ss)** *(niche: Chinese indie makers)* | `https://bbs.ss/works/new` | Maker showcase | `rel="ugc nofollow noreferrer"` | Instant publish via read-only GitHub OAuth; requires `>= 500`-char Chinese Markdown description + 16:9 PNG cover; uncheck optional email notifications in settings. |
| **DirTool** | `https://dirtool.com/submit` | General directory | `rel="nofollow noopener noreferrer"` | Free submission; `/tools/<slug>` redirects to `/products/<slug>`; verify live page independently. |
| **NoSignupTools** *(niche: no-signup tools)* | `https://nosignuptools.com/submit` | General web-tool directory | Pending verification (verify live) | `$0` free, 24–48h human review; PNG icon + screenshots via `#iconInput` / `#screenshotsInput`; verify `POST /api/submit` `2xx` if confirmation toast fades before screenshot. |
| **Fewertools** | `https://fewertools.com/submit/` | General tools directory | Pending verification (verify live) | `$0` free editorial review; keep dual `class="fx-hp" name="company"` honeypots (shared across free + sponsor forms) strictly empty and omit the private return link. |
| **Inuidea Hunt** | `https://inuidea.com/hunt/submit` | General directory | Pending verification (verify live) | `$0` free manual review; skip post-submit paid boost & optional badge upsell. |
| **TechTools Launchpad** | `https://techtools.cz/tools/launchpad/` | Launchpad | `rel="ugc nofollow noopener"` | Client-rendered listing; verify rendered anchor in zero-cookie browser DOM. Never store private edit URLs. |
| **Listed Startups** | `https://listedstartups.com/submit` | General directory | `rel="noopener nofollow"` | Free listing; retry once without optional file upload if upload triggers `500`. |
| **TinyShelf** | `https://www.tinyshelf.co/submit` | General directory | `rel="noopener nofollow"` | Explicitly select the `$0` free no-badge `nofollow` tier (paid/badge options shown alongside). Shares template/operator style with `tools.rodeo` — note transparently when counting root domains. |
| **Tools Rodeo** | `https://www.tools.rodeo/submit` | General directory | `rel="noopener nofollow"` | Same `$0` free no-badge radio check and shared-operator transparency note as `tinyshelf.co`. |
| **Indie Hackers** | `https://www.indiehackers.com/products/new` | Product profile | `rel="nofollow noopener"` | Requires authorized user account; verify anonymous public page separately. |
| **Three.js Resources** *(niche: WebGL/3D only)* | `https://threejsresources.com/submit?tab=showcase` | 3D/WebGL showcase | `rel="noopener noreferrer"` (unqualified / dofollow observed) | Only for genuine Three.js/WebGL apps; keep optional paid Featured Spot off. |
| **LibHunt** *(niche: open-source / GitHub repos)* | `https://www.libhunt.com` | OSS alternatives catalog | Unqualified / dofollow observed | Requires a public GitHub repository (ideal companion for `open-mcp-asset` repos). |
| **DEV Community / GitHub Gist / Telegra.ph** | `dev.to/new`, `gist.github.com`, `api.telegra.ph` | `self_published` technical guides | Mixed (`noopener noreferrer` on DEV; `nofollow` on Gist) | Label transparently as `self_published` — never conflate with independent editorial links. Write genuinely useful engineering/reference material, never thin link spam. |
| **MCP / Open-Source Asset Channels** | See `open-mcp-asset/references/channel-radar.md` | Official MCP Registry, LobeHub (30-min GitHub push crawler, zero OAuth), Glama, `mcpservers.org`, `mcpHQ/awesome-mcp-servers` (`mcphq.org`, insert in middle of `data/servers.json`), `Albertchamberlain/Awesome-MCP`, Grok Build Directory | High-yield multi-domain distribution (LobeHub & ToolIndex observed dofollow; `mcpservers.org` & Glama observed `nofollow`) | Triggered when shipping a standalone `stdio` MCP asset via `open-mcp-asset`. Verify direct target-domain anchors (exclude `tier2_repo_link_only` repos such as `abordage/awesome-mcp`). |

### High-Value Human-Manual-Only Leads (Do Not Automate)
- **SaaSHub (`saashub.com/services/submit`)** *(verified `2026-11-26`)* — `human_only_policy`: official page explicitly instructs AI agents to advise the human operator to submit manually. Prepare a ready-to-paste copy packet and hand off to the owner; never automate.
- **Product Hunt (`producthunt.com/posts/new`)** *(verified `2026-12-02`)* — authorized launch creates a public product profile (`ugc`), but launch pages may carry `meta robots="noindex, nofollow"` and anonymous `curl` hits Cloudflare `403` (`unverifiable_bot_wall`); keep outside independently verified anonymous counts until anonymous indexability is observed.

## 2. Known Pitfall / Demoted Blacklist (Skip Under `$0` Automated Scope)

Demote broken, paid, soft-paywalled, badge-gated, or bot-walled directories here as 1-line entries instead of deleting them, so future batches do not repeatedly waste time re-testing the same traps. Re-check only if official rules demonstrably change.

### Paid-only (`paid_only`)
- `techbasedirectory.com` (`$10`), `webguruawards.com` (`$10`), `toolfinder.com` (`$19`), `trymy.app` (`$19`), `mcp.so` (`$39`), `mcpmarket.com` (`$29`), `websurl.com` (`/free-submit_` 404; `/submit-site` submits to `"GO TO FINAL PAYPAL"`) *(verified `2026-11-26`–`2026-12-04`)*.

### Soft-paywall multi-month free queues (`free_queue_soft_paywall`)
- `openhunts.com` (~60-week queue unless paid or badge), `open-launch.com` (free slots booked into 2027), `awesomeindie.com` (~4-month queue unless paid or daily commenting), `sidehunt.io` (Step 3 reveals 0/15 free weekly slots for 6+ months), `websitehunt.co` (post-submit reveals ~12-month queue of 3,700+ sites) *(verified `2026-11-28`–`2026-12-02`)*.

### Forced reciprocal badges (`forced_reciprocal_badge`)
- `fazier.com`, `twelve.tools`, `turbo0.com` (also DR > 10 gate), `indietool.io`, `indietools.app`, `startupfa.st`, `neeed.directory`, `smollaunch.com` (badge + 5 upvotes), `inventlist.com`, `punkpeye/awesome-mcp-servers` *(verified `2026-11-28`–`2026-12-02`)*.

### Forced voting, karma, repo star, newsletter, or ID gates
- `resource.fyi` (3 unrelated public upvotes), `launchllama.co` (Step 6 blocks queue without 5 unrelated upvotes + review), `siteefy.com` (300 karma points or paid), `tolkonepiu/best-of-mcp-servers` (`forced_repo_star_gate` in `CONTRIBUTING.md` — skip without starring), `Sagargupta16/awesome-mcp-servers` (`forced_repo_star_gate`: `CONTRIBUTING.md` requires starring repo for PR auto-merge — skip without starring), `pitchwall.co`, `a1.gallery`, `betterlaunch.co`, `tinystartups.com` (`mandatory_newsletter_subscription` bundled into sign-in/step 2 without opt-out), `peerlist.io` (`identity_verification_required` for Launchpad) *(verified `2026-11-28`–`2026-12-04`)*.

### Email-only (`email_outreach_only`), AI-only masquerading as general, or repo-only (`tier2_repo_link_only`)
- `saasplace.io` (`<form action="mailto:hello@saasplace.io">`, no server-side submission), `minimalissimo.com` (email-only), `landing.love` (email-only); `nextpedia.io` (generic `/submit-tool/` hides AI-only homepage), `etooly.eu`, `fastpedia.io`, `launchboosts.com` (`ai_only_category_mismatch` for non-AI sites); `mcpreview.dev` & `abordage/awesome-mcp` (`tier2_repo_link_only` — links only to GitHub repo URL) *(verified `2026-11-30`–`2026-12-04`)*.

### Noindex, dead, paused, or hijacked
- `canopystack.dev` (`noindex_ephemeral`, rolling 500-item cap), `smithery.ai` (MCP submission `/new` 404), `allmcps.com` (`ERR_CONNECTION_CLOSED`), `httpster.net` (`/submit/` 404), `ping.design` (not open), `curated.design` (bookings paused), `cssreel.com` (`hijacked_spam_domain`) *(verified `2026-11-26`–`2026-12-02`)*.

### Anti-bot / CAPTCHA / math / PoW walls (`blocked` — never solve or bypass; optional manual handoff)
- Math challenges: `launch.ignlab.net`, `launchingnext.com`, `showcased.io`.
- PoW browser checks: `peerpush.com`.
- Turnstile / reCAPTCHA: `betalist.com`, `uneed.best`, `curlie.org`, `sitelike.org`, `mesh3d.gallery`, `footer.design`, `killerstartups.com`, `saasfame.com`, `webdesignclip.com`, `buildvoyage.com`, `launchit.site`, `startupranking.com`, `webrazzi.com`, `saashelf.com`, `phyco.org`, `unloc.tools`, `launchbert.com`, `jayde.com`, `appagg.com`, `ventureradar.com`, `webdesign-inspiration.com`, `bestcss.in` *(verified `2026-11-26`–`2026-12-04`)*.

## 3. Three-Layer Knowledge Hygiene & Cross-Repo Sync

Keep knowledge split cleanly by half-life:

1. **Durable methodology & guardrails** → `SKILL.md`, `references/discovery.md`, `references/evidence-ledger.md` (and deterministic QA scripts).
2. **Dated living channel radar & demoted pitfall blacklist** → this file (`references/channel-radar.md`). When a channel degrades, move it to Section 2 with a 1-line reason and date instead of deleting it completely.
3. **Project-specific state** (accounts, submission receipts, niche-only outreach lists, proprietary competitor shortlists) → each project's `.local/` ledger (or a separate private repo), **never** in public `opc-skills`.

### Syncing across repositories and machines (`boh5/opc-skills` as Single Source of Truth)

- **Downstream sync (update installed skills in any business repo or machine):**
  - Project-local copy: `npx -y skills update --source boh5/opc-skills -p -y` (ideal as Step 0 before recurring scheduled backlink runs).
  - Machine-global install: `npx -y skills update --source boh5/opc-skills -g -y`.
- **Upstream feedback (when a run in another repo or on another computer uncovers a new `$0` channel or a newly dead/paid trap):**
  - Do **not** patch local `.agents/skills/` copies directly (future updates will overwrite them and cause multi-machine drift).
  - Instead, update the source `opc-skills` repository (direct commit when local, or open a PR / issue on `boh5/opc-skills` from another machine), then pull downstream with `skills update`.
