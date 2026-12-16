#!/usr/bin/env python3
"""Deterministic unit tests for skills/seo-page-refresh/scripts/check_page_draft.py."""

from __future__ import annotations

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "skills" / "seo-page-refresh" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import check_page_draft as qa  # noqa: E402


CLEAN_DRAFT = """# StageGrid vs SeatChart: Which Arena Map Fits Concert Buyers?

For concert buyers comparing sightlines before checkout, StageGrid focuses on 3D bowl sightlines across major arenas while SeatChart focuses on crowd-uploaded seat photos. Both tools let you preview sections free without an account.

## Core Differences

StageGrid renders interactive geometry for every section so you can inspect elevation angles, stage distance, and overhang sightlines on [Madison Square Garden](/venues/madison-square-garden) and [T-Mobile Arena](/venues/t-mobile-arena). SeatChart relies on user-submitted photos, which gives real lighting texture when recent photos exist for your exact row.

## Where SeatChart Fits Better

If a small theater has no 3D bowl model yet and dozens of fan photos from recent shows, SeatChart gives faster photo evidence than an estimated angle. For verified venue specifications, see the official [arena seating guide](https://docs.stagegrid.test/seating-guide).

## Frequently Asked Questions

### Does StageGrid require an account to preview seats?

No. Every venue map and section preview opens directly in the browser without registration.

<script type="application/ld+json">
{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":"Does StageGrid require an account?","acceptedAnswer":{"@type":"Answer","text":"No."}}]}
</script>
"""


