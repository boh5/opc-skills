#!/usr/bin/env python3
"""Deterministic unit tests for skills/site-seo-loop/scripts/seo_loop.py."""

from __future__ import annotations

import datetime as dt
import email.message
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "skills" / "site-seo-loop" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import seo_loop  # noqa: E402


SAMPLE_CONFIG = {
    "siteName": "StageGrid",
    "origin": "https://stagegrid.example",
    "gscProperty": "sc-domain:stagegrid.example",
    "maturityStage": "growth",
    "locales": {
        "default": "en",
        "supported": ["en", "zh-CN", "ja"],
    },
    "searchTypes": [
        {
            "type": "web",
            "posRange": [5, 20],
            "minImpressions": 100,
            "minClicks": 5,
            "decayDropPct": 20,
            "lowCtrMaxPos": 8,
            "lowCtrRatio": 0.6,
        },
        {
            "type": "image",
            "posRange": [15, 45],
            "minImpressions": 200,
            "minClicks": 5,
            "decayDropPct": 25,
            "lowCtrMaxPos": 20,
            "lowCtrRatio": 0.5,
        },
    ],
    "urlClassifiers": [
        {"name": "home", "match": "^/$", "lifecycle": "evergreen", "indexPolicy": "index"},
        {
            "name": "event",
            "match": "^/events/[^/]+$",
            "lifecycle": "dated",
            "indexPolicy": "index",
            "jsonLdTypes": ["MusicEvent", "SportsEvent"],
            "checkEventDates": True,
            "forbidJsonLdFields": ["offers"],
        },
        {
            "name": "tool",
            "match": "^/tools/[^/]+$",
            "lifecycle": "evergreen",
            "indexPolicy": "index",
            "jsonLdTypes": ["SoftwareApplication"],
            "forbidJsonLdFields": ["aggregateRating"],
        },
        {
            "name": "sportHub",
            "match": "^/sports/[^/]+$",
            "lifecycle": "evergreen",
            "indexPolicy": "conditional",
        },
        {"name": "guide", "match": "^/guides/[^/]+$", "lifecycle": "evergreen", "indexPolicy": "index"},
    ],
    "driftRules": {
        "preserveTrailingSlash": True,
        "maskTitleRegex": r"\(\d+[^)]*\)",
    },
    "hygieneProbes": {
        "forbidSsrLinks": [r"\?(section|seat)="],
        "forbidSsrPreloads": [r"\.glb$"],
        "llmsTxtPath": "/llms.txt",
    },
    "quotas": {
        "maxInspectionsPerRun": 60,
        "maxUiIndexSubmitsPerDay": 3,
        "observationDays": 28,
        "retainRuns": 2,
    },
}


