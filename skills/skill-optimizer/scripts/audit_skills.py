#!/usr/bin/env python3
"""Deterministic auditor for Agent Skills, lockfiles, and repo guidance docs.

Zero external dependencies (Python 3 stdlib only). Inspects:
- Root guidance docs (AGENTS.md, CLAUDE.md, DESIGN.md, MODELING.md, etc.)
- Skill catalog under .agents/skills or skills/
- Ownership and integrity against skills-lock.json
- Size budgets, frontmatter routing budgets, dense-paragraph bloat, and reference splits
- Orphan directories (missing SKILL.md) and embedded runtime bloat (.venv, node_modules, etc.)
- Relative markdown link and #heading anchor integrity
- Non-portable absolute paths and missing local executables referenced in skills
- Pairwise routing/domain overlap clusters across skills
- Before/after deltas via --baseline <before.json>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import unquote

ROOT_DOC_CANDIDATES = (
    "AGENTS.md",
    "CLAUDE.md",
    "DESIGN.md",
    "MODELING.md",
    "ARCHITECTURE.md",
    "CONVENTIONS.md",
    "RULES.md",
)

BLOAT_DIR_NAMES = {
    ".venv",
    "venv",
    "node_modules",
    "ms-playwright",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
}

STOPWORDS = {
    "a",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "before",
    "by",
    "can",
    "do",
    "for",
    "from",
    "how",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "not",
    "of",
    "on",
    "only",
    "or",
    "over",
    "run",
    "skill",
    "skills",
    "that",
    "the",
    "their",
    "this",
    "to",
    "use",
    "used",
    "user",
    "using",
    "via",
    "when",
    "whenever",
    "with",
    "without",
    "workflow",
    "workflows",
    "your",
    "also",
    "all",
    "new",
    "existing",
    "based",
    "end",
    "first",
    "full",
    "local",
    "live",
    "data",
    "page",
    "pages",
    "site",
    "sites",
    "web",
    "check",
    "checks",
    "audit",
    "fix",
    "guide",
    "tool",
    "tools",
}

MAX_DESCRIPTION_CHARS = 600
SKILL_WARN_BYTES = 20 * 1024
SKILL_CRIT_BYTES = 32 * 1024
ROOT_ALWAYS_WARN_BYTES = 20 * 1024
ROOT_AUX_WARN_BYTES = 40 * 1024


def slugify_heading(text: str) -> str:
    """GitHub-compatible Markdown heading slugifier."""
    s = text.strip()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = s.lower()
    # Keep unicode word chars, spaces, and hyphens; preserve consecutive spaces -> hyphens like GitHub
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    return s.strip().replace(" ", "-")


def safe_rel(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def strip_code_regions(text: str) -> tuple[str, bool]:
    """Remove fenced code blocks and inline backtick spans; return (cleaned_text, has_unclosed_fence)."""
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if m:
            marker, rest = m.group(1), m.group(2)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and not rest.strip():
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue
        if not in_fence:
            out.append(re.sub(r"`[^`\n]+`", "", line))
    return "\n".join(out), in_fence


def parse_frontmatter(skill_md: Path) -> tuple[dict[str, str], str, int, str | None]:
    text = skill_md.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not match:
        return {}, text, 0, "Missing YAML frontmatter"
    raw_fm, body = match.group(1), match.group(2)
    fm_bytes = len(match.group(0).encode("utf-8")) - len(body.encode("utf-8"))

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
                        data[f"metadata.{sub.group(1)}"] = sub.group(2).strip().strip("\"'")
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
            data[key] = val.strip("\"'")
        i += 1
    return data, body, fm_bytes, None


def dir_stats(path: Path) -> tuple[int, int, list[dict[str, Any]]]:
    total_bytes = 0
    file_count = 0
    bloat_dirs: list[dict[str, Any]] = []
    seen_bloat: set[Path] = set()

    for root, dirs, files in os.walk(path):
        root_p = Path(root)
        for d in list(dirs):
            if d in BLOAT_DIR_NAMES:
                bp = root_p / d
                if bp not in seen_bloat:
                    seen_bloat.add(bp)
                    b_bytes = 0
                    b_files = 0
                    for br, _, bfs in os.walk(bp):
                        for bf in bfs:
                            try:
                                b_bytes += (Path(br) / bf).lstat().st_size
                                b_files += 1
                            except OSError:
                                pass
                    bloat_dirs.append(
                        {
                            "path": str(bp.relative_to(path)),
                            "bytes": b_bytes,
                            "files": b_files,
                        }
                    )
                    total_bytes += b_bytes
                    file_count += b_files
                    dirs.remove(d)
        for fn in files:
            try:
                total_bytes += (root_p / fn).lstat().st_size
                file_count += 1
            except OSError:
                pass
    return total_bytes, file_count, bloat_dirs


def check_markdown_links(
    md_file: Path,
    repo_root: Path,
    anchor_cache: dict[Path, set[str]],
    check_anchors: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool, set[Path]]:
    """Return (broken_links, absolute_local_links, has_unclosed_fence, linked_local_md_files)."""
    broken: list[dict[str, Any]] = []
    abs_links: list[dict[str, Any]] = []
    linked_mds: set[Path] = set()
    text = md_file.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    clean, has_unclosed_fence = strip_code_regions(text)
    rel_src = safe_rel(md_file, repo_root)

    # Match markdown links (skip images starting with !)
    for m in re.finditer(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", clean):
        raw_target = m.group(1).strip()
        if raw_target.startswith("file://"):
            abs_links.append({"source": rel_src, "target": raw_target})
            continue
        # Skip external / custom URI schemes (http://, https://, mailto:, t3-thread://, skill://, etc.)
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw_target) and not re.match(r"^[a-zA-Z]:\\", raw_target):
            continue
        if raw_target.startswith(("/Users/", "/home/", "C:\\", "c:\\")):
            abs_links.append({"source": rel_src, "target": raw_target})
            continue
        if raw_target.startswith("#"):
            anchor = unquote(raw_target[1:])
            if check_anchors and anchor:
                if md_file not in anchor_cache:
                    anchor_cache[md_file] = extract_heading_anchors(text)
                if anchor.lower() not in anchor_cache[md_file]:
                    broken.append(
                        {"source": rel_src, "target": raw_target, "reason": "missing_anchor"}
                    )
            continue

        # Skip template placeholders like <path> or {slug}
        if "<" in raw_target or ">" in raw_target or "{" in raw_target:
            continue

        path_part, _, anchor_part = raw_target.partition("#")
        if not path_part:
            continue
        # Only verify relative links (leading / inside web repos often denotes URL routes)
        if path_part.startswith("/"):
            continue
        resolved = (md_file.parent / unquote(path_part)).resolve()
        if not resolved.exists():
            broken.append({"source": rel_src, "target": raw_target, "reason": "missing_file"})
        elif resolved.is_file() and resolved.suffix.lower() == ".md":
            linked_mds.add(resolved)
            if check_anchors and anchor_part:
                decoded_anchor = unquote(anchor_part)
                if resolved not in anchor_cache:
                    anchor_cache[resolved] = extract_heading_anchors(
                        resolved.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
                    )
                if decoded_anchor.lower() not in anchor_cache[resolved]:
                    broken.append(
                        {"source": rel_src, "target": raw_target, "reason": "missing_anchor"}
                    )
    return broken, abs_links, has_unclosed_fence, linked_mds


def find_dead_local_executables(md_file: Path, repo_root: Path) -> list[dict[str, str]]:
    """Detect absolute local script/tool paths inside a skill that do not exist."""
    text = md_file.read_text(encoding="utf-8-sig", errors="replace")
    rel_src = safe_rel(md_file, repo_root)
    hits: list[dict[str, str]] = []
    seen: set[str] = set()
    # Match quoted, backticked, or bare absolute local paths pointing into scripts/ or .agents/skills/
    for m in re.finditer(r'(/(?:Users|home)/[^\s"`\'()<>]+/(?:scripts|\.agents/skills)/[^\s"`\'()<>]+)', text):
        candidate = m.group(1).rstrip(".,;:")
        if "<" in candidate or ">" in candidate or "*" in candidate:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not Path(candidate).exists():
            hits.append({"source": rel_src, "path": candidate})
    return hits


def tokenize_for_overlap(name: str, description: str) -> set[str]:
    # Strip explicit "Not for ..." / "Exclude ..." negative routing clauses
    positive = re.split(r"\b(?:not for|exclude|rather than|do not use for)\b", description, maxsplit=1, flags=re.I)[0]
    raw = f"{name.replace('-', ' ')} {positive}".lower()
    tokens = set(re.findall(r"[a-z0-9]{2,}", raw))
    return {t for t in tokens if t not in STOPWORDS and not t.isdigit()}


def extract_heading_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line)
        if m:
            base = slugify_heading(m.group(1))
            if not base:
                continue
            count = seen.get(base, 0)
            seen[base] = count + 1
            anchors.add(base if count == 0 else f"{base}-{count}")
    return anchors


def extract_negative_clause(description: str) -> str:
    parts = re.split(r"\b(?:not for|exclude|rather than|do not use for|see also|for broader)\b", description, maxsplit=1, flags=re.I)
    return parts[1].lower() if len(parts) > 1 else ""


def explicitly_disambiguated(a_name: str, a_desc: str, b_name: str, b_desc: str) -> bool:
    """True only when a negative/deferral routing clause names the sibling skill explicitly."""
    a_neg = extract_negative_clause(a_desc)
    b_neg = extract_negative_clause(b_desc)
    pat_b = rf"(?<![a-z0-9-]){re.escape(b_name.lower())}(?![a-z0-9-])"
    pat_a = rf"(?<![a-z0-9-]){re.escape(a_name.lower())}(?![a-z0-9-])"
    # Require hyphenated skill names or explicit parenthetical/see reference for single-word names
    if "-" in b_name and re.search(pat_b, a_neg):
        return True
    if "-" in a_name and re.search(pat_a, b_neg):
        return True
    if "-" not in b_name and re.search(rf"(?:\(\s*|see\s+){re.escape(b_name.lower())}(?:\s*\)|\b)", a_neg):
        return True
    if "-" not in a_name and re.search(rf"(?:\(\s*|see\s+){re.escape(a_name.lower())}(?:\s*\)|\b)", b_neg):
        return True
    return False


def detect_overlaps(skills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    overlaps: list[dict[str, Any]] = []
    active = [s for s in skills if not s["is_orphan"] and s["description"]]
    token_map = {s["name"]: tokenize_for_overlap(s["name"], s["description"]) for s in active}
    name_parts = {s["name"]: {p for p in s["name"].split("-") if p not in STOPWORDS} for s in active}

    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            a, b = active[i], active[j]
            # Skip explicitly disambiguated sibling pairs in negative/deferral clauses only
            if explicitly_disambiguated(a["name"], a["description"], b["name"], b["description"]):
                continue
            ta, tb = token_map[a["name"]], token_map[b["name"]]
            if not ta or not tb:
                continue
            shared = sorted(ta & tb)
            jaccard = len(shared) / len(ta | tb)
            shared_name = sorted(name_parts[a["name"]] & name_parts[b["name"]])
            same_source = a["source"] == b["source"]

            # Flag cross-source overlap (different third-party / upstream packs) aggressively,
            # and same-source pairs only when overlap is genuinely high (>= 0.45).
            is_cross_overlap = (not same_source) and (
                (len(shared) >= 3 and jaccard >= 0.18)
                or (bool(shared_name) and len(shared) >= 2 and jaccard >= 0.14)
            )
            is_high_same_source = same_source and jaccard >= 0.45 and len(shared) >= 5
            if is_cross_overlap or is_high_same_source:
                overlaps.append(
                    {
                        "skills": [a["name"], b["name"]],
                        "sources": [a["source"], b["source"]],
                        "jaccard": round(jaccard, 3),
                        "shared_tokens": shared[:10],
                    }
                )
    overlaps.sort(key=lambda x: (-x["jaccard"], x["skills"]))
    return overlaps


def audit_workspace(
    repo_root: Path,
    skills_rel: str | None = None,
    lockfile_rel: str = "skills-lock.json",
) -> dict[str, Any]:
    repo_root = repo_root.resolve()
    issues: list[dict[str, Any]] = []
    if not repo_root.is_dir():
        issues.append(
            {
                "severity": "error",
                "code": "missing_root",
                "target": str(repo_root),
                "detail": f"Workspace root does not exist: {repo_root}",
            }
        )
        return {
            "repo_root": str(repo_root),
            "skills_dir": skills_rel or ".agents/skills",
            "summary": {
                "root_doc_count": 0,
                "always_loaded_doc_bytes": 0,
                "aux_root_doc_bytes": 0,
                "skill_count": 0,
                "orphan_dir_count": 0,
                "orphan_disk_bytes": 0,
                "total_frontmatter_bytes": 0,
                "total_skill_md_bytes": 0,
                "local_skill_md_bytes": 0,
                "overlap_pairs": 0,
                "error_count": 1,
                "warn_count": 0,
            },
            "root_docs": [],
            "skills": [],
            "overlaps": [],
            "issues": issues,
        }

    if skills_rel:
        skills_dir = (repo_root / skills_rel).resolve()
    else:
        if (repo_root / ".agents" / "skills").is_dir():
            skills_dir = (repo_root / ".agents" / "skills").resolve()
        elif (repo_root / "skills").is_dir():
            skills_dir = (repo_root / "skills").resolve()
        else:
            skills_dir = (repo_root / ".agents" / "skills").resolve()

    lock_path = (repo_root / lockfile_rel).resolve()
    lock_skills: dict[str, dict[str, Any]] = {}
    if lock_path.is_file():
        try:
            lock_data = json.loads(lock_path.read_text(encoding="utf-8-sig"))
            if not isinstance(lock_data, dict):
                issues.append(
                    {
                        "severity": "error",
                        "code": "invalid_lockfile",
                        "target": lockfile_rel,
                        "detail": "Lockfile root must be a JSON object",
                    }
                )
            else:
                raw_skills = lock_data.get("skills", {})
                if not isinstance(raw_skills, dict):
                    issues.append(
                        {
                            "severity": "error",
                            "code": "invalid_lockfile",
                            "target": lockfile_rel,
                            "detail": "Lockfile 'skills' field must be a JSON object",
                        }
                    )
                else:
                    for k, v in raw_skills.items():
                        if isinstance(v, dict):
                            lock_skills[str(k)] = v
                        else:
                            issues.append(
                                {
                                    "severity": "error",
                                    "code": "invalid_lockfile",
                                    "target": f"{lockfile_rel}:{k}",
                                    "detail": f"Lockfile entry for {k!r} must be a JSON object",
                                }
                            )
        except json.JSONDecodeError as exc:
            issues.append(
                {
                    "severity": "error",
                    "code": "invalid_lockfile",
                    "target": lockfile_rel,
                    "detail": f"Malformed JSON in {lockfile_rel}: {exc.msg} (line {exc.lineno})",
                }
            )

    anchor_cache: dict[Path, set[str]] = {}
    linked_docs_to_audit: set[Path] = set()
    root_docs: list[dict[str, Any]] = []

    for doc_name in ROOT_DOC_CANDIDATES:
        doc_path = repo_root / doc_name
        if not doc_path.is_file():
            continue
        text = doc_path.read_text(encoding="utf-8-sig", errors="replace")
        size_bytes = doc_path.stat().st_size
        lines = text.splitlines()
        max_para = max((len(p) for p in text.split("\n\n")), default=0)
        always_loaded = doc_name in ("AGENTS.md", "CLAUDE.md")
        broken_links, abs_links, unclosed_fence, linked_mds = check_markdown_links(
            doc_path, repo_root, anchor_cache
        )
        for lm in linked_mds:
            try:
                rel_lm = lm.relative_to(repo_root)
                if rel_lm.parts and rel_lm.parts[0] == "docs":
                    linked_docs_to_audit.add(lm)
            except ValueError:
                pass
        if unclosed_fence:
            issues.append(
                {
                    "severity": "error",
                    "code": "unclosed_code_fence",
                    "target": doc_name,
                    "detail": f"Unclosed fenced code block in {doc_name}",
                }
            )
        for bl in broken_links:
            issues.append(
                {
                    "severity": "error",
                    "code": f"doc_{bl['reason']}",
                    "target": bl["source"],
                    "detail": f"Broken link {bl['target']!r} ({bl['reason']})",
                }
            )
        for al in abs_links:
            issues.append(
                {
                    "severity": "warn",
                    "code": "doc_absolute_local_link",
                    "target": al["source"],
                    "detail": f"Non-portable local link {al['target']!r}",
                }
            )
        if always_loaded and size_bytes > ROOT_ALWAYS_WARN_BYTES:
            issues.append(
                {
                    "severity": "warn",
                    "code": "always_loaded_doc_bloat",
                    "target": doc_name,
                    "detail": f"{doc_name} is {size_bytes/1024:.1f} KB (always-loaded target <= {ROOT_ALWAYS_WARN_BYTES//1024} KB)",
                }
            )
        elif not always_loaded and size_bytes > ROOT_AUX_WARN_BYTES:
            issues.append(
                {
                    "severity": "warn",
                    "code": "root_doc_bloat",
                    "target": doc_name,
                    "detail": f"{doc_name} is {size_bytes/1024:.1f} KB (consider separating durable rules from historical case logs)",
                }
            )
        root_docs.append(
            {
                "path": doc_name,
                "always_loaded": always_loaded,
                "bytes": size_bytes,
                "lines": len(lines),
                "max_paragraph_chars": max_para,
                "broken_links": len(broken_links),
            }
        )

    skills: list[dict[str, Any]] = []
    present_skill_names: set[str] = set()
    orphan_disk_bytes = 0

    if skills_dir.is_dir():
        for entry in sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
            name = entry.name
            present_skill_names.add(name)
            lock_meta = lock_skills.get(name)
            if lock_meta:
                source = str(lock_meta.get("source", "external"))
                source_type = str(lock_meta.get("sourceType", "unknown"))
                ownership = "external-local" if source_type == "local" else "external-locked"
            else:
                source = "project-local"
                source_type = "project-local"
                ownership = "project-local"

            skill_md = entry / "SKILL.md"
            total_bytes, total_files, bloat_dirs = dir_stats(entry)

            if not skill_md.is_file():
                orphan_disk_bytes += total_bytes
                issues.append(
                    {
                        "severity": "error",
                        "code": "orphan_skill_dir",
                        "target": safe_rel(entry, repo_root),
                        "detail": f"Missing SKILL.md ({total_files} files, {total_bytes/1024/1024:.2f} MB on disk)",
                    }
                )
                skills.append(
                    {
                        "name": name,
                        "ownership": "broken-orphan",
                        "source": source,
                        "source_type": source_type,
                        "is_orphan": True,
                        "skill_md_bytes": 0,
                        "skill_md_lines": 0,
                        "frontmatter_bytes": 0,
                        "description_chars": 0,
                        "description": "",
                        "has_references": False,
                        "has_scripts": False,
                        "dir_bytes": total_bytes,
                        "dir_files": total_files,
                        "bloat_dirs": bloat_dirs,
                    }
                )
                continue

            fm, body, fm_bytes, fm_err = parse_frontmatter(skill_md)
            md_bytes = skill_md.stat().st_size
            md_lines = len(skill_md.read_text(encoding="utf-8-sig", errors="replace").splitlines())
            desc = fm.get("description", "")
            has_refs = (entry / "references").is_dir() and any((entry / "references").iterdir())
            has_scripts = (entry / "scripts").is_dir() and any((entry / "scripts").iterdir())
            rel_skill_md = safe_rel(skill_md, repo_root)

            if fm_err:
                issues.append(
                    {
                        "severity": "error",
                        "code": "missing_frontmatter",
                        "target": rel_skill_md,
                        "detail": fm_err,
                    }
                )
            elif fm.get("name") != name:
                issues.append(
                    {
                        "severity": "error",
                        "code": "frontmatter_name_mismatch",
                        "target": rel_skill_md,
                        "detail": f"Frontmatter name {fm.get('name')!r} != directory {name!r}",
                    }
                )

            if not desc:
                issues.append(
                    {
                        "severity": "error",
                        "code": "missing_description",
                        "target": rel_skill_md,
                        "detail": "Empty frontmatter description",
                    }
                )
            elif len(desc) > MAX_DESCRIPTION_CHARS:
                issues.append(
                    {
                        "severity": "warn",
                        "code": "description_over_budget",
                        "target": rel_skill_md,
                        "detail": f"Description is {len(desc)} chars (> {MAX_DESCRIPTION_CHARS}); trim to routing triggers only",
                    }
                )

            if ownership == "project-local":
                if md_bytes > SKILL_CRIT_BYTES:
                    issues.append(
                        {
                            "severity": "warn",
                            "code": "fat_local_skill_critical",
                            "target": rel_skill_md,
                            "detail": f"Project-local SKILL.md is {md_bytes/1024:.1f} KB (> {SKILL_CRIT_BYTES//1024} KB); split into thin skeleton + references/",
                        }
                    )
                elif md_bytes > SKILL_WARN_BYTES:
                    issues.append(
                        {
                            "severity": "warn",
                            "code": "fat_local_skill",
                            "target": rel_skill_md,
                            "detail": f"Project-local SKILL.md is {md_bytes/1024:.1f} KB (> {SKILL_WARN_BYTES//1024} KB; has_references={has_refs})",
                        }
                    )
            elif ownership == "external-local":
                issues.append(
                    {
                        "severity": "warn",
                        "code": "lockfile_local_source",
                        "target": name,
                        "detail": f"Lockfile tracks {name!r} with sourceType='local' ({source}); prefer pinned remote source for portability",
                    }
                )

            for bd in bloat_dirs:
                issues.append(
                    {
                        "severity": "warn",
                        "code": "embedded_runtime_bloat",
                        "target": f"{safe_rel(entry, repo_root)}/{bd['path']}",
                        "detail": f"Embedded cache/runtime directory ({bd['files']} files, {bd['bytes']/1024:.1f} KB)",
                    }
                )

            # Check links, unclosed code fences, and dead executable refs across SKILL.md and references/*.md
            md_files_to_check = [skill_md]
            if (entry / "references").is_dir():
                md_files_to_check.extend(sorted((entry / "references").rglob("*.md")))

            for mf in md_files_to_check:
                # Only strict-fail broken links & unclosed fences on project-local skills; warn on locked third-party docs
                sev = "error" if ownership == "project-local" else "warn"
                broken_links, abs_links, unclosed_fence, linked_mds = check_markdown_links(
                    mf, repo_root, anchor_cache
                )
                if ownership == "project-local":
                    for lm in linked_mds:
                        try:
                            rel_lm = lm.relative_to(repo_root)
                            if rel_lm.parts and rel_lm.parts[0] == "docs":
                                linked_docs_to_audit.add(lm)
                        except ValueError:
                            pass
                if unclosed_fence:
                    issues.append(
                        {
                            "severity": sev,
                            "code": "unclosed_code_fence",
                            "target": safe_rel(mf, repo_root),
                            "detail": f"Unclosed fenced code block in {safe_rel(mf, repo_root)}",
                        }
                    )
                for bl in broken_links:
                    issues.append(
                        {
                            "severity": sev,
                            "code": f"skill_{bl['reason']}",
                            "target": bl["source"],
                            "detail": f"Broken link {bl['target']!r} ({bl['reason']})",
                        }
                    )
                for al in abs_links:
                    issues.append(
                        {
                            "severity": "warn",
                            "code": "skill_absolute_local_link",
                            "target": al["source"],
                            "detail": f"Non-portable local link {al['target']!r}",
                        }
                    )
                dead_execs = find_dead_local_executables(mf, repo_root)
                for de in dead_execs:
                    issues.append(
                        {
                            "severity": "error",
                            "code": "missing_referenced_executable",
                            "target": de["source"],
                            "detail": f"Referenced local executable does not exist: {de['path']}",
                        }
                    )

            skills.append(
                {
                    "name": name,
                    "ownership": ownership,
                    "source": source,
                    "source_type": source_type,
                    "is_orphan": False,
                    "skill_md_bytes": md_bytes,
                    "skill_md_lines": md_lines,
                    "frontmatter_bytes": fm_bytes,
                    "description_chars": len(desc),
                    "description": desc,
                    "has_references": has_refs,
                    "has_scripts": has_scripts,
                    "dir_bytes": total_bytes,
                    "dir_files": total_files,
                    "bloat_dirs": bloat_dirs,
                }
            )

    # Audit linked docs/*.md files (e.g. extracted case logs / surface specs) for broken links & unclosed fences
    for linked_doc in sorted(linked_docs_to_audit):
        if not linked_doc.is_file():
            continue
        broken_links, abs_links, unclosed_fence, _ = check_markdown_links(
            linked_doc, repo_root, anchor_cache
        )
        rel_doc = safe_rel(linked_doc, repo_root)
        if unclosed_fence:
            issues.append(
                {
                    "severity": "error",
                    "code": "unclosed_code_fence",
                    "target": rel_doc,
                    "detail": f"Unclosed fenced code block in {rel_doc}",
                }
            )
        for bl in broken_links:
            issues.append(
                {
                    "severity": "error",
                    "code": f"doc_{bl['reason']}",
                    "target": bl["source"],
                    "detail": f"Broken link {bl['target']!r} ({bl['reason']})",
                }
            )
        for al in abs_links:
            issues.append(
                {
                    "severity": "warn",
                    "code": "doc_absolute_local_link",
                    "target": al["source"],
                    "detail": f"Non-portable local link {al['target']!r}",
                }
            )

    # Check dangling lockfile entries
    for locked_name in sorted(lock_skills.keys()):
        if locked_name not in present_skill_names:
            issues.append(
                {
                    "severity": "error",
                    "code": "dangling_lockfile_entry",
                    "target": locked_name,
                    "detail": f"{lockfile_rel} tracks {locked_name!r}, but directory is missing under {safe_rel(skills_dir, repo_root)}",
                }
            )

    overlaps = detect_overlaps(skills)
    for ov in overlaps:
        issues.append(
            {
                "severity": "warn",
                "code": "routing_overlap",
                "target": " vs ".join(ov["skills"]),
                "detail": f"Overlapping domain tokens ({', '.join(ov['shared_tokens'][:6])}; jaccard={ov['jaccard']}) across {ov['sources'][0]} and {ov['sources'][1]}",
            }
        )

    always_loaded_doc_bytes = sum(d["bytes"] for d in root_docs if d["always_loaded"])
    aux_root_doc_bytes = sum(d["bytes"] for d in root_docs if not d["always_loaded"])
    total_frontmatter_bytes = sum(s["frontmatter_bytes"] for s in skills)
    total_skill_md_bytes = sum(s["skill_md_bytes"] for s in skills)
    local_skill_md_bytes = sum(s["skill_md_bytes"] for s in skills if s["ownership"] == "project-local")

    sev_counts = defaultdict(int)
    for iss in issues:
        sev_counts[iss["severity"]] += 1

    # Strip raw description text from summary JSON to keep snapshots compact
    compact_skills = [{k: v for k, v in s.items() if k != "description"} for s in skills]

    return {
        "repo_root": str(repo_root),
        "skills_dir": safe_rel(skills_dir, repo_root),
        "summary": {
            "root_doc_count": len(root_docs),
            "always_loaded_doc_bytes": always_loaded_doc_bytes,
            "aux_root_doc_bytes": aux_root_doc_bytes,
            "skill_count": sum(1 for s in skills if not s["is_orphan"]),
            "orphan_dir_count": sum(1 for s in skills if s["is_orphan"]),
            "orphan_disk_bytes": orphan_disk_bytes,
            "total_frontmatter_bytes": total_frontmatter_bytes,
            "total_skill_md_bytes": total_skill_md_bytes,
            "local_skill_md_bytes": local_skill_md_bytes,
            "overlap_pairs": len(overlaps),
            "error_count": sev_counts["error"],
            "warn_count": sev_counts["warn"],
        },
        "root_docs": root_docs,
        "skills": compact_skills,
        "overlaps": overlaps,
        "issues": issues,
    }


def format_kb(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    return f"{num_bytes / 1024:.1f} KB"


def format_delta(after: int, before: int, is_bytes: bool = False) -> str:
    diff = after - before
    if is_bytes:
        sign = "+" if diff > 0 else ("-" if diff < 0 else "")
        return f"{format_kb(before)} -> {format_kb(after)} ({sign}{format_kb(abs(diff))})"
    sign = "+" if diff > 0 else ""
    return f"{before} -> {after} ({sign}{diff})"


def render_markdown(report: dict[str, Any], baseline: dict[str, Any] | None = None) -> str:
    s = report["summary"]
    lines: list[str] = [
        f"# Skill & Guidance Audit: `{Path(report['repo_root']).name}`",
        "",
        "## Summary",
        "",
    ]

    if baseline and isinstance(baseline.get("summary"), dict):
        b = baseline["summary"]
        lines.extend(
            [
                "| Metric | Before -> After (Delta) |",
                "| --- | --- |",
                f"| Always-loaded root docs | {format_delta(s['always_loaded_doc_bytes'], b['always_loaded_doc_bytes'], True)} |",
                f"| Auxiliary root docs | {format_delta(s['aux_root_doc_bytes'], b['aux_root_doc_bytes'], True)} |",
                f"| Active skills | {format_delta(s['skill_count'], b['skill_count'])} |",
                f"| Frontmatter total | {format_delta(s['total_frontmatter_bytes'], b['total_frontmatter_bytes'], True)} |",
                f"| Project-local SKILL.md total | {format_delta(s['local_skill_md_bytes'], b['local_skill_md_bytes'], True)} |",
                f"| All SKILL.md total | {format_delta(s['total_skill_md_bytes'], b['total_skill_md_bytes'], True)} |",
                f"| Orphan dirs / disk | {format_delta(s['orphan_dir_count'], b['orphan_dir_count'])} / {format_delta(s['orphan_disk_bytes'], b['orphan_disk_bytes'], True)} |",
                f"| Overlap pairs | {format_delta(s['overlap_pairs'], b['overlap_pairs'])} |",
                f"| Errors / Warnings | {format_delta(s['error_count'], b['error_count'])} / {format_delta(s['warn_count'], b['warn_count'])} |",
                "",
            ]
        )
    else:
        lines.extend(
            [
                f"- Always-loaded root docs: **{format_kb(s['always_loaded_doc_bytes'])}** | Auxiliary root docs: **{format_kb(s['aux_root_doc_bytes'])}**",
                f"- Active skills: **{s['skill_count']}** (frontmatter total: **{format_kb(s['total_frontmatter_bytes'])}**, project-local `SKILL.md`: **{format_kb(s['local_skill_md_bytes'])}**, all `SKILL.md`: **{format_kb(s['total_skill_md_bytes'])}**)",
                f"- Orphan dirs: **{s['orphan_dir_count']}** ({format_kb(s['orphan_disk_bytes'])}) | Overlap pairs: **{s['overlap_pairs']}** | Errors: **{s['error_count']}** | Warnings: **{s['warn_count']}**",
                "",
            ]
        )

    if report["root_docs"]:
        lines.extend(["## Root Docs", "", "| File | Loading | Lines | Size | Max Paragraph | Broken Links |", "| --- | --- | ---: | ---: | ---: | ---: |"])
        for d in report["root_docs"]:
            load = "always" if d["always_loaded"] else "on-task"
            lines.append(
                f"| `{d['path']}` | {load} | {d['lines']} | {format_kb(d['bytes'])} | {d['max_paragraph_chars']} | {d['broken_links']} |"
            )
        lines.append("")

    if report["skills"]:
        lines.extend(["## Skills", "", "| Skill | Ownership | Source | SKILL.md | Desc Chars | Refs | Scripts |", "| --- | --- | --- | ---: | ---: | :---: | :---: |"])
        for sk in sorted(report["skills"], key=lambda x: (-x["skill_md_bytes"], x["name"])):
            refs = "yes" if sk["has_references"] else "no"
            scr = "yes" if sk["has_scripts"] else "no"
            md_col = "MISSING" if sk["is_orphan"] else f"{sk['skill_md_lines']}L / {format_kb(sk['skill_md_bytes'])}"
            lines.append(
                f"| `{sk['name']}` | {sk['ownership']} | `{sk['source']}` | {md_col} | {sk['description_chars']} | {refs} | {scr} |"
            )
        lines.append("")

    if report["issues"]:
        lines.extend(["## Findings", ""])
        for iss in sorted(report["issues"], key=lambda x: (0 if x["severity"] == "error" else 1, x["code"], x["target"])):
            tag = "ERROR" if iss["severity"] == "error" else "WARN"
            lines.append(f"- **[{tag}]** `{iss['code']}` (`{iss['target']}`): {iss['detail']}")
        lines.append("")
    else:
        lines.extend(["## Findings", "", "- None (all checks passed).", ""])

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Agent Skills, lockfiles, and repo guidance docs.")
    parser.add_argument("--root", default=".", help="Workspace or skill repository root (default: .)")
    parser.add_argument("--skills-dir", default=None, help="Relative skills directory (auto-detects .agents/skills or skills)")
    parser.add_argument("--lockfile", default="skills-lock.json", help="Relative lockfile path (default: skills-lock.json)")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format")
    parser.add_argument("--out", default=None, help="Optional file path to save raw JSON report")
    parser.add_argument("--baseline", default=None, help="Optional prior JSON report to compute before/after deltas")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any error-severity issue is present")
    args = parser.parse_args(argv)

    report = audit_workspace(Path(args.root), args.skills_dir, args.lockfile)

    baseline = None
    if args.baseline:
        baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.format == "json":
        payload = {"report": report, "baseline_summary": baseline.get("summary")} if baseline else report
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(report, baseline))

    if args.strict and report["summary"]["error_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
