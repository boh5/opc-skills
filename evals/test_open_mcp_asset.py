"""Deterministic tests for open-mcp-asset pre-publish auditor (scripts/audit_asset.py)."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = REPO_ROOT / "skills" / "open-mcp-asset" / "scripts" / "audit_asset.py"


def run_auditor(*args: str, expect_ok: bool = True) -> dict:
    proc = subprocess.run(
        [sys.executable, str(AUDIT_SCRIPT), *args],
        capture_output=True,
        text=True,
    )
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"Expected exit 0 for {args}, got {proc.returncode}\nstdout={proc.stdout}\nstderr={proc.stderr}"
        )
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(f"Expected non-zero exit for {args}, got stdout={proc.stdout}")
    return json.loads(proc.stdout)


def make_valid_repo(root: Path, base_url: str = "https://gridcraft.example") -> None:
    (root / "bin").mkdir(parents=True, exist_ok=True)
    (root / "data" / "json").mkdir(parents=True, exist_ok=True)
    (root / "i18n").mkdir(parents=True, exist_ok=True)

    (root / "bin" / "gridcraft-specs.js").write_text(
        "#!/usr/bin/env node\nconsole.error('ready');\n", encoding="utf-8"
    )
    (root / "data" / "json" / "palettes.json").write_text(
        json.dumps({"id": "alpha", "colors": [{"code": "A1", "hex": "#FFFFFF"}]}),
        encoding="utf-8",
    )
    (root / "package.json").write_text(
        json.dumps(
            {
                "name": "gridcraft-specs",
                "version": "1.0.0",
                "description": "Clean open palettes and stdio MCP server.",
                "keywords": ["craft", "open-data", "mcp", "mcp-server"],
                "homepage": f"{base_url}/",
                "repository": {
                    "type": "git",
                    "url": "git+https://github.com/gridcraft/gridcraft-specs.git",
                },
                "license": "(MIT AND CC-BY-4.0)",
                "mcpName": "io.github.gridcraft/gridcraft-specs",
                "bin": {"gridcraft-specs": "bin/gridcraft-specs.js"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (root / "server.json").write_text(
        json.dumps(
            {
                "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
                "name": "io.github.gridcraft/gridcraft-specs",
                "title": "GridCraft Specs",
                "description": "Look up calibrated palettes and calculate pegboard sizes.",
                "websiteUrl": f"{base_url}/",
                "repository": {
                    "url": "https://github.com/gridcraft/gridcraft-specs",
                    "source": "github",
                },
                "version": "1.0.0",
                "packages": [
                    {
                        "registryType": "npm",
                        "identifier": "gridcraft-specs",
                        "version": "1.0.0",
                        "transport": {"type": "stdio"},
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (root / "LICENSE-DATA.md").write_text(
        f"Original data licensed under CC BY 4.0.\nCredit: GridCraft ({base_url}/)\n",
        encoding="utf-8",
    )
    (root / "SOURCES.md").write_text(
        "# Sources\n\n- `palettes.json`: measured first-party compilation.\n",
        encoding="utf-8",
    )
    (root / "i18n" / "README.zh-CN.md").write_text(
        f"# GridCraft 开放色卡\n\n- [色卡表]({base_url}/zh-CN/tools/palettes)\n",
        encoding="utf-8",
    )
    (root / "README.md").write_text(
        f"# GridCraft Specs\n\n"
        f"[简体中文](i18n/README.zh-CN.md)\n\n"
        f"| Dataset | File | Tool |\n"
        f"| --- | --- | --- |\n"
        f"| Alpha | [JSON](data/json/palettes.json) | [Alpha Color Chart]({base_url}/tools/alpha-chart) |\n",
        encoding="utf-8",
    )


class _LiveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/tools/alpha-chart", "/zh-CN/tools/palettes") or self.path.startswith("/items/"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b'<html><head><title>GridCraft Tool</title><meta name="robots" content="index,follow"></head><body>OK</body></html>'
            )
        elif self.path == "/tools/broken":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><head><title>404 Not Found</title></head><body>Missing</body></html>")
        elif self.path == "/tools/noindex-meta":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(
                b'<html><head><title>Hidden Tool</title><meta content="noindex, nofollow" name="robots"/></head><body>Hidden</body></html>'
            )
        elif self.path == "/tools/noindex-header":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("X-Robots-Tag", "noindex, noarchive")
            self.end_headers()
            self.wfile.write(b"<html><head><title>Header Noindex</title></head><body>Hidden</body></html>")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


class OpenMcpAssetAuditorTest(unittest.TestCase):
    def test_valid_dual_licensed_repo_passes_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_repo(root)
            report = run_auditor(str(root), "--strict", expect_ok=True)
            self.assertTrue(report["ok"])
            self.assertEqual(report["errors"], [])
            self.assertEqual(report["warnings"], [])
            self.assertEqual(report["mcp_name"], "io.github.gridcraft/gridcraft-specs")
            self.assertEqual(report["i18n_readmes"], ["README.zh-CN.md"])

    def test_lean_mit_mvp_without_data_passes_strict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            (root / "bin" / "grid-calc.js").write_text(
                "#!/usr/bin/env node\nconsole.error('ready');\n", encoding="utf-8"
            )
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "name": "grid-calc-mcp",
                        "version": "1.0.0",
                        "description": "Minimal grid size calculator stdio MCP.",
                        "keywords": ["craft", "mcp", "mcp-server"],
                        "homepage": "https://gridcraft.example/",
                        "repository": {
                            "type": "git",
                            "url": "git+https://github.com/gridcraft/grid-calc-mcp.git",
                        },
                        "license": "MIT",
                        "mcpName": "io.github.gridcraft/grid-calc-mcp",
                        "bin": {"grid-calc-mcp": "bin/grid-calc.js"},
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            (root / "server.json").write_text(
                json.dumps(
                    {
                        "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
                        "name": "io.github.gridcraft/grid-calc-mcp",
                        "title": "Grid Calc MCP",
                        "description": "Calculate grid board counts and physical dimensions.",
                        "websiteUrl": "https://gridcraft.example/",
                        "repository": {
                            "url": "https://github.com/gridcraft/grid-calc-mcp",
                            "source": "github",
                        },
                        "version": "1.0.0",
                        "packages": [
                            {
                                "registryType": "npm",
                                "identifier": "grid-calc-mcp",
                                "version": "1.0.0",
                                "transport": {"type": "stdio"},
                            }
                        ],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            (root / "LICENSE").write_text("MIT License\n", encoding="utf-8")
            (root / "README.md").write_text(
                "# Grid Calc MCP\n\n"
                "- [Pegboard Size Calculator](https://gridcraft.example/tools/pegboard-size)\n"
                "- [Cross-Stitch Size Calculator](https://gridcraft.example/tools/cross-stitch-size)\n",
                encoding="utf-8",
            )
            report = run_auditor(str(root), "--strict", expect_ok=True)
            self.assertTrue(report["ok"])
            self.assertEqual(report["errors"], [])
            self.assertEqual(report["warnings"], [])

    def test_catches_manifest_mismatch_shebang_utm_and_missing_data_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_repo(root)
            # Break server.json name + version
            srv = json.loads((root / "server.json").read_text(encoding="utf-8"))
            srv["name"] = "io.github.gridcraft/wrong-name"
            srv["version"] = "1.0.1"
            (root / "server.json").write_text(json.dumps(srv), encoding="utf-8")
            # Remove shebang
            (root / "bin" / "gridcraft-specs.js").write_text("console.error('no shebang');\n", encoding="utf-8")
            # Delete LICENSE-DATA.md
            (root / "LICENSE-DATA.md").unlink()
            # Inject UTM + broken relative link in README
            (root / "README.md").write_text(
                "# Bad\n[Site](https://gridcraft.example/?utm_source=github)\n[Missing](data/missing.json)\n",
                encoding="utf-8",
            )
            report = run_auditor(str(root), expect_ok=False)
            joined = "\n".join(report["errors"])
            self.assertIn("Namespace mismatch", joined)
            self.assertIn("Version mismatch", joined)
            self.assertIn("#!/usr/bin/env node", joined)
            self.assertIn("LICENSE-DATA.md", joined)
            self.assertIn("UTM", joined)
            self.assertIn("Broken relative link", joined)

    def test_catches_secret_leak_internal_mcp_and_uncleaned_scrape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_repo(root)
            (root / ".env").write_text("SECRET=123\n", encoding="utf-8")
            (root / "src").mkdir(exist_ok=True)
            (root / "src" / "client.js").write_text(
                "const token = process.env.CONTENT_MCP_TOKEN;\nfetch('/api/mcp', { headers: { Authorization: 'Bearer ' + token } });\n",
                encoding="utf-8",
            )
            (root / "SOURCES.md").write_text(
                "# Sources\nThis file was scraped from competitor HTML without permission.\n",
                encoding="utf-8",
            )
            report = run_auditor(str(root), expect_ok=False)
            joined = "\n".join(report["errors"])
            self.assertIn(".env", joined)
            self.assertIn("internal_mcp_token", joined)
            self.assertIn("/api/mcp", joined)
            self.assertIn("scraped competitor data", joined)

    def test_strict_warns_when_readme_has_no_deep_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_repo(root)
            (root / "README.md").write_text(
                "# Only Home\nSee [GridCraft](https://gridcraft.example/).\n",
                encoding="utf-8",
            )
            # Non-strict passes with warning; --strict fails
            res_warn = run_auditor(str(root), expect_ok=True)
            self.assertTrue(any("bare homepage" in w for w in res_warn["warnings"]))
            res_strict = run_auditor(str(root), "--strict", expect_ok=False)
            self.assertFalse(res_strict["ok"])

    def test_catches_server_description_over_100_chars_and_allows_exact_100(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_valid_repo(root)
            srv_path = root / "server.json"
            srv = json.loads(srv_path.read_text(encoding="utf-8"))
            srv["description"] = "A" * 101
            srv_path.write_text(json.dumps(srv), encoding="utf-8")
            bad = run_auditor(str(root), "--strict", expect_ok=False)
            self.assertTrue(any("100-character limit" in e for e in bad["errors"]))

            srv["description"] = "A" * 100
            srv_path.write_text(json.dumps(srv), encoding="utf-8")
            good = run_auditor(str(root), "--strict", expect_ok=True)
            self.assertTrue(good["ok"])

    def test_live_url_check_detects_soft_404_noindex_and_checks_over_25_urls(self):
        server = HTTPServer(("127.0.0.1", 0), _LiveHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                make_valid_repo(root)
                sys.path.insert(0, str(AUDIT_SCRIPT.parent))
                import audit_asset  # type: ignore

                # Verify soft-404, meta robots noindex, and X-Robots-Tag noindex are all caught
                errs: list[str] = []
                checks = audit_asset.check_live_urls(
                    [
                        f"http://127.0.0.1:{port}/tools/alpha-chart",
                        f"http://127.0.0.1:{port}/tools/broken",
                        f"http://127.0.0.1:{port}/tools/noindex-meta",
                        f"http://127.0.0.1:{port}/tools/noindex-header",
                    ],
                    errs,
                )
                self.assertEqual(len(checks), 4)
                self.assertTrue(checks[0]["ok"])
                self.assertFalse(checks[0]["noindex"])
                self.assertFalse(checks[1]["ok"])
                self.assertFalse(checks[2]["ok"])
                self.assertTrue(checks[2]["noindex"])
                self.assertFalse(checks[3]["ok"])
                self.assertTrue(checks[3]["noindex"])
                joined = "\n".join(errs)
                self.assertIn("soft_404=True", joined)
                self.assertIn("noindex=True", joined)

                # Verify unlimited default checks > 25 URLs without silent truncation
                many_errs: list[str] = []
                many_urls = [f"http://127.0.0.1:{port}/items/{i}" for i in range(30)]
                many_checks = audit_asset.check_live_urls(many_urls, many_errs)
                self.assertEqual(len(many_checks), 30)
                self.assertEqual(many_errs, [])
                self.assertTrue(all(c["ok"] for c in many_checks))
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
