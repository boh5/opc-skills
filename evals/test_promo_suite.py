"""Deterministic tests for promo-studio, youtube-promoter, x-promoter, tiktok-promoter, pinterest-promoter, instagram-promoter, threads-promoter, and xiaohongshu-promoter helpers."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import zlib


REPO_ROOT = Path(__file__).resolve().parents[1]
PROMO_HUB = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "promo_hub.py"
BUILD_TIMELINE = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "build_video_timeline.py"
MIX_AUDIO = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "mix_audio.py"
COMPOSE_SHORT = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "compose_short.py"
RENDER_KINETIC = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "render_kinetic_video.mjs"
GEN_LOCAL_TTS = REPO_ROOT / "skills" / "promo-studio" / "scripts" / "generate_local_tts.py"
CHECK_YT = REPO_ROOT / "skills" / "youtube-promoter" / "scripts" / "check_youtube.py"
CHECK_X = REPO_ROOT / "skills" / "x-promoter" / "scripts" / "check_x.py"
CHECK_TT = REPO_ROOT / "skills" / "tiktok-promoter" / "scripts" / "check_tiktok.py"
CHECK_PIN = REPO_ROOT / "skills" / "pinterest-promoter" / "scripts" / "check_pinterest.py"
CHECK_IG = REPO_ROOT / "skills" / "instagram-promoter" / "scripts" / "check_instagram.py"
CHECK_THREADS = REPO_ROOT / "skills" / "threads-promoter" / "scripts" / "check_threads.py"
CHECK_XHS = REPO_ROOT / "skills" / "xiaohongshu-promoter" / "scripts" / "check_xiaohongshu.py"


def run_py(script: Path, *args, expect_ok: bool = True):
    proc = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"Expected exit 0 for {script.name} {args}, got {proc.returncode}\nstdout={proc.stdout}\nstderr={proc.stderr}"
        )
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(f"Expected non-zero exit for {script.name} {args}, got stdout={proc.stdout}")
    raw = proc.stdout.strip() or proc.stderr.strip()
    return json.loads(raw) if raw.startswith("{") else raw


def make_tiny_png(path: Path, width: int = 1000, height: int = 1500) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x10\x20\x30" * width for _ in range(height))
    idat = zlib.compress(raw)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Live Craft Page</title></head><body>OK</body></html>")
        elif self.path == "/soft404":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>404 Page Not Found</title></head><body>Missing</body></html>")
        elif self.path == "/gated":
            self.send_response(302)
            self.send_header("Location", "/login")
            self.end_headers()
        elif self.path == "/login":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Account</title></head><body>Login</body></html>")
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found")

    def log_message(self, format, *args):
        return


class PromoStudioHubTest(unittest.TestCase):
    def test_shared_and_local_channel_locks_and_dispatch_enforcement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws_a = root / "project-a"
            ws_b = root / "project-b"
            locks = root / "shared-channels.json"

            # Init two separate projects sharing one account-level channel lock file
            res_a = run_py(PROMO_HUB, "init", "--workspace", str(ws_a), "--project", "MeltDots", "--origin", "https://meltdots.com/", "--channel-locks", str(locks))
            res_b = run_py(PROMO_HUB, "init", "--workspace", str(ws_b), "--project", "SeatVP", "--origin", "https://seatvp.com/", "--channel-locks", str(locks))
            self.assertTrue(res_a["initialized"] and res_b["initialized"])

            # Pause reddit globally via shared lock (simulating shadowban on shared Reddit account)
            run_py(PROMO_HUB, "channel-set", "reddit", "--state", "paused", "--scope", "shared", "--reason", "Shadowban appeal pending", "--channel-locks", str(locks))

            # Disable tiktok only locally for project-a
            run_py(PROMO_HUB, "channel-set", "tiktok", "--state", "disabled", "--scope", "local", "--reason", "Not using TikTok yet", "--workspace", str(ws_a), "--channel-locks", str(locks))

            # Check resolved channels for Project A vs Project B
            ch_a = run_py(PROMO_HUB, "channels", "--workspace", str(ws_a), "--channel-locks", str(locks))
            ch_b = run_py(PROMO_HUB, "channels", "--workspace", str(ws_b), "--channel-locks", str(locks))
            self.assertFalse(ch_a["channels"]["reddit"]["allowed"])
            self.assertEqual(ch_a["channels"]["reddit"]["source"], "shared")
            self.assertFalse(ch_a["channels"]["tiktok"]["allowed"])
            self.assertEqual(ch_a["channels"]["tiktok"]["source"], "local")
            self.assertTrue(ch_a["channels"]["x"]["allowed"])

            # Project B automatically inherits shared reddit pause, while tiktok stays enabled!
            self.assertFalse(ch_b["channels"]["reddit"]["allowed"])
            self.assertTrue(ch_b["channels"]["tiktok"]["allowed"])
            self.assertTrue(ch_b["channels"]["youtube"]["allowed"])

            # Attempting drafted OR send-pending on paused reddit in Project B MUST FAIL, while skipped (without --format/--canonical-url) succeeds
            blocked_draft = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-reddit-draft",
                "--topic-key", "bts-sg",
                "--channel", "reddit",
                "--format", "play-a-reply",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "drafted",
                expect_ok=False,
            )
            self.assertIn("paused", blocked_draft["error"])

            skipped_row = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-reddit-skip",
                "--topic-key", "bts-sg",
                "--channel", "reddit",
                "--status", "skipped",
                "--notes", "Skipped due to shared shadowban pause",
            )
            self.assertEqual(skipped_row["dispatch"]["status"], "skipped")
            self.assertEqual(skipped_row["dispatch"]["format"], "skipped")

            # Dry-run drafted on healthy channel does NOT burn 14d cooldown
            run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "drafted",
            )
            chk_dry = run_py(PROMO_HUB, "check-candidate", "--workspace", str(ws_b), "--topic-key", "bts-sg", "--url", "https://seatvp.com/venues/sg")
            self.assertTrue(chk_dry["eligible"])

            # Healthy channel (x) blocks send-pending until bound via account-set, then advances drafted -> send-pending -> published
            unbound_x = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed account binding gate", unbound_x["error"])

            run_py(
                PROMO_HUB,
                "account-set", "x",
                "--workspace", str(ws_b),
                "--login-account", "@demo",
                "--target-handle", "@demo",
                "--channel-mode", "shared-account",
            )
            run_py(
                PROMO_HUB,
                "account-set", "youtube",
                "--workspace", str(ws_b),
                "--login-account", "owner@example.test",
                "--target-name", "SeatVP Demo",
                "--target-handle", "@seatvpdemo",
                "--target-id", "UCdemo123",
                "--channel-mode", "subchannel",
                "--allow-switch-subchannel", "true",
            )

            run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "send-pending",
            )
            pub = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "published",
                "--post-url", "https://x.com/demo/status/999",
                "--verified-logged-out", "0",
            )
            self.assertEqual(pub["dispatch"]["status"], "published")

            # verified-public MUST reject verified_logged_out=0 and succeed only with 1
            bad_vp = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "verified-public",
                "--verified-logged-out", "0",
                expect_ok=False,
            )
            self.assertIn("verified-logged-out 1", bad_vp["error"])

            ok_vp = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-bts-x",
                "--topic-key", "bts-sg",
                "--channel", "x",
                "--format", "visual-card",
                "--canonical-url", "https://seatvp.com/venues/sg",
                "--status", "verified-public",
                "--verified-logged-out", "1",
            )
            self.assertEqual(ok_vp["dispatch"]["status"], "verified-public")

            # Pausing channel mid-flight blocks advancing in-flight send-pending -> published; --scope both sets local+shared
            run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-yt-inflight",
                "--topic-key", "bts-sg-2",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://seatvp.com/venues/sg-2",
                "--status", "send-pending",
            )
            both_res = run_py(
                PROMO_HUB,
                "channel-set", "youtube",
                "--state", "paused",
                "--scope", "both",
                "--reason", "No YouTube channel created yet",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
            )
            self.assertFalse(both_res["effective"]["allowed"])
            blocked_pub = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws_b),
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-11-30-yt-inflight",
                "--topic-key", "bts-sg-2",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://seatvp.com/venues/sg-2",
                "--status", "published",
                "--post-url", "https://youtube.com/shorts/abc",
                expect_ok=False,
            )
            self.assertIn("paused", blocked_pub["error"])

            # Cooldown blocks repeating published topic/URL in Project B (including UTM-tagged variants)
            chk = run_py(PROMO_HUB, "check-candidate", "--workspace", str(ws_b), "--topic-key", "other", "--url", "https://SEATVP.COM/venues/sg/?utm_source=x")
            self.assertFalse(chk["eligible"])
            self.assertEqual(chk["normalized_url"], "https://seatvp.com/venues/sg")

            # tag-url produces clean utm_source=<channel>, preserves verified non-UTM params, and warns on Umami utm_medium traps
            t1 = run_py(PROMO_HUB, "tag-url", "--url", "https://seatvp.com/venues/sg", "--channel", "x")
            self.assertEqual(t1["tagged_url"], "https://seatvp.com/venues/sg?utm_source=x")
            t2 = run_py(PROMO_HUB, "tag-url", "--url", "https://seatvp.com/compare?a=A1&b=105&utm_source=old", "--channel", "reddit")
            self.assertEqual(t2["tagged_url"], "https://seatvp.com/compare?a=A1&b=105&utm_source=reddit")
            t3 = run_py(PROMO_HUB, "tag-url", "--url", "https://seatvp.com/venues/sg", "--channel", "x", "--medium", "organic_social")
            self.assertTrue(any("organicSearch" in w for w in t3["warnings"]))

    def test_pack_validation_probe_media_and_verify_urls(self):
        server = HTTPServer(("127.0.0.1", 0), _Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            ok_u = run_py(PROMO_HUB, "verify-urls", f"http://127.0.0.1:{port}/ok")
            self.assertTrue(ok_u["ok"])
            self.assertEqual(ok_u["results"][0]["title"], "Live Craft Page")

            bad_u = run_py(PROMO_HUB, "verify-urls", f"http://127.0.0.1:{port}/soft404", f"http://127.0.0.1:{port}/gated", expect_ok=False)
            self.assertFalse(bad_u["ok"])
            self.assertIn("soft-404", bad_u["results"][0]["soft_error"])
            self.assertIn("Redirected to login/error path", bad_u["results"][1]["soft_error"])
        finally:
            server.shutdown()
            server.server_close()

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            pin = d / "pin.png"
            make_tiny_png(pin, 1000, 1500)
            pr = run_py(PROMO_HUB, "probe-media", "--file", str(pin))
            self.assertTrue(pr["ok"])
            self.assertEqual(pr["aspect"], "2:3")

            pack = run_py(PROMO_HUB, "schema")
            pack["primary_url"] = "https://craft-demo.test/tool"
            pack["verified_urls"] = {"https://craft-demo.test/tool": 200}
            pack["media"]["assets"] = [{"id": "pin-1", "role": "pin_vertical", "tier": "pin_2x3", "path": str(pin), "qa_passed": True}]
            pf = d / "pack.json"
            pf.write_text(json.dumps(pack), encoding="utf-8")
            self.assertTrue(run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media")["ok"])

            # Pack with utm_source embedded in primary_url emits warning to keep pack.json canonical
            utm_pack = json.loads(json.dumps(pack))
            utm_pack["primary_url"] = "https://craft-demo.test/tool?utm_source=x"
            utm_pack["verified_urls"] = {"https://craft-demo.test/tool?utm_source=x": 200}
            pf.write_text(json.dumps(utm_pack), encoding="utf-8")
            utm_res = run_py(PROMO_HUB, "validate-pack", "--file", str(pf))
            self.assertTrue(utm_res["ok"])
            self.assertTrue(any("canonical/UTM-free" in w for w in utm_res["warnings"]))

            # Fail-closed honesty: plan_only cannot claim qa_passed=true or omit shotlist
            pack["media"] = {"assets": [{"id": "p1", "role": "shotlist_plan", "tier": "plan_only", "qa_passed": True}], "shotlist": []}
            pf.write_text(json.dumps(pack), encoding="utf-8")
            bad_p = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), expect_ok=False)
            self.assertIn("qa_passed must be false", "\n".join(bad_p["errors"]))
            self.assertIn("media.shotlist is required", "\n".join(bad_p["errors"]))

            # --strict-media fails when qa_passed_asset_count == 0, and send-pending --pack-dir enforces per-format fail-closed QA
            pack["media"] = {
                "assets": [
                    {"id": "v1", "role": "primary_video", "tier": "video_9x16", "path": str(pin), "qa_passed": False},
                    {"id": "pin-ok", "role": "pin_vertical", "tier": "pin_2x3", "path": str(pin), "qa_passed": True},
                ],
                "shotlist": [],
            }
            pf.write_text(json.dumps(pack), encoding="utf-8")
            ws = d / "ws"
            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "craft", "--origin", "https://craft-demo.test")
            run_py(
                PROMO_HUB,
                "account-set", "youtube",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                "--target-name", "Craft Demo",
                "--target-handle", "@craftdemo",
                "--target-id", "UCcraft999",
                "--channel-mode", "subchannel",
                "--allow-switch-subchannel", "true",
            )
            run_py(
                PROMO_HUB,
                "account-set", "pinterest",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                "--target-handle", "@craftowner",
                "--target-name", "Craft Patterns Board",
                "--channel-mode", "shared-account",
            )
            # Video channel blocked by fail-closed media gate; Pinterest still channel passes!
            blocked_vid = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "yt-fail-closed",
                "--topic-key", "t1",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://craft-demo.test/tool",
                "--status", "send-pending",
                "--pack-dir", str(d),
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", blocked_vid["error"])
            ok_pin = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "pin-ok-still",
                "--topic-key", "t1",
                "--channel", "pinterest",
                "--format", "standard-pin",
                "--canonical-url", "https://craft-demo.test/tool",
                "--status", "send-pending",
                "--pack-dir", str(d),
            )
            self.assertEqual(ok_pin["dispatch"]["status"], "send-pending")

            # Strict aspect-tier gate: youtube/video requires video_16x9 (cannot silently pass with only video_9x16)
            pack["media"] = {
                "assets": [
                    {"id": "v9", "role": "primary_video", "tier": "video_9x16", "path": str(pin), "has_audio": True, "qa_passed": True},
                ],
                "shotlist": [],
            }
            pf.write_text(json.dumps(pack), encoding="utf-8")
            blocked_16x9 = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "yt-16x9-missing",
                "--topic-key", "t-yt-16x9",
                "--channel", "youtube",
                "--format", "video",
                "--canonical-url", "https://craft-demo.test/tool-16x9",
                "--status", "send-pending",
                "--pack-dir", str(d),
                expect_ok=False,
            )
            self.assertIn("video_16x9", blocked_16x9["error"])

            pack["media"]["assets"].append(
                {"id": "v16", "role": "long_video", "tier": "video_16x9", "path": str(pin), "has_audio": True, "qa_passed": True}
            )
            pf.write_text(json.dumps(pack), encoding="utf-8")
            ok_16x9 = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "yt-16x9-ok",
                "--topic-key", "t-yt-16x9",
                "--channel", "youtube",
                "--format", "video",
                "--canonical-url", "https://craft-demo.test/tool-16x9",
                "--status", "send-pending",
                "--pack-dir", str(d),
            )
            self.assertEqual(ok_16x9["dispatch"]["status"], "send-pending")

            # Pack with 0 qa_passed assets fails --strict-media
            pack["media"]["assets"] = [{"id": "p1", "role": "shotlist_plan", "tier": "plan_only", "qa_passed": False}]
            pack["media"]["shotlist"] = [{"time": "0:00-0:03", "visual": "Demo", "overlay": "Demo"}]
            pf.write_text(json.dumps(pack), encoding="utf-8")
            strict_zero = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media", expect_ok=False)
            self.assertIn("qa_passed=true", "\n".join(strict_zero["errors"]))

    def test_account_binding_contract_and_fail_closed_send_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "project-yt"
            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "demo-app", "--origin", "https://demo-app.test")

            # Initially accounts.json does not exist and all channels are unbound
            acc0 = run_py(PROMO_HUB, "accounts", "--workspace", str(ws))
            self.assertFalse(acc0["exists"])
            self.assertEqual(acc0["bound_channels"], [])
            self.assertIn("youtube", acc0["unbound_channels"])

            ch0 = run_py(PROMO_HUB, "channels", "--workspace", str(ws))
            self.assertFalse(ch0["channels"]["youtube"]["account_bound"])
            self.assertIsNone(ch0["channels"]["youtube"]["account"])

            # Reject placeholders and missing target identifiers
            bad_ph = run_py(
                PROMO_HUB,
                "account-set", "youtube",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                "--target-handle", "<handle>",
                expect_ok=False,
            )
            self.assertIn("placeholder", bad_ph["error"])

            bad_missing = run_py(
                PROMO_HUB,
                "account-set", "youtube",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                expect_ok=False,
            )
            self.assertIn("target_handle", bad_missing["error"])

            # Persist confirmed subchannel binding under primary login with default strict boundaries
            saved_yt = run_py(
                PROMO_HUB,
                "account-set", "youtube",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                "--target-name", "Demo Brand Channel",
                "--target-handle", "@demobrand",
                "--target-id", "UC1234567890",
                "--channel-mode", "subchannel",
                "--allow-switch-subchannel", "true",
                "--notes", "Brand Account under primary Google login",
            )
            self.assertTrue(saved_yt["account"]["confirmed_by_user"])
            self.assertFalse(saved_yt["account"]["allow_switch_login_account"])
            self.assertTrue(saved_yt["account"]["allow_switch_subchannel"])
            self.assertFalse(saved_yt["account"]["allow_create_channel"])

            acc_file = Path(saved_yt["accounts_file"])
            self.assertTrue(acc_file.is_file())
            self.assertEqual(acc_file.name, "accounts.json")

            # channels & accounts reflect bound youtube and unbound x
            ch1 = run_py(PROMO_HUB, "channels", "--workspace", str(ws))
            self.assertTrue(ch1["channels"]["youtube"]["account_bound"])
            self.assertEqual(ch1["channels"]["youtube"]["account"]["login_account"], "owner@example.test")
            self.assertFalse(ch1["channels"]["x"]["account_bound"])

            # render-summary echoes confirmed bindings AND explicitly flags unbound enabled channels
            pack = run_py(PROMO_HUB, "schema")
            pack["primary_url"] = "https://demo-app.test/guide"
            pack["verified_urls"] = {"https://demo-app.test/guide": 200}
            pack["media"] = {
                "assets": [{"id": "p1", "role": "shotlist_plan", "tier": "plan_only", "qa_passed": False}],
                "shotlist": [{"time": "0:00-0:03", "visual": "Demo", "overlay": "Demo"}],
            }
            pf = root / "pack.json"
            pf.write_text(json.dumps(pack), encoding="utf-8")
            sum_res = run_py(PROMO_HUB, "render-summary", "--file", str(pf), "--workspace", str(ws))
            summary_text = Path(sum_res["rendered"]).read_text(encoding="utf-8")
            self.assertIn("## Target Accounts (Confirmed Bindings)", summary_text)
            self.assertIn("owner@example.test", summary_text)
            self.assertIn("@demobrand", summary_text)
            self.assertIn("switch-login=`false`", summary_text)
            self.assertIn("`x`: **UNBOUND**", summary_text)

            # Bound youtube passes send-pending; unconfirmed tamper fails closed; account-clear re-blocks
            ok_yt = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-05-yt-bound",
                "--topic-key", "guide",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://demo-app.test/guide",
                "--status", "send-pending",
            )
            self.assertEqual(ok_yt["dispatch"]["status"], "send-pending")

            # Tampering confirmed_by_user=false blocks subsequent send-pending
            raw = json.loads(acc_file.read_text(encoding="utf-8"))
            raw["channels"]["youtube"]["confirmed_by_user"] = False
            acc_file.write_text(json.dumps(raw), encoding="utf-8")
            blocked_tamper = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-05-yt-tamper",
                "--topic-key", "guide-2",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://demo-app.test/guide-2",
                "--status", "send-pending",
                expect_ok=False,
            )
            self.assertIn("confirmed_by_user", blocked_tamper["error"])

            # Clear removes channel and blocks send-pending
            clr = run_py(PROMO_HUB, "account-clear", "youtube", "--workspace", str(ws))
            self.assertTrue(clr["removed"])
            blocked_after_clear = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-05-yt-cleared",
                "--topic-key", "guide-3",
                "--channel", "youtube",
                "--format", "shorts",
                "--canonical-url", "https://demo-app.test/guide-3",
                "--status", "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed account binding gate", blocked_after_clear["error"])

    def test_instagram_and_xiaohongshu_hub_support_and_aspect_probing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "project-ig-xhs"
            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "craft", "--origin", "https://craft-demo.test")

            # Probe 4:5 (IG Carousel) and 3:4 (XHS Image Note) PNGs
            ig_png = root / "ig-4x5.png"
            xhs_png = root / "xhs-3x4.png"
            make_tiny_png(ig_png, 1080, 1350)
            make_tiny_png(xhs_png, 1080, 1440)
            self.assertEqual(run_py(PROMO_HUB, "probe-media", "--file", str(ig_png))["aspect"], "4:5")
            self.assertEqual(run_py(PROMO_HUB, "probe-media", "--file", str(xhs_png))["aspect"], "3:4")

            # Channels include instagram and xiaohongshu; tag-url supports instagram
            chs = run_py(PROMO_HUB, "channels", "--workspace", str(ws))
            self.assertIn("instagram", chs["channels"])
            self.assertIn("xiaohongshu", chs["channels"])
            self.assertEqual(
                run_py(PROMO_HUB, "tag-url", "--url", "https://craft-demo.test/patterns", "--channel", "instagram")["tagged_url"],
                "https://craft-demo.test/patterns?utm_source=instagram",
            )

            # Bind instagram & xiaohongshu accounts and verify fail-closed video vs still gates
            run_py(
                PROMO_HUB,
                "account-set", "instagram",
                "--workspace", str(ws),
                "--login-account", "@craft_ig",
                "--target-handle", "@craft_ig",
                "--channel-mode", "dedicated-account",
            )
            run_py(
                PROMO_HUB,
                "account-set", "xiaohongshu",
                "--workspace", str(ws),
                "--login-account", "craft_xhs_id",
                "--target-handle", "craft_xhs_id",
                "--target-name", "手工图纸笔记",
                "--channel-mode", "dedicated-account",
            )

            pack_dir = root / "pack"
            pack_dir.mkdir()
            pack = run_py(PROMO_HUB, "schema")
            pack["primary_url"] = "https://craft-demo.test/patterns"
            pack["verified_urls"] = {"https://craft-demo.test/patterns": 200}
            pack["target_channels"] = ["instagram", "xiaohongshu"]
            pack["media"] = {
                "assets": [
                    {"id": "broken-vid", "role": "primary_video", "tier": "video_9x16", "path": str(ig_png), "qa_passed": False},
                    {"id": "still-ok", "role": "gallery_slide", "tier": "stills", "path": str(xhs_png), "qa_passed": True},
                ],
                "shotlist": [],
            }
            pf = pack_dir / "pack.json"
            pf.write_text(json.dumps(pack), encoding="utf-8")
            # Default schema audience_locales=["en"] rejects xiaohongshu unless zh* audience overlap is explicit
            bad_locale_res = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media", expect_ok=False)
            self.assertIn("audience_locales contains no 'zh*' locale", "\n".join(bad_locale_res["errors"]))

            # Omitting audience_locales on content_language="en" STILL rejects xiaohongshu (no bypass)
            pack_no_locales = dict(pack)
            pack_no_locales.pop("audience_locales", None)
            pf.write_text(json.dumps(pack_no_locales), encoding="utf-8")
            no_loc_res = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media", expect_ok=False)
            self.assertIn("audience_locales contains no 'zh*' locale", "\n".join(no_loc_res["errors"]))

            # Non-string / null entries in audience_locales fail cleanly
            pack_null_loc = dict(pack, audience_locales=[None])
            pf.write_text(json.dumps(pack_null_loc), encoding="utf-8")
            null_loc_res = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media", expect_ok=False)
            self.assertIn("non-empty list of non-empty locale strings", "\n".join(null_loc_res["errors"]))

            # Fail-closed send-pending gate also blocks xiaohongshu on English-only pack even if validate-pack was skipped
            pf.write_text(json.dumps(pack), encoding="utf-8")
            xhs_locale_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-xhs-en-blocked",
                "--topic-key", "craft-t0",
                "--channel", "xiaohongshu",
                "--format", "image-note",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("Fail-closed market-routing gate", xhs_locale_blocked["error"])

            pack["audience_locales"] = ["en", "zh-CN"]
            pf.write_text(json.dumps(pack), encoding="utf-8")
            self.assertTrue(run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media")["ok"])

            # Video formats (instagram/reels, xiaohongshu/video-note) blocked when video qa_passed=false
            ig_reels_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-ig-reels",
                "--topic-key", "craft-t1",
                "--channel", "instagram",
                "--format", "reels",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", ig_reels_blocked["error"])

            xhs_vid_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-xhs-vid",
                "--topic-key", "craft-t1",
                "--channel", "xiaohongshu",
                "--format", "video-note",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", xhs_vid_blocked["error"])

            # Still formats (instagram/carousel, xiaohongshu/image-note) cleanly pass fail-closed degradation!
            ig_car_ok = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-ig-carousel",
                "--topic-key", "craft-t1",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
            )
            self.assertEqual(ig_car_ok["dispatch"]["status"], "send-pending")

            xhs_img_ok = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-xhs-img",
                "--topic-key", "craft-t1",
                "--channel", "xiaohongshu",
                "--format", "image-note",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
            )
            self.assertEqual(xhs_img_ok["dispatch"]["status"], "send-pending")

            # Strengthened fail-closed media gate blocks muted video, OCR domain leakage, QR code, and English-only XHS assets
            pack["media"]["assets"] = [
                {
                    "id": "muted-vid",
                    "role": "primary_video",
                    "tier": "video_9x16",
                    "path": str(ig_png),
                    "qa_passed": True,
                    "has_audio": False,
                },
                {
                    "id": "qr-still",
                    "role": "gallery_slide",
                    "tier": "stills",
                    "path": str(xhs_png),
                    "qa_passed": True,
                    "qr_free": False,
                },
                {
                    "id": "en-still",
                    "role": "gallery_slide",
                    "tier": "stills",
                    "path": str(xhs_png),
                    "qa_passed": True,
                    "locale": "en",
                },
                {
                    "id": "ocr-dirty-still",
                    "role": "gallery_slide",
                    "tier": "stills",
                    "path": str(xhs_png),
                    "qa_passed": True,
                    "ocr_domain_free": False,
                },
            ]
            pf.write_text(json.dumps(pack), encoding="utf-8")
            muted_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-ig-reels-muted",
                "--topic-key", "craft-t2",
                "--channel", "instagram",
                "--format", "reels",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("audio-valid channel-clean", muted_blocked["error"])

            xhs_dirty_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-07-xhs-dirty",
                "--topic-key", "craft-t2",
                "--channel", "xiaohongshu",
                "--format", "image-note",
                "--canonical-url", "https://craft-demo.test/patterns",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("channel-clean pin_2x3/stills", xhs_dirty_blocked["error"])


class PlatformLintersTest(unittest.TestCase):
    def test_youtube_linter(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "yt.json"
            good = {
                "synthetic": True,
                "format": "shorts",
                "content_language": "en",
                "review_language": "zh-CN",
                "verified_urls": {"https://tool.test/a": 200, "https://tool.test/b": 200},
                "duration_sec": 24,
                "has_audio": True,
                "ai_modified": True,
                "ai_realistic_media": False,
                "thumbnail_text": "15m vs 105m",
                "title": "Metro Dome 3D Seat Views: Floor vs Upper Deck",
                "description": (
                    "Free 3D map (no login): https://tool.test/a?utm_source=youtube\n\n"
                    "0:00 Floor PIT2 vs Lower Bowl\n"
                    "0:08 Side-by-side comparison\n"
                    "0:18 Upper deck elevation\n\n"
                    "#SeatView #ConcertSeats #MetroDome"
                ),
                "pinned_comment": "Which section would you pick first — A (floor) or B (lower bowl)?",
                "review_translation": {
                    "title": "Metro Dome 3D 座位视角：内场 vs 上层看台",
                    "description": "免费 3D 地图（https://tool.test/a?utm_source=youtube）。",
                    "pinned_comment": "你会先选哪一区——A（内场）还是 B（下层看台）？",
                },
            }
            f.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
            res = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(res["ok"])
            self.assertTrue(any("ai_realistic_media is false" in w for w in res["warnings"]))

            # Shorts pinned_comment with external URL warns conservatively; has_audio=false hard-errors
            pin_warn = dict(good)
            pin_warn["pinned_comment"] = "Desktop compare tool: https://tool.test/b?utm_source=youtube"
            pin_warn["review_translation"] = dict(good["review_translation"], pinned_comment="电脑端对比工具（https://tool.test/b?utm_source=youtube）。")
            f.write_text(json.dumps(pin_warn, ensure_ascii=False), encoding="utf-8")
            pw = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(pw["ok"])
            self.assertTrue(any("pinned_comment contains an external URL" in w for w in pw["warnings"]))

            silent_yt = dict(good)
            silent_yt["has_audio"] = False
            f.write_text(json.dumps(silent_yt, ensure_ascii=False), encoding="utf-8")
            sres = run_py(CHECK_YT, "--file", str(f), expect_ok=False)
            self.assertIn("has_audio is false", "\n".join(sres["errors"]))

            # Bad Shorts: clickable-link claim, chapter >= duration, missing line-1 URL, missing utm_source=youtube, duplicate thumbnail text, failed media QA
            bad = dict(good)
            bad["media_path"] = "assets/broken.mp4"
            bad["media_qa_passed"] = False
            bad["thumbnail_text"] = "Metro Dome Seat Views"
            bad["description"] = "Tap the link in my Shorts description!\n0:00 Intro\n0:26 Past end\nhttps://tool.test/a\nhttps://tool.test/b?utm_source=x"
            f.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            bres = run_py(CHECK_YT, "--file", str(f), expect_ok=False)
            joined = "\n".join(bres["errors"])
            self.assertIn("Line 1 must contain a verified canonical URL", joined)
            self.assertIn("tap/click links", joined)
            self.assertIn("video duration", joined)
            self.assertIn("media_qa_passed is false", joined)
            self.assertIn("missing utm_source=youtube", joined)
            self.assertIn("wrong utm_source='x'", joined)
            self.assertTrue(any("thumbnail_text mostly duplicates" in w for w in bres["warnings"]))

            # Guessed non-UTM query param still fails verified_urls even with utm_source=youtube
            guessed = dict(good)
            guessed["description"] = "Free map: https://tool.test/a?guess=1&utm_source=youtube\n\n0:00 Hook\n0:08 Proof\n0:16 End"
            f.write_text(json.dumps(guessed, ensure_ascii=False), encoding="utf-8")
            gres = run_py(CHECK_YT, "--file", str(f), expect_ok=False)
            self.assertIn("is not in verified_urls", "\n".join(gres["errors"]))

            # Linkless community-post poll succeeds without verified_urls
            poll = {"synthetic": True, "format": "community-post", "content_language": "en", "post_text": "Which venue should we map next: Tokyo Dome or Wembley?"}
            f.write_text(json.dumps(poll), encoding="utf-8")
            self.assertTrue(run_py(CHECK_YT, "--file", str(f))["ok"])

            # Long-form 16:9 GEO video: warns if missing captions/transcript or clickable pinned_comment URL, clean when complete
            geo_video_missing = {
                "synthetic": True,
                "format": "video",
                "content_language": "en",
                "verified_urls": {"https://tool.test/a": 200},
                "duration_sec": 95,
                "has_audio": True,
                "title": "Metro Dome Best Concert Seats: Floor vs Lower Bowl (3D Comparison)",
                "description": (
                    "Compare Metro Dome in free 3D: https://tool.test/a?utm_source=youtube\n\n"
                    "0:00 Floor vs lower bowl\n"
                    "0:25 Why rear floor gets blocked\n"
                    "0:55 Lower bowl elevation check\n\n"
                    "#ConcertSeats #SeatView"
                ),
            }
            f.write_text(json.dumps(geo_video_missing, ensure_ascii=False), encoding="utf-8")
            gv_warn = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(gv_warn["ok"])
            self.assertTrue(any("captions_path" in w for w in gv_warn["warnings"]))
            self.assertTrue(any("empty pinned_comment" in w for w in gv_warn["warnings"]))

            geo_video_full = dict(
                geo_video_missing,
                captions_path="assets/metro-dome-en.srt",
                transcript_verified=True,
                pinned_comment="1. Front floor rows 1-10.\n2. Lower bowl rows 5-15.\n3. Free 3D compare: https://tool.test/a?utm_source=youtube",
            )
            f.write_text(json.dumps(geo_video_full, ensure_ascii=False), encoding="utf-8")
            gv_ok = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(gv_ok["ok"])
            self.assertEqual(gv_ok["warnings"], [])

            # Short-duration 16:9 video (<60s) warns for GEO transcript/chapter depth
            geo_video_too_short = dict(
                geo_video_full,
                duration_sec=42,
                description=(
                    "Compare Metro Dome in free 3D: https://tool.test/a?utm_source=youtube\n\n"
                    "0:00 Floor vs lower bowl\n"
                    "0:14 Why rear floor gets blocked\n"
                    "0:28 Lower bowl elevation check\n\n"
                    "#ConcertSeats #SeatView"
                ),
            )
            f.write_text(json.dumps(geo_video_too_short, ensure_ascii=False), encoding="utf-8")
            gv_short = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(gv_short["ok"])
            self.assertTrue(any("60-180s" in w for w in gv_short["warnings"]))

            # Shorts related_video_url accepts valid YouTube watch URL and rejects non-YouTube URLs
            shorts_rel_ok = dict(good, related_video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
            f.write_text(json.dumps(shorts_rel_ok, ensure_ascii=False), encoding="utf-8")
            srel_ok = run_py(CHECK_YT, "--file", str(f))
            self.assertTrue(srel_ok["ok"])
            self.assertTrue(srel_ok["metrics"]["has_related_video"])

            shorts_rel_bad = dict(good, related_video_url="https://tool.test/a")
            f.write_text(json.dumps(shorts_rel_bad, ensure_ascii=False), encoding="utf-8")
            srel_bad = run_py(CHECK_YT, "--file", str(f), expect_ok=False)
            self.assertIn("related_video_url", "\n".join(srel_bad["errors"]))

    def test_x_linter_multi_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "x.json"
            # 1) Thread with zero links on Tweet 1, shell filename allowed, UTM-tagged link in self_reply matching canonical verified_urls
            thread = {
                "synthetic": True,
                "format": "thread",
                "content_language": "en",
                "review_language": "zh-CN",
                "verified_urls": {"https://tool.test/pdf": 200},
                "link_in_reply": True,
                "tweets": [
                    "Replaced our clunky resize.sh script with true 1:1 browser PDF tiling for Perler pegboards. Here is how the math works:",
                    "1/ Standard 5 mm Perler beads sit on a 29x29 pegboard (145 mm square). Most image prints drift by 4-8% unless scaled at exact nominal pitch.",
                    "2/ Browser-side tiling splits large grids across US Letter or A4 pages with row/column markers and a full bead count legend.",
                ],
                "self_reply": "Try the free browser converter (no login): https://tool.test/pdf?utm_source=x",
                "review_translation": {
                    "tweets": ["第一条", "第二条", "第三条"],
                    "self_reply": "免费工具（https://tool.test/pdf?utm_source=x）。",
                },
            }
            f.write_text(json.dumps(thread, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(run_py(CHECK_X, "--file", str(f))["ok"])

            # 2) Listening-reply batch: requested link passes; unsolicited link or bare domain FAILS
            replies = {
                "synthetic": True,
                "format": "listening-reply",
                "content_language": "en",
                "verified_urls": {"https://tool.test/compare?a=A1&b=105": 200},
                "replies": [
                    {
                        "target_tweet_url": "https://x.com/fan123/status/1899999999999999999",
                        "link_requested": True,
                        "reply_text": "Sec 138 row 1 sits around 45 m out at 3.2 m height vs ~73 m at the back. I built a free 3D view compare if you want to inspect rows: https://tool.test/compare?a=A1&b=105&utm_source=x",
                    }
                ],
            }
            f.write_text(json.dumps(replies), encoding="utf-8")
            self.assertTrue(run_py(CHECK_X, "--file", str(f))["ok"])

            unsolicited = {
                "synthetic": True,
                "format": "listening-reply",
                "content_language": "en",
                "verified_urls": {"https://tool.test/compare?a=A1&b=105": 200},
                "replies": [
                    {
                        "target_tweet_url": "https://x.com/fan123/status/1899999999999999999",
                        "reply_text": "Sec 138 row 1 sits around 45 m out. Check tool.test for rows.",
                    }
                ],
            }
            f.write_text(json.dumps(unsolicited), encoding="utf-8")
            ures = run_py(CHECK_X, "--file", str(f), expect_ok=False)
            self.assertIn("without link_requested=true", "\n".join(ures["errors"]))

            # 2b) Conservative linkless visual-card (omitting link_in_reply and self_reply) passes cleanly!
            linkless_card = {
                "synthetic": True,
                "format": "visual-card",
                "content_language": "en",
                "media_paths": ["assets/compare.png"],
                "media_qa_passed": True,
                "main_post": "Front row floor sits 15m from stage, but heads and phones block half the view. Lower bowl row 1 lifts you 3.2m clean over the crowd.",
            }
            f.write_text(json.dumps(linkless_card), encoding="utf-8")
            lc_res = run_py(CHECK_X, "--file", str(f), "--for-publish")
            self.assertTrue(lc_res["ok"])
            self.assertFalse(lc_res["metrics"]["link_in_reply"])

            # 3) Violations: bare .test domain in main_post, CJK overflow, failed media QA, missing utm_source=x
            bad = {
                "synthetic": True,
                "format": "visual-card",
                "content_language": "ja",
                "media_path": "assets/bad.png",
                "media_qa_passed": False,
                "verified_urls": {"https://stageview.test/a": 200},
                "link_in_reply": True,
                "main_post": "あ" * 135 + " stageview.test",
                "self_reply": "https://stageview.test/a",
            }
            f.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            bres = run_py(CHECK_X, "--file", str(f), expect_ok=False)
            joined = "\n".join(bres["errors"])
            self.assertIn("exceeds 280 weighted chars", joined)
            self.assertIn("bare domain", joined)
            self.assertIn("media_qa_passed is false", joined)
            self.assertIn("missing utm_source=x", joined)

            # Wrong utm_source on X fails deterministically
            wrong_utm = {
                "synthetic": True,
                "format": "visual-card",
                "content_language": "en",
                "verified_urls": {"https://stageview.test/a": 200},
                "link_in_reply": True,
                "main_post": "Comparing front row vs upper deck sightlines in 3D. Link in reply.",
                "self_reply": "https://stageview.test/a?utm_source=reddit",
            }
            f.write_text(json.dumps(wrong_utm), encoding="utf-8")
            wres = run_py(CHECK_X, "--file", str(f), expect_ok=False)
            self.assertIn("wrong utm_source='reddit'", "\n".join(wres["errors"]))

            # Linkless quote-tweet passes by default without forcing link_in_reply=false
            qt = {
                "synthetic": True,
                "format": "quote-tweet",
                "content_language": "en",
                "target_tweet_url": "https://x.com/fan/status/1900000000000000002",
                "main_post": "Tip #1 for stadium end bowls: check track distance before paying lower-tier prices.",
            }
            f.write_text(json.dumps(qt), encoding="utf-8")
            self.assertTrue(run_py(CHECK_X, "--file", str(f))["ok"])

            # 4) Video-first native-video happy path + format/media-extension mismatch guardrails
            nv = {
                "synthetic": True,
                "format": "native-video",
                "content_language": "en",
                "media_path": "assets/demo-9x16.mp4",
                "media_qa_passed": True,
                "verified_urls": {"https://stageview.test/arena": 200},
                "link_in_reply": True,
                "main_post": "Rear Floor RS3 sits below the 1.25 m stage behind flat rows. Lower Bowl Sec 5 starts 9 m closer on a 22.5 deg rake.",
                "self_reply": "Inspect all 58 sections in 3D (free, no login): https://stageview.test/arena?utm_source=x",
            }
            f.write_text(json.dumps(nv), encoding="utf-8")
            nv_res = run_py(CHECK_X, "--file", str(f), "--for-publish")
            self.assertTrue(nv_res["ok"])
            self.assertEqual(nv_res["metrics"]["format"], "native-video")

            bad_nv = dict(nv, media_path="assets/compare-card.png")
            f.write_text(json.dumps(bad_nv), encoding="utf-8")
            bad_nv_res = run_py(CHECK_X, "--file", str(f), "--for-publish", expect_ok=False)
            self.assertIn("requires video media", "\n".join(bad_nv_res["errors"]))

            bad_vc = dict(linkless_card, media_paths=["assets/demo-9x16.mp4"])
            f.write_text(json.dumps(bad_vc), encoding="utf-8")
            bad_vc_res = run_py(CHECK_X, "--file", str(f), "--for-publish", expect_ok=False)
            self.assertIn("requires image media", "\n".join(bad_vc_res["errors"]))

    def test_tiktok_and_pinterest_linters(self):
        with tempfile.TemporaryDirectory() as tmp:
            tf = Path(tmp) / "tt.json"
            tt_good = {
                "synthetic": True,
                "format": "photo-mode",
                "content_language": "en",
                "review_language": "zh-CN",
                "brand_domain": "craftdemo.test",
                "verified_urls": {"https://craftdemo.test/": 200},
                "bio_link_active": False,
                "sound_track": "TikTok Commercial Sound — cozy acoustic loop",
                "ai_modified": False,
                "ai_realistic_media": False,
                "media_paths": ["s1.png", "s2.png", "s3.png", "s4.png"],
                "media_qa_passed": True,
                "caption": "Photo to 1:1 printable craft grid PDF in 3 steps.\n\nConvert directly in your browser across 20 real palettes free on CraftDemo.\n\n#CraftPatterns #DIYProjects #GridArt #HandmadeCrafts",
                "review_translation": {"caption": "3 步把照片转成 1:1 可打印手工网格 PDF。"},
            }
            tf.write_text(json.dumps(tt_good, ensure_ascii=False), encoding="utf-8")
            tt_ok = run_py(CHECK_TT, "--file", str(tf), "--for-publish")
            self.assertTrue(tt_ok["ok"])
            self.assertEqual(tt_ok["warnings"], [])

            # Active bio_link_active=true allows 'link in bio' + verified ?utm_source=tiktok bio_url
            tt_bio_ok = dict(tt_good)
            tt_bio_ok["bio_link_active"] = True
            tt_bio_ok["bio_url"] = "https://craftdemo.test/?utm_source=tiktok"
            tt_bio_ok["caption"] = "Photo to 1:1 printable craft grid PDF in 3 steps.\n\nTry CraftDemo free (link in bio).\n\n#CraftPatterns #DIYProjects #GridArt #HandmadeCrafts"
            tf.write_text(json.dumps(tt_bio_ok, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(run_py(CHECK_TT, "--file", str(tf), "--for-publish")["ok"])

            # Hard errors: raw URL, bare domain, double-hash ##tag, 'link in bio' without bio_link_active, silent photo-mode, DM bait, bad bio_url UTM
            tt_bad = dict(tt_good)
            tt_bad["bio_url"] = "https://craftdemo.test/"
            tt_bad["sound_track"] = "silent"
            tt_bad["media_qa_passed"] = False
            tt_bad["caption"] = (
                "DM me for link and click the link in my caption at https://craftdemo.test/ or craftdemo.test (link in bio) "
                "##CraftPatterns #a #b #c #d #e #f #g #h #i"
            )
            tf.write_text(json.dumps(tt_bad), encoding="utf-8")
            tb = run_py(CHECK_TT, "--file", str(tf), expect_ok=False)
            tb_joined = "\n".join(tb["errors"])
            self.assertIn("DM me", tb_joined)
            self.assertIn("not have clickable links", tb_joined)
            self.assertIn("raw http(s):// URL", tb_joined)
            self.assertIn("bare domain(s)", tb_joined)
            self.assertIn("double-hash tag", tb_joined)
            self.assertIn("bio_link_active is not true", tb_joined)
            self.assertIn("photo-mode cannot be silent", tb_joined)
            self.assertIn("too many hashtags", tb_joined)
            self.assertIn("media_qa_passed is false", tb_joined)
            self.assertIn("missing utm_source=tiktok", tb_joined)

            # Silent TikTok video fails deterministically
            tt_silent_vid = {
                "synthetic": True,
                "format": "video",
                "content_language": "en",
                "ai_modified": False,
                "has_audio": False,
                "media_paths": ["v.mp4"],
                "media_qa_passed": True,
                "caption": "Quick craft grid walkthrough on CraftDemo.\n\n#CraftPatterns #DIYProjects #GridArt",
            }
            tf.write_text(json.dumps(tt_silent_vid), encoding="utf-8")
            tsv = run_py(CHECK_TT, "--file", str(tf), expect_ok=False)
            self.assertIn("has_audio=false", "\n".join(tsv["errors"]))

            # Clean video dispatch with plain brand-name overlays + pure engagement first_comment passes --for-publish
            tt_vid_good = {
                "synthetic": True,
                "format": "video",
                "content_language": "en",
                "review_language": "zh-CN",
                "brand_domain": "craftdemo.test",
                "verified_urls": {"https://craftdemo.test/": 200},
                "bio_link_active": False,
                "has_audio": True,
                "duration_sec": 28,
                "ai_modified": True,
                "ai_realistic_media": False,
                "media_paths": ["assets/demo-9x16.mp4"],
                "media_qa_passed": True,
                "hook_0_3s": "Blurry screenshot vs crisp 1:1 printable grid",
                "on_screen_text": [
                    "Blurry screenshot vs crisp 1:1 grid",
                    "Search CraftDemo to try free",
                ],
                "caption": "Turn a pet photo into a 1:1 printable craft grid in 3 steps.\n\nSearch CraftDemo to try it free in your browser.\n\n#CraftPatterns #DIYProjects #GridArt #HandmadeCrafts",
                "first_comment": "Would you start with a pet photo or a pixel character?",
                "review_translation": {
                    "caption": "3 步把宠物照片转成 1:1 可打印手工网格，搜索 CraftDemo 免费浏览器试用。",
                    "first_comment": "你会先拿宠物照还是像素角色来试？",
                },
            }
            tf.write_text(json.dumps(tt_vid_good, ensure_ascii=False), encoding="utf-8")
            tvg = run_py(CHECK_TT, "--file", str(tf), "--for-publish")
            self.assertTrue(tvg["ok"])

            # Optional brand_name allows organic Line-2 placement cleanly (no forced Line-1 ad-speak), and warns on Line-1 profile-pointer promo clutter
            tt_line2_brand = dict(
                tt_vid_good,
                brand_name="CraftDemo",
                ai_modified=False,
                ai_realistic_media=False,
            )
            tf.write_text(json.dumps(tt_line2_brand, ensure_ascii=False), encoding="utf-8")
            tl2_ok = run_py(CHECK_TT, "--file", str(tf), "--for-publish")
            self.assertTrue(tl2_ok["ok"])
            self.assertTrue(tl2_ok["metrics"]["brand_in_caption"])
            self.assertFalse(tl2_ok["metrics"]["brand_in_first_line"])
            self.assertEqual(tl2_ok["warnings"], [])

            tt_line1_ad = dict(
                tt_line2_brand,
                caption="CraftDemo (on my profile) turns pet photos into 1:1 craft grids\n\n#CraftPatterns #DIYProjects #GridArt",
            )
            tf.write_text(json.dumps(tt_line1_ad, ensure_ascii=False), encoding="utf-8")
            tl1_ad = run_py(CHECK_TT, "--file", str(tf), "--for-publish")
            self.assertTrue(tl1_ad["ok"])
            self.assertTrue(any("profile-pointer promo cue" in w for w in tl1_ad["warnings"]))

            tt_line1_brand = dict(
                tt_line2_brand,
                caption='Turn a pet photo into a 1:1 craft grid (Google "CraftDemo" free)\n\n#CraftPatterns #DIYProjects #GridArt',
            )
            tf.write_text(json.dumps(tt_line1_brand, ensure_ascii=False), encoding="utf-8")
            tl1_ok = run_py(CHECK_TT, "--file", str(tf), "--for-publish")
            self.assertTrue(tl1_ok["ok"])
            self.assertTrue(tl1_ok["metrics"]["brand_in_first_line"])
            self.assertEqual(tl1_ok["warnings"], [])

            # Hard errors on full-chain OCR/ASR/author-comment off-platform links, bare domains, and slide_texts bare domains
            tt_ocr_bad = dict(tt_vid_good)
            tt_ocr_bad["hook_0_3s"] = "Check craftdemo.test for grids"
            tt_ocr_bad["on_screen_text"] = ["Visit https://craftdemo.test/ now", "Check link in bio"]
            tt_ocr_bad["first_comment"] = "Grab it at craftdemo.test (link in bio)"
            tt_ocr_bad["review_translation"] = {"caption": "仅翻译正文"}
            tf.write_text(json.dumps(tt_ocr_bad, ensure_ascii=False), encoding="utf-8")
            tob = run_py(CHECK_TT, "--file", str(tf), expect_ok=False)
            tob_joined = "\n".join(tob["errors"])
            self.assertIn("hook_0_3s: contains bare domain(s)", tob_joined)
            self.assertIn("on_screen_text[0]: contains raw http(s):// URL", tob_joined)
            self.assertIn("on_screen_text[1]: mentions 'link in bio'", tob_joined)
            self.assertIn("first_comment: contains bare domain(s)", tob_joined)
            self.assertIn("first_comment: mentions 'link in bio'", tob_joined)
            self.assertIn("review_translation.first_comment is required", tob_joined)

            tt_slide_bad = dict(tt_good)
            tt_slide_bad["slide_texts"] = [
                "Blurry photo vs crisp grid",
                "Try craftdemo.test free",
                "Check link in bio for templates",
                "Save for later",
            ]
            tt_slide_bad["review_translation"] = {
                "caption": "3 步转图",
                "slide_texts": ["页1", "页2", "页3", "页4"],
            }
            tf.write_text(json.dumps(tt_slide_bad, ensure_ascii=False), encoding="utf-8")
            tsb = run_py(CHECK_TT, "--file", str(tf), expect_ok=False)
            tsb_joined = "\n".join(tsb["errors"])
            self.assertIn("slide_texts[1]: contains bare domain(s)", tsb_joined)
            self.assertIn("slide_texts[2]: mentions 'link in bio'", tsb_joined)

            pf = Path(tmp) / "pin.json"
            pin_good = {
                "synthetic": True,
                "format": "standard-pin",
                "content_language": "en",
                "review_language": "zh-CN",
                "domain_claimed": True,
                "media_path": "assets/pin.png",
                "media_qa_passed": True,
                "verified_urls": {"https://tool.test/animals": 200},
                "destination_url": "https://tool.test/animals?utm_source=pinterest",
                "board": "Craft Grid Patterns",
                "tagged_topics": ["Craft patterns", "DIY projects", "Animal crafts", "Pixel art"],
                "ai_modified": False,
                "title": "Animal Craft Grid Patterns: Cat, Dog, Rabbit and Panda",
                "description": "Browse free animal craft grid patterns with exact 26x26 grid sizes, color codes, and bead counts. Open any pattern in your browser to customize colors and export a free PNG or 1:1 printable PDF without signing in.",
                "alt_text": "Four 26 by 26 color grid animal patterns arranged in a two-by-two layout: cat, dog, rabbit, and panda.",
                "review_translation": {
                    "title": "动物网格图纸：猫、狗、兔与熊猫",
                    "description": "免费浏览动物网格图纸，支持免登录导出 PNG 与 1:1 可打印 PDF。",
                    "alt_text": "2x2 网格展示 4 张 26x26 动物网格图纸。",
                },
            }
            pf.write_text(json.dumps(pin_good, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(run_py(CHECK_PIN, "--file", str(pf), "--for-publish")["ok"])

            # Unclaimed domain fails --for-publish; URL shortener hard-errors; ai_modified=true emits Gen-AI warning
            pin_unclaimed = dict(pin_good)
            pin_unclaimed["domain_claimed"] = False
            pin_unclaimed["ai_modified"] = True
            pf.write_text(json.dumps(pin_unclaimed, ensure_ascii=False), encoding="utf-8")
            pu_pub = run_py(CHECK_PIN, "--file", str(pf), "--for-publish", expect_ok=False)
            self.assertIn("domain_claimed is false", "\n".join(pu_pub["errors"]))
            self.assertTrue(any("See fewer Gen AI Pins" in w for w in pu_pub["warnings"]))

            pin_short = dict(pin_good)
            pin_short["verified_urls"] = {"https://bit.ly/demo": 200}
            pin_short["destination_url"] = "https://bit.ly/demo?utm_source=pinterest"
            pf.write_text(json.dumps(pin_short, ensure_ascii=False), encoding="utf-8")
            ps = run_py(CHECK_PIN, "--file", str(pf), expect_ok=False)
            self.assertIn("blocked URL shortener", "\n".join(ps["errors"]))

            pin_bad = dict(pin_good)
            del pin_bad["ai_modified"]
            pin_bad["media_qa_passed"] = False
            pin_bad["alt_text"] = pin_bad["title"]
            pin_bad["description"] = "Short #a #b #c"
            pin_bad["destination_url"] = "https://tool.test/unverified"
            pf.write_text(json.dumps(pin_bad), encoding="utf-8")
            pb = run_py(CHECK_PIN, "--file", str(pf), expect_ok=False)
            joined = "\n".join(pb["errors"])
            self.assertIn("ai_modified boolean is required", joined)
            self.assertIn("duplicating title verbatim", joined)
            self.assertIn("too many hashtags", joined)
            self.assertIn("destination_url", joined)
            self.assertIn("media_qa_passed is false", joined)

            # Pinterest rejects missing utm_source=pinterest on verified destination_url
            pin_untagged = dict(pin_good)
            pin_untagged["destination_url"] = "https://tool.test/animals"
            pf.write_text(json.dumps(pin_untagged, ensure_ascii=False), encoding="utf-8")
            pu = run_py(CHECK_PIN, "--file", str(pf), expect_ok=False)
            self.assertIn("missing utm_source=pinterest", "\n".join(pu["errors"]))

    def test_instagram_and_xiaohongshu_linters(self):
        with tempfile.TemporaryDirectory() as tmp:
            # --- Instagram Reels & Carousel linter ---
            igf = Path(tmp) / "ig.json"
            ig_reels_good = {
                "synthetic": True,
                "format": "reels",
                "content_language": "en",
                "review_language": "zh-CN",
                "brand_domain": "craftdemo.test",
                "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                "bio_link_active": True,
                "bio_url": "https://craftdemo.test/cross-stitch?utm_source=instagram",
                "has_audio": True,
                "has_third_party_watermark": False,
                "duration_sec": 34,
                "media_paths": ["assets/confetti-fix-9x16.mp4"],
                "media_qa_passed": True,
                "ai_modified": True,
                "ai_realistic_media": False,
                "hook_0_3s": "36-color confetti trap vs clean 12-color DMC chart",
                "on_screen_text": [
                    "36 colors + dither vs 12 clean DMC shades",
                    "Search CraftDemo for free printable symbol PDF",
                ],
                "caption": (
                    "One default setting ruins photo-to-cross-stitch patterns.\n\n"
                    "Dropping from 36 dithered colors to 12 clean DMC shades cuts single-stitch confetti by 73% "
                    "and removes 11 wasted skeins. Free in your browser — link in bio or search CraftDemo.\n\n"
                    "#CrossStitchPattern #DMCEmbroidery #DIYCrafts #PixelArt"
                ),
                "first_comment": "Do you stitch on 14ct or 18ct Aida most often?",
                "review_translation": {
                    "caption": "一个默认设置会毁掉照片转十字绣图纸，降到 12 色无抖动可减少 73% 单格杂色。",
                    "first_comment": "你平时更常用 14ct 还是 18ct 绣布？",
                },
            }
            igf.write_text(json.dumps(ig_reels_good, ensure_ascii=False), encoding="utf-8")
            ig_ok = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_ok["ok"])
            self.assertTrue(any("ai_realistic_media is false" in w for w in ig_ok["warnings"]))

            # Instagram 4:5 Carousel happy path
            ig_car_good = {
                "synthetic": True,
                "format": "carousel",
                "content_language": "en",
                "brand_domain": "craftdemo.test",
                "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                "bio_link_active": True,
                "bio_url": "https://craftdemo.test/cross-stitch?utm_source=instagram",
                "story_link_url": "https://craftdemo.test/cross-stitch?utm_source=instagram",
                "has_third_party_watermark": False,
                "media_paths": ["s1.png", "s2.png", "s3.png"],
                "media_qa_passed": True,
                "ai_modified": False,
                "ai_realistic_media": False,
                "slide_texts": [
                    "Photo to clean DMC cross stitch in 3 steps",
                    "Turn off dithering and cap at 12 shades",
                    "Export free 1:1 symbol PDF on CraftDemo",
                ],
                "alt_texts": [
                    "Side-by-side comparison of 36-color dithered cross stitch vs 12-color clean DMC symbol grid.",
                    "Zoomed legend showing 12 DMC thread codes with stitch counts above 50.",
                    "Two wooden embroidery hoops showing 14ct 6-inch frame vs 18ct 4-inch ornament.",
                ],
                "caption": (
                    "Save this before converting your next photo into a cross-stitch pattern.\n\n"
                    "Three quick settings eliminate single-stitch confetti and wasted floss skeins. Link in bio.\n\n"
                    "#CrossStitch #DIYCrafts #EmbroideryTips #Handmade"
                ),
            }
            igf.write_text(json.dumps(ig_car_good, ensure_ascii=False), encoding="utf-8")
            ig_car_res = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_car_res["ok"])
            self.assertEqual(ig_car_res["warnings"], [])

            # Instagram violations: TikTok watermark, silent Reel, raw URL, bare domain, bio link inactive, DM bait, ##tag, >8 hashtags, bad UTM, wrong media ext
            ig_bad = dict(ig_reels_good)
            ig_bad["has_third_party_watermark"] = True
            ig_bad["has_audio"] = False
            ig_bad["bio_link_active"] = False
            ig_bad["bio_url"] = "https://craftdemo.test/cross-stitch?utm_source=tiktok"
            ig_bad["media_paths"] = ["assets/static-card.png"]
            ig_bad["media_qa_passed"] = False
            ig_bad["caption"] = (
                "DM me for link and click the link below https://craftdemo.test/cross-stitch or craftdemo.test (link in bio) "
                "##Crafts #a #b #c #d #e #f #g #h #i"
            )
            igf.write_text(json.dumps(ig_bad, ensure_ascii=False), encoding="utf-8")
            ig_b = run_py(CHECK_IG, "--file", str(igf), "--for-publish", expect_ok=False)
            ig_joined = "\n".join(ig_b["errors"])
            self.assertIn("has_third_party_watermark is true", ig_joined)
            self.assertIn("has_audio=false", ig_joined)
            self.assertIn("wrong utm_source='tiktok'", ig_joined)
            self.assertIn("requires video media", ig_joined)
            self.assertIn("media_qa_passed is false", ig_joined)
            self.assertIn("raw http(s):// URL", ig_joined)
            self.assertIn("bare domain(s)", ig_joined)
            self.assertIn("bio_link_active is not true", ig_joined)
            self.assertIn("DM me", ig_joined)
            self.assertIn("double-hash tag", ig_joined)
            self.assertIn("too many hashtags", ig_joined)

            # --- Xiaohongshu Image Note & Video Note linter ---
            xhsf = Path(tmp) / "xhs.json"
            xhs_good = {
                "synthetic": True,
                "format": "image-note",
                "content_language": "zh-CN",
                "brand_domain": "craftdemo.test",
                "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                "has_qr_code": False,
                "has_third_party_watermark": False,
                "media_paths": ["xhs-01.png", "xhs-02.png", "xhs-03.png", "xhs-04.png"],
                "media_qa_passed": True,
                "ai_modified": False,
                "ai_realistic_media": False,
                "title": "照片转十字绣防杂色：36色vs12色实测",
                "cover_text": "照片转十字绣别开默认抖动｜杂色直降73%",
                "slide_texts": [
                    "36色+抖动：1464个单格杂色、11卷线不到25针",
                    "关掉抖动降到12色：杂色少73%，省下三分之二绣线",
                    "同张64x64图纸：14ct配6寸框，18ct缩成4寸挂件",
                ],
                "body": (
                    "把冬日小鸟照片直接转成十字绣图纸时，如果默认开着 36 色加抖动，整张图会冒出 1464 个单格杂色，"
                    "还有 11 卷 DMC 绣线整张图只用不到 25 针。\n\n"
                    "后来把色数调到 12 色并关掉抖动，单格杂色直接降了 73%，色块干净很多。"
                    "同张 64×64 图纸在 14ct 绣布上是 11.6×11.6cm，放 18ct 绣布能缩成 9×9cm 小挂件。\n\n"
                    "这组图纸和色号表是用浏览器免费工具 CraftDemo 直接导出的，不需要注册登录就能看色号和针数。"
                ),
                "tags": ["十字绣图纸", "拼豆图纸", "手工DIY", "DMC绣线", "像素画"],
                "first_comment": "大家平时做照片转图纸习惯用 14ct 还是 18ct 绣布？",
            }
            xhsf.write_text(json.dumps(xhs_good, ensure_ascii=False), encoding="utf-8")
            xhs_ok = run_py(CHECK_XHS, "--file", str(xhsf), "--for-publish")
            self.assertTrue(xhs_ok["ok"])
            self.assertEqual(xhs_ok["warnings"], [])
            self.assertLessEqual(xhs_ok["metrics"]["title_chars"], 20)

            # Xiaohongshu Video Note happy path
            xhs_vid_good = dict(xhs_good)
            xhs_vid_good["format"] = "video-note"
            xhs_vid_good["media_paths"] = ["assets/xhs-demo-9x16.mp4"]
            xhs_vid_good["cover_path"] = "assets/xhs-cover-3x4.png"
            xhs_vid_good["has_audio"] = True
            xhs_vid_good["duration_sec"] = 35
            xhsf.write_text(json.dumps(xhs_vid_good, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(run_py(CHECK_XHS, "--file", str(xhsf), "--for-publish")["ok"])

            # Xiaohongshu violations: >20 char title, non-zh lang, QR code, watermark, raw URL, bare domain, WeChat/DM-bait/homophone, ad-law superlative, >10 tags
            xhs_bad = {
                "synthetic": True,
                "format": "image-note",
                "content_language": "en",
                "brand_domain": "craftdemo.test",
                "has_qr_code": True,
                "has_third_party_watermark": True,
                "media_paths": ["assets/demo.mp4"],
                "media_qa_passed": False,
                "title": "全网最好用的免费照片转拼豆图纸工具超长标题测试二十一字",
                "cover_text": "加微 vx12345 领图纸",
                "body": (
                    "全网第一100%还原！点这里 https://craftdemo.test/ 或访问 craftdemo.test，"
                    "私信领免费图纸，评论扣1发百度网盘，也可以搜公众号或去淘宝看，联系 13800138000，链接在主页。##拼豆"
                ),
                "tags": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k"],
                "first_comment": "加v发你 craftdemo.test",
            }
            xhsf.write_text(json.dumps(xhs_bad, ensure_ascii=False), encoding="utf-8")
            xb = run_py(CHECK_XHS, "--file", str(xhsf), "--for-publish", expect_ok=False)
            xb_joined = "\n".join(xb["errors"])
            self.assertIn("requires Chinese-localized content", xb_joined)
            self.assertIn("has_qr_code is true", xb_joined)
            self.assertIn("has_third_party_watermark is true", xb_joined)
            self.assertIn("ai_modified boolean is required", xb_joined)
            self.assertIn("requires image media", xb_joined)
            self.assertIn("20-char hard limit", xb_joined)
            self.assertIn("Ad-law absolute superlative", xb_joined)
            self.assertIn("raw http(s):// URL", xb_joined)
            self.assertIn("bare domain(s)", xb_joined)
            self.assertIn("WeChat", xb_joined)
            self.assertIn("DM/comment-bait", xb_joined)
            self.assertIn("External marketplace/platform", xb_joined)
            self.assertIn("phone number", xb_joined)
            self.assertIn("too many #话题 tags", xb_joined)
            self.assertIn("double-hash tag", xb_joined)
            self.assertIn("first_comment:", xb_joined)

            # Raw English-only text fails CJK gate even if content_language claims zh-CN
            xhs_en_only = dict(xhs_good, title="Perler Bead Guide", body="Turn any photo into a crisp bead grid pattern in three browser steps with zero login required.")
            xhsf.write_text(json.dumps(xhs_en_only, ensure_ascii=False), encoding="utf-8")
            xe = run_py(CHECK_XHS, "--file", str(xhsf), expect_ok=False)
            self.assertIn("zero Chinese characters", "\n".join(xe["errors"]))

            # Anti-ban brand-density & self-comment brand-drop hard gates on IG and XHS
            ig_spam = dict(ig_car_good)
            ig_spam["brand_name"] = "CraftDemo"
            ig_spam["account_tier"] = "cold"
            ig_spam["caption"] = (
                "Try CraftDemo for charts. CraftDemo converts photos. CraftDemo exports free PDF.\n\n"
                "#CrossStitch #DIYCrafts #Handmade"
            )
            ig_spam["first_comment"] = "Just search CraftDemo to grab it!"
            igf.write_text(json.dumps(ig_spam, ensure_ascii=False), encoding="utf-8")
            ig_sp = run_py(CHECK_IG, "--file", str(igf), expect_ok=False)
            ig_sp_err = "\n".join(ig_sp["errors"])
            self.assertIn("repeats brand_name 'CraftDemo' 3 times", ig_sp_err)
            self.assertIn("first_comment repeats brand_name 'CraftDemo'", ig_sp_err)
            self.assertTrue(any("account_tier is 'cold'" in w for w in ig_sp["warnings"]))

            xhs_promo = dict(xhs_good)
            xhs_promo["brand_name"] = "CraftDemo"
            xhs_promo["account_tier"] = "cold"
            xhs_promo["title"] = "用CraftDemo转十字绣实测"
            xhs_promo["body"] = xhs_good["body"] + "\n\n限时免费再试一次 CraftDemo！"
            xhs_promo["first_comment"] = "工具名字叫 CraftDemo 哦"
            xhsf.write_text(json.dumps(xhs_promo, ensure_ascii=False), encoding="utf-8")
            xp = run_py(CHECK_XHS, "--file", str(xhsf), expect_ok=False)
            xp_err = "\n".join(xp["errors"])
            self.assertIn("title mentions brand_name 'CraftDemo'", xp_err)
            self.assertIn("first_comment mentions brand_name 'CraftDemo'", xp_err)
            self.assertIn("body repeats brand_name 'CraftDemo' 2 times", xp_err)
            self.assertTrue(any("未报备商业营销" in w for w in xp["warnings"]))

            # Short natural copy + 1× natural brand mention on cold XHS / IG / Pinterest / Shorts passes with zero copy-bloat warnings
            xhs_short = dict(xhs_good)
            xhs_short["brand_name"] = "CraftDemo"
            xhs_short["account_tier"] = "cold"
            xhs_short["body"] = "关掉抖动改12色干净多了，图纸用 CraftDemo 导出的。"
            xhs_short["tags"] = ["十字绣图纸", "手工DIY"]
            xhsf.write_text(json.dumps(xhs_short, ensure_ascii=False), encoding="utf-8")
            xhs_short_res = run_py(CHECK_XHS, "--file", str(xhsf), "--for-publish")
            self.assertTrue(xhs_short_res["ok"])
            self.assertEqual(xhs_short_res["warnings"], [])

            ig_short = dict(ig_car_good)
            ig_short["brand_name"] = "CraftDemo"
            ig_short["caption"] = "12 clean DMC shades via CraftDemo.\n\n#CrossStitch"
            igf.write_text(json.dumps(ig_short, ensure_ascii=False), encoding="utf-8")
            ig_short_res = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_short_res["ok"])
            self.assertEqual(ig_short_res["warnings"], [])

            # IG alt_texts blocks bare .com domains too
            ig_alt_dom = dict(ig_short, alt_texts=["Grid chart exported from craftdemo.test", "Legend detail", "Finished hoop"])
            igf.write_text(json.dumps(ig_alt_dom, ensure_ascii=False), encoding="utf-8")
            ig_alt_res = run_py(CHECK_IG, "--file", str(igf), "--for-publish", expect_ok=False)
            self.assertIn("alt_texts[0]: contains bare domain(s)", "\n".join(ig_alt_res["errors"]))

            pin_short = Path(tmp) / "pin_short.json"
            pin_short.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "content_language": "en",
                        "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                        "domain_claimed": True,
                        "board": "Cross Stitch Charts",
                        "ai_modified": False,
                        "media_path": "assets/pin-2x3.png",
                        "media_qa_passed": True,
                        "tagged_topics": ["Cross Stitch", "Embroidery"],
                        "title": "12-Color DMC Cross Stitch Chart",
                        "description": "Clean 12-color printable grid exported free on CraftDemo.",
                        "alt_text": "12-color printable cross stitch symbol chart on cream paper.",
                        "destination_url": "https://craftdemo.test/cross-stitch?utm_source=pinterest",
                    }
                ),
                encoding="utf-8",
            )
            pin_short_res = run_py(CHECK_PIN, "--file", str(pin_short), "--for-publish")
            self.assertTrue(pin_short_res["ok"])
            self.assertEqual(pin_short_res["warnings"], [])

            yt_short_no_chapters = Path(tmp) / "yt_short.json"
            yt_short_no_chapters.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "shorts",
                        "content_language": "en",
                        "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                        "media_path": "assets/demo-9x16.mp4",
                        "media_qa_passed": True,
                        "has_audio": True,
                        "duration_sec": 22,
                        "ai_modified": False,
                        "title": "36 Colors vs 12 Colors Cross Stitch",
                        "description": "Free pattern: https://craftdemo.test/cross-stitch?utm_source=youtube\n\nMade with CraftDemo. #CrossStitch",
                    }
                ),
                encoding="utf-8",
            )
            yt_short_res = run_py(CHECK_YT, "--file", str(yt_short_no_chapters), "--for-publish")
            self.assertTrue(yt_short_res["ok"])
            self.assertEqual(yt_short_res["warnings"], [])

            # Long-form YouTube video with 0 chapters still warns cleanly
            yt_long_no_ch = Path(tmp) / "yt_long.json"
            yt_long_no_ch.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "video",
                        "content_language": "en",
                        "verified_urls": {"https://craftdemo.test/cross-stitch": 200},
                        "media_path": "assets/demo-16x9.mp4",
                        "media_qa_passed": True,
                        "has_audio": True,
                        "duration_sec": 180,
                        "ai_modified": False,
                        "title": "How to Convert Any Photo to a 12-Color DMC Cross Stitch Chart",
                        "description": "Free pattern: https://craftdemo.test/cross-stitch?utm_source=youtube\n\nFull walkthrough made with CraftDemo.",
                    }
                ),
                encoding="utf-8",
            )
            yt_long_res = run_py(CHECK_YT, "--file", str(yt_long_no_ch), "--for-publish")
            self.assertTrue(yt_long_res["ok"])
            self.assertTrue(any("0 chapters" in w for w in yt_long_res["warnings"]))

    def test_organic_video_helpers_and_audio_extraction(self):
        import shutil

        # 1. Local TTS env probe always returns clean JSON
        env_res = run_py(GEN_LOCAL_TTS, "--check-env")
        self.assertTrue(env_res["ok"])
        self.assertIn("binaries", env_res)
        self.assertIn("tts", env_res)

        ffmpeg_bin = shutil.which("ffmpeg")
        node_bin = shutil.which("node")
        if not ffmpeg_bin or not node_bin:
            self.skipTest("ffmpeg and node are required to test timeline/audio/video helpers")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Synthesize a 6.4s fake speech WAV with two clear silence gaps (3 speech islands)
            raw_vo = root / "vo-raw.wav"
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=240:duration=1.8[a];anullsrc=r=48000:cl=mono:d=0.45[s1];"
                    "sine=frequency=280:duration=1.9[b];anullsrc=r=48000:cl=mono:d=0.45[s2];"
                    "sine=frequency=260:duration=1.8[c];[a][s1][b][s2][c]concat=n=5:v=0:a=1",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    str(raw_vo),
                ],
                check=True,
            )

            # 2. --detect-only finds the 3 speech islands
            det = run_py(BUILD_TIMELINE, "--vo", str(raw_vo), "--detect-only")
            self.assertTrue(det["ok"])
            self.assertEqual(det["island_count"], 3)

            # 3. Full build with auto silencedetect alignment + tempo 1.1 + sentence/orphan rules
            phrases_file = root / "phrases.json"
            phrases_file.write_text(
                json.dumps(
                    {
                        "phrases": [
                            {"scene": "hook", "text": "Going to the big event?"},
                            {"scene": "proof", "text": "Look at option A vs option B."},
                            {"scene": "close", "text": "Comment your pick or visit domain.example."},
                        ],
                        "extra_sfx": [{"type": "tap", "rawSec": 2.8, "amp": 0.22}],
                        "beats": {"urlPopRawSec": 5.2},
                    }
                ),
                encoding="utf-8",
            )
            out_vo = root / "vo-paced.wav"
            out_tl = root / "timeline.json"
            tl_res = run_py(
                BUILD_TIMELINE,
                "--vo", str(raw_vo),
                "--phrases", str(phrases_file),
                "--out-vo", str(out_vo),
                "--out-timeline", str(out_tl),
                "--tempo", "1.1",
                "--end-hold", "1.2",
            )
            self.assertTrue(tl_res["ok"])
            self.assertEqual(tl_res["alignmentMode"], "silencedetect-exact")
            self.assertTrue(out_vo.is_file() and out_tl.is_file())
            tl = json.loads(out_tl.read_text(encoding="utf-8"))
            self.assertEqual(list(tl["sceneFrames"].keys()), ["hook", "proof", "close"])
            self.assertIn("urlPopSec", tl["beats"])
            # Ensure no caption chunk merges text across a sentence-ending '?' or '.'
            for ch in tl["captionChunks"]:
                for w in ch["words"][:-1]:
                    self.assertNotIn(w["word"][-1], ".?!", f"Sentence punctuation crossed inside chunk: {ch['text']}")
            # 5-word first sentence ('Going to the big event?') avoids stranding trailing article 'the'
            self.assertEqual(tl["captionChunks"][0]["text"], "Going to")
            self.assertEqual(tl["captionChunks"][1]["text"], "the big event?")

            # 4. Mix zero-muzak audio across muted-native, platform-native, sfx-impact, and curated modes
            ev_file = root / "sfx-events.json"
            ev_file.write_text(
                json.dumps(
                    {
                        "bpm": 124,
                        "dropSec": 1.8,
                        "events": [
                            {"type": "riser", "timeSec": 1.15, "durationSec": 0.65, "amp": 0.45},
                            {"type": "boom", "timeSec": 1.80, "amp": 0.85},
                            {"type": "whip", "timeSec": 3.40, "amp": 0.60},
                            {"type": "pop", "timeSec": 3.70, "amp": 0.50},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            muted_res = run_py(MIX_AUDIO, "--mode", "muted-native", "--duration", "5.0")
            self.assertTrue(muted_res["ok"] and muted_res["has_audio"] is False)

            pn_out = root / "platform-native-sfx.wav"
            pn_res = run_py(MIX_AUDIO, "--mode", "platform-native", "--duration", "5.0", "--events", str(ev_file), "--out", str(pn_out))
            self.assertTrue(pn_res["ok"] and pn_out.is_file() and pn_out.stat().st_size > 10000)

            imp_out = root / "sfx-impact.wav"
            imp_res = run_py(
                MIX_AUDIO,
                "--mode", "sfx-impact",
                "--duration", "5.5",
                "--events", str(ev_file),
                "--vo", str(out_vo),
                "--loop",
                "--out", str(imp_out),
            )
            self.assertTrue(imp_res["ok"] and imp_out.is_file() and imp_out.stat().st_size > 10000)

            cur_out = root / "curated-mix.wav"
            cur_res = run_py(
                MIX_AUDIO,
                "--mode", "curated",
                "--track", str(imp_out),
                "--track-drop-sec", "1.8",
                "--align-drop-to", "1.2",
                "--duration", "5.0",
                "--events", str(ev_file),
                "--loop",
                "--out", str(cur_out),
            )
            self.assertTrue(cur_res["ok"] and cur_out.is_file() and cur_out.stat().st_size > 10000)

            # 5. Probe a real H.264 yuv420p + AAC vertical MP4 with --extract-frames AND --extract-audio
            mp4 = root / "sample-9x16.mp4"
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=#121826:s=1080x1920:r=30:d=5.5",
                    "-i",
                    str(imp_out),
                    "-shortest",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    str(mp4),
                ],
                check=True,
            )
            qa_dir = root / "qa-frames"
            qa_wav = qa_dir / "final-mix.wav"
            probe = run_py(
                PROMO_HUB,
                "probe-media",
                "--file", str(mp4),
                "--continuous-shot",
                "--extract-frames", str(qa_dir),
                "--count", "4",
                "--extract-audio", str(qa_wav),
            )
            self.assertTrue(probe["ok"])
            self.assertEqual(probe["aspect"], "9:16")
            self.assertEqual(probe["pix_fmt"], "yuv420p")
            self.assertEqual(len(probe["extracted_frames"]), 4)
            self.assertIsNotNone(probe["pacing_qa"])
            self.assertIsNotNone(probe["audio_qa"])
            self.assertTrue(probe["has_audio"])
            self.assertEqual(probe["warnings"], [])
            self.assertEqual(probe["extracted_audio"], str(qa_wav.resolve()))
            self.assertTrue(qa_wav.is_file() and qa_wav.stat().st_size > 10000)

    def test_cross_project_shared_account_pacing_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws_a = root / "site-a"
            ws_b = root / "site-b"
            locks = root / ".promo-channels.json"

            run_py(PROMO_HUB, "init", "--workspace", str(ws_a), "--profile", "a", "--project", "site-a", "--origin", "https://site-a.test")
            run_py(PROMO_HUB, "init", "--workspace", str(ws_b), "--profile", "b", "--project", "site-b", "--origin", "https://site-b.test")

            # Both sites bind the SAME shared personal IG & Xiaohongshu accounts
            for ws, prof in ((ws_a, "a"), (ws_b, "b")):
                run_py(
                    PROMO_HUB, "account-set", "instagram",
                    "--workspace", str(ws), "--profile", prof,
                    "--login-account", "@shared_maker",
                    "--target-handle", "@shared_maker",
                    "--channel-mode", "shared-account",
                )
                run_py(
                    PROMO_HUB, "account-set", "xiaohongshu",
                    "--workspace", str(ws), "--profile", prof,
                    "--login-account", "49214476005",
                    "--target-handle", "49214476005",
                    "--target-id", "49214476005",
                    "--target-name", "fynn",
                    "--channel-mode", "shared-account",
                )

            # Configure combined cold-start pacing on shared lock file (<=2/7d, >=72h gap across ALL projects)
            p_ig = run_py(
                PROMO_HUB, "account-pacing-set", "instagram",
                "--channel-locks", str(locks),
                "--account", "@shared_maker",
                "--tier", "cold",
                "--min-gap-hours", "72",
                "--max-per-7d", "2",
            )
            self.assertEqual(p_ig["account_key"], "instagram:shared_maker")
            p_xhs = run_py(
                PROMO_HUB, "account-pacing-set", "xiaohongshu",
                "--channel-locks", str(locks),
                "--workspace", str(ws_a), "--profile", "a",
                "--tier", "cold",
                "--min-gap-hours", "72",
                "--max-per-7d", "2",
            )
            self.assertEqual(p_xhs["account_key"], "xiaohongshu:49214476005")

            # Site A reserves send-pending on Instagram -> succeeds and updates shared pacing
            res_a = run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_a), "--profile", "a",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-a-ig",
                "--topic-key", "topic-a",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-a.test/post-1",
                "--status", "send-pending",
            )
            self.assertEqual(res_a["dispatch"]["status"], "send-pending")

            # Site B checks channels/status/check-candidate -> visibly cooling down because of Site A
            ch_b = run_py(
                PROMO_HUB, "channels",
                "--workspace", str(ws_b), "--profile", "b",
                "--channel-locks", str(locks),
            )
            ig_pacing = ch_b["channels"]["instagram"]["account_pacing"]
            self.assertTrue(ig_pacing["cooling_down"])
            self.assertEqual(ig_pacing["active_dispatches_7d"], 1)
            self.assertEqual(ig_pacing["recent_projects_7d"], ["site-a"])
            self.assertIsNotNone(ig_pacing["next_eligible_at"])

            chk_b = run_py(
                PROMO_HUB, "check-candidate",
                "--workspace", str(ws_b), "--profile", "b",
                "--channel-locks", str(locks),
                "--topic-key", "topic-b",
                "--url", "https://site-b.test/post-1",
                "--channel", "instagram",
            )
            self.assertFalse(chk_b["eligible"])
            self.assertIn("min_gap_hours", "\n".join(chk_b["reasons"]))

            # Site B attempting send-pending FAILS CLOSED!
            blocked_b = run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_b), "--profile", "b",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-b-ig",
                "--topic-key", "topic-b",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-b.test/post-1",
                "--status", "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed shared-account pacing gate", blocked_b["error"])
            self.assertIn("site-a", blocked_b["error"])

            # Site A marks send-pending -> failed: releases the shared slot immediately so Site B can proceed
            run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_a), "--profile", "a",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-a-ig",
                "--topic-key", "topic-a",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-a.test/post-1",
                "--status", "failed",
            )
            ok_b = run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_b), "--profile", "b",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-b-ig",
                "--topic-key", "topic-b",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-b.test/post-1",
                "--status", "send-pending",
            )
            self.assertEqual(ok_b["dispatch"]["status"], "send-pending")

            # Rolling 7-day cap test: even if both previous posts were >72h ago (4d and 5d ago), a 3rd post in 7d is blocked!
            manifest = json.loads(locks.read_text(encoding="utf-8"))
            from datetime import datetime, timedelta, timezone
            now_dt = datetime.now(timezone.utc)
            manifest["shared_accounts"]["instagram:shared_maker"]["dispatches"] = [
                {
                    "project": "site-a",
                    "dispatch_key": "hist-1",
                    "status": "published",
                    "timestamp": (now_dt - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
                {
                    "project": "site-b",
                    "dispatch_key": "hist-2",
                    "status": "verified-public",
                    "timestamp": (now_dt - timedelta(days=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
            ]
            locks.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            blocked_7d = run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_a), "--profile", "a",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-a-ig-3rd",
                "--topic-key", "topic-a-3",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-a.test/post-3",
                "--status", "send-pending",
                expect_ok=False,
            )
            self.assertIn("2/2 active dispatches in last 7d", blocked_7d["error"])

            # Aging out the 6d-old post to 8d ago clears both 72h gap and 7d cap -> Site A succeeds!
            manifest["shared_accounts"]["instagram:shared_maker"]["dispatches"][1]["timestamp"] = (
                now_dt - timedelta(days=8)
            ).strftime("%Y-%m-%dT%H:%M:%SZ")
            locks.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            ok_after_window = run_py(
                PROMO_HUB, "record-dispatch",
                "--workspace", str(ws_a), "--profile", "a",
                "--channel-locks", str(locks),
                "--dispatch-key", "2026-12-07-a-ig-3rd",
                "--topic-key", "topic-a-3",
                "--channel", "instagram",
                "--format", "carousel",
                "--canonical-url", "https://site-a.test/post-3",
                "--status", "send-pending",
            )
            self.assertEqual(ok_after_window["dispatch"]["status"], "send-pending")

            # Clear pacing policy removes it cleanly
            clr = run_py(
                PROMO_HUB, "account-pacing-clear", "instagram",
                "--channel-locks", str(locks),
                "--account", "@shared_maker",
            )
            self.assertTrue(clr["removed"])


class ThreadsPromoterTest(unittest.TestCase):
    def test_promo_hub_threads_channel_utm_and_media_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "site"
            locks = root / "shared.json"
            pack_dir = root / "pack"
            assets_dir = pack_dir / "assets"
            assets_dir.mkdir(parents=True)

            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "craftgrid", "--origin", "https://craftgrid.test/")
            ch = run_py(PROMO_HUB, "channels", "--workspace", str(ws), "--channel-locks", str(locks))
            self.assertIn("threads", ch["channels"])
            self.assertTrue(ch["channels"]["threads"]["allowed"])

            tagged = run_py(PROMO_HUB, "tag-url", "--url", "https://craftgrid.test/photo?tab=beads", "--channel", "threads")
            self.assertEqual(tagged["utm_source"], "threads")
            self.assertIn("utm_source=threads", tagged["tagged_url"])
            self.assertIn("tab=beads", tagged["tagged_url"])

            run_py(
                PROMO_HUB,
                "account-set",
                "threads",
                "--workspace",
                str(ws),
                "--login-account",
                "@sharedmaker",
                "--target-handle",
                "@sharedmaker",
                "--channel-mode",
                "shared-account",
            )
            run_py(
                PROMO_HUB,
                "account-pacing-set",
                "threads",
                "--channel-locks",
                str(locks),
                "--account",
                "@sharedmaker",
                "--tier",
                "cold",
                "--min-gap-hours",
                "72",
                "--max-per-7d",
                "2",
            )

            # Pack with only plan_only (no qa_passed video/still): media-requiring threads formats fail closed, text-post succeeds!
            pack = {
                "schema": "opc-promo-pack/v1",
                "project": "craftgrid",
                "brand_name": "CraftGrid",
                "topic_key": "cat-pattern-2026",
                "title": "Cat bead comparison",
                "content_language": "en",
                "audience_locales": ["en"],
                "primary_url": "https://craftgrid.test/photo",
                "verified_urls": {"https://craftgrid.test/photo": 200},
                "key_facts": ["Free browser photo-to-bead tool", "Exports 1:1 printable PDFs without signup"],
                "target_channels": ["threads"],
                "media": {
                    "assets": [{"id": "plan", "role": "shotlist_plan", "tier": "plan_only", "qa_passed": False}],
                    "shotlist": [{"time": "0:00-0:03", "visual": "Cat comparison"}],
                },
            }
            (pack_dir / "pack.json").write_text(json.dumps(pack), encoding="utf-8")
            val = run_py(PROMO_HUB, "validate-pack", "--file", str(pack_dir / "pack.json"))
            self.assertTrue(val["ok"])

            # threads/native-video MUST fail closed without a QA-passed video
            blocked_vid = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-vid",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "native-video",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", blocked_vid["error"])

            # threads/carousel MUST fail closed without QA-passed stills
            blocked_car = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-car",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "carousel",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", blocked_car["error"])

            # threads/visual-post also MUST fail closed without QA-passed stills
            blocked_vp = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-vp",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "visual-post",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", blocked_vp["error"])

            # threads/text-post succeeds without media!
            ok_txt = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-txt",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "text-post",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
            )
            self.assertEqual(ok_txt["dispatch"]["status"], "send-pending")

            # A 2nd active threads dispatch inside the 72h pacing window MUST fail closed!
            blocked_pace = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-txt-2",
                "--topic-key",
                "dog-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "text-post",
                "--canonical-url",
                "https://craftgrid.test/dog",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
                expect_ok=False,
            )
            self.assertIn("Fail-closed shared-account pacing gate", blocked_pace["error"])

            # Add QA-passed 4:5 still -> threads/carousel now unblocks once previous slot released
            slide = assets_dir / "slide-01.png"
            make_tiny_png(slide, 1080, 1350)
            pack["media"]["assets"] = [
                {
                    "id": "slide-1",
                    "role": "gallery_slide",
                    "tier": "stills",
                    "path": "assets/slide-01.png",
                    "width": 1080,
                    "height": 1350,
                    "qa_passed": True,
                }
            ]
            (pack_dir / "pack.json").write_text(json.dumps(pack), encoding="utf-8")
            run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-txt",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "text-post",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--status",
                "failed",
            )
            ok_car = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace",
                str(ws),
                "--channel-locks",
                str(locks),
                "--dispatch-key",
                "2026-12-15-threads-car-ok",
                "--topic-key",
                "cat-pattern-2026",
                "--channel",
                "threads",
                "--format",
                "carousel",
                "--canonical-url",
                "https://craftgrid.test/photo",
                "--pack-dir",
                str(pack_dir),
                "--status",
                "send-pending",
            )
            self.assertEqual(ok_car["dispatch"]["status"], "send-pending")

    def test_check_threads_linter_formats_and_guardrails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # 1. Valid carousel with single native topic_tag, linkless main_post, ?utm_source=threads self_reply, alt_texts, and translation
            good_carousel = root / "good_carousel.json"
            good_carousel.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "carousel",
                        "content_language": "en",
                        "review_language": "zh-CN",
                        "brand_name": "CraftGrid",
                        "brand_domain": "example.test",
                        "account_tier": "warming",
                        "verified_urls": {"https://example.test/photo": 200},
                        "link_in_reply": True,
                        "has_third_party_watermark": False,
                        "media_paths": ["assets/s1.png", "assets/s2.png"],
                        "media_qa_passed": True,
                        "topic_tag": "Perler Beads",
                        "main_post": "Always wondered why photo-to-bead grids blur on 1 board until I put 29x29 next to 52x52 in CraftGrid. How big do you usually go for pet portraits?",
                        "self_reply": "Made free in the browser (1:1 printable PDF, no signup): https://example.test/photo?utm_source=threads",
                        "alt_texts": [
                            "Side-by-side comparison of an orange cat bead grid at 29x29 and 52x52.",
                            "Close-up of the 52x52 cat face showing clear eyes and nose detail.",
                        ],
                        "review_translation": {
                            "main_post": "一直好奇为什么单块板转拼豆照片总发糊，直到在 CraftGrid 把 29x29 和 52x52 放一起对比。大家做宠物拼豆一般做多大？",
                            "self_reply": "浏览器免登录免费导出 1:1 可打印 PDF：https://example.test/photo?utm_source=threads",
                        },
                    }
                ),
                encoding="utf-8",
            )
            res = run_py(CHECK_THREADS, "--file", str(good_carousel), "--for-publish")
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["metrics"]["topic_tag"], "Perler Beads")

            # 2. Invalid topic_tag ('.' and '&'), inline multi-hashtag wall, URL in main_post with link_in_reply=true, watermark, missing utm_source=threads
            bad = root / "bad.json"
            bad.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "carousel",
                        "content_language": "en",
                        "brand_name": "CraftGrid",
                        "brand_domain": "example.test",
                        "verified_urls": {"https://example.test/photo": 200},
                        "link_in_reply": True,
                        "has_third_party_watermark": True,
                        "media_paths": ["assets/s1.png"],
                        "media_qa_passed": False,
                        "topic_tag": "Perler & Beads.",
                        "main_post": "Game-changing tool! Check https://example.test/photo #perler #pixelart #diy",
                        "self_reply": "Try here: https://example.test/photo",
                    }
                ),
                encoding="utf-8",
            )
            bad_res = run_py(CHECK_THREADS, "--file", str(bad), "--for-publish", expect_ok=False)
            joined = "\n".join(bad_res["errors"])
            self.assertIn("has_third_party_watermark", joined)
            self.assertIn("'.' or '&'", joined)
            self.assertIn("inline #hashtag", joined)
            self.assertIn("at least 2 media items", joined)
            self.assertIn("media_qa_passed is false", joined)
            self.assertIn("main_post contains an external URL", joined)
            self.assertIn("missing utm_source=threads", joined)
            self.assertIn("game-changing", joined)

            # 3. 500-char limit & emoji UTF-8 byte-budget overflow (while BMP CJK 300 chars passes cleanly)
            cjk_ok = root / "cjk_ok.json"
            cjk_ok.write_text(
                json.dumps(
                    {
                        "format": "text-post",
                        "content_language": "zh-CN",
                        "main_post": "拼" * 300,
                    }
                ),
                encoding="utf-8",
            )
            self.assertTrue(run_py(CHECK_THREADS, "--file", str(cjk_ok))["ok"])

            emoji_overflow = root / "emoji_overflow.json"
            emoji_overflow.write_text(
                json.dumps(
                    {
                        "format": "text-post",
                        "content_language": "en",
                        "main_post": ("a" * 485) + ("🔥" * 5),  # 485 + 20 = 505 > 500
                    }
                ),
                encoding="utf-8",
            )
            eo_res = run_py(CHECK_THREADS, "--file", str(emoji_overflow), expect_ok=False)
            self.assertIn("exceeds 500-char Threads limit", "\n".join(eo_res["errors"]))

            # 4. Short chain (thread) & quote-post & listening-reply rules
            good_thread = root / "thread.json"
            good_thread.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "thread",
                        "content_language": "en",
                        "verified_urls": {"https://example.test/guide": 200},
                        "link_in_reply": True,
                        "posts": [
                            "Quick breakdown on why floor seats at domes often lose to front lower bowl.",
                            "In CraftGrid 3D, row 1 of section 113 sits ~2.4m above the crowd line.",
                        ],
                        "self_reply": "Full 3D angle comparison here: https://example.test/guide?utm_source=threads",
                    }
                ),
                encoding="utf-8",
            )
            self.assertTrue(run_py(CHECK_THREADS, "--file", str(good_thread))["ok"])

            bad_reply = root / "bad_reply.json"
            bad_reply.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "listening-reply",
                        "content_language": "en",
                        "verified_urls": {"https://example.test/photo": 200},
                        "replies": [
                            {
                                "target_post_url": "https://www.threads.com/@user1/post/DTh123456",
                                "target_summary": "Asked about cat bead sizes",
                                "link_requested": False,
                                "reply_text": "Check https://example.test/photo?utm_source=threads for a free grid!",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            br_res = run_py(CHECK_THREADS, "--file", str(bad_reply), expect_ok=False)
            self.assertIn("without link_requested=true", "\n".join(br_res["errors"]))

            good_quote = root / "good_quote.json"
            good_quote.write_text(
                json.dumps(
                    {
                        "format": "quote-post",
                        "content_language": "en",
                        "target_post_url": "https://m.threads.net/@concertfan/post/DTh999888?xmt=AQGz1",
                        "main_post": "Tested the exact same section in 3D and row 1 clears the standing floor cleanly.",
                    }
                ),
                encoding="utf-8",
            )
            self.assertTrue(run_py(CHECK_THREADS, "--file", str(good_quote))["ok"])

            # 5. P1/P2 regressions: JSON null handling, .jpeg/prose non-domain, topic_tag multi-# injection,
            # adjacent/CJK multi-hashtag bypass, brand_name inside URLs, --for-publish media QA on optional-media format,
            # native-video audio/duration/count, alt-text duplicate/mismatch, URL shortener, and cold-account warnings
            null_bad = root / "null_bad.json"
            null_bad.write_text(
                json.dumps(
                    {
                        "format": "text-post",
                        "content_language": "en",
                        "review_language": None,
                        "account_tier": None,
                        "main_post": None,
                        "self_reply": None,
                    }
                ),
                encoding="utf-8",
            )
            nb_res = run_py(CHECK_THREADS, "--file", str(null_bad), expect_ok=False)
            self.assertIn("main_post is required", "\n".join(nb_res["errors"]))
            self.assertNotIn("account_tier", "\n".join(nb_res["errors"]))
            self.assertNotIn("review_translation", "\n".join(nb_res["errors"]))

            prose_ok = root / "prose_ok.json"
            prose_ok.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "visual-post",
                        "content_language": "en",
                        "brand_name": "CraftGrid",
                        "verified_urls": {"https://example.test/craftgrid-guide": 200},
                        "link_in_reply": True,
                        "has_third_party_watermark": False,
                        "media_paths": ["assets/cat.png"],
                        "media_qa_passed": True,
                        "alt_text": "Orange tabby bead pattern preview.",
                        "main_post": "Exported cat.jpeg and photo.camera in CraftGrid using React.Components. Works.Usually way sharper.",
                        "self_reply": "Try CraftGrid free: https://example.test/craftgrid-guide?utm_source=threads",
                    }
                ),
                encoding="utf-8",
            )
            self.assertTrue(run_py(CHECK_THREADS, "--file", str(prose_ok), "--for-publish")["ok"])

            bypass_tags = root / "bypass_tags.json"
            bypass_tags.write_text(
                json.dumps(
                    {
                        "format": "text-post",
                        "content_language": "zh-CN",
                        "topic_tag": "#perler #pixelart",
                        "main_post": "效果对比，#拼豆，#像素画 还有 #perler#diy 和 ##double",
                    }
                ),
                encoding="utf-8",
            )
            bt_res = run_py(CHECK_THREADS, "--file", str(bypass_tags), expect_ok=False)
            bt_err = "\n".join(bt_res["errors"])
            self.assertIn("multiple '#' tags", bt_err)
            self.assertIn("malformed double-hash", bt_err)
            self.assertIn("inline #hashtag", bt_err)

            opt_media_bypass = root / "opt_media_bypass.json"
            opt_media_bypass.write_text(
                json.dumps(
                    {
                        "format": "quote-post",
                        "content_language": "en",
                        "account_tier": "cold",
                        "target_post_url": "https://www.threads.com/@user/post/DTh123 trailing garbage",
                        "media_paths": ["assets/proof.png"],
                        "main_post": "Check https://bit.ly/fake123",
                    }
                ),
                encoding="utf-8",
            )
            om_res = run_py(CHECK_THREADS, "--file", str(opt_media_bypass), "--for-publish", expect_ok=False)
            om_err = "\n".join(om_res["errors"])
            self.assertIn("target_post_url", om_err)
            self.assertIn("media_qa_passed must be true", om_err)
            self.assertIn("has_third_party_watermark=false", om_err)
            self.assertIn("URL shortener 'bit.ly'", om_err)
            self.assertIn("cold", "\n".join(om_res["warnings"]))

            bad_video = root / "bad_video.json"
            bad_video.write_text(
                json.dumps(
                    {
                        "format": "native-video",
                        "content_language": "en",
                        "has_audio": False,
                        "duration_sec": 360,
                        "media_paths": ["assets/a.mp4", "assets/b.mp4"],
                        "media_qa_passed": True,
                        "has_third_party_watermark": False,
                        "main_post": "Same copy.",
                        "alt_text": "Same copy.",
                    }
                ),
                encoding="utf-8",
            )
            bv_res = run_py(CHECK_THREADS, "--file", str(bad_video), "--for-publish", expect_ok=False)
            bv_err = "\n".join(bv_res["errors"])
            self.assertIn("has_audio=false", bv_err)
            self.assertIn("exceeds Threads 300s", bv_err)
            self.assertIn("expects 1 video file", bv_err)
            self.assertIn("duplicates post copy verbatim", bv_err)

    def test_platform_split_branding_dual_overlay_and_search_brand(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            pack_dir = root / "pack"
            pack_dir.mkdir()
            dummy_vid = pack_dir / "vid.png"
            make_tiny_png(dummy_vid, 1080, 1920)

            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "stagevp", "--origin", "https://stagevp.example")
            for ch, handle in (("x", "@maker"), ("tiktok", "@stage_tt"), ("instagram", "@stage_ig")):
                run_py(
                    PROMO_HUB,
                    "account-set", ch,
                    "--workspace", str(ws),
                    "--login-account", handle,
                    "--target-handle", handle,
                    "--channel-mode", "dedicated-account",
                )

            # 1. pack.json validates search_brand must be domain-free
            pack = run_py(PROMO_HUB, "schema")
            pack["brand_name"] = "Stage Viewpoint"
            pack["search_brand"] = "stagevp.example"
            pack["primary_url"] = "https://stagevp.example/arena"
            pack["verified_urls"] = {"https://stagevp.example/arena": 200}
            pack["media"] = {
                "assets": [
                    {
                        "id": "v9-web",
                        "role": "primary_video",
                        "tier": "video_9x16",
                        "path": str(dummy_vid),
                        "has_audio": True,
                        "ocr_domain_free": False,
                        "qa_passed": True,
                    }
                ],
                "shotlist": [],
            }
            pf = pack_dir / "pack.json"
            pf.write_text(json.dumps(pack), encoding="utf-8")
            bad_sb = run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media", expect_ok=False)
            self.assertIn("domain-free searchable token", "\n".join(bad_sb["errors"]))

            # Valid domain-free search_brand passes validate-pack
            pack["search_brand"] = "StageVP"
            pf.write_text(json.dumps(pack), encoding="utf-8")
            self.assertTrue(run_py(PROMO_HUB, "validate-pack", "--file", str(pf), "--strict-media")["ok"])

            # 2. Split 9:16 gate: domain-visible variant passes X, fails closed on TikTok until domain-free twin exists
            x_ok = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-17-x-web",
                "--topic-key", "arena-split",
                "--channel", "x",
                "--format", "native-video",
                "--canonical-url", "https://stagevp.example/arena",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
            )
            self.assertEqual(x_ok["dispatch"]["status"], "send-pending")

            tt_blocked = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-17-tt-nodomain",
                "--topic-key", "arena-split",
                "--channel", "tiktok",
                "--format", "video",
                "--canonical-url", "https://stagevp.example/arena",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
                expect_ok=False,
            )
            self.assertIn("Fail-closed media gate", tt_blocked["error"])

            pack["media"]["assets"].append(
                {
                    "id": "v9-social",
                    "role": "primary_video",
                    "tier": "video_9x16",
                    "path": str(dummy_vid),
                    "has_audio": True,
                    "ocr_domain_free": True,
                    "qa_passed": True,
                }
            )
            pf.write_text(json.dumps(pack), encoding="utf-8")
            tt_ok = run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "2026-12-17-tt-nodomain",
                "--topic-key", "arena-split",
                "--channel", "tiktok",
                "--format", "video",
                "--canonical-url", "https://stagevp.example/arena",
                "--status", "send-pending",
                "--pack-dir", str(pack_dir),
            )
            self.assertEqual(tt_ok["dispatch"]["status"], "send-pending")

            # 3. check_tiktok.py honors search_brand organically on Line 1 or Line 2, warns on missing brand or Line-1 profile-pointer clutter, and blocks .com in search_brand
            tt_base = {
                "synthetic": True,
                "format": "video",
                "content_language": "en",
                "brand_name": "Stage Viewpoint",
                "search_brand": "StageVP",
                "brand_domain": "stagevp.example",
                "verified_urls": {"https://stagevp.example/arena": 200},
                "bio_link_active": False,
                "has_audio": True,
                "duration_sec": 24,
                "media_paths": ["assets/demo-9x16-social.mp4"],
                "media_qa_passed": True,
                "ai_modified": False,
                "ai_realistic_media": False,
                "caption": "Upper U7 is 20m closer than Lower Sec 1 (Google \"StageVP\")\n\n#concertseats #seatview",
            }
            ttf = root / "tt.json"
            ttf.write_text(json.dumps(tt_base), encoding="utf-8")
            tt_pass = run_py(CHECK_TT, "--file", str(ttf), "--for-publish")
            self.assertTrue(tt_pass["ok"])
            self.assertEqual(tt_pass["warnings"], [])
            self.assertTrue(tt_pass["metrics"]["brand_in_first_line"])

            tt_below = dict(tt_base, caption="Upper U7 is 20m closer than Lower Sec 1\n\n3D view: StageVP\n\n#concertseats")
            ttf.write_text(json.dumps(tt_below), encoding="utf-8")
            tt_l2_ok = run_py(CHECK_TT, "--file", str(ttf), "--for-publish")
            self.assertTrue(tt_l2_ok["ok"])
            self.assertTrue(tt_l2_ok["metrics"]["brand_in_caption"])
            self.assertEqual(tt_l2_ok["warnings"], [])

            tt_missing_brand = dict(tt_base, caption="Upper U7 is 20m closer than Lower Sec 1\n\n#concertseats")
            ttf.write_text(json.dumps(tt_missing_brand), encoding="utf-8")
            tt_warn = run_py(CHECK_TT, "--file", str(ttf), "--for-publish")
            self.assertTrue(tt_warn["ok"])
            self.assertTrue(any("does not mention plain search_brand 'StageVP'" in w for w in tt_warn["warnings"]))

            tt_bad_sb = dict(tt_base, search_brand="stagevp.com")
            ttf.write_text(json.dumps(tt_bad_sb), encoding="utf-8")
            tt_err = run_py(CHECK_TT, "--file", str(ttf), "--for-publish", expect_ok=False)
            self.assertIn("search_brand: contains bare domain", "\n".join(tt_err["errors"]))

            # 4. check_instagram.py enforces search_brand domain-free, combined spam cap, and first_comment block
            ig_base = {
                "synthetic": True,
                "format": "carousel",
                "content_language": "en",
                "brand_name": "Stage Viewpoint",
                "search_brand": "StageVP",
                "brand_domain": "stagevp.example",
                "account_tier": "cold",
                "bio_link_active": False,
                "has_third_party_watermark": False,
                "media_paths": ["assets/s1.png", "assets/s2.png"],
                "media_qa_passed": True,
                "ai_modified": False,
                "ai_realistic_media": False,
                "caption": "Upper U7 beats Lower Sec 1 by 20m — Google \"StageVP\" free.\n\n#concertseats #seatview",
                "alt_texts": ["3D arena comparison slide 1.", "3D arena comparison slide 2."],
            }
            igf = root / "ig.json"
            igf.write_text(json.dumps(ig_base), encoding="utf-8")
            ig_ok = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_ok["ok"])
            self.assertEqual(ig_ok["warnings"], [])

            ig_bad_sb = dict(ig_base, search_brand="stagevp.com")
            igf.write_text(json.dumps(ig_bad_sb), encoding="utf-8")
            ig_sb_err = run_py(CHECK_IG, "--file", str(igf), "--for-publish", expect_ok=False)
            self.assertIn("search_brand: contains bare domain", "\n".join(ig_sb_err["errors"]))

            ig_spam = dict(
                ig_base,
                caption="Stage Viewpoint beats guesses. Try StageVP free on Stage Viewpoint!\n\n#seatview",
                first_comment="Google StageVP!",
            )
            igf.write_text(json.dumps(ig_spam), encoding="utf-8")
            ig_err = run_py(CHECK_IG, "--file", str(igf), "--for-publish", expect_ok=False)
            ig_err_text = "\n".join(ig_err["errors"])
            self.assertIn("repeats brand_name", ig_err_text)
            self.assertIn("first_comment repeats brand_name", ig_err_text)

            # 5. Live Google SERP gate blocks Google-search CTAs when search_brand_serp_verified is false and allows profile pointers
            tt_serp_bad = dict(
                tt_base,
                search_brand_serp_verified=False,
                on_screen_text=["StageVP", 'Search "StageVP" on Google'],
            )
            ttf.write_text(json.dumps(tt_serp_bad), encoding="utf-8")
            tt_serp_err = run_py(CHECK_TT, "--file", str(ttf), "--for-publish", expect_ok=False)
            tt_serp_text = "\n".join(tt_serp_err["errors"])
            self.assertIn("caption directs viewers to Google the brand", tt_serp_text)
            self.assertIn("on_screen_text[1]: directs viewers to Google the brand", tt_serp_text)

            tt_serp_ok = dict(
                tt_base,
                search_brand_serp_verified=False,
                on_screen_text=["StageVP", "StageVP · Tool on my profile"],
                caption="Upper U7 is 20m closer than Lower Sec 1 👀 (3D view: StageVP)\n\n#concertseats #seatview",
            )
            ttf.write_text(json.dumps(tt_serp_ok), encoding="utf-8")
            tt_serp_pass = run_py(CHECK_TT, "--file", str(ttf), "--for-publish")
            self.assertTrue(tt_serp_pass["ok"])
            self.assertEqual(tt_serp_pass["warnings"], [])

            ig_serp_bad = dict(ig_base, search_brand_serp_verified=False)
            igf.write_text(json.dumps(ig_serp_bad), encoding="utf-8")
            ig_serp_err = run_py(CHECK_IG, "--file", str(igf), "--for-publish", expect_ok=False)
            self.assertIn("caption: directs viewers to Google the brand", "\n".join(ig_serp_err["errors"]))

            ig_serp_ok = dict(
                ig_base,
                search_brand_serp_verified=False,
                caption="Upper U7 beats Lower Sec 1 by 20m — swipe for the 3D view.\n\nChecked free on StageVP.\n\n#concertseats #seatview",
            )
            igf.write_text(json.dumps(ig_serp_ok), encoding="utf-8")
            ig_serp_pass = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_serp_pass["ok"])
            self.assertEqual(ig_serp_pass["warnings"], [])

            ig_line1_ad = dict(
                ig_base,
                search_brand_serp_verified=False,
                caption="Upper U7 beats Lower Sec 1 on StageVP (tool on my profile).\n\n#concertseats #seatview",
            )
            igf.write_text(json.dumps(ig_line1_ad), encoding="utf-8")
            ig_l1_warn = run_py(CHECK_IG, "--file", str(igf), "--for-publish")
            self.assertTrue(ig_l1_warn["ok"])
            self.assertTrue(any("profile-pointer promo cue" in w for w in ig_l1_warn["warnings"]))

    def test_probe_media_detects_stutter_and_blend_ghosting(self):
        import shutil
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            self.skipTest("ffmpeg is required to test probe-media motion QA")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Generate a detailed textured pattern panning smoothly at true 30fps with silent AAC audio (6s)
            true30 = root / "true30.mp4"
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-v", "error",
                    "-f", "lavfi", "-i", "mandelbrot=size=640x360:rate=30:maxiter=40",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "5.5",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest",
                    str(true30),
                ],
                check=True,
            )
            # 1. True smooth 30fps passes cleanly with zero motion warnings
            p_ok = run_py(PROMO_HUB, "probe-media", "--file", str(true30))
            self.assertTrue(p_ok["ok"])
            self.assertEqual(p_ok["warnings"], [], f"Unexpected warnings on smooth 30fps clip: {p_ok['warnings']}")
            self.assertIsNotNone(p_ok["video_bitrate_kbps"])
            self.assertIsNotNone(p_ok["motion_qa"])
            self.assertGreaterEqual(p_ok["motion_qa"]["active_windows"], 1)
            self.assertGreaterEqual(p_ok["motion_qa"]["effective_active_fps"], 24.0)

            # 2. 6fps duplicated to 30fps triggers interleaved duplicate/dropped frame warning
            dup6 = root / "dup6.mp4"
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-v", "error",
                    "-i", str(true30),
                    "-vf", "fps=6,fps=30",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy",
                    str(dup6),
                ],
                check=True,
            )
            p_dup = run_py(PROMO_HUB, "probe-media", "--file", str(dup6))
            self.assertTrue(p_dup["ok"])
            self.assertTrue(
                any("duplicate/dropped frames" in w for w in p_dup["warnings"]),
                f"Expected duplicate-frame warning, got: {p_dup['warnings']}",
            )

            # 3. 6fps upsampled via ffmpeg 'framerate' linear alpha-blending triggers blend-ghosting warning
            blend6 = root / "blend6.mp4"
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-v", "error",
                    "-i", str(true30),
                    "-vf", "fps=6,framerate=fps=30:interp_start=0:interp_end=255:scene=100",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy",
                    str(blend6),
                ],
                check=True,
            )
            p_blend = run_py(PROMO_HUB, "probe-media", "--file", str(blend6))
            self.assertTrue(p_blend["ok"])
            self.assertTrue(
                any("frame-blending ghosting/judder" in w for w in p_blend["warnings"]),
                f"Expected frame-blending ghosting warning, got: {p_blend['warnings']}",
            )

            # 4. Smooth 30fps followed by an intentional 2.0s static end-card hold must NOT false-positive
            hold_end = root / "smooth_then_hold.mp4"
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-v", "error",
                    "-i", str(true30),
                    "-vf", "trim=0:3.5,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2.0",
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-t", "5.5",
                    str(hold_end),
                ],
                check=True,
            )
            p_hold = run_py(PROMO_HUB, "probe-media", "--file", str(hold_end))
            self.assertTrue(p_hold["ok"])
            self.assertEqual(p_hold["warnings"], [], f"False-positive warning on smooth+static-hold clip: {p_hold['warnings']}")

    def test_viral_compose_audio_modes_format_cooldown_and_anti_slop_gates(self):
        import shutil
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            self.skipTest("ffmpeg is required for viral composer and anti-slop tests")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. Generate two contrasting 30fps test video clips (reddish dark vs bright cyan motion)
            clip_a = root / "clip_a.mp4"
            clip_b = root / "clip_b.mp4"
            subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=30:duration=3.0", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip_a)],
                check=True,
            )
            subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-f", "lavfi", "-i", "mandelbrot=size=540x960:rate=30:maxiter=30", "-t", "3.0", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip_b)],
                check=True,
            )

            # 2. Anti-slop validator MUST fail closed on ALL-CAPS corporate headers & >1.0s closing billboards
            slop_spec = root / "slop.json"
            slop_spec.write_text(
                json.dumps(
                    {
                        "width": 540,
                        "height": 960,
                        "fps": 30,
                        "profile": "viral-short",
                        "clips": [{"type": "shot", "video": str(clip_a), "duration_sec": 2.0}],
                        "stickers": [
                            {"text": "STOP LOSING YOUR PLACE ON BEAD GRIDS", "start": 0.0, "end": 1.5},
                            {"text": "Brand", "role": "outro_card", "start": 0.5, "end": 2.0},
                            {"text": "Pick one 👇", "start": 0.0, "end": 1.0},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            slop_res = run_py(COMPOSE_SHORT, "--spec", str(slop_spec), "--out", str(root / "slop.mp4"), expect_ok=False)
            self.assertFalse(slop_res["ok"])
            self.assertGreaterEqual(len(slop_res["anti_slop_errors"]), 3)
            self.assertTrue(any("tofu box" in e for e in slop_res["anti_slop_errors"]))

            # 3. Clean kinetic viral spec (shot + impact_punch + wipe_reveal + split_slam + flash transition + native pill stickers)
            audio_wav = root / "viral-mix.wav"
            ev_json = root / "events.json"
            ev_json.write_text(
                json.dumps(
                    {
                        "bpm": 124,
                        "dropSec": 1.6,
                        "events": [
                            {"type": "riser", "timeSec": 1.0, "durationSec": 0.6, "amp": 0.5},
                            {"type": "boom", "timeSec": 1.6, "amp": 0.85},
                            {"type": "whip", "timeSec": 3.4, "amp": 0.6},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            run_py(MIX_AUDIO, "--mode", "sfx-impact", "--duration", "5.8", "--events", str(ev_json), "--loop", "--out", str(audio_wav))

            good_spec = root / "viral.json"
            good_spec.write_text(
                json.dumps(
                    {
                        "width": 540,
                        "height": 960,
                        "fps": 30,
                        "grade": "concert-hdr",
                        "profile": "viral-short",
                        "clips": [
                            {"type": "shot", "video": str(clip_a), "duration_sec": 1.7, "impact_punch": 0.8, "crop_zoom": {"start": 1.0, "end": 1.12}},
                            {"type": "wipe_reveal", "before": {"video": str(clip_a)}, "after": {"video": str(clip_b)}, "duration_sec": 2.0, "direction": "left_to_right", "hold_in_sec": 0.25, "sweep_dur_sec": 1.1},
                            {"type": "split_slam", "top": {"video": str(clip_a), "crop_y": 0.6}, "bottom": {"video": str(clip_b), "crop_y": 0.55}, "duration_sec": 2.0, "slam_at_sec": 0.3},
                        ],
                        "transitions": [{"type": "hard"}, {"type": "flash", "duration_sec": 0.14}],
                        "stickers": [
                            {"style": "pill_light", "text": "Paid floor prices for THIS?", "accent_text": "THIS?", "accent_color": "#FB7185", "font_size": 52, "start": 0.0, "end": 1.5, "y": 240},
                            {"style": "verdict_good", "text": "Sec 109 · 12m closer", "start": 2.2, "end": 3.6, "y": 240},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            viral_mp4 = root / "viral.mp4"
            comp_res = run_py(COMPOSE_SHORT, "--spec", str(good_spec), "--audio", str(audio_wav), "--out", str(viral_mp4))
            self.assertTrue(comp_res["ok"] and viral_mp4.is_file())

            # Verify mix_audio.py accepts build_video_timeline.py's 'sfxEvents' / 'cut' schema AND platform-native foley passes probe-media cleanly
            tl_compat = root / "tl-compat.json"
            tl_compat.write_text(json.dumps({"sfxEvents": [{"type": "cut", "timeSec": 1.5, "amp": 0.3}]}), encoding="utf-8")
            pn_foley = root / "pn-foley.wav"
            pn_mix = run_py(MIX_AUDIO, "--mode", "platform-native", "--duration", "5.5", "--events", str(tl_compat), "--out", str(pn_foley))
            self.assertTrue(pn_mix["ok"] and pn_mix["event_count"] == 1)
            pn_mp4 = root / "pn-foley.mp4"
            run_py(COMPOSE_SHORT, "--spec", str(good_spec), "--audio", str(pn_foley), "--out", str(pn_mp4))
            probe_pn = run_py(PROMO_HUB, "probe-media", "--file", str(pn_mp4), "--audio-mode", "platform-native")
            self.assertTrue(probe_pn["ok"])
            self.assertEqual(probe_pn["warnings"], [], f"platform-native foley should not trigger dead-air warnings: {probe_pn['warnings']}")

            # Verify strict cross-linter audio_mode gates (platform-native requires sound_track even when has_audio=true; youtube/video rejects platform-native)
            tt_pn_nosound = root / "tt-pn-nosound.json"
            tt_pn_nosound.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "video",
                        "verified_urls": {"https://stagevp.example/tool": 200},
                        "has_audio": True,
                        "audio_mode": "platform-native",
                        "media_paths": [str(pn_mp4)],
                        "media_qa_passed": True,
                        "ai_modified": False,
                        "caption": "Floor vs Sec 109 #seatview",
                    }
                ),
                encoding="utf-8",
            )
            tt_bad = run_py(CHECK_TT, "--file", str(tt_pn_nosound), "--for-publish", expect_ok=False)
            self.assertTrue(any("sound_track" in e for e in tt_bad["errors"]))

            yt_16_pn = root / "yt-16-pn.json"
            yt_16_pn.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "video",
                        "verified_urls": {"https://stagevp.example/tool": 200},
                        "duration_sec": 75,
                        "has_audio": True,
                        "audio_mode": "platform-native",
                        "media_path": str(viral_mp4),
                        "media_qa_passed": True,
                        "title": "Metro Dome Floor vs Lower Bowl",
                        "description": "Compare seats: https://stagevp.example/tool?utm_source=youtube\n\n0:00 Intro\n0:25 Floor\n0:50 Lower",
                    }
                ),
                encoding="utf-8",
            )
            yt_bad = run_py(CHECK_YT, "--file", str(yt_16_pn), "--for-publish", expect_ok=False)
            self.assertTrue(any("audio_mode='embedded'" in e for e in yt_bad["errors"]))

            qa_frames = root / "viral-qa"
            probe_v = run_py(PROMO_HUB, "probe-media", "--file", str(viral_mp4), "--extract-frames", str(qa_frames), "--count", "6")
            self.assertTrue(probe_v["ok"])
            self.assertEqual(probe_v["warnings"], [], f"Unexpected warnings on kinetic viral short: {probe_v['warnings']}")
            self.assertEqual(len(probe_v["extracted_frames"]), 6)
            self.assertGreaterEqual(probe_v["pacing_qa"]["cut_count"], 1)

            # 4. Muted-native X video & platform-native TikTok/IG/Shorts audio_mode gates
            muted_mp4 = root / "x-muted.mp4"
            run_py(COMPOSE_SHORT, "--spec", str(good_spec), "--out", str(muted_mp4))
            probe_muted = run_py(PROMO_HUB, "probe-media", "--file", str(muted_mp4), "--audio-mode", "muted-native")
            self.assertTrue(probe_muted["ok"] and not probe_muted["has_audio"])
            self.assertEqual(probe_muted["warnings"], [], f"Muted-native probe should not warn on missing audio: {probe_muted['warnings']}")

            # Platform linter checks for platform-native & comment-curiosity & muted-native
            tt_pn = root / "tiktok-pn.json"
            tt_pn.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "video",
                        "brand_name": "Stage Viewpoint",
                        "search_brand": "StageVP",
                        "conversion_mode": "comment-curiosity",
                        "verified_urls": {"https://stagevp.example/tool": 200},
                        "has_audio": False,
                        "audio_mode": "platform-native",
                        "sound_track": "TikTok Commercial bass drop",
                        "duration_sec": 12,
                        "media_paths": [str(muted_mp4)],
                        "media_qa_passed": True,
                        "ai_modified": False,
                        "ai_realistic_media": False,
                        "caption": "Be honest — floor or Sec 109 after seeing this? 💀\n\n#concertseats #seatview",
                    }
                ),
                encoding="utf-8",
            )
            tt_res = run_py(CHECK_TT, "--file", str(tt_pn), "--for-publish")
            self.assertTrue(tt_res["ok"])
            self.assertEqual(tt_res["warnings"], [], f"comment-curiosity should not warn on missing brand_in_caption: {tt_res['warnings']}")

            th_muted = root / "threads-muted.json"
            th_muted.write_text(
                json.dumps(
                    {
                        "synthetic": True,
                        "format": "native-video",
                        "brand_name": "StageVP",
                        "verified_urls": {"https://stagevp.example/tool": 200},
                        "has_audio": False,
                        "audio_mode": "muted-native",
                        "has_third_party_watermark": False,
                        "media_path": str(muted_mp4),
                        "media_qa_passed": True,
                        "duration_sec": 12,
                        "main_post": "Watched Back Floor 7 vs Lower 109 side by side on StageVP — wild how much closer lower bowl actually is.",
                        "alt_text": "Animated split-wipe 3D comparison of Back Floor 7 behind standing heads versus elevated Lower Tier 109.",
                    }
                ),
                encoding="utf-8",
            )
            th_res = run_py(CHECK_THREADS, "--file", str(th_muted), "--for-publish")
            self.assertTrue(th_res["ok"])

            # 5. Format-scoped cooldown allows YouTube Shorts to bridge immediately to a newly published 16:9 video on the same URL
            ws = root / "ws"
            run_py(PROMO_HUB, "init", "--workspace", str(ws), "--project", "stagevp", "--origin", "https://stagevp.example")
            run_py(
                PROMO_HUB,
                "account-set",
                "youtube",
                "--workspace", str(ws),
                "--login-account", "owner@example.test",
                "--target-handle", "@stagevp",
                "--target-id", "UC123456",
            )
            run_py(
                PROMO_HUB,
                "record-dispatch",
                "--workspace", str(ws),
                "--dispatch-key", "yt-geo-1",
                "--topic-key", "detroit-show",
                "--channel", "youtube",
                "--format", "video",
                "--canonical-url", "https://stagevp.example/detroit",
                "--status", "send-pending",
            )
            chk_same = run_py(
                PROMO_HUB,
                "check-candidate",
                "--workspace", str(ws),
                "--topic-key", "detroit-show",
                "--url", "https://stagevp.example/detroit",
                "--channel", "youtube",
                "--format", "video",
            )
            self.assertFalse(chk_same["eligible"])
            chk_bridge = run_py(
                PROMO_HUB,
                "check-candidate",
                "--workspace", str(ws),
                "--topic-key", "detroit-show",
                "--url", "https://stagevp.example/detroit",
                "--channel", "youtube",
                "--format", "shorts",
            )
            self.assertTrue(chk_bridge["eligible"])

            # 6. Studio-groove audio + HTML5/Chrome render_kinetic_video.mjs end-to-end & anti-slop gate
            groove_ev = root / "groove-events.json"
            groove_ev.write_text(
                json.dumps(
                    {
                        "bpm": 124,
                        "dropSec": 1.0,
                        "events": [
                            {"type": "stamp", "timeSec": 0.4, "amp": 0.9},
                            {"type": "click", "timeSec": 1.2, "amp": 0.8},
                            {"type": "boom", "timeSec": 2.0, "amp": 0.9},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            groove_wav = root / "studio-groove.wav"
            g_res = run_py(
                MIX_AUDIO,
                "--mode", "studio-groove",
                "--duration", "5.3",
                "--events", str(groove_ev),
                "--loop",
                "--out", str(groove_wav),
            )
            self.assertTrue(g_res["ok"] and groove_wav.is_file())

            node_bin = shutil.which("node")
            chrome_bin = next(
                (
                    p
                    for p in (
                        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                        "/Applications/Chromium.app/Contents/MacOS/Chromium",
                        shutil.which("google-chrome"),
                        shutil.which("chromium"),
                    )
                    if p and Path(p).is_file()
                ),
                None,
            )
            if node_bin and chrome_bin:
                # Anti-slop gate rejects 3+ word ALL-CAPS corporate headers and >2 concurrent overlay zones
                bad_kin = root / "bad-kinetic.json"
                bad_kin.write_text(
                    json.dumps(
                        {
                            "width": 540,
                            "height": 960,
                            "fps": 30,
                            "scenes": [
                                {
                                    "type": "callout_zoom",
                                    "duration_sec": 1.8,
                                    "bubble": "STOP LOSING PLACE",
                                    "badge": "EXTRA BADGE HERE",
                                    "brand_chip": "thirdzone.test",
                                    "media": {"video": str(clip_a)},
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                bad_proc = subprocess.run(
                    [node_bin, str(RENDER_KINETIC), "--spec", str(bad_kin), "--out", str(root / "bad-k.mp4")],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(bad_proc.returncode, 0)
                self.assertIn("anti_slop_errors", bad_proc.stderr)
                self.assertIn("overlay text zones", bad_proc.stderr)

                # Clean 3-scene kinetic render (editorial_poster + ui_cursor_dive + split_verdict, >=5s, whip_left overlap)
                ui_png = root / "ui-mock.png"
                make_tiny_png(ui_png, 540, 960)
                good_kin = root / "good-kinetic.json"
                good_kin.write_text(
                    json.dumps(
                        {
                            "width": 540,
                            "height": 960,
                            "fps": 30,
                            "grade": "concert-hdr",
                            "profile": "viral-short",
                            "scenes": [
                                {
                                    "type": "editorial_poster",
                                    "palette": "paper",
                                    "duration_sec": 1.8,
                                    "top_text": "Paid $2,032",
                                    "top_accent": "$2,032",
                                    "bottom_text": "for THIS?!",
                                    "arrows": "spin",
                                    "stamp": {"text": "COOKED", "at_sec": 0.4},
                                    "media": {"video": str(clip_a)},
                                },
                                {
                                    "type": "ui_cursor_dive",
                                    "duration_sec": 1.8,
                                    "click_x": 0.6,
                                    "click_y": 0.45,
                                    "click_at_sec": 0.6,
                                    "click_badge": "Sec 109 ✓",
                                    "ui": {"image": str(ui_png)},
                                },
                                {
                                    "type": "split_verdict",
                                    "duration_sec": 1.8,
                                    "slam_at_sec": 0.25,
                                    "top_badge": "Floor 7 ✕",
                                    "bottom_badge": "Sec 109 ✓",
                                    "bubble": {"text": "Which one? 👇", "y": 480, "font_size": 30},
                                    "top": {"video": str(clip_a), "crop_y": 0.6},
                                    "bottom": {"video": str(clip_b), "crop_y": 0.55},
                                },
                            ],
                            "transitions": [
                                {"type": "flash", "duration_sec": 0.12},
                                {"type": "whip_left", "duration_sec": 0.14},
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                kin_mp4 = root / "kinetic.mp4"
                ok_proc = subprocess.run(
                    [node_bin, str(RENDER_KINETIC), "--spec", str(good_kin), "--audio", str(groove_wav), "--out", str(kin_mp4)],
                    capture_output=True,
                    text=True,
                    timeout=90,
                )
                self.assertEqual(ok_proc.returncode, 0, f"render_kinetic_video failed: {ok_proc.stderr}")
                kin_res = json.loads(ok_proc.stdout)
                self.assertTrue(kin_res["ok"] and kin_mp4.is_file())
                kin_probe = run_py(PROMO_HUB, "probe-media", "--file", str(kin_mp4), "--audio-mode", "embedded")
                self.assertTrue(kin_probe["ok"])
                self.assertEqual(kin_probe["warnings"], [], f"Kinetic probe warnings: {kin_probe['warnings']}")


if __name__ == "__main__":
    unittest.main()
