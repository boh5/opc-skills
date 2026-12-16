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

    def test_robots_ai_bots_rfc9309_audit(self) -> None:
        robots = """
        # Block all by wildcard except Googlebot and OAI-SearchBot
        User-agent: *
        Disallow: /

        User-agent: Googlebot
        Allow: /

        User-agent: OAI-SearchBot
        Disallow: /
        Allow: /

        User-agent: GPTBot
        Disallow: /
        """
        audit, alerts = seo_loop.audit_robots_ai_bots(robots, SAMPLE_CONFIG)
        self.assertTrue(audit["bots"]["Googlebot"]["allowed"])
        # Equal-length Disallow:/ and Allow:/ resolves in favor of Allow (RFC 9309).
        self.assertTrue(audit["bots"]["OAI-SearchBot"]["allowed"])
        # Claude-SearchBot & PerplexityBot fall back to wildcard Disallow: /.
        self.assertFalse(audit["bots"]["Claude-SearchBot"]["allowed"])
        self.assertFalse(audit["bots"]["PerplexityBot"]["allowed"])
        self.assertFalse(audit["bots"]["GPTBot"]["allowed"])
        # Googlebot allowed -> no CRITICAL; AI search bots blocked -> WARNING; missing Sitemap -> INFO.
        self.assertFalse(any(a["severity"] == "CRITICAL" for a in alerts))
        self.assertTrue(any(a["rule"] == "ai_search_bot_disallowed_in_robots" and "PerplexityBot" in a["detail"] for a in alerts))
        self.assertTrue(any(a["rule"] == "robots_missing_sitemap_directive" for a in alerts))
        # GPTBot is training category -> not warned unless listed in requireAllowedAiBots.
        self.assertFalse(any("GPTBot" in a["detail"] for a in alerts))

        # Blocking Googlebot triggers CRITICAL; allowBlockedAiBots suppresses intentional AI blocks.
        cfg_strict = dict(SAMPLE_CONFIG)
        cfg_strict["hygieneProbes"] = {
            **SAMPLE_CONFIG["hygieneProbes"],
            "allowBlockedAiBots": ["PerplexityBot", "Perplexity-User", "Claude-SearchBot", "Claude-User", "ChatGPT-User", "OAI-SearchBot"],
            "requireAllowedAiBots": ["gptbot"],  # lowercase verifies case-insensitive dedup
        }
        audit2, alerts2 = seo_loop.audit_robots_ai_bots("User-agent: *\nDisallow: /\nSitemap: https://stagegrid.example/sitemap.xml\n", cfg_strict)
        self.assertTrue(any(a["rule"] == "googlebot_disallowed_in_robots" and a["severity"] == "CRITICAL" for a in alerts2))
        self.assertEqual(sum(1 for a in alerts2 if a["rule"] == "ai_bot_disallowed_in_robots"), 1)
        self.assertEqual(sum(1 for k in audit2["bots"] if k.lower() == "gptbot"), 1)
        self.assertFalse(any(a["rule"] == "ai_search_bot_disallowed_in_robots" for a in alerts2))

        # BOM + Crawl-delay + explicit empty User-agent group (must NOT merge into * Disallow: /).
        bom_robots = "\ufeffUser-agent: Googlebot\nCrawl-delay: 1\n\nUser-agent: *\nDisallow: /\nSitemap: https://stagegrid.example/sitemap.xml\n"
        audit3, alerts3 = seo_loop.audit_robots_ai_bots(bom_robots, SAMPLE_CONFIG)
        self.assertTrue(audit3["bots"]["Googlebot"]["allowed"])
        self.assertEqual(audit3["bots"]["Googlebot"]["matchedUserAgent"], "Googlebot")
        self.assertFalse(any(a["rule"] == "googlebot_disallowed_in_robots" for a in alerts3))

        # 503 HTML error page triggers CRITICAL robots_txt_unavailable; 404 HTML is treated as allow-all.
        audit503, alerts503 = seo_loop.audit_robots_ai_bots("<html>503</html>", SAMPLE_CONFIG, robots_status=503)
        self.assertTrue(any(a["rule"] == "robots_txt_unavailable" and a["severity"] == "CRITICAL" for a in alerts503))
        audit404, alerts404 = seo_loop.audit_robots_ai_bots("<html>404</html>", SAMPLE_CONFIG, robots_status=404)
        self.assertTrue(audit404["robotsTxtEmpty"])
        self.assertEqual(alerts404, [])

    def test_llms_txt_substance_and_link_health_audit(self) -> None:
        llms_url = "https://stagegrid.example/llms.txt"
        allowed_hosts = seo_loop._allowed_hosts(SAMPLE_CONFIG)

        thin_res, thin_alerts = seo_loop.audit_llms_txt(llms_url, "StageGrid", SAMPLE_CONFIG, allowed_hosts)
        self.assertTrue(any(a["rule"] == "llms_txt_thin_or_empty" for a in thin_alerts))
        self.assertEqual(thin_res["linkChecks"]["checkedCount"], 0)

        rich_body = """# StageGrid Official Facts
Last updated: 2026-12-16. Canonical site for StageGrid (not to be confused with StageGrid Inc.).
- [Home](https://stagegrid.example/)
- `https://stagegrid.example/docs/markdown-doc`
- [Dead Guide](https://stagegrid.example/guides/deleted)
- [Noindex Page](https://stagegrid.example/guides/draft)
- [External Ref](https://other.example/doc)
"""

        def fake_fetch(url: str, **_kwargs) -> dict:
            if url.endswith("/deleted"):
                return {"status": 404, "headers": {}, "body": "Not found", "error": None}
            if url.endswith("/draft"):
                return {
                    "status": 200,
                    "headers": {"content-type": "text/html; charset=utf-8"},
                    "body": '<html><head><meta content="noindex, follow" name="robots"></head></html>',
                    "error": None,
                }
            if url.endswith("/markdown-doc"):
                # Non-HTML doc quoting meta noindex text must NOT be misclassified as HTML noindex.
                return {
                    "status": 200,
                    "headers": {"content-type": "text/markdown; charset=utf-8"},
                    "body": 'Example tag: `<meta name="robots" content="noindex">`',
                    "error": None,
                }
            return {"status": 200, "headers": {"content-type": "text/html"}, "body": "<html><head><title>OK</title></head></html>", "error": None}

        with mock.patch.object(seo_loop, "fetch_live_url", side_effect=fake_fetch):
            res, alerts = seo_loop.audit_llms_txt(llms_url, rich_body, SAMPLE_CONFIG, allowed_hosts)
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["geoSignals"]["hasDateStamp"])
        self.assertTrue(res["geoSignals"]["hasDisambiguationCue"])
        self.assertEqual(res["geoSignals"]["sameOriginUrlCount"], 4)
        self.assertEqual(res["geoSignals"]["externalUrlCount"], 1)
        self.assertEqual(res["linkChecks"]["checkedCount"], 4)
        self.assertEqual(res["linkChecks"]["brokenOrNoindexCount"], 2)
        self.assertTrue(any(a["rule"] == "llms_txt_broken_or_noindex_links" for a in alerts))

    def test_indexnow_fail_closed_host_guard_dry_run_and_ledger_submit(self) -> None:
        # Disabled by default -> fail closed.
        disabled = seo_loop.submit_indexnow(SAMPLE_CONFIG, ["https://stagegrid.example/guides/a"])
        self.assertFalse(disabled["ok"])
        self.assertIn("not true", disabled["error"])

        cfg_in = {
            **SAMPLE_CONFIG,
            "indexNow": {
                "enabled": True,
                "key": "abcdef1234567890",
                "keyLocation": "https://stagegrid.example/abcdef1234567890.txt",
            },
        }
        # Non-allowlisted endpoint host refused (prevents SSRF / key exfiltration).
        bad_ep = seo_loop.submit_indexnow(
            {**cfg_in, "indexNow": {**cfg_in["indexNow"], "endpoint": "https://evil.attacker.test/steal"}},
            ["https://stagegrid.example/guides/a"],
            skip_key_verify=True,
        )
        self.assertFalse(bad_ep["ok"])
        self.assertIn("official IndexNow endpoint", bad_ep["error"])

        # Invalid key characters refused.
        bad_key = seo_loop.submit_indexnow(
            {**cfg_in, "indexNow": {**cfg_in["indexNow"], "key": "bad key!@#"}},
            ["https://stagegrid.example/guides/a"],
            skip_key_verify=True,
        )
        self.assertFalse(bad_key["ok"])

        # keyLocation on different subdomain refused.
        bad_kl = seo_loop.submit_indexnow(
            {**cfg_in, "indexNow": {**cfg_in["indexNow"], "keyLocation": "https://www.stagegrid.example/key.txt"}},
            ["https://stagegrid.example/guides/a"],
            skip_key_verify=True,
        )
        self.assertFalse(bad_kl["ok"])

        # Cross-host or userinfo URL refused.
        cross = seo_loop.submit_indexnow(cfg_in, ["https://evil.example/page"], skip_key_verify=True)
        self.assertFalse(cross["ok"])
        userinfo = seo_loop.submit_indexnow(cfg_in, ["https://user@stagegrid.example/page"], skip_key_verify=True)
        self.assertFalse(userinfo["ok"])

        # keyLocation fetch error redacts raw key.
        with mock.patch.object(
            seo_loop,
            "fetch_live_url",
            return_value={"status": 500, "body": "", "error": "Failed https://stagegrid.example/abcdef1234567890.txt"},
        ):
            kl_err = seo_loop.submit_indexnow(cfg_in, ["https://stagegrid.example/guides/a"])
        self.assertFalse(kl_err["ok"])
        self.assertNotIn("abcdef1234567890", json.dumps(kl_err))

        # Non-200 JSON response with "message" key surfaces redacted detail.
        with mock.patch.object(seo_loop, "_http_json", return_value=(422, {"code": "InvalidKey", "message": "Bad key abcdef1234567890"})):
            bad_resp = seo_loop.submit_indexnow(cfg_in, ["https://stagegrid.example/guides/a"], skip_key_verify=True)
        self.assertFalse(bad_resp["ok"])
        self.assertIn("Bad key", bad_resp["error"])
        self.assertNotIn("abcdef1234567890", json.dumps(bad_resp))

        # Dry-run verifies keyLocation and masks key.
        with mock.patch.object(seo_loop, "fetch_live_url", return_value={"status": 200, "finalUrl": "https://stagegrid.example/abcdef1234567890.txt", "body": "abcdef1234567890\n", "error": None}):
            dry = seo_loop.submit_indexnow(cfg_in, ["https://stagegrid.example/guides/a"], dry_run=True)
        self.assertTrue(dry["ok"])
        self.assertTrue(dry["dryRun"])
        self.assertTrue(dry["keyVerified"])
        self.assertNotIn("abcdef1234567890", json.dumps(dry))
        self.assertNotIn("abcd", json.dumps(dry))

        # CLI ledger indexnow-submit --from-ready-queue caps at 100 URLs and reports remainingQueued.
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            state_dir = ws / ".local" / "site-seo-loop"
            state_dir.mkdir(parents=True)
            (state_dir / "config.json").write_text(json.dumps(cfg_in), encoding="utf-8")
            led_init = seo_loop.load_ledger(state_dir)
            for i in range(105):
                led_init["indexQueue"].append(
                    {
                        "url": f"https://stagegrid.example/guides/p-{i}",
                        "status": "ready_for_submit",
                        "addedAt": "2026-12-16T00:00:00Z",
                        "submittedAt": None,
                    }
                )
            seo_loop.save_ledger(state_dir, led_init)
            with mock.patch.object(seo_loop, "fetch_live_url", return_value={"status": 200, "finalUrl": "https://stagegrid.example/abcdef1234567890.txt", "body": "abcdef1234567890", "error": None}), mock.patch.object(
                seo_loop, "_http_json", return_value=(202, {})
            ) as m_post:
                rc = seo_loop.main(["ledger", "--workspace", str(ws), "indexnow-submit", "--from-ready-queue"])
            self.assertEqual(rc, 0)
            self.assertEqual(m_post.call_count, 1)
            led = seo_loop.load_ledger(state_dir)
            pinged = [q for q in led["indexQueue"] if q.get("indexNowHttpStatus") == 202]
            self.assertEqual(len(pinged), 100)

    def test_fragment_canonical_allow_bare_root_and_growth_signals(self) -> None:
        # Fragment on finalUrl must NOT trigger false canonical_mismatch.
        frag_html = '<html lang="en"><head><title>Guide</title><link rel="canonical" href="https://stagegrid.example/guides/a"></head><body><h1>Guide</h1></body></html>'
        frag_snap = seo_loop.parse_html_seo_signals(
            frag_html,
            {},
            "https://stagegrid.example/guides/a#sec1",
            "https://stagegrid.example/guides/a#sec1",
            200,
            [],
            SAMPLE_CONFIG,
        )
        frag_findings = seo_loop.diff_page_against_baseline(frag_snap, None, SAMPLE_CONFIG)
        self.assertFalse(any(f["rule"] == "canonical_mismatch" for f in frag_findings))

        # allowBareRootCanonical=True suppresses Next.js bare-root canonical mismatch while keeping non-root strict.
        cfg_bare = {**SAMPLE_CONFIG, "driftRules": {**SAMPLE_CONFIG["driftRules"], "allowBareRootCanonical": True}}
        home_html = '<html lang="en"><head><title>Home</title><link rel="canonical" href="https://stagegrid.example"></head><body><h1>Home</h1></body></html>'
        home_snap = seo_loop.parse_html_seo_signals(
            home_html, {}, "https://stagegrid.example/", "https://stagegrid.example/", 200, [], cfg_bare
        )
        self.assertFalse(any(f["rule"] == "canonical_mismatch" for f in seo_loop.diff_page_against_baseline(home_snap, None, cfg_bare)))

        # Non-root trailing-slash mismatch still triggers CRITICAL even when allowBareRootCanonical=True.
        sub_html = '<html lang="en"><head><title>Sub</title><link rel="canonical" href="https://stagegrid.example/guides/a/"></head><body><h1>Sub</h1></body></html>'
        sub_snap = seo_loop.parse_html_seo_signals(
            sub_html, {}, "https://stagegrid.example/guides/a", "https://stagegrid.example/guides/a", 200, [], cfg_bare
        )
        self.assertTrue(any(f["rule"] == "canonical_mismatch" for f in seo_loop.diff_page_against_baseline(sub_snap, None, cfg_bare)))

        # Sitemap diff ignores #fragment and http:// legacy URLs when canonical HTTPS base is in sitemap.
        shards = [{"sitemap": "https://stagegrid.example/s1.xml", "http": 200, "urls": ["https://stagegrid.example/", "https://stagegrid.example/guides/a"], "imageTags": 0, "videoTags": 0}]
        sm_res = seo_loop.analyze_sitemap_inventory(
            shards,
            None,
            {"https://stagegrid.example/guides/a#top", "http://stagegrid.example/", "https://stagegrid.example/guides/missing"},
            SAMPLE_CONFIG,
        )
        self.assertEqual(sm_res["gscActiveMissingFromSitemap"]["cleanCount"], 1)
        self.assertEqual(sm_res["gscActiveMissingFromSitemap"]["paramCount"], 2)

        # build_growth_signals surfaces unlocked refresh candidates with topQueries and high-intent new page signals.
        cfg_growth = {**SAMPLE_CONFIG, "growthProbes": {"buyerPrompts": ["best 3d arena seat view website"]}}
        gsc_by_type = {
            "web": {
                "recentTotals": {"clicks": 100, "impressions": 4000, "ctr": 2.5, "position": 8.0},
                "previousTotals": {"clicks": 100, "impressions": 4000, "ctr": 2.5, "position": 8.0},
                "d90Totals": {"clicks": 300, "impressions": 12000, "ctr": 2.5, "position": 8.0},
                "recentDates": [],
                "previousPages": [],
                "recentPages": [
                    {"page": "https://stagegrid.example/guides/acoustics", "clicks": 3, "impressions": 500, "ctr": 0.6, "position": 5.5},
                    {"page": "https://stagegrid.example/guides/locked", "clicks": 1, "impressions": 900, "ctr": 0.11, "position": 4.0},
                ],
                "recentQueryPage": [
                    {"query": "arena acoustics guide", "page": "https://stagegrid.example/guides/acoustics", "clicks": 2, "impressions": 300, "ctr": 0.67, "position": 8.2},
                    {"query": "stagegrid vs viewfrommyseat", "page": "https://stagegrid.example/", "clicks": 1, "impressions": 120, "ctr": 0.83, "position": 11.4},
                    {"query": "concert seat distance calculator", "page": "https://stagegrid.example/", "clicks": 0, "impressions": 85, "ctr": 0.0, "position": 14.0},
                ],
            }
        }
        locked = {"https://stagegrid.example/guides/locked"}
        opps = seo_loop.mine_opportunities(gsc_by_type, cfg_growth, locked)
        gs = seo_loop.build_growth_signals(gsc_by_type, opps, cfg_growth, locked)
        self.assertEqual(gs["topRefreshCandidates"][0]["url"], "https://stagegrid.example/guides/acoustics")
        self.assertNotIn("https://stagegrid.example/guides/locked", [c["url"] for c in gs["topRefreshCandidates"]])
        self.assertEqual(gs["topRefreshCandidates"][0]["topQueries"][0]["query"], "arena acoustics guide")
        archetypes = {x["archetype"] for x in gs["highIntentNewPageSignals"]}
        self.assertIn("comparison_vs", archetypes)
        self.assertIn("mini_tool", archetypes)
        self.assertEqual(gs["buyerPrompts"], ["best 3d arena seat view website"])

    def test_collect_git_freshness_fetches_without_mutating_dirty_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            non_git = root / "plain"
            non_git.mkdir()
            plain_res = seo_loop.collect_git_freshness(non_git)
            self.assertFalse(plain_res["inGitRepo"])
            self.assertEqual(seo_loop.build_git_freshness_alerts(plain_res), [])

            def _git(cwd: Path, *args: str) -> None:
                subprocess.run(
                    ["git", "-C", str(cwd), *args],
                    check=True,
                    capture_output=True,
                    text=True,
                )

            bare = root / "remote.git"
            bare.mkdir()
            _git(bare, "init", "--bare", "--initial-branch=main")

            author = root / "author"
            author.mkdir()
            _git(author, "init", "--initial-branch=main")
            _git(author, "config", "user.name", "Test")
            _git(author, "config", "user.email", "test@example.com")
            (author / "app.txt").write_text("v1\n", encoding="utf-8")
            _git(author, "add", "app.txt")
            _git(author, "commit", "-m", "chore: initial v1")
            _git(author, "remote", "add", "origin", str(bare))
            _git(author, "push", "-u", "origin", "main")

            # Clone workspace at v1 and leave an uncommitted dirty edit.
            ws = root / "workspace"
            subprocess.run(["git", "clone", str(bare), str(ws)], check=True, capture_output=True, text=True)
            (ws / "app.txt").write_text("local-dirty-edit\n", encoding="utf-8")

            # Push a newer fix commit (e.g. mobile INP fix) to remote from another clone.
            (author / "app.txt").write_text("v2-inp-fix\n", encoding="utf-8")
            _git(author, "add", "app.txt")
            _git(author, "commit", "-m", "perf: slash mobile INP")
            _git(author, "push", "origin", "main")

            # Without fetching first, workspace still thinks it is 0 behind.
            no_fetch = seo_loop.collect_git_freshness(ws, fetch=False)
            self.assertTrue(no_fetch["inGitRepo"])
            self.assertTrue(no_fetch["fetchSkipped"])
            self.assertEqual(no_fetch["behindCount"], 0)
            self.assertFalse(no_fetch["isStaleCheckout"])

            # Default fetch=True updates remote-tracking ref without touching dirty working tree or HEAD!
            fresh = seo_loop.collect_git_freshness(ws, fetch=True)
            self.assertTrue(fresh["fetched"])
            self.assertIsNone(fresh["fetchError"])
            self.assertEqual(fresh["behindCount"], 1)
            self.assertTrue(fresh["isStaleCheckout"])
            self.assertEqual(fresh["remoteRef"], "origin/main")
            self.assertEqual(fresh["latestCodeRef"], "origin/main")
            self.assertEqual(fresh["dirtyFileCount"], 1)
            self.assertEqual((ws / "app.txt").read_text(encoding="utf-8"), "local-dirty-edit\n")
            self.assertEqual(fresh["recentRemoteCommits"][0]["subject"], "perf: slash mobile INP")
            self.assertTrue(fresh["recentRemoteCommits"][0]["missingFromLocalHead"])

            alerts = seo_loop.build_git_freshness_alerts(fresh)
            self.assertEqual(len(alerts), 1)
            self.assertEqual(alerts[0]["severity"], "WARNING")
            self.assertEqual(alerts[0]["type"], "local_checkout_behind_origin")
            self.assertIn("origin/main", alerts[0]["detail"])


if __name__ == "__main__":
    unittest.main()
