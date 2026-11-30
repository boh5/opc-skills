"""Deterministic tests for the social-promoter ledger, URL verifier, kit linter, media prober, and renderer."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import zlib


REPO_ROOT = Path(__file__).resolve().parents[1]
HELPER = REPO_ROOT / "skills" / "social-promoter" / "scripts" / "promo_kit.py"


def run_helper(*args, workspace=None, profile="default", ws_after=False, expect_ok=True):
    cmd = [sys.executable, str(HELPER)]
    if workspace is not None and not ws_after:
        cmd.extend(["--workspace", str(workspace), "--profile", profile])
    cmd.extend(args)
    if workspace is not None and ws_after:
        cmd.extend(["--workspace", str(workspace), "--profile", profile])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"Expected exit 0 for {args}, got {proc.returncode}\nstdout={proc.stdout}\nstderr={proc.stderr}"
        )
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(f"Expected non-zero exit for {args}, got stdout={proc.stdout}")
    raw = proc.stdout.strip() or proc.stderr.strip()
    return json.loads(raw) if raw.startswith("{") else raw


def make_tiny_png(path: Path, width: int = 32, height: int = 24) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x10\x20\x30" * width for _ in range(height))
    idat = zlib.compress(raw)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(png)


class _TestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Live Craft Tool</title></head><body>Live tool page</body></html>")
        elif self.path == "/soft404":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>404 Page Not Found</title></head><body>Oops</body></html>")
        elif self.path == "/gated":
            self.send_response(302)
            self.send_header("Location", "/login")
            self.end_headers()
        elif self.path == "/login":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Account</title></head><body>Please enter password</body></html>")
        elif self.path == "/empty":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found")

    def log_message(self, format, *args):
        return


def valid_kit(base_url: str = "https://tool-demo.test") -> dict:
    return {
        "synthetic": True,
        "project": "tool-demo",
        "title": "Demo Tool Feature Comparison",
        "topic_key": "demo-feature-compare",
        "content_language": "en",
        "review_language": "zh-CN",
        "status": "ready-for-review",
        "rationale": "Upcoming seasonal weekend demand with fresh printable chart output.",
        "verified_urls": {
            f"{base_url}/feature": 200,
            f"{base_url}/compare": 200,
        },
        "media": {
            "tier": "video_9x16",
            "duration_sec": 22,
            "files": ["assets/demo-9x16.mp4"],
            "qa_passed": True,
        },
        "platforms": {
            "youtube": {
                "format": "shorts",
                "title": "Compare Output A vs B Before Starting (Free Tool)",
                "description": (
                    f"Try the free browser tool (no login): {base_url}/feature\n"
                    f"Side-by-side comparison: {base_url}/compare\n\n"
                    "Compare two layouts before printing so you know exact dimensions.\n\n"
                    "0:00 Input Setup\n"
                    "0:06 Side-by-Side Comparison\n"
                    "0:14 Printable Export\n\n"
                    "#CraftTools #DIYPatterns #FreeTool"
                ),
                "pinned_comment": f"Open the direct comparison page here (no login): {base_url}/compare",
                "review_translation": {
                    "title": "开始前对比方案 A 与 B（免费工具）",
                    "description": (
                        f"免费在线工具（无需登录）：{base_url}/feature\n"
                        f"并排对比：{base_url}/compare\n\n"
                        "打印前对比两种排版，提前确认实际尺寸。\n\n"
                        "0:00 输入设置\n"
                        "0:06 并排对比\n"
                        "0:14 打印导出\n\n"
                        "#CraftTools #DIYPatterns #FreeTool"
                    ),
                    "pinned_comment": f"点这里直接打开并排对比页（无需登录）：{base_url}/compare",
                },
            },
            "x": {
                "link_in_reply": True,
                "main_post": (
                    "Trying to decide between a 29x29 single-board layout and a 58x58 multi-board grid?\n\n"
                    "Here is a 22s side-by-side preview showing bead count and actual print size before you start.\n\n"
                    "Free no-login link in the reply."
                ),
                "self_reply": f"Free browser tool (no login): {base_url}/feature\nCompare two sizes: {base_url}/compare",
                "review_translation": {
                    "main_post": (
                        "纠结选 29x29 单板还是 58x58 拼接大图？\n\n"
                        "这条 22 秒对比演示直接展示拼豆数量和实际打印尺寸。\n\n"
                        "免费免登录链接放在回复里。"
                    ),
                    "self_reply": f"免费网页工具（无需登录）：{base_url}/feature\n双尺寸对比：{base_url}/compare",
                },
            },
            "threads": {
                "post": f"Testing two grid sizes before printing? Preview bead counts and 1:1 print pages for free (no login): {base_url}/feature",
                "review_translation": {
                    "post": f"打印前想对比两种尺寸？免费免登录预览用豆数和 1:1 打印页：{base_url}/feature",
                },
            },
        },
        "reddit_handoff": {
            "angle": "Share standalone printable comparison chart in hobby sub",
            "url": f"{base_url}/feature",
            "communities": ["r/CraftTemplates", "hobbyist subs"],
            "notes": "Execute via $reddit-promoter for subreddit rules and pacing checks.",
        },
    }


class SocialPromoterHelperTest(unittest.TestCase):
    def test_schema_subcommand(self):
        schema = run_helper("schema")
        self.assertIn("verified_urls", schema)
        self.assertIn("platforms", schema)
        self.assertIn("media", schema)

    def test_ledger_lifecycle_cooldown_record_kit_and_arg_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            # Test --workspace AFTER subcommand as well as before
            init_res = run_helper("init", "--project", "MeltDots", "--origin", "https://MeltDots.com/", workspace=ws, ws_after=True)
            self.assertTrue(init_res["initialized"])
            self.assertEqual(init_res["project"], "meltdots")
            self.assertEqual(init_res["origin"], "https://meltdots.com")
            self.assertTrue((ws / ".social-promo" / "default" / "state.sqlite").is_file())

            # Rebinding to a different project/origin must fail
            err = run_helper("init", "--project", "other-app", "--origin", "https://other.test", workspace=ws, expect_ok=False)
            self.assertIn("already belongs", err["error"])

            # Batch record-kit works and maps youtube/x/threads automatically
            kit_file = ws / "kit.json"
            kit = valid_kit(base_url="https://meltdots.com")
            kit["synthetic"] = False
            kit_file.write_text(json.dumps(kit), encoding="utf-8")
            rec_kit = run_helper("record-kit", "--file", str(kit_file), "--date", "2026-11-30", workspace=ws, ws_after=True)
            self.assertEqual(rec_kit["recorded_count"], 3)
            recorded_plats = {item["platform"] for item in rec_kit["items"]}
            self.assertEqual(recorded_plats, {"youtube-shorts", "x", "threads"})

            # Cooldown blocks both same topic_key and same normalized URL (ignoring trailing slash)
            chk_dup = run_helper(
                "check-candidate",
                "--topic-key", "different-angle",
                "--url", "https://MELTDOTS.COM/feature/",
                "--cooldown-days", "14",
                workspace=ws,
                ws_after=True,
            )
            self.assertFalse(chk_dup["eligible"])
            self.assertEqual(len(chk_dup["matching_items"]), 3)

            # Cannot jump straight to published without send-pending
            bad_new = run_helper(
                "record-item",
                "--item-key", "2026-11-30-capybara-x",
                "--topic-key", "capybara-beads",
                "--platform", "x",
                "--canonical-url", "https://meltdots.com/patterns/capybara",
                "--status", "published",
                workspace=ws,
                expect_ok=False,
            )
            self.assertIn("send-pending", bad_new["error"])

            # Pause blocks send-pending and rejects invalid date format
            bad_date = run_helper("pause", "--reason", "rate limit", "--until", "20261201", workspace=ws, expect_ok=False)
            self.assertIn("strict YYYY-MM-DD", bad_date["error"])

            paused = run_helper("pause", "--reason", "X rate limit", "--until", "2099-12-31", workspace=ws)
            self.assertTrue(paused["pause"]["active"])

            blocked_send = run_helper(
                "record-item",
                "--item-key", "2026-11-30-demo-feature-compare-x",
                "--topic-key", "demo-feature-compare",
                "--platform", "x",
                "--canonical-url", "https://meltdots.com/feature",
                "--status", "send-pending",
                workspace=ws,
                expect_ok=False,
            )
            self.assertIn("paused", blocked_send["error"])

            # Unpause and advance cleanly through send-pending -> published
            run_helper("unpause", workspace=ws, ws_after=True)
            run_helper(
                "record-item",
                "--item-key", "2026-11-30-demo-feature-compare-x",
                "--topic-key", "demo-feature-compare",
                "--platform", "x",
                "--canonical-url", "https://meltdots.com/feature",
                "--status", "send-pending",
                workspace=ws,
            )
            no_proof = run_helper(
                "record-item",
                "--item-key", "2026-11-30-demo-feature-compare-x",
                "--topic-key", "demo-feature-compare",
                "--platform", "x",
                "--canonical-url", "https://meltdots.com/feature",
                "--status", "published",
                workspace=ws,
                expect_ok=False,
            )
            self.assertIn("--post-url", no_proof["error"])

            pub = run_helper(
                "record-item",
                "--item-key", "2026-11-30-demo-feature-compare-x",
                "--topic-key", "demo-feature-compare",
                "--platform", "x",
                "--canonical-url", "https://meltdots.com/feature",
                "--status", "published",
                "--post-url", "https://x.com/demo/status/123456",
                "--verified-logged-out", "0",
                workspace=ws,
            )
            self.assertEqual(pub["item"]["status"], "published")
            self.assertIsNotNone(pub["item"]["published_at"])

            st = run_helper("status", workspace=ws, ws_after=True)
            self.assertEqual(st["counts_by_status"]["published"], 1)
            self.assertEqual(st["counts_by_status"]["ready-for-review"], 2)

    def test_verify_urls_live_local_server_and_soft_errors(self):
        server = HTTPServer(("127.0.0.1", 0), _TestHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            ok_res = run_helper("verify-urls", f"http://127.0.0.1:{port}/ok")
            self.assertTrue(ok_res["ok"])
            self.assertEqual(ok_res["results"][0]["status"], 200)
            self.assertEqual(ok_res["results"][0]["title"], "Live Craft Tool")

            bad_res = run_helper(
                "verify-urls",
                f"http://127.0.0.1:{port}/ok",
                f"http://127.0.0.1:{port}/missing",
                f"http://127.0.0.1:{port}/empty",
                f"http://127.0.0.1:{port}/soft404",
                f"http://127.0.0.1:{port}/gated",
                expect_ok=False,
            )
            self.assertFalse(bad_res["ok"])
            self.assertEqual(bad_res["results"][1]["status"], 404)
            self.assertFalse(bad_res["results"][2]["ok"])
            self.assertFalse(bad_res["results"][3]["ok"])
            self.assertIn("soft-404", bad_res["results"][3]["soft_error"])
            self.assertFalse(bad_res["results"][4]["ok"])
            self.assertIn("Redirected to login/error path", bad_res["results"][4]["soft_error"])
        finally:
            server.shutdown()
            server.server_close()

    def test_lint_kit_rules_and_renderer_polish(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit_dir = Path(tmp)
            kit_file = kit_dir / "kit.json"
            kit = valid_kit()
            # Omit threads and include tiktok to test sequential heading numbers (1, 2, 3)
            del kit["platforms"]["threads"]
            kit["platforms"]["tiktok"] = {
                "caption": "Compare two grid layouts before printing.\n\nTry free at tool-demo.test #CraftTools",
                "review_translation": {"caption": "打印前对比两种网格排版。\n\n在 tool-demo.test 免费试用 #CraftTools"},
            }
            kit_file.write_text(json.dumps(kit, indent=2), encoding="utf-8")

            res = run_helper("lint-kit", "--file", str(kit_file))
            self.assertTrue(res["ok"])
            self.assertEqual(res["errors"], [])

            readme_file = kit_dir / "README.md"
            ren = run_helper("render-kit", "--file", str(kit_file), "--out", str(readme_file))
            self.assertTrue(ren["ok"])
            md = readme_file.read_text(encoding="utf-8")
            self.assertIn("## 1. YouTube Shorts", md)
            self.assertIn("## 2. X (Twitter)", md)
            self.assertIn("## 3. TikTok", md)
            self.assertNotIn("## 4. TikTok", md)
            self.assertIn("Suggested Communities", md)

            # Test non-Chinese review_language uses English translation headings + plan_only duration label
            ja_kit = valid_kit()
            ja_kit["content_language"] = "ja"
            ja_kit["review_language"] = "en"
            ja_kit["media"] = {"tier": "plan_only", "duration_sec": 24, "files": [], "qa_passed": False, "notes": "Pending capture"}
            ja_kit["shotlist"] = [{"time": "0:00-0:04", "visual": "Opening shot"}]
            ja_file = kit_dir / "ja-kit.json"
            ja_file.write_text(json.dumps(ja_kit, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(run_helper("lint-kit", "--file", str(ja_file))["ok"])
            ja_md_file = kit_dir / "JA_README.md"
            run_helper("render-kit", "--file", str(ja_file), "--out", str(ja_md_file))
            ja_md = ja_md_file.read_text(encoding="utf-8")
            self.assertIn("Planned Duration**: 24s (not yet rendered)", ja_md)
            self.assertIn("Media Notes**: Pending capture", ja_md)
            self.assertIn("Verbatim Description Translation", ja_md)
            self.assertNotIn("简介逐字翻译", ja_md)

            # Test violations: Shorts clickable-link claim, plan_only with qa_passed=true & missing shotlist,
            # unverified reddit_handoff URL & translation URL, bare domain in X, title > 70 warning
            bad = valid_kit()
            bad["media"] = {"tier": "plan_only", "duration_sec": 21, "files": ["ghost.mp4"], "qa_passed": True}
            bad["platforms"]["x"]["main_post"] = "Game-changing tool! Check tool-demo.com right now #a #b #c #d"
            bad["platforms"]["youtube"]["title"] = "A" * 74
            bad["platforms"]["youtube"]["description"] = (
                "No link on line one!\n"
                "Tap the link in the Shorts description!\n"
                "0:02 Bad start\n"
                "0:25 Past video end\n"
                "https://tool-demo.test/feature"
            )
            bad["platforms"]["youtube"]["review_translation"]["description"] = "Bad URL https://tool-demo.test/hallucinated"
            bad["platforms"]["x"]["review_translation"]["main_post"] = ""
            bad["reddit_handoff"]["url"] = "https://tool-demo.test/unverified-reddit"
            bad_file = kit_dir / "bad-kit.json"
            bad_file.write_text(json.dumps(bad, indent=2), encoding="utf-8")

            bad_res = run_helper("lint-kit", "--file", str(bad_file), expect_ok=False)
            self.assertFalse(bad_res["ok"])
            joined = "\n".join(bad_res["errors"])
            self.assertIn("external link or bare domain while link_in_reply is true", joined)
            self.assertIn("Line 1 must contain a verified canonical URL", joined)
            self.assertIn("non-clickable on mobile", joined)
            self.assertIn("chapters must start at 0:00", joined)
            self.assertIn("video duration", joined)
            self.assertIn("game-changing", joined)
            self.assertIn("too many hashtags", joined)
            self.assertIn("review_translation.main_post", joined)
            self.assertIn("youtube.review_translation.description", joined)
            self.assertIn("reddit_handoff.url", joined)
            self.assertIn("media.qa_passed must be false", joined)
            self.assertIn("media.files must be empty", joined)
            self.assertIn("'shotlist' is missing or empty", joined)
            self.assertTrue(any("recommend <= 70" in w for w in bad_res["warnings"]))

    def test_x_cjk_weighted_length_and_sh_filename_allowance(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit_file = Path(tmp) / "cjk-kit.json"
            kit = valid_kit()
            kit["content_language"] = "ja"
            kit["platforms"]["x"]["main_post"] = "あ" * 141
            kit_file.write_text(json.dumps(kit, ensure_ascii=False), encoding="utf-8")
            res = run_helper("lint-kit", "--file", str(kit_file), expect_ok=False)
            self.assertEqual(res["metrics"]["x_main_weighted_len"], 282)
            self.assertTrue(any("exceeds 280 weighted chars" in e for e in res["errors"]))

            # Shell script filename like deploy.sh should NOT false-positive as a bare web link
            sh_kit = valid_kit()
            sh_kit["platforms"]["x"]["main_post"] = "Replaced our messy deploy.sh script with a single browser export flow. Free tool link in reply."
            # CJK full-width punctuation immediately after URLs in Chinese translation must parse cleanly
            sh_kit["platforms"]["youtube"]["review_translation"]["pinned_comment"] = (
                "电脑端直达（https://tool-demo.test/compare）。手机端看简介"
            )
            sh_file = Path(tmp) / "sh-kit.json"
            sh_file.write_text(json.dumps(sh_kit, ensure_ascii=False), encoding="utf-8")
            sh_res = run_helper("lint-kit", "--file", str(sh_file))
            self.assertTrue(sh_res["ok"])

    def test_probe_media_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "sample.png"
            make_tiny_png(img, width=1080, height=1920)
            res = run_helper("probe-media", "--file", str(img))
            self.assertTrue(res["ok"])
            self.assertEqual(res["kind"], "image")
            self.assertEqual(res["width"], 1080)
            self.assertEqual(res["height"], 1920)


if __name__ == "__main__":
    unittest.main()