class TestSiteSeoLoop(unittest.TestCase):
    def test_explicit_28d_and_90d_windows(self) -> None:
        win = seo_loop.compute_explicit_windows("2026-12-04")
        self.assertEqual(win["recent"], ("2026-11-07", "2026-12-04"))
        self.assertEqual(win["previous"], ("2026-10-10", "2026-11-06"))
        self.assertEqual(win["90d"], ("2026-09-06", "2026-12-04"))
        rs, re_ = [dt.date.fromisoformat(x) for x in win["recent"]]
        ps, pe = [dt.date.fromisoformat(x) for x in win["previous"]]
        self.assertEqual((re_ - rs).days + 1, 28)
        self.assertEqual((pe - ps).days + 1, 28)
        self.assertEqual((rs - pe).days, 1)

    def test_load_config_requires_explicit_property(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "config.json"
            p.write_text(json.dumps({"origin": "https://stagegrid.example"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                seo_loop.load_config(p)

    def test_oauth_refresh_locked_atomic_rotated_rt_and_scope_check(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cdir = Path(td)
            (cdir / "google-api.json").write_text(
                json.dumps(
                    {
                        "api_key": "AIzaSyTestFakeKey1234567890",
                        "default_property": "sc-domain:wrongsite.example",
                        "ga4_property_id": "properties/999999",
                    }
                ),
                encoding="utf-8",
            )
            (cdir / "oauth-client.json").write_text(
                json.dumps({"installed": {"client_id": "cid", "client_secret": "csec"}}),
                encoding="utf-8",
            )
            # Naive ISO expiry in past + GA4-only scope.
            (cdir / "oauth-token.json").write_text(
                json.dumps(
                    {
                        "access_token": "ya29.expired",
                        "refresh_token": "1//old_rt",
                        "expiry": "2020-01-01T00:00:00",
                        "scope": "https://www.googleapis.com/auth/analytics.readonly",
                    }
                ),
                encoding="utf-8",
            )
            calls = []

            def fake_refresher(uri: str, payload: bytes) -> dict:
                calls.append((uri, payload.decode("utf-8")))
                return {
                    "access_token": "ya29.fresh_token_12345",
                    "refresh_token": "1//rotated_rt",
                    "expires_in": 3600,
                }

            auth = seo_loop.GoogleAuthManager(cdir, token_refresher=fake_refresher)
            st = auth.inspect_status()
            self.assertFalse(st["hasGscScope"])
            self.assertTrue(st["hasGa4Scope"])

            tok1 = auth.get_access_token()
            tok2 = auth.get_access_token()
            self.assertEqual(tok1, "ya29.fresh_token_12345")
            self.assertEqual(tok2, "ya29.fresh_token_12345")
            self.assertEqual(len(calls), 1)
            saved = json.loads((cdir / "oauth-token.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["refresh_token"], "1//rotated_rt")
            self.assertNotIn("expiry", saved)
            self.assertEqual(auth.read_api_key(), "AIzaSyTestFakeKey1234567890")
            redacted = seo_loop.redact_secrets("key=AIzaSyTestFakeKey1234567890 Bearer ya29.fresh_token_12345_abcdefg")
            self.assertNotIn("AIzaSy", redacted)
            self.assertNotIn("ya29.", redacted)

    def test_authed_http_retries_401_and_degrades_on_network_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cdir = Path(td)
            (cdir / "oauth-client.json").write_text(
                json.dumps({"installed": {"client_id": "cid", "client_secret": "csec"}}),
                encoding="utf-8",
            )
            (cdir / "oauth-token.json").write_text(
                json.dumps({"access_token": "ya29.stale", "refresh_token": "1//rt", "expires_at": 9999999999}),
                encoding="utf-8",
            )
            auth = seo_loop.GoogleAuthManager(
                cdir,
                token_refresher=lambda _u, _p: {"access_token": "ya29.new", "expires_in": 3600},
            )
            with mock.patch.object(
                seo_loop,
                "_http_json",
                side_effect=[(401, {"error": "unauthorized"}), (200, {"siteEntry": [{"siteUrl": "sc-domain:stagegrid.example", "permissionLevel": "siteOwner"}]})],
            ):
                res = seo_loop.gsc_list_sites(auth)
                self.assertIsNone(res["error"])
                self.assertEqual(len(res["sites"]), 1)

            with mock.patch.object(seo_loop, "_http_json", return_value=(None, {"error": "Network timeout"})):
                insp = seo_loop.gsc_inspect_url(auth, "sc-domain:stagegrid.example", "https://stagegrid.example/")
                self.assertIn("Network timeout", insp["error"])
                crux = seo_loop.crux_collect_origin("AIzaFakeKey12345678901234", "https://stagegrid.example")
                self.assertEqual(crux["status"], "unavailable")

    def test_html_parser_svg_title_duplicate_headers_schema_and_hreflang(self) -> None:
        html = """<!doctype html>
        <html lang="en">
        <head>
          <title>Arena Tour (153 seats) | StageGrid</title>
          <meta name="description" content="3D view guide">
          <link rel="canonical" href="https://stagegrid.example/events/arena-tour">
          <link rel="alternate" hreflang="en" href="https://stagegrid.example/events/arena-tour">
          <link rel="preload" href="https://assets.stagegrid.example/bowl.glb" as="fetch">
          <script type="application/ld+json">
            {"@context":"https://schema.org","@type":"MusicEvent","startDate":"2026-08-15T20:00:00-05:00","endDate":"2026-08-15T18:00:00-05:00","offers":{"price":"99"}}
          </script>
        </head>
        <body>
          <h1>Arena Tour Seat Map</h1>
          <svg><title>Close Icon</title></svg>
          <a href="/events/arena-tour?section=101">Section 101</a>
        </body>
        </html>"""
        snap = seo_loop.parse_html_seo_signals(
            html,
            {"cache-control": "public, s-maxage=3600", "cf-cache-status": "HIT"},
            "https://stagegrid.example/events/arena-tour",
            "https://stagegrid.example/events/arena-tour",
            200,
            [],
            SAMPLE_CONFIG,
        )
        # SVG <title> must NOT bleed into page <title>.
        self.assertEqual(snap["title"], "Arena Tour (153 seats) | StageGrid")
        self.assertEqual(snap["maskedTitle"], "Arena Tour (#) | StageGrid")
        # Same-day endDate earlier than startDate caught.
        self.assertTrue(any("precedes startDate" in e for e in snap["schemaErrors"]))
        self.assertTrue(any("offers" in e for e in snap["schemaErrors"]))
        kinds = {v["kind"] for v in snap["hygieneViolations"]}
        self.assertEqual(kinds, {"forbid_ssr_link", "forbid_ssr_preload"})

        # forbidJsonLdFields runs even when checkEventDates is False (e.g. SoftwareApplication).
        tool_html = """<html lang="en"><head><title>Tool</title><link rel="canonical" href="https://stagegrid.example/tools/calc">
          <link rel="alternate" hreflang="ja" href="https://stagegrid.example/ja/tools/calc">
          <script type="application/ld+json">{"@type":"SoftwareApplication","aggregateRating":{"ratingValue":"5"}}</script>
        </head><body><h1>Calc</h1></body></html>"""
        tool_snap = seo_loop.parse_html_seo_signals(
            tool_html, {}, "https://stagegrid.example/tools/calc", "https://stagegrid.example/tools/calc", 200, [], SAMPLE_CONFIG
        )
        self.assertTrue(any("aggregateRating" in e for e in tool_snap["schemaErrors"]))
        tool_findings = seo_loop.diff_page_against_baseline(tool_snap, None, SAMPLE_CONFIG)
        self.assertTrue(any(f["rule"] == "hreflang_missing_self" and f["severity"] == "CRITICAL" for f in tool_findings))

        # Multi-header collection preserves both X-Robots-Tag values.
        msg = email.message.Message()
        msg.add_header("X-Robots-Tag", "noarchive")
        msg.add_header("X-Robots-Tag", "noindex")
        hdrs = seo_loop._collect_headers(msg)
        self.assertEqual(hdrs["x-robots-tag"], "noarchive, noindex")

        # Bare root finalUrl normalizes to "/" while canonical missing trailing slash still triggers CRITICAL.
        home_html = '<html lang="en"><head><title>Home</title><link rel="canonical" href="https://stagegrid.example"></head><body><h1>Home</h1></body></html>'
        home_snap = seo_loop.parse_html_seo_signals(
            home_html, {}, "https://stagegrid.example", "https://stagegrid.example", 200, [], SAMPLE_CONFIG
        )
        home_findings = seo_loop.diff_page_against_baseline(home_snap, None, SAMPLE_CONFIG)
        self.assertTrue(any(f["rule"] == "canonical_mismatch" and f["severity"] == "CRITICAL" for f in home_findings))

        # Conditional noindex hub must NOT trigger unexpected_noindex CRITICAL.
        hub_html = '<html lang="en"><head><title>Hockey</title><link rel="canonical" href="https://stagegrid.example/sports/hockey"></head><body><h1>Hockey</h1></body></html>'
        hub_snap = seo_loop.parse_html_seo_signals(
            hub_html, {"x-robots-tag": "noindex, follow"}, "https://stagegrid.example/sports/hockey", "https://stagegrid.example/sports/hockey", 200, [], SAMPLE_CONFIG
        )
        hub_findings = seo_loop.diff_page_against_baseline(hub_snap, None, SAMPLE_CONFIG)
        self.assertFalse(any(f["rule"] == "unexpected_noindex" for f in hub_findings))

    def test_namespace_agnostic_sitemap_xml_and_diff(self) -> None:
        # Both https namespace and no-namespace sitemaps parse cleanly.
        idx_https = '<sitemapindex xmlns="https://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://stagegrid.example/s1.xml</loc></sitemap></sitemapindex>'
        parsed_idx = seo_loop.parse_sitemap_xml(idx_https)
        self.assertEqual(parsed_idx["kind"], "index")
        self.assertEqual(parsed_idx["sitemaps"], ["https://stagegrid.example/s1.xml"])

        urlset_plain = '<urlset><url><loc>https://stagegrid.example/</loc><image><loc>https://stagegrid.example/a.webp</loc></image></url></urlset>'
        parsed_u = seo_loop.parse_sitemap_xml(urlset_plain)
        self.assertEqual(parsed_u["urls"], ["https://stagegrid.example/"])
        self.assertEqual(parsed_u["imageTags"], 1)

        shards = [
            {"sitemap": "https://stagegrid.example/sitemaps/a.xml", "http": 200, "urls": ["https://stagegrid.example/", "https://stagegrid.example/guides/dup"], "imageTags": 2, "videoTags": 0},
            {"sitemap": "https://stagegrid.example/sitemaps/b.xml", "http": 200, "urls": ["https://stagegrid.example/guides/dup", "https://stagegrid.example/ja/guides/bowl"], "imageTags": 1, "videoTags": 0},
        ]
        prev_urls = {"https://stagegrid.example/", "https://stagegrid.example/guides/dropped-1"}
        gsc_active = {"https://stagegrid.example/", "https://stagegrid.example/guides/missing-clean", "https://stagegrid.example/guides/bowl?page=2"}
        res = seo_loop.analyze_sitemap_inventory(shards, prev_urls, gsc_active, SAMPLE_CONFIG)
        self.assertEqual(res["duplicateUrlCount"], 1)
        self.assertEqual(res["diffVsPreviousRun"]["droppedCount"], 1)
        self.assertEqual(res["gscActiveMissingFromSitemap"]["cleanCount"], 1)
        self.assertEqual(res["gscActiveMissingFromSitemap"]["paramCount"], 1)

    def test_opportunities_sparse_calendar_weeks_lifecycle_and_locks(self) -> None:
        gsc_by_type = {
            "web": {
                "recentTotals": {"clicks": 100, "impressions": 5000, "ctr": 2.0, "position": 8.0},
                "previousTotals": {"clicks": 120, "impressions": 5000, "ctr": 2.4, "position": 7.5},
                "d90Totals": {"clicks": 300, "impressions": 15000, "ctr": 2.0, "position": 8.2},
                # Sparse daily data: only day 1 and day 22 have entries.
                "recentDates": [
                    {"date": "2026-11-07", "clicks": 10, "impressions": 500},
                    {"date": "2026-11-28", "clicks": 30, "impressions": 1200},
                ],
                "previousPages": [
                    {"page": "https://stagegrid.example/guides/evergreen-drop", "clicks": 30, "impressions": 400, "ctr": 7.5, "position": 4.0},
                    {"page": "https://stagegrid.example/events/past-show", "clicks": 40, "impressions": 500, "ctr": 8.0, "position": 3.0},
                ],
                "recentPages": [
                    {"page": "https://stagegrid.example/guides/evergreen-drop", "clicks": 15, "impressions": 250, "ctr": 6.0, "position": 6.0},
                    {"page": "https://stagegrid.example/events/past-show", "clicks": 2, "impressions": 30, "ctr": 6.7, "position": 9.0},
                    {"page": "https://stagegrid.example/guides/low-ctr", "clicks": 2, "impressions": 600, "ctr": 0.33, "position": 4.2},
                ],
                "recentQueryPage": [
                    {"query": "bowl view", "page": "https://stagegrid.example/guides/evergreen-drop", "clicks": 10, "impressions": 300, "ctr": 3.3, "position": 9.5},
                    {"query": "bowl view", "page": "https://stagegrid.example/guides/low-ctr", "clicks": 10, "impressions": 200, "ctr": 5.0, "position": 11.0},
                ],
            },
            "image": {
                "recentTotals": {"clicks": 20, "impressions": 10000, "ctr": 0.2, "position": 35.0},
                "previousTotals": {"clicks": 10, "impressions": 6000, "ctr": 0.17, "position": 39.0},
                "d90Totals": {"clicks": 40, "impressions": 22000, "ctr": 0.18, "position": 36.0},
                "recentDates": [],
                "previousPages": [],
                "recentPages": [],
                "recentQueryPage": [
                    {"query": "seat chart photo", "page": "https://stagegrid.example/guides/bowl", "clicks": 5, "impressions": 450, "ctr": 1.1, "position": 28.0},
                ],
            },
        }
        res = seo_loop.mine_opportunities(
            gsc_by_type,
            SAMPLE_CONFIG,
            {"https://stagegrid.example/guides/low-ctr"},
            recent_start_date="2026-11-07",
        )
        # Calendar weekly bucketing puts 11-07 in W1 and 11-28 in W4 (W2/W3 are 0).
        self.assertEqual([w["clicks"] for w in res["web"]["weeklyTrend"]], [10, 0, 0, 30])
        self.assertEqual(res["web"]["anonymizedQueryCoverage"]["visibleClickSharePct"], 20.0)
        self.assertEqual([x["url"] for x in res["web"]["evergreenDecay"]], ["https://stagegrid.example/guides/evergreen-drop"])
        self.assertEqual([x["url"] for x in res["web"]["datedOrSeasonalDrops"]], ["https://stagegrid.example/events/past-show"])
        self.assertTrue(res["web"]["lowCtrPages"][0]["lockedInObservation"])
        self.assertEqual(len(res["image"]["strikingDistance"]), 1)

    def test_cf_bot_logs_parser_catches_low_volume_blocked_bots_from_blocked_rows(self) -> None:
        summary_rows = [
            {
                "userAgent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
                "edgeResponseStatus": "200",
                "reqs": "5000",
                "status2xx": "5000",
                "edgeServed2xx": "4000",
                "originDurSum": "200000",
                "originDurReqs": "1000",
            },
        ]
        blocked_rows = [
            {
                "userAgent": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
                "path": "/guides/acoustics",
                "edgeResponseStatus": "403",
                "reqs": "24",
            }
        ]
        parsed = seo_loop.parse_cf_bot_logs(summary_rows, [], blocked_rows)
        self.assertEqual(parsed["bots"]["Googlebot"]["edgeCacheHitPct"], 80.0)
        self.assertTrue(any(a["type"] == "crawler_blocked" and a["bot"] == "ClaudeBot" for a in parsed["alerts"]))

    def test_ledger_cli_duplicate_guard_zero_days_resolve_queue_and_mark_submitted(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            state_dir = ws / ".local" / "site-seo-loop"
            state_dir.mkdir(parents=True)
            (state_dir / "config.json").write_text(json.dumps(SAMPLE_CONFIG), encoding="utf-8")
            today = dt.date.today()

            # --observation-days 0 works cleanly and duplicate id is rejected.
            self.assertEqual(
                seo_loop.main(
                    [
                        "ledger", "--workspace", str(ws), "log-experiment",
                        "--id", "exp-1", "--url", "https://stagegrid.example/guides/a",
                        "--summary", "Fact fix", "--published-date", today.isoformat(), "--observation-days", "0",
                    ]
                ),
                0,
            )
            self.assertEqual(
                seo_loop.main(
                    [
                        "ledger", "--workspace", str(ws), "log-experiment",
                        "--id", "exp-1", "--url", "https://stagegrid.example/guides/a",
                        "--summary", "Dup",
                    ]
                ),
                1,
            )
            self.assertEqual(
                seo_loop.main(
                    [
                        "ledger", "--workspace", str(ws), "resolve-experiment",
                        "--id", "exp-1", "--status", "evaluated", "--note", "Verified clean",
                    ]
                ),
                0,
            )
            self.assertEqual(
                seo_loop.main(
                    [
                        "ledger", "--workspace", str(ws), "queue-index",
                        "--url", "https://stagegrid.example/guides/a", "--expected-title", "Updated",
                    ]
                ),
                0,
            )
            # check-edge-fresh surfaces fetch error cleanly.
            with mock.patch.object(seo_loop, "fetch_live_url", return_value={"error": "DNS fail"}):
                self.assertEqual(seo_loop.main(["ledger", "--workspace", str(ws), "check-edge-fresh"]), 0)
            led = seo_loop.load_ledger(state_dir)
            self.assertEqual(led["indexQueue"][0]["lastEdgeError"], "DNS fail")

            # mark-submitted records submittedAt so daily quota tracking works.
            self.assertEqual(
                seo_loop.main(["ledger", "--workspace", str(ws), "mark-submitted", "--url", "https://stagegrid.example/guides/a", "--receipt", "ui-ok"]),
                0,
            )
            led = seo_loop.load_ledger(state_dir)
            self.assertEqual(led["indexQueue"][0]["status"], "submitted")
            self.assertIsNotNone(led["indexQueue"][0]["submittedAt"])

    def test_git_ignore_guard_detects_unignored_state_dir(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            subprocess.run(["git", "init", "-q", str(ws)], check=True)
            (ws / ".gitignore").write_text(".local/\n", encoding="utf-8")
            self.assertTrue(seo_loop.check_git_ignored(ws, ws / ".local" / "site-seo-loop")["ignored"])
            self.assertFalse(seo_loop.check_git_ignored(ws, ws / "unignored-seo-state")["ignored"])


if __name__ == "__main__":
    unittest.main()