class TestSeoPageRefreshQa(unittest.TestCase):
    def test_clean_draft_passes_with_sitemap_and_live_url_checks(self) -> None:
        sitemap = {
            "https://stagegrid.test/venues/madison-square-garden",
            "https://stagegrid.test/venues/t-mobile-arena",
        }
        res = qa.check_draft(
            CLEAN_DRAFT,
            origin="https://stagegrid.test",
            archetype="vs-comparison",
            sitemap_urls=sitemap,
            reference_date=dt.date(2026, 12, 16),
            check_urls=True,
            url_fetcher=lambda u: {"url": u, "status": 200, "noindex": False, "error": None},
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["errorCount"], 0)
        self.assertEqual(res["warningCount"], 0)
        self.assertEqual(res["internalLinkCount"], 2)
        self.assertEqual(res["externalLinkCount"], 1)
        self.assertIn("FAQPage", res["jsonLdTypes"])

    def test_catches_placeholders_fluff_stale_year_and_invalid_jsonld(self) -> None:
        bad = """# Best Tools in 2024
# Second H1

In today's fast-paced digital landscape, let us delve into a game-changer that will revolutionize your workflow and unlock the power of a seamless solution.
TODO: replace link to https://yourbusiness.com/demo and https://example.com/test.

### Skipped H2 straight to H3

<script type="application/ld+json">
{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[]}
</script>
"""
        res = qa.check_draft(bad, reference_date=dt.date(2026, 12, 16))
        err_rules = {e["rule"] for e in res["errors"]}
        warn_rules = {w["rule"] for w in res["warnings"]}
        self.assertFalse(res["ok"])
        self.assertIn("placeholder_leak", err_rules)
        self.assertIn("duplicate_h1", err_rules)
        self.assertIn("ai_fluff_excessive", err_rules)
        self.assertIn("invalid_jsonld", err_rules)
        self.assertIn("stale_year_claim", warn_rules)
        self.assertIn("skipped_heading_level", warn_rules)

    def test_baseline_diff_catches_dropped_links_and_h2s(self) -> None:
        baseline = """# Arena Acoustics Guide
## Bowl Sightlines
Read [Venue Index](/venues) and [Sound Study](https://docs.stagegrid.test/acoustics).
## Floor vs Lower Bowl
Detailed comparison of floor seating and lower bowl elevation angles across standard arena configurations.
"""
        refreshed = """# Arena Acoustics Guide
## Bowl Sightlines
Updated acoustics guide with fresh measurements for [Venue Index](/venues) and extended practical notes so the word count comfortably exceeds minimum thresholds across every section. We inspect concrete seating geometry, line-of-sight elevations, speaker array placement, reverberation decay in domed arenas, overhang sound muffling under upper-deck balconies, and practical ear-protection notes for live concerts and basketball games without relying on generic filler phrasing.
"""
        res = qa.check_draft(
            refreshed,
            origin="https://stagegrid.test",
            baseline_text=baseline,
            reference_date=dt.date(2026, 12, 16),
        )
        self.assertFalse(res["ok"])
        self.assertIn("https://docs.stagegrid.test/acoustics", res["droppedBaselineLinks"])
        self.assertIn("Floor vs Lower Bowl", res["droppedBaselineH2s"])

        # With --allow-link-drop it downgrades to warning.
        res_allow = qa.check_draft(
            refreshed,
            origin="https://stagegrid.test",
            baseline_text=baseline,
            allow_link_drop=True,
            reference_date=dt.date(2026, 12, 16),
        )
        self.assertTrue(res_allow["ok"])
        self.assertTrue(any(w["rule"] == "dropped_baseline_links" for w in res_allow["warnings"]))

    def test_sitemap_membership_and_live_noindex_or_404(self) -> None:
        def fake_fetch(url: str) -> dict:
            if "missing" in url:
                return {"url": url, "status": 404, "noindex": False, "error": "HTTP 404"}
            if "draft" in url:
                return {"url": url, "status": 200, "noindex": True, "error": None}
            return {"url": url, "status": 200, "noindex": False, "error": None}

        draft = """# Guide
## Links
Check [Hallucinated](/venues/missing) and [Draft](/venues/draft) and [Valid](/venues/ok) with plenty of concrete arena seating guidance covering section angles, stage layouts, accessibility entrances, rail obstructions, camera zooms, audio delay towers, club level sightlines, upper-deck steepness, exit flow, and parking logistics for concertgoers evaluating live venues in detail.
"""
        res = qa.check_draft(
            draft,
            origin="https://stagegrid.test",
            sitemap_urls={"https://stagegrid.test/venues/ok"},
            check_urls=True,
            url_fetcher=fake_fetch,
            reference_date=dt.date(2026, 12, 16),
        )
        err_rules = {e["rule"] for e in res["errors"]}
        warn_rules = {w["rule"] for w in res["warnings"]}
        self.assertIn("unverified_internal_links", warn_rules)
        self.assertIn("broken_url", err_rules)
        self.assertIn("noindex_internal_link", err_rules)

    def test_cli_strict_and_geo_entity_facts(self) -> None:
        geo_doc = """# StageGrid Official Facts

Last updated: 2026-12-16. Canonical site: https://stagegrid.test/.
Not to be confused with StageGrid Energy or StageGrid Audio.

## What StageGrid Does
StageGrid provides interactive 3D arena seat-view previews for concert and sports venues so buyers can compare section elevation, stage distance, and overhang sightlines before purchasing tickets.

## Scope and Limits
- Free browser access with zero registration required.
- Focuses on major arenas and stadiums; small club rooms without bowl geometry are out of scope.

## Official Pages
- [All Venues](https://stagegrid.test/venues)
- [Concerts Directory](https://stagegrid.test/concerts)
"""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "llms.txt"
            p.write_text(geo_doc, encoding="utf-8")
            rc = qa.main(
                [
                    "--file",
                    str(p),
                    "--origin",
                    "https://stagegrid.test",
                    "--archetype",
                    "geo-entity-facts",
                    "--reference-date",
                    "2026-12-16",
                    "--strict",
                ]
            )
            self.assertEqual(rc, 0)

    def test_html_input_extracts_headings_links_and_jsonld(self) -> None:
        html_doc = """<!doctype html><html><head>
        <script type="application/ld+json">{"@context":"https://schema.org","@type":"Article","headline":"Bowl Sightlines"}</script>
        </head><body>
        <h1>Bowl Sightlines</h1>
        <svg><title>Ignored Icon</title></svg>
        <h2>Lower Bowl</h2>
        <p>Detailed concert and sports seating guide comparing lower bowl elevation angles, row spacing, speaker stack sightlines, arena concourse exits, rail obstructions, camera framing, accessible seating ramps, club deck overhangs, upper tier steepness, floor stage height, lighting rig clearance, acoustic delay towers, and ticket resale checkpoints across twenty major North American and Asian indoor venues so buyers know exactly what sits in front of their seats before paying checkout fees. See <a href="/venues/msg">MSG</a> and <a href="https://docs.stagegrid.test/angles">angle methodology</a>.</p>
        </body></html>"""
        res = qa.check_draft(
            html_doc,
            is_html=True,
            origin="https://stagegrid.test",
            reference_date=dt.date(2026, 12, 16),
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["h1Count"], 1)
        self.assertEqual(res["h2Count"], 1)
        self.assertEqual(res["internalLinkCount"], 1)
        self.assertEqual(res["externalLinkCount"], 1)
        self.assertEqual(res["jsonLdTypes"], ["Article"])

    def test_edge_cases_historical_dates_code_fences_normalization_gz_gzip_ssrf(self) -> None:
        import gzip as _gzip

        # Historical dates, C# heading, protocol-relative URL, JSON-LD inside code fence, and normalized baseline link.
        baseline = """# Arena History
## C#
Read [Home](https://STAGEGRID.test) and [Venues](/venues/).
"""
        refreshed = """# Arena History
## C#
Founded in 2022 and opened in 2021, this venue guide covers real sightlines, bowl angles, seating geometry, row widths, overhang acoustics, entry gates, wheelchair ramps, speaker delay placements, transit access, locker rules, camera guidelines, arena lighting clearance, club-level concourses, upper-tier stair steepness, floor stage height, and sightline comparisons across North American indoor arenas.
See [Home](/) and [Venues](https://stagegrid.test/venues) and [Partner](//partner.test/info).

```html
<script type="application/ld+json">{broken example inside fence}</script>
```
"""
        res = qa.check_draft(
            refreshed,
            origin="https://stagegrid.test",
            baseline_text=baseline,
            reference_date=dt.date(2026, 12, 16),
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["droppedBaselineLinks"], [])
        self.assertEqual(res["droppedBaselineH2s"], [])
        self.assertFalse(any(w["rule"] == "stale_year_claim" for w in res["warnings"]))
        # //partner.test/info is external, not mangled into internal.
        self.assertEqual(res["externalLinkCount"], 1)

        # Placeholder domain inside markdown link URL is caught even when stripped from plain text.
        md_leak = "# Guide\nVisit [Demo](https://yourdomain.com/demo) for details.\n"
        leak_res = qa.check_draft(md_leak, reference_date=dt.date(2026, 12, 16))
        self.assertTrue(any(e["rule"] == "placeholder_leak" for e in leak_res["errors"]))

        # .json.gz sitemap file loads cleanly.
        with tempfile.TemporaryDirectory() as td:
            gz_path = Path(td) / "latest-sitemap-urls.json.gz"
            with _gzip.open(gz_path, "wt", encoding="utf-8") as fh:
                json.dump(["https://stagegrid.test/venues"], fh)
            loaded = qa._load_sitemap_urls(gz_path)
            self.assertEqual(loaded, {"https://stagegrid.test/venues"})

        # Partial gzip decompression works even when >64KB compressed payload is truncated.
        big_html = ('<html><head><meta name="robots" content="noindex"></head><body>' + ("x" * 200000) + "</body></html>").encode("utf-8")
        gz_full = _gzip.compress(big_html)
        truncated = gz_full[:512]
        out = qa._decompress_partial_gzip(truncated, 65536).decode("utf-8", errors="replace")
        self.assertIn("noindex", out)

        # SSRF guard blocks loopback and link-local metadata endpoints.
        self.assertIsNotNone(qa._validate_public_http_url("http://127.0.0.1/admin"))
        self.assertIsNotNone(qa._validate_public_http_url("http://169.254.169.254/latest/meta-data/"))
        self.assertIsNotNone(qa._validate_public_http_url("http://localhost:8080/"))


if __name__ == "__main__":
    unittest.main()
