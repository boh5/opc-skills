import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
EVALS_DIR = REPO_ROOT / "evals"
PLUGIN_JSON = REPO_ROOT / ".codex-plugin" / "plugin.json"
VERSIONS_MD = REPO_ROOT / "VERSIONS.md"

MAX_DESCRIPTION_CHARS = 600


def parse_frontmatter(skill_md: Path) -> tuple[dict[str, str], str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not match:
        raise AssertionError(f"Missing YAML frontmatter in {skill_md}")
    raw_fm, body = match.group(1), match.group(2)

    lines = raw_fm.splitlines()
    data: dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        top_key = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if top_key:
            key, val = top_key.group(1), top_key.group(2).strip()
            if key == "metadata":
                i += 1
                while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                    sub = re.match(r"^\s+([A-Za-z0-9_-]+):\s*(.*)$", lines[i])
                    if sub:
                        data[f"metadata.{sub.group(1)}"] = sub.group(2).strip().strip('"\'')
                    i += 1
                continue
            if val in (">", ">-", "|", "|-", ""):
                folded: list[str] = []
                i += 1
                while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                    if lines[i].strip():
                        folded.append(lines[i].strip())
                    i += 1
                data[key] = " ".join(folded)
                continue
            data[key] = val.strip('"\'')
        i += 1
    return data, body


def parse_versions_table(versions_md: Path) -> dict[str, str]:
    versions: dict[str, str] = {}
    for line in versions_md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*`?([^`|]+?)`?\s*\|\s*`([^`]+)`\s*\|", line)
        if m:
            versions[m.group(1).strip()] = m.group(2).strip()
    return versions


class SkillCatalogTests(unittest.TestCase):
    def test_frontmatter_budget_and_links(self) -> None:
        versions_map = parse_versions_table(VERSIONS_MD)
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertGreater(len(skill_dirs), 0)

        for skill_dir in skill_dirs:
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md in {skill_dir}")
            fm, body = parse_frontmatter(skill_md)

            self.assertEqual(
                fm.get("name"),
                skill_dir.name,
                f"Frontmatter name mismatch in {skill_md}",
            )
            desc = fm.get("description", "")
            self.assertTrue(desc, f"Empty description in {skill_md}")
            self.assertLessEqual(
                len(desc),
                MAX_DESCRIPTION_CHARS,
                f"{skill_dir.name} description is {len(desc)} chars (> {MAX_DESCRIPTION_CHARS}); keep routing-only",
            )
            version = fm.get("metadata.version", "")
            self.assertRegex(
                version,
                r"^\d+\.\d+\.\d+$",
                f"Invalid metadata.version in {skill_md}: {version!r}",
            )
            self.assertEqual(
                versions_map.get(skill_dir.name),
                version,
                f"VERSIONS.md mismatch for {skill_dir.name}: {versions_map.get(skill_dir.name)!r} vs {version!r}",
            )

            openai_yaml = skill_dir / "agents" / "openai.yaml"
            if openai_yaml.is_file():
                self.assertIn(
                    f"${skill_dir.name}",
                    openai_yaml.read_text(encoding="utf-8"),
                    f"{openai_yaml} does not reference ${skill_dir.name}",
                )

            for link_target in re.findall(r"\]\(([^)#]+)(?:#[^)]+)?\)", body):
                if link_target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (skill_dir / link_target).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken relative link {link_target!r} in {skill_md}",
                )

    def test_plugin_version_matches_versions_md(self) -> None:
        plugin = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
        versions_map = parse_versions_table(VERSIONS_MD)
        self.assertEqual(plugin["version"], versions_map.get("Plugin suite"))

    def test_eval_jsonl_integrity(self) -> None:
        valid_skills = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}

        for name in ("cases.jsonl", "routing.jsonl"):
            path = EVALS_DIR / name
            lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertGreater(len(lines), 0, f"{name} is empty")
            for idx, line in enumerate(lines, start=1):
                row = json.loads(line)
                skill = row.get("expected_skill") or row.get("skill")
                if skill and skill != "none":
                    self.assertIn(
                        skill,
                        valid_skills,
                        f"{name}:{idx} references unknown skill {skill!r}",
                    )


if __name__ == "__main__":
    unittest.main()
