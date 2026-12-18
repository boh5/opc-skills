#!/usr/bin/env python3
"""Deterministic stdlib tests for skills/promo-inbox/scripts/inbox_hub.py."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX_HUB = REPO_ROOT / "skills" / "promo-inbox" / "scripts" / "inbox_hub.py"


def run_cli(*args: str, stdin: str | None = None) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(INBOX_HUB), *args],
        input=stdin,
        text=True,
        capture_output=True,
        check=False,
    )
    raw = (proc.stdout or proc.stderr or "").strip()
    data = json.loads(raw) if raw else {}
    return proc.returncode, data


def create_synthetic_project(
    root: Path,
    slug: str,
    yt_channel_id: str,
    dispatches: list[tuple[str, str, str]],
    paused_channels: list[str] | None = None,
) -> Path:
    proj_dir = root / slug
    promo_dir = proj_dir / ".promo-studio" / slug
    promo_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / ".agents").mkdir(parents=True, exist_ok=True)
    (proj_dir / ".agents" / "product-marketing.md").write_text(
        f"# {slug} marketing facts\n", encoding="utf-8"
    )

    accounts = {
        "version": 1,
        "channels": {
            "youtube": {
                "login_account": "maker@example.test",
                "target_id": yt_channel_id,
                "target_handle": f"@{slug}",
                "channel_mode": "subchannel",
                "allow_switch_subchannel": True,
            },
            "x": {
                "login_account": "@sharedmaker",
                "target_handle": "@sharedmaker",
                "channel_mode": "shared-account",
            },
            "tiktok": {
                "login_account": "@sharedmaker",
                "target_handle": "@sharedmaker",
                "channel_mode": "shared-account",
            },
        },
    }
    (promo_dir / "accounts.json").write_text(json.dumps(accounts), encoding="utf-8")

    with closing(sqlite3.connect(promo_dir / "state.sqlite")) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE channel_settings (
                channel TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                reason TEXT,
                until TEXT,
                updated_at TEXT
            );
            CREATE TABLE dispatches (
                dispatch_key TEXT PRIMARY KEY,
                channel TEXT NOT NULL,
                status TEXT NOT NULL,
                canonical_url TEXT,
                post_id TEXT,
                post_url TEXT
            );
            """
        )
        for ch in paused_channels or []:
            conn.execute(
                "INSERT INTO channel_settings (channel, state, reason, until, updated_at) VALUES (?, 'paused', 'paused in project', NULL, '2026-12-01T00:00:00Z')",
                (ch,),
            )
        for idx, (ch, post_id, post_url) in enumerate(dispatches):
            conn.execute(
                "INSERT INTO dispatches (dispatch_key, channel, status, canonical_url, post_id, post_url) VALUES (?, ?, 'verified-public', 'https://example.test/', ?, ?)",
                (f"disp-{idx}", ch, post_id, post_url),
            )
    return proj_dir


class PromoInboxTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.ops_ws = self.root / "ops"
        self.ops_ws.mkdir()

        self.locks_path = self.ops_ws / ".promo-channels.json"
        self.locks_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "channels": {
                        "reddit": {"state": "paused", "reason": "shadowban"},
                        "youtube": {"state": "enabled"},
                    },
                }
            ),
            encoding="utf-8",
        )

        self.stage_ws = create_synthetic_project(
            self.root,
            "stagegrid",
            "UC_STAGEGRID_111",
            dispatches=[
                ("tiktok", "771000111222333", "https://www.tiktok.com/@sharedmaker/video/771000111222333"),
                ("x", "2127776250718814307", "https://x.com/sharedmaker/status/2127776250718814307"),
            ],
            paused_channels=["pinterest"],
        )
        self.craft_ws = create_synthetic_project(
            self.root,
            "craftgrid",
            "UC_CRAFTGRID_222",
            dispatches=[
                ("tiktok", "7715260492016536846", "https://www.tiktok.com/@sharedmaker/photo/7715260492016536846"),
                ("youtube", "dQw4w9WgXcQ", "https://www.youtube.com/shorts/dQw4w9WgXcQ"),
            ],
            paused_channels=["pinterest"],
        )

        code, res = run_cli(
            "init", "--workspace", str(self.ops_ws), "--profile", "default", "--channel-locks", str(self.locks_path)
        )
        self.assertEqual(code, 0, res)

        code, res = run_cli(
            "project-add",
            "--workspace",
            str(self.ops_ws),
            "--slug",
            "stagegrid",
            "--name",
            "StageGrid",
            "--project-workspace",
            str(self.stage_ws),
            "--domain",
            "stagegrid.example",
            "--keywords",
            "stadium,concert,seat,sightline",
        )
        self.assertEqual(code, 0, res)

        code, res = run_cli(
            "project-add",
            "--workspace",
            str(self.ops_ws),
            "--slug",
            "craftgrid",
            "--name",
            "CraftGrid",
            "--project-workspace",
            str(self.craft_ws),
            "--domain",
            "craftgrid.example",
            "--keywords",
            "bead,perler,pixel,pegboard",
        )
        self.assertEqual(code, 0, res)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_reddit_rejected_cleanly(self) -> None:
        code, res = run_cli("check-reply", "--channel", "reddit", "--text", "hello there")
        self.assertEqual(code, 2)
        self.assertIn("reddit-inbox", res["error"])

    def test_multi_project_routing(self) -> None:
        # Tier 1: Exact TikTok post_url match on shared account
        code, res = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--post-url",
            "https://www.tiktok.com/@sharedmaker/video/771000111222333?is_from_webapp=1",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["project"], "stagegrid")
        self.assertEqual(res["reason"], "dispatch_exact_match")

        # Tier 1: YouTube watch URL matches stored Shorts URL by video ID
        code, res = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "youtube",
            "--post-url",
            "https://youtu.be/dQw4w9WgXcQ",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["project"], "craftgrid")
        self.assertEqual(res["reason"], "dispatch_exact_match")

        # Tier 2: Unique YouTube Brand Account channel_id
        code, res = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "youtube",
            "--channel-id",
            "UC_STAGEGRID_111",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["project"], "stagegrid")
        self.assertEqual(res["reason"], "unique_account_binding")

        # Tier 3: Keyword match when post_url is absent (e.g., DM)
        code, res = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "x",
            "--text",
            "Do you support 29x29 pegboard perler patterns?",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["project"], "craftgrid")

        # Ambiguous / unmatched DM on shared account escalates as unknown
        code, res = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "x",
            "--text",
            "Hey, loved your post today!",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["status"], "unknown")
        self.assertIsNone(res["project"])

    def test_status_detects_all_projects_paused_and_cold_guard(self) -> None:
        # Try setting instagram (cold) to auto-reply without --allow-cold-auto
        code, res = run_cli(
            "channel-policy",
            "set",
            "instagram",
            "--workspace",
            str(self.ops_ws),
            "--mode",
            "auto-reply",
        )
        self.assertEqual(code, 0, res)
        self.assertEqual(res["channel"]["effective_mode"], "draft-only")
        self.assertIn("cold_account_guard:draft_only", res["channel"]["block_reasons"])

        code, status = run_cli("status", "--workspace", str(self.ops_ws))
        self.assertEqual(code, 0, status)
        by_ch = {c["channel"]: c for c in status["channels"]}
        self.assertTrue(by_ch["pinterest"]["blocked"])
        self.assertIn("all_projects_paused_in_promo_studio", by_ch["pinterest"]["block_reasons"])

    def test_check_reply_platform_and_voice_gates(self) -> None:
        # TikTok blocks URL, bare domain, DM bait, and unauthorized bio link
        for bad in (
            "Check https://stagegrid.example/show for row 7!",
            "Search stagegrid.example to preview row 7.",
            "DM me and I'll send the map!",
            "Link in bio to check that section.",
        ):
            code, res = run_cli(
                "check-reply",
                "--channel",
                "tiktok",
                "--text",
                bad,
                "--brand-name",
                "StageGrid",
                "--domain",
                "stagegrid.example",
            )
            self.assertEqual(code, 1, f"Expected TikTok failure for: {bad}")
            self.assertFalse(res["ok"])

        # TikTok passes clean helpful reply with plain BrandName
        code, res = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--text",
            "Row 7 in that lower block clears the floor crowd nicely. Search StageGrid and tap the show map to check the exact angle.",
            "--brand-name",
            "StageGrid",
            "--domain",
            "stagegrid.example",
        )
        self.assertEqual(code, 0, res)
        self.assertTrue(res["ok"])

        # Xiaohongshu blocks redirect cues and ad-law superlatives
        for bad in (
            "加我微信发你工具哈",
            "私信我领链接，主页链接也能看",
            "这是全网第一好用的免费工具",
            "直接去 craftgrid.example 就能用",
        ):
            code, res = run_cli(
                "check-reply",
                "--channel",
                "xiaohongshu",
                "--text",
                bad,
                "--brand-name",
                "CraftGrid",
                "--domain",
                "craftgrid.example",
            )
            self.assertEqual(code, 1, f"Expected XHS failure for: {bad}")

        # Xiaohongshu passes natural human reply
        code, res = run_cli(
            "check-reply",
            "--channel",
            "xiaohongshu",
            "--text",
            "是我周末顺手写的小工具叫 CraftGrid，免登录就能导打印图，直接搜名字就能看到～",
            "--brand-name",
            "CraftGrid",
            "--domain",
            "craftgrid.example",
        )
        self.assertEqual(code, 0, res)

        # X blocks unsolicited URL, allows requested URL with UTM, blocks >280 weighted chars
        code, res = run_cli(
            "check-reply",
            "--channel",
            "x",
            "--surface",
            "mentions",
            "--text",
            "Glad you liked it! Try it at https://craftgrid.example/?utm_source=x",
            "--domain",
            "craftgrid.example",
        )
        self.assertEqual(code, 1, res)
        self.assertIn("x_unsolicited_url_blocked_set_link_requested_only_when_asked", res["errors"])

        code, res = run_cli(
            "check-reply",
            "--channel",
            "x",
            "--surface",
            "mentions",
            "--text",
            "Free in the browser with no signup: https://craftgrid.example/?utm_source=x",
            "--domain",
            "craftgrid.example",
            "--link-requested",
        )
        self.assertEqual(code, 0, res)

        # Corporate/AI clichés, Markdown, placeholders, and secret leaks fail everywhere
        for bad in (
            "Great question! You can check that section right away.",
            "Thank you for reaching out, we appreciate your feedback!",
            "It's not just a map, it's a whole experience.",
            "Check **StageGrid** now:\n- Step 1\n- Step 2",
            "Try [BrandName] here",
            "Debug path /Users/alice/.env.local",
        ):
            code, res = run_cli("check-reply", "--channel", "youtube", "--text", bad)
            self.assertEqual(code, 1, f"Expected AI/hygiene failure for: {bad}")

    def test_reserve_send_dedup_pacing_copy_paste_and_circuit_breaker(self) -> None:
        # Enable auto-reply on tiktok with min_gap_sec=0 for fast deterministic test
        code, res = run_cli(
            "channel-policy",
            "set",
            "tiktok",
            "--workspace",
            str(self.ops_ws),
            "--mode",
            "auto-reply",
            "--min-gap-sec",
            "0",
            "--max-per-run",
            "2",
        )
        self.assertEqual(code, 0, res)

        obs_payload = {
            "checkpoint": "2026-12-11T10:00:00Z",
            "items": [
                {
                    "id": "cmt_1",
                    "post_url": "https://www.tiktok.com/@sharedmaker/video/771000111222333",
                    "author_handle": "fan1",
                },
                {
                    "id": "cmt_2",
                    "post_url": "https://www.tiktok.com/@sharedmaker/video/771000111222333",
                    "author_handle": "fan2",
                },
                {
                    "id": "cmt_3",
                    "post_url": "https://www.tiktok.com/@sharedmaker/video/771000111222333",
                    "author_handle": "sponsor_dm",
                },
            ],
        }
        code, obs = run_cli(
            "observe",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            stdin=json.dumps(obs_payload),
        )
        self.assertEqual(code, 0, obs)
        self.assertEqual(obs["new_count"], 3)
        self.assertEqual(obs["new_items"][0]["project_slug"], "stagegrid")

        # Escalated item cannot be auto-reserved
        code, _ = run_cli(
            "triage",
            "tiktok:comments:cmt_3",
            "--workspace",
            str(self.ops_ws),
            "--status",
            "needs-user",
            "--category",
            "high_risk_escalate",
            "--summary",
            "Sponsorship inquiry",
        )
        self.assertEqual(code, 0)
        code, res = run_cli(
            "reserve-send",
            "tiktok:comments:cmt_3",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--reply-text",
            "Sounds good, let's chat about pricing!",
        )
        self.assertEqual(code, 2)
        self.assertIn("high_risk_escalate", res["error"])

        # Reserve and mark first item sent with a feedback note
        reply_1 = "PD8 row 7 clears the flat floor cleanly since it sits right by the front edge. Search StageGrid to preview that exact block in 3D."
        code, res = run_cli(
            "reserve-send",
            "tiktok:comments:cmt_1",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--category",
            "specific_request",
            "--feedback-note",
            "Video-reply candidate: viewer asked for PD8 row 7 seat 9",
            "--reply-text",
            reply_1,
        )
        self.assertEqual(code, 0, res)
        code, res = run_cli(
            "mark-sent",
            "tiktok:comments:cmt_1",
            "--workspace",
            str(self.ops_ws),
            "--evidence",
            "Visible reply under cmt_1",
        )
        self.assertEqual(code, 0, res)

        # Verify raw reply text is NOT stored verbatim in SQLite
        db_bytes = (self.ops_ws / ".promo-inbox" / "default" / "state.sqlite").read_bytes()
        self.assertNotIn(b"PD8 row 7 clears the flat floor cleanly", db_bytes)

        # Copy-paste near-duplicate reply on cmt_2 is blocked!
        code, res = run_cli(
            "reserve-send",
            "tiktok:comments:cmt_2",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--reply-text",
            "PD8 row 7 clears the flat floor cleanly since it sits right by the front edge. Search StageGrid to preview that exact block in 3D!",
        )
        self.assertEqual(code, 2)
        self.assertIn("copy_paste", res["error"])

        # Unique natural reply on cmt_2 succeeds
        code, res = run_cli(
            "reserve-send",
            "tiktok:comments:cmt_2",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--reply-text",
            "100% once you stand behind phones on flat floor once, front rows of lower bowl ruin GA forever",
        )
        self.assertEqual(code, 0, res)

        # Circuit breaker blocks further sends immediately
        code, res = run_cli(
            "pause",
            "tiktok",
            "--workspace",
            str(self.ops_ws),
            "--days",
            "7",
            "--reason",
            "Commenting too fast toast",
        )
        self.assertEqual(code, 0, res)
        self.assertTrue(res["channel"]["circuit_breaker_active"])

        # Feedback report surfaces logged opportunity
        code, fb = run_cli("feedback-report", "--workspace", str(self.ops_ws))
        self.assertEqual(code, 0, fb)
        self.assertEqual(fb["count"], 1)
        self.assertIn("PD8 row 7", fb["feedback"][0]["feedback_note"])

    def test_threads_routing_cold_guard_lint_and_legacy_db_backfill(self) -> None:
        # Add a Threads dispatch saved with threads.net permalink to verify threads.net <-> threads.com normalization
        promo_db = self.craft_ws / ".promo-studio" / "craftgrid" / "state.sqlite"
        with closing(sqlite3.connect(promo_db)) as conn, conn:
            conn.execute(
                "INSERT INTO dispatches (dispatch_key, channel, status, canonical_url, post_id, post_url) "
                "VALUES ('disp-th-1', 'threads', 'verified-public', 'https://craftgrid.example/photo', 'DThCraft123', 'https://www.threads.net/@sharedmaker/post/DThCraft123')"
            )

        # Simulate a pre-0.2.0 promo-inbox SQLite DB that lacks the 'threads' row in channel_policies
        inbox_db = self.ops_ws / ".promo-inbox" / "default" / "state.sqlite"
        with closing(sqlite3.connect(inbox_db)) as conn, conn:
            conn.execute("DELETE FROM channel_policies WHERE channel = 'threads'")

        # status MUST self-heal / backfill the missing 'threads' default policy without crashing
        code, st = run_cli("status", "--workspace", str(self.ops_ws))
        self.assertEqual(code, 0, st)
        ch_map = {c["channel"]: c for c in st["channels"]}
        self.assertIn("threads", ch_map)
        self.assertEqual(ch_map["threads"]["account_tier"], "cold")
        self.assertEqual(ch_map["threads"]["effective_mode"], "draft-only")

        # Routing an incoming threads.com permalink matches the threads.net dispatch in craftgrid!
        code, routed = run_cli(
            "route",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "threads",
            "--post-url",
            "https://www.threads.com/@sharedmaker/post/DThCraft123",
        )
        self.assertEqual(code, 0, routed)
        self.assertEqual(routed["project"], "craftgrid")
        self.assertEqual(routed["reason"], "dispatch_exact_match")

        # Even if mode is set to auto-reply while cold & allow_cold_auto=false, effective_mode stays draft-only!
        code, cp = run_cli(
            "channel-policy",
            "set",
            "threads",
            "--workspace",
            str(self.ops_ws),
            "--mode",
            "auto-reply",
        )
        self.assertEqual(code, 0, cp)
        self.assertEqual(cp["channel"]["effective_mode"], "draft-only")
        self.assertIn("cold_account_guard:draft_only", cp["channel"]["block_reasons"])

        # check-reply blocks unsolicited URLs, multi-hashtag walls, spam bait, and >500 chars on Threads
        code, bad_url = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "Check https://craftgrid.example/photo?utm_source=threads for your grid",
            "--domain",
            "craftgrid.example",
        )
        self.assertEqual(code, 1)
        self.assertIn("threads_unsolicited_url_blocked_set_link_requested_only_when_asked", bad_url["errors"])

        code, bad_tags = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "52x52 keeps pet faces sharp #perler #pixelart",
        )
        self.assertEqual(code, 1)
        self.assertIn("threads_multiple_hashtags_not_supported", bad_tags["errors"])

        code, bad_len = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            ("a" * 490) + ("🔥" * 4),  # 490 + 16 = 506 > 500
        )
        self.assertEqual(code, 1)
        self.assertTrue(any(e.startswith("threads_length_exceeds_500") for e in bad_len["errors"]))

        # When link_requested=true and utm_source=threads is included, reply passes cleanly (brand inside URL not double-counted)
        code, ok_rep = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "Yep, CraftGrid exports a 1:1 printable PDF right in the browser with no signup: https://craftgrid.example/photo?utm_source=threads",
            "--brand-name",
            "CraftGrid",
            "--domain",
            "craftgrid.example",
            "--link-requested",
        )
        self.assertEqual(code, 0, ok_rep)
        self.assertEqual(ok_rep["warnings"], [])
        self.assertEqual(ok_rep["stats"]["brand_mentions"], 1)

        # Missing or wrong utm_source on own domain triggers warning; unrelated host with domain in query does not
        code, bad_utm = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "Here you go: https://craftgrid.example/photo?utm_source=threads_fake",
            "--domain",
            "craftgrid.example",
            "--link-requested",
        )
        self.assertEqual(code, 0, bad_utm)
        self.assertIn("threads_own_domain_url_missing_utm_source_threads", bad_utm["warnings"])

        # Adjacent/CJK multi-hashtag, double-hash, spam bait, and unsolicited bare domain are all blocked
        code, bad_cjk_tags = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "效果对比，#拼豆，#像素画 ##bad PM me for the link",
        )
        self.assertEqual(code, 1)
        self.assertIn("threads_multiple_hashtags_not_supported", bad_cjk_tags["errors"])
        self.assertIn("threads_double_hash_not_allowed", bad_cjk_tags["errors"])
        self.assertIn("threads_spam_bait_banned", bad_cjk_tags["errors"])

        code, bad_bare = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--text",
            "Check craftgrid.example for free patterns",
            "--domain",
            "craftgrid.example",
        )
        self.assertEqual(code, 1)
        self.assertIn("threads_unsolicited_bare_domain_blocked", bad_bare["errors"])

        # DM and Message Requests surfaces allow up to 1000 chars (>500 ok, >1000 blocked)
        code, req_ok = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "requests",
            "--text",
            "a" * 600,
        )
        self.assertEqual(code, 0, req_ok)
        code, req_too_long = run_cli(
            "check-reply",
            "--channel",
            "threads",
            "--surface",
            "requests",
            "--text",
            "a" * 1005,
        )
        self.assertEqual(code, 1)
        self.assertIn("threads_dm_too_long_gt_1000", req_too_long["errors"])

        # Direct observe + reserve-send on a legacy DB missing 'threads' row before status runs fails closed as draft-only
        with closing(sqlite3.connect(inbox_db)) as conn, conn:
            conn.execute("DELETE FROM channel_policies WHERE channel = 'threads'")
        obs_payload = json.dumps(
            {
                "items": [
                    {
                        "id": "th_999",
                        "post_url": "https://m.threads.net/t/DThCraft123",
                        "author_handle": "@pixel_fan",
                    }
                ]
            }
        )
        code, obs = run_cli(
            "observe",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "threads",
            "--surface",
            "comments",
            stdin=obs_payload,
        )
        self.assertEqual(code, 0, obs)
        self.assertEqual(obs["new_items"][0]["project_slug"], "craftgrid")

        code, blocked_cold = run_cli(
            "reserve-send",
            "threads:comments:th_999",
            "--workspace",
            str(self.ops_ws),
            "--channel",
            "threads",
            "--surface",
            "comments",
            "--reply-text",
            "Yep, exports 1:1 printable PDFs right in the browser with no signup.",
        )
        self.assertEqual(code, 2)
        self.assertIn("draft-only", blocked_cold["error"])

        # 7-day circuit breaker works cleanly on threads
        code, paused = run_cli(
            "pause",
            "threads",
            "--workspace",
            str(self.ops_ws),
            "--days",
            "7",
            "--reason",
            "Meta automated behavior warning",
        )
        self.assertEqual(code, 0, paused)
        self.assertTrue(paused["channel"]["circuit_breaker_active"])

    def test_high_intent_url_policy_and_conversion_cue_warning(self) -> None:
        # X & Threads allow verified UTM URLs on high-intent categories (specific_request / product_question) without requiring --link-requested
        for ch in ("x", "threads"):
            code, res = run_cli(
                "check-reply",
                "--channel",
                ch,
                "--surface",
                "comments",
                "--category",
                "specific_request",
                "--brand-name",
                "StageVP",
                "--domain",
                "stagevp.example",
                "--text",
                f"Sec 122 Row R sits ~9m up over heads. Compare rows in 3D: https://stagevp.example/arena?utm_source={ch}",
            )
            self.assertEqual(code, 0, res)
            self.assertEqual(res["warnings"], [])

            # Pure praise_or_story still blocks unsolicited URLs
            code, blocked = run_cli(
                "check-reply",
                "--channel",
                ch,
                "--surface",
                "comments",
                "--category",
                "praise_or_story",
                "--domain",
                "stagevp.example",
                "--text",
                f"Appreciate it! Try https://stagevp.example/?utm_source={ch}",
            )
            self.assertEqual(code, 1, blocked)

        # High-intent reply missing brand/URL/profile cue emits conversion-cue warning
        code, warn_res = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--category",
            "specific_request",
            "--brand-name",
            "StageVP",
            "--domain",
            "stagevp.example",
            "--text",
            "PA14 Row 6 sits ~7m off the NW runway tip, super close though flat floor can get blocked by tall heads.",
        )
        self.assertEqual(code, 0, warn_res)
        self.assertIn("high_intent_reply_missing_website_or_profile_cue", warn_res["warnings"])

        # Profile pointer on TikTok clears high-intent warning cleanly even when bio_link_active is false
        code, prof_ok = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--category",
            "specific_request",
            "--brand-name",
            "StageVP",
            "--domain",
            "stagevp.example",
            "--text",
            "PA14 Row 6 sits ~7m off the NW runway tip! You can check that exact 3D angle free on my profile.",
        )
        self.assertEqual(code, 0, prof_ok)
        self.assertEqual(prof_ok["warnings"], [])

        # TikTok Studio comments enforce hard 150-char maxlength, while DMs still allow up to 300 chars
        code, tt_151 = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--text",
            "a" * 151,
        )
        self.assertEqual(code, 1, tt_151)
        self.assertTrue(any(e.startswith("tiktok_comment_reply_exceeds_150_char_studio_limit") for e in tt_151["errors"]))

        code, tt_150 = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--surface",
            "comments",
            "--text",
            "a" * 150,
        )
        self.assertEqual(code, 0, tt_150)

        code, tt_dm_200 = run_cli(
            "check-reply",
            "--channel",
            "tiktok",
            "--surface",
            "dm",
            "--text",
            "a" * 200,
        )
        self.assertEqual(code, 0, tt_dm_200)


if __name__ == "__main__":
    unittest.main()
