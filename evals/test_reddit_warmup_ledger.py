"""Deterministic tests for the reddit-warmup local SQLite ledger helper."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
LEDGER = REPO_ROOT / "skills" / "reddit-warmup" / "scripts" / "ledger.py"


def run_ledger(workspace, *args, profile="default", expect_ok=True):
    cmd = [
        sys.executable,
        str(LEDGER),
        "--workspace",
        str(workspace),
        "--profile",
        profile,
        *args,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if expect_ok and proc.returncode != 0:
        raise AssertionError(f"Expected success for {args}, got {proc.returncode}: {proc.stderr}")
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(f"Expected failure for {args}, got stdout: {proc.stdout}")
    return json.loads(proc.stdout) if proc.returncode == 0 else proc.stderr


class RedditWarmupLedgerTest(unittest.TestCase):
    def test_init_snapshot_subreddits_and_action_lifecycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            init_res = run_ledger(ws, "init", "--account", "/u/Demo_Maker/")
            self.assertEqual(init_res["account"], "demo_maker")
            self.assertTrue((ws / ".reddit-warmup" / "default" / "state.sqlite").is_file())

            # Reject binding another account to the same profile
            err = run_ledger(ws, "init", "--account", "other_user", expect_ok=False)
            self.assertIn("already belongs", err)

            # Negative comment karma is valid on Reddit and maps to warmup-only
            neg_snap = run_ledger(ws, "snapshot", "--comment-karma", "-5", "--link-karma", "10")
            self.assertEqual(neg_snap["comment_karma"], -5)
            self.assertEqual(neg_snap["karma_tier"]["tier"], "warmup-only (<50)")

            snap = run_ledger(
                ws,
                "snapshot",
                "--comment-karma",
                "4",
                "--link-karma",
                "48",
                "--cqs",
                "low",
            )
            self.assertEqual(snap["total_karma"], 52)
            self.assertEqual(snap["karma_tier"]["tier"], "warmup-only (<50)")
            self.assertFalse(snap["karma_tier"]["links_allowed"])

            # Strict YYYY-MM-DD validation rejects compact/week ISO dates
            err_date = run_ledger(
                ws, "sub-set", "QuickTech", "--status", "cooldown", "--until", "20260101", expect_ok=False
            )
            self.assertIn("strict YYYY-MM-DD", err_date)

            # Trailing slash normalization + clearing notes with empty string
            sub_res = run_ledger(ws, "sub-set", "r/ExampleDev/", "--status", "eligible", "--joined", "1", "--notes", "ok")
            self.assertEqual(sub_res["subreddit"], "exampledev")
            cleared = run_ledger(ws, "sub-set", "ExampleDev", "--status", "eligible", "--notes", "")
            self.assertIsNone(cleared["notes"])
            self.assertTrue(cleared["joined"])

            run_ledger(ws, "sub-set", "StrictHobby", "--status", "banned", "--notes", "perm ban")
            run_ledger(ws, "sub-set", "QuickTech", "--status", "cooldown", "--until", "2099-12-31")
            run_ledger(ws, "sub-set", "OldCooldown", "--status", "cooldown", "--until", "2020-01-01")

            self.assertFalse(run_ledger(ws, "check-target", "t3_ban1", "--subreddit", "StrictHobby")["eligible"])
            self.assertFalse(run_ledger(ws, "check-target", "t3_cool1", "--subreddit", "QuickTech")["eligible"])
            chk_exp = run_ledger(ws, "check-target", "t3_exp1", "--subreddit", "OldCooldown")
            self.assertTrue(chk_exp["eligible"])
            self.assertTrue(chk_exp["subreddit_status"]["cooldown_expired"])

            # Promotional send-pending blocked when comment_karma < 50
            err_promo = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_promo_blocked",
                "--thread-id",
                "t3_prm1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "send-pending",
                "--promotional",
                "1",
                expect_ok=False,
            )
            self.assertIn("warmup-only", err_promo)

            # Cannot mark posted without send-pending reservation
            err = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_bad",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "posted",
                "--evidence",
                "https://reddit.com/r/ExampleDev/comments/dev1/c1",
                expect_ok=False,
            )
            self.assertIn("initial action status", err)

            # Full valid lifecycle: drafted -> send-pending -> posted -> verified-alive -> late removed
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "T3_DEV1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "drafted",
            )
            # Banned-sub / target-mismatch bypass blocked on update
            err_mismatch = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "early-rising",
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("cannot change target metadata", err_mismatch)

            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "send-pending",
            )

            # Duplicate thread bypass via drafted -> send-pending is blocked
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1_dup",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "early-rising",
                "--status",
                "drafted",
            )
            err_dup = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1_dup",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "early-rising",
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("already has action", err_dup)

            # Same-subreddit daily cap enforced in BOTH check-target and record-action
            self.assertFalse(run_ledger(ws, "check-target", "t3_dev9", "--subreddit", "ExampleDev")["eligible"])
            err_cap = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_same_sub",
                "--thread-id",
                "t3_dev9",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("daily subreddit cap", err_cap)

            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "posted",
                "--comment-id",
                "t1_ok1",
                "--url",
                "https://www.reddit.com/r/ExampleDev/comments/dev1/x/ok1/",
                "--evidence",
                "visible comment t1_ok1",
            )

            # Downgrading posted -> drafted or skipped is blocked
            err_down = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "drafted",
                expect_ok=False,
            )
            self.assertIn("invalid status transition", err_down)

            st = run_ledger(ws, "status")
            self.assertEqual(st["posted_today"], 1)
            self.assertEqual(st["recent_promo_share"], 0.0)
            self.assertEqual(st["recent_non_promo_share"], 1.0)
            self.assertEqual(len(st["needs_survival_audit"]), 1)

            # Verify alive, then allow late moderator removal -> terminal
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "verified-alive",
                "--evidence",
                "5m audit body intact",
            )
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "removed",
                "--evidence",
                "later removed by moderator",
            )
            # Removed is strictly terminal
            err_term = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_1",
                "--thread-id",
                "t3_dev1",
                "--subreddit",
                "ExampleDev",
                "--mode",
                "early-rising",
                "--status",
                "verified-alive",
                "--evidence",
                "retry",
                expect_ok=False,
            )
            self.assertIn("invalid status transition", err_term)

            # Incident surfaces in status
            st2 = run_ledger(ws, "status")
            self.assertEqual(len(st2["recent_incidents"]), 1)
            self.assertEqual(st2["recent_incidents"][0]["status"], "removed")

    def test_cross_day_audit_does_not_inflate_today_and_circuit_breaker_blocks_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run_ledger(ws, "init", "--account", "demo_maker")
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_yest",
                "--thread-id",
                "t3_yest1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "niche-help",
                "--status",
                "send-pending",
            )
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_yest",
                "--thread-id",
                "t3_yest1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "niche-help",
                "--status",
                "posted",
                "--comment-id",
                "t1_y1",
                "--evidence",
                "posted yesterday",
            )
            # Backdate posted_at and created_at to yesterday
            db = ws / ".reddit-warmup" / "default" / "state.sqlite"
            with sqlite3.connect(db) as conn:
                conn.execute(
                    "UPDATE actions SET posted_at = '2020-01-01T10:00:00Z', created_at = '2020-01-01T09:55:00Z' "
                    "WHERE action_key = 'act_yest'"
                )
            # Auditing yesterday's comment today must NOT count as posted_today or block CraftBench today
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_yest",
                "--thread-id",
                "t3_yest1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "niche-help",
                "--status",
                "verified-alive",
                "--evidence",
                "still alive next day",
            )
            st = run_ledger(ws, "status")
            self.assertEqual(st["posted_today"], 0)
            self.assertTrue(run_ledger(ws, "check-target", "t3_new1", "--subreddit", "CraftBench")["eligible"])

            # Circuit breaker pause blocks check-target and send-pending until resumed
            p = run_ledger(ws, "pause", "--reason", "site-wide removal on t1_xyz")
            self.assertTrue(p["active"])
            self.assertFalse(run_ledger(ws, "check-target", "t3_new1", "--subreddit", "CraftBench")["eligible"])
            err_brk = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_blocked",
                "--thread-id",
                "t3_new1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "niche-help",
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("circuit breaker active", err_brk)

            resumed = run_ledger(ws, "resume", "--reason", "reviewed ratio and cleared")
            self.assertFalse(resumed["active"])
            self.assertTrue(run_ledger(ws, "check-target", "t3_new1", "--subreddit", "CraftBench")["eligible"])

            # Resolve send-pending clears posted_at and skipped threads stay non-eligible
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_ambig",
                "--thread-id",
                "t3_amb1",
                "--subreddit",
                "CraftBench",
                "--mode",
                "top-comment",
                "--parent-id",
                "t1_top1",
                "--status",
                "send-pending",
            )
            resolved = run_ledger(
                ws,
                "resolve",
                "--action-key",
                "act_ambig",
                "--status",
                "skipped",
                "--evidence",
                "checked profile, comment not created",
            )
            self.assertEqual(resolved["status"], "skipped")
            self.assertIsNone(resolved["posted_at"])
            chk_skip = run_ledger(ws, "check-target", "t3_amb1", "--subreddit", "CraftBench")
            self.assertFalse(chk_skip["eligible"])
            self.assertTrue(chk_skip["previously_skipped"])

    def test_rejects_symlink_state_directory_and_missing_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            target = ws / "outside"
            target.mkdir()
            os.symlink(target, ws / ".reddit-warmup")
            err = run_ledger(ws, "init", "--account", "demo_maker", expect_ok=False)
            self.assertIn("symbolic links", err)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run_ledger(ws, "init", "--account", "demo_maker")
            db = ws / ".reddit-warmup" / "default" / "state.sqlite"
            with sqlite3.connect(db) as conn:
                conn.execute("DELETE FROM profile")
            err = run_ledger(ws, "status", expect_ok=False)
            self.assertIn("profile missing", err)


class RedditWarmupDraftLinterTest(unittest.TestCase):
    def run_lint(self, text, *extra_args):
        cmd = [sys.executable, str(LEDGER), "check-draft", "--text", text, *extra_args]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        return proc.returncode, json.loads(proc.stdout)

    def test_blocks_ai_tells_and_accepts_natural_human_reply(self):
        # Em-dash + antithesis must fail
        rc, res = self.run_lint("It wasn't for the size — they threw it in as a proof test.")
        self.assertEqual(rc, 1)
        self.assertFalse(res["ok"])
        self.assertTrue(any("em-dash" in e for e in res["errors"]))
        self.assertTrue(any("antithesis" in e for e in res["errors"]))

        # Pricing phrase + URL + emoji must fail by default
        rc2, res2 = self.run_lint("Check https://example.test and upgrade to the $5/mo paid plan 🔥")
        self.assertEqual(rc2, 1)
        self.assertTrue(any("URL" in e for e in res2["errors"]))
        self.assertTrue(any("pricing" in e for e in res2["errors"]))
        self.assertTrue(any("emoji" in e for e in res2["errors"]))

        # Pedantic opener yields warning; clean conversational comment passes with 0 errors
        rc3, res3 = self.run_lint(
            "Yeah 275F is a bit cool for those beads, so bumping closer to 300F helps a lot. "
            "Just set a couple heavy books on top while it cools so it stays flat."
        )
        self.assertEqual(rc3, 0)
        self.assertTrue(res3["ok"])
        self.assertEqual(res3["errors"], [])

    def test_deleted_cleanup_transition_from_verified_alive(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run_ledger(ws, "init", "--account", "demo_maker")
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_clean",
                "--thread-id",
                "t3_til99",
                "--subreddit",
                "BigTrivia",
                "--mode",
                "top-comment",
                "--status",
                "send-pending",
            )
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_clean",
                "--thread-id",
                "t3_til99",
                "--subreddit",
                "BigTrivia",
                "--mode",
                "top-comment",
                "--status",
                "posted",
                "--comment-id",
                "t1_neg42",
                "--evidence",
                "created t1_neg42",
            )
            run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_clean",
                "--thread-id",
                "t3_til99",
                "--subreddit",
                "BigTrivia",
                "--mode",
                "top-comment",
                "--status",
                "verified-alive",
                "--evidence",
                "5m alive",
            )
            cleaned = run_ledger(
                ws,
                "record-action",
                "--action-key",
                "act_clean",
                "--thread-id",
                "t3_til99",
                "--subreddit",
                "BigTrivia",
                "--mode",
                "top-comment",
                "--status",
                "deleted-cleanup",
                "--evidence",
                "deleted after score dropped to -1",
            )
            self.assertEqual(cleaned["status"], "deleted-cleanup")
            st = run_ledger(ws, "status")
            self.assertEqual(st["recent_incidents"][0]["status"], "deleted-cleanup")


if __name__ == "__main__":
    unittest.main()
