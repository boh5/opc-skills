import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_SCRIPT = REPO_ROOT / "skills" / "skill-optimizer" / "scripts" / "audit_skills.py"


def run_audit(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(AUDIT_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class SkillOptimizerAuditTests(unittest.TestCase):
    def test_detects_bloat_orphans_broken_links_dead_execs_and_overlaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Bloated always-loaded and aux root docs
            (root / "AGENTS.md").write_text(
                "# Agents\n\nSee [Missing Doc](docs/missing.md) and [Design](DESIGN.md#missing-anchor).\n"
                + ("x" * 22000),
                encoding="utf-8",
            )
            (root / "DESIGN.md").write_text(
                "# Design\n\n## Tokens\n\n" + ("y" * 45000),
                encoding="utf-8",
            )

            skills_dir = root / ".agents" / "skills"
            skills_dir.mkdir(parents=True)

            # 1. Fat project-local skill with absolute file link and dead executable
            fat = skills_dir / "fat-local"
            fat.mkdir()
            (fat / "SKILL.md").write_text(
                "---\n"
                "name: fat-local\n"
                "description: Deploy and validate catalog data workflows.\n"
                "---\n\n"
                "# Fat Local\n\n"
                "See [Local](file:///Users/demo/project/docs/ops.md) and [Ref](references/missing.md).\n"
                'Run `"/Users/demo/project/.agents/skills/dead-runner/scripts/run-tool"`.\n\n'
                + ("rule line\n" * 4000),
                encoding="utf-8",
            )

            # 2. Orphan skill dir with embedded .venv bloat
            orphan = skills_dir / "dead-runner"
            (orphan / ".venv").mkdir(parents=True)
            (orphan / ".venv" / "blob.bin").write_bytes(b"0" * 4096)

            # 3. Two overlapping third-party skills from different sources
            geo_a = skills_dir / "ai-geo-a"
            geo_a.mkdir()
            (geo_a / "SKILL.md").write_text(
                "---\n"
                "name: ai-geo-a\n"
                "description: Optimize AI search visibility, GEO citations, llms.txt, robots.txt AI crawlers, and ChatGPT Perplexity answers.\n"
                "---\n\n# Geo A\n",
                encoding="utf-8",
            )
            geo_b = skills_dir / "seo-geo-b"
            geo_b.mkdir()
            (geo_b / "SKILL.md").write_text(
                "---\n"
                "name: seo-geo-b\n"
                "description: Audit GEO citations, AI search visibility, llms.txt, robots.txt AI crawlers, and ChatGPT Perplexity answers.\n"
                "---\n\n# Geo B\n",
                encoding="utf-8",
            )

            # Lockfile with local sourceType and a dangling entry
            (root / "skills-lock.json").write_text(
                json.dumps(
                    {
                        "version": 2,
                        "skills": {
                            "ai-geo-a": {"source": "org-a/pack", "sourceType": "github"},
                            "seo-geo-b": {"source": "../../local/pack", "sourceType": "local"},
                            "ghost-skill": {"source": "org-c/ghost", "sourceType": "github"},
                        },
                    }
                ),
                encoding="utf-8",
            )

            before_json = root / "before.json"
            res = run_audit(["--root", str(root), "--format", "json", "--out", str(before_json), "--strict"])
            self.assertEqual(res.returncode, 1)

            data = json.loads(res.stdout)
            codes = {iss["code"] for iss in data["issues"]}
            self.assertIn("doc_missing_file", codes)
            self.assertIn("doc_missing_anchor", codes)
            self.assertIn("always_loaded_doc_bloat", codes)
            self.assertIn("root_doc_bloat", codes)
            self.assertIn("fat_local_skill_critical", codes)
            self.assertIn("skill_missing_file", codes)
            self.assertIn("skill_absolute_local_link", codes)
            self.assertIn("missing_referenced_executable", codes)
            self.assertIn("orphan_skill_dir", codes)
            self.assertIn("lockfile_local_source", codes)
            self.assertIn("dangling_lockfile_entry", codes)
            self.assertIn("routing_overlap", codes)
            self.assertEqual(data["summary"]["orphan_dir_count"], 1)
            self.assertGreaterEqual(data["summary"]["overlap_pairs"], 1)

            # Now clean up everything and verify --baseline + --strict passes cleanly
            (root / "AGENTS.md").write_text("# Agents\n\nSee [Design](DESIGN.md#tokens).\n", encoding="utf-8")
            (root / "DESIGN.md").write_text("# Design\n\n## Tokens\n\nClean.\n", encoding="utf-8")
            (fat / "references").mkdir()
            (fat / "references" / "details.md").write_text("# Details\n\nMoved out.\n", encoding="utf-8")
            (root / "src" / "app" / "(group)").mkdir(parents=True)
            (root / "src" / "app" / "(group)" / "page.tsx").write_text("export default null;\n", encoding="utf-8")
            (fat / "SKILL.md").write_text(
                "---\n"
                "name: fat-local\n"
                "description: Deploy and validate catalog data workflows.\n"
                "---\n\n# Fat Local\n\nLoad [details](references/details.md) and [page](../../../src/app/%28group%29/page.tsx).\n",
                encoding="utf-8",
            )
            import shutil

            shutil.rmtree(orphan)
            shutil.rmtree(geo_b)
            (root / "skills-lock.json").write_text(
                json.dumps(
                    {
                        "version": 2,
                        "skills": {
                            "ai-geo-a": {"source": "org-a/pack", "sourceType": "github"},
                        },
                    }
                ),
                encoding="utf-8",
            )

            res_after = run_audit(["--root", str(root), "--baseline", str(before_json), "--strict"])
            self.assertEqual(res_after.returncode, 0, res_after.stdout + res_after.stderr)
            self.assertIn("Before -> After (Delta)", res_after.stdout)
            self.assertIn("Errors / Warnings", res_after.stdout)

    def test_edge_cases_corrupt_lockfile_fences_linked_docs_crlf_and_generic_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "AGENTS.md").write_text(
                "# Agents\n\nSee [Case Log](docs/case-log.md#%E4%B8%AD%E6%96%87%E6%A0%87%E9%A2%98).\n",
                encoding="utf-8",
            )
            # Linked docs/*.md with a valid percent-encoded CJK heading, a broken link, and an unclosed fence
            (root / "docs" / "case-log.md").write_text(
                "# Case Log\n\n## 中文标题\n\nSee [Broken](DESIGN.md#missing).\n\n```\nunclosed\n",
                encoding="utf-8",
            )

            skills_dir = root / ".agents" / "skills"
            skills_dir.mkdir(parents=True)

            # CRLF + UTF-8 BOM skill with unquoted dead executable + generic name "schema"
            s1 = skills_dir / "schema"
            s1.mkdir()
            (s1 / "SKILL.md").write_bytes(
                "\ufeff---\r\nname: schema\r\ndescription: Add, fix, or validate JSON-LD schema markup and structured data for rich results.\r\n---\r\n\r\n"
                "Run `python3 /Users/demo/project/scripts/dead_tool.py --check`.\r\n".encode("utf-8")
            )
            s2 = skills_dir / "seo-schema"
            s2.mkdir()
            (s2 / "SKILL.md").write_text(
                "---\nname: seo-schema\ndescription: Validate JSON-LD schema markup and structured data for rich results.\n---\n\n# SEO Schema\n",
                encoding="utf-8",
            )

            # Corrupt lockfile JSON -> must emit invalid_lockfile error under --strict
            (root / "skills-lock.json").write_text("{not valid json", encoding="utf-8")
            res = run_audit(["--root", str(root), "--format", "json", "--strict"])
            self.assertEqual(res.returncode, 1)
            data = json.loads(res.stdout)
            codes = {iss["code"] for iss in data["issues"]}
            self.assertIn("invalid_lockfile", codes)
            self.assertIn("doc_missing_file", codes)
            self.assertIn("unclosed_code_fence", codes)
            self.assertIn("missing_referenced_executable", codes)
            # Percent-encoded CJK anchor in AGENTS.md must NOT be flagged broken
            self.assertNotIn("doc_missing_anchor", codes)
            # Non-existent --root must exit 1 under --strict
            res_missing = run_audit(["--root", str(root / "does-not-exist"), "--format", "json", "--strict"])
            self.assertEqual(res_missing.returncode, 1)
            self.assertIn("missing_root", {i["code"] for i in json.loads(res_missing.stdout)["issues"]})

            # Fix lockfile with distinct external sources -> generic "schema" vs "seo-schema" overlap MUST be caught
            (root / "skills-lock.json").write_text(
                json.dumps(
                    {
                        "version": 2,
                        "skills": {
                            "schema": {"source": "org-a/pack", "sourceType": "github"},
                            "seo-schema": {"source": "org-b/pack", "sourceType": "github"},
                        },
                    }
                ),
                encoding="utf-8",
            )
            res2 = run_audit(["--root", str(root), "--format", "json"])
            data2 = json.loads(res2.stdout)
            self.assertTrue(
                any(set(ov["skills"]) == {"schema", "seo-schema"} for ov in data2["overlaps"]),
                f"Expected schema vs seo-schema overlap, got: {data2['overlaps']}",
            )

    def test_passes_strict_on_opc_skills_repo_itself(self) -> None:
        res = run_audit(["--root", str(REPO_ROOT), "--skills-dir", "skills", "--format", "json", "--strict"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["summary"]["error_count"], 0)
        self.assertGreaterEqual(data["summary"]["skill_count"], 30)


if __name__ == "__main__":
    unittest.main()
