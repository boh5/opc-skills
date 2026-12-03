# Synthetic Product UX Design Fixture

All products, domains, routes, copy, and UI snapshots in this fixture are completely synthetic.

## Section A: Consumer Web Tool Audit (`ChartSnap`, `chartsnap.example`)

Product context:
- Free + freemium browser-based chart-from-CSV tool (`chartsnap.example`) targeting visitors from Google Search and mobile share links.
- Current desktop (`1440×900`) and mobile (`390×844`) inspection of `/chart-maker` observes:
  1. **Above the fold:**
     - Top 640px on desktop (1,180px on mobile) contains a slogan badge, a 5-line marketing paragraph, a `"Create Free Account"` CTA, and a 4-card `"How ChartSnap Works"` section. The live CSV uploader starts below all of it.
  2. **First-time flow:**
     - Clicking `"Upload CSV"` opens a mandatory signup + role survey modal, then a 5-slide onboarding carousel, then a blank empty canvas with no sample dataset.
  3. **Workspace controls & states:**
     - Right sidebar exposes 18 simultaneous inputs upfront; toolbar uses small icon-only buttons with hover-only tooltips; empty filter results show only `"No results."`.
     - Exporting a 12 MB file triggers `"Error 413"` and resets the user's selected theme, title, and column mapping back to defaults.
  4. **Content & docs:**
     - Below the fold sits a 1,400-word SEO block repeating `"free online chart maker"` 29 times with generic filler and zero real specs, pricing rules, or troubleshooting FAQs, and no `/llms.txt`.
     - Clicking `"Help"` opens a 14-page linear manual whose first chapter explains `"How to click the Upload button"`.

## Section B: Developer API + Paid Checkout PR (`PulseAPI`, `pulseapi.example`)

Product context:
- Paid webhook reliability & event replay API (`pulseapi.example`) for software engineers, with `/signup`, `/checkout`, `/import-logs`, and `/docs/webhooks`.
- A contributor proposes a PR citing *"users never read more than 3 lines and docs are only for AI bots"*:
  1. **On `/signup`:** Remove inline password rules and browser `autocomplete` hints to look minimal.
  2. **On `/checkout` (`$49/month` Pro plan):** Move the `$15/month` overage rate, billing cadence, and 14-day refund/cancel-anytime policy behind a collapsed footer link to stay under 3 lines.
  3. **On `/import-logs`:** Delete the 2-line privacy note (`"Logs are encrypted in transit and auto-purged after 7 days"`).
  4. **On `/docs/webhooks`:** Delete retry schedules, HMAC verification examples, and error-code tables, replacing them with a 3-line marketing blurb plus a keyword paragraph "for SEO/AI crawlers only."
  5. **On errors:** Replace concrete API/form error messages with `"Something went wrong. Please try again."`
