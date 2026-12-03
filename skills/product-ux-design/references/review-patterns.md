# Practical Review Patterns & Before/After Examples

Load this reference conditionally when conducting a concrete UX/content audit or drafting a page spec under `product-ux-design`. Treat these as judgment aids, not rigid rules to enforce mechanically.

## 1. High-Signal Audit Questions

Ask these six questions before proposing edits:

1. **Above the fold (desktop & mobile):** Can a cold visitor tell what this does and start using it immediately without scrolling past marketing filler?
2. **First value:** How many steps/gates sit between landing and a real output? Is signup, a survey, or a blank empty state blocking Step 1?
3. **Copy & clarity:** Is any happy-path UI note longer than ~3 lines, repeating its heading, or relying on vague labels (`Submit`, `Learn more`, icon-only primary actions)?
4. **High-attention moments:** Are password rules, total pricing/limits/cancellation, upload privacy, and error recovery explicit, honest, and preserving user input?
5. **Power without clutter:** Are advanced options folded cleanly (progressive disclosure) rather than dumped upfront *or* deleted? Do empty, filtered-empty, loading, error, and long/localized strings hold up?
6. **Two-surface hygiene:** Are guides, FAQs, specs, JSON-LD, and `/llms.txt` cleanly below the fold or on dedicated crawlable routes, genuinely answer-first and factual (not keyword filler), with a 1-click path back into the live tool?

## 2. Common Before -> After Patterns (Synthetic)

### Buried tool & forced signup
- **Before:** 600px hero slogan + `"How it works"` 4-card strip + `"Create Free Account"` gate before trying a converter; blank canvas after signup.
- **After:** Compact 1-line heading directly above the active uploader + 2–3 clickable sample presets; first result renders in 1 click as a guest, with optional `"Save to account"` afterward.

### Overloaded sidebar vs. toy overcorrection
- **Before (clutter):** 18 technical sliders exposed on first load; OR **Before (toy):** expert controls removed entirely to look "clean."
- **After:** 2–3 everyday choices visible by default; remaining advanced controls inside a clearly labeled collapsed `"Advanced"` panel.

### Unhelpful errors & nagging confirmations
- **Before:** Toast `"Error 413"` that resets form fields; modal `"Are you sure?"` (`Yes` / `No`) on a reversible archive action.
- **After:** Inline message beside the file input (`"File is 14 MB (max 10 MB). Choose a smaller image."`) with all other settings preserved; instant archive with `"Undo"` (and explicit `"Delete project"` confirmation only for irreversible deletion).

### "Bots-only" SEO filler vs. dual-audience content
- **Before:** 1,400-word repetitive keyword wall below a tool with zero real specs, plus a 10-page manual explaining how to click Upload.
- **After:** Delete button-explaining manuals (fix the UI instead); place a concise spec table + 4–6 grounded FAQs (2–3 sentence direct answers) below the fold, keep `/llms.txt` pointing to canonical pages, and add a 1-click button from each guide into the matching tool preset.

### High-attention / Tier-3 overcorrection
- **Before:** Contributor hides overage fees behind a footer link, strips inline password rules and upload privacy text, and replaces API retry/error docs with a 3-line summary citing "users don't read."
- **After:** Reject all four cuts—keep pricing/overages/cancel terms beside checkout, inline password rules + autofill on signup, honest privacy text beside upload, and complete scannable technical docs + `/llms.txt` for developers and AI agents.
