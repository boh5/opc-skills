#!/usr/bin/env python3
"""Deterministic pre-publish QA auditor for open-data + stdio MCP asset repositories.

Validates package.json <-> server.json alignment, executable bin entrypoints,
dual-licensing & data provenance hygiene, secret/internal-API leak prevention,
canonical README deep links, and optional live HTTP 200 URL verification.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


NAMESPACE_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*\/[a-z0-9][a-z0-9._-]*$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
URL_RE = re.compile(r"https?://[^\s<>)\"']+")
UTM_RE = re.compile(r"[?&]utm_(?:source|medium|campaign|term|content)=", re.I)

SECRET_PATTERNS = [
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{20,}\b")),
    ("npm_token", re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("hardcoded_bearer", re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{24,}")),
    ("internal_mcp_token", re.compile(r"\b(?:CONTENT_MCP_TOKEN|ADMIN_MCP_TOKEN)\b")),
]

INTERNAL_MCP_RE = re.compile(r"/api/mcp\b")
SCRAPE_WARNING_RE = re.compile(
    r"\b(?:scraped\s+from\s+competitor|raw\s+competitor\s+scrape|unauthorized\s+scrape)\b",
    re.I,
)
META_ROBOTS_NOINDEX_RE = re.compile(
    r"<meta\b[^>]*(?:name=[\"']robots[\"'][^>]*content=[\"'][^\"']*noindex|content=[\"'][^\"']*noindex[^\"']*[\"'][^>]*name=[\"']robots[\"'])[^>]*>",
    re.I,
)
MAX_SERVER_DESCRIPTION_LEN = 100

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", "__pycache__", ".venv"}
TEXT_EXTENSIONS = {
    ".js", ".mjs", ".cjs", ".ts", ".mts", ".json", ".md", ".txt",
    ".yml", ".yaml", ".csv", ".toml", ".sh",
}


def load_json(path: Path, errors: list[str], label: str) -> dict[str, Any] | None:
    if not path.is_file():
        errors.append(f"Missing required file: {label}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Invalid JSON in {label}: {exc}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{label} must contain a JSON object")
        return None
    return data


def is_https_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme == "https" and bool(parsed.netloc)


def host_of(url: str) -> str:
    return urlparse(url.strip()).netloc.lower().removeprefix("www.")


def check_package_and_server(
    repo: Path, errors: list[str], warnings: list[str]
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
    pkg = load_json(repo / "package.json", errors, "package.json")
    srv = load_json(repo / "server.json", errors, "server.json")
    canonical_host = ""

    if pkg:
        for field in ("name", "version", "description", "license"):
            if not isinstance(pkg.get(field), str) or not pkg[field].strip():
                errors.append(f"package.json missing non-empty string field '{field}'")

        homepage = pkg.get("homepage")
        if not is_https_url(homepage):
            errors.append("package.json 'homepage' must be a valid https:// URL")
        else:
            canonical_host = host_of(homepage)

        repo_field = pkg.get("repository")
        repo_url = repo_field.get("url") if isinstance(repo_field, dict) else repo_field
        if not isinstance(repo_url, str) or "github.com" not in repo_url.lower():
            warnings.append("package.json 'repository' does not reference a GitHub repository URL")

        keywords = pkg.get("keywords")
        if not isinstance(keywords, list) or not any(
            isinstance(k, str) and k.lower() in {"mcp", "mcp-server"} for k in keywords
        ):
            warnings.append("package.json 'keywords' should include 'mcp' or 'mcp-server'")

        mcp_name = pkg.get("mcpName")
        if not isinstance(mcp_name, str) or not NAMESPACE_RE.match(mcp_name.strip()):
            errors.append(
                "package.json 'mcpName' must be a valid registry namespace (e.g. 'io.github.owner/repo')"
            )

        bin_field = pkg.get("bin")
        bin_paths: list[str] = []
        if isinstance(bin_field, str) and bin_field.strip():
            bin_paths.append(bin_field.strip())
        elif isinstance(bin_field, dict) and bin_field:
            bin_paths.extend(str(v).strip() for v in bin_field.values() if isinstance(v, str) and v.strip())
        else:
            errors.append("package.json must declare a 'bin' entrypoint for stdio MCP execution")

        for rel in bin_paths:
            bp = (repo / rel).resolve()
            if not bp.is_file():
                errors.append(f"package.json bin entrypoint does not exist: {rel}")
            else:
                first_line = bp.read_text(encoding="utf-8", errors="ignore").splitlines()[:1]
                if not first_line or not first_line[0].startswith("#!/usr/bin/env node"):
                    errors.append(
                        f"bin entrypoint '{rel}' must start with '#!/usr/bin/env node' for npx execution"
                    )

    if srv:
        schema = srv.get("$schema")
        if not isinstance(schema, str) or "modelcontextprotocol.io" not in schema:
            warnings.append("server.json should reference the official modelcontextprotocol.io $schema URL")

        srv_name = srv.get("name")
        if not isinstance(srv_name, str) or not NAMESPACE_RE.match(srv_name.strip()):
            errors.append("server.json 'name' must be a valid registry namespace (e.g. 'io.github.owner/repo')")

        srv_title = srv.get("title")
        if not isinstance(srv_title, str) or not srv_title.strip():
            warnings.append("server.json should include a non-empty 'title'")

        srv_desc = srv.get("description")
        if not isinstance(srv_desc, str) or not srv_desc.strip():
            errors.append("server.json missing non-empty string field 'description'")
        elif len(srv_desc.strip()) > MAX_SERVER_DESCRIPTION_LEN:
            errors.append(
                f"server.json 'description' exceeds Official MCP Registry {MAX_SERVER_DESCRIPTION_LEN}-character limit "
                f"({len(srv_desc.strip())} chars)"
            )

        website_url = srv.get("websiteUrl")
        if not is_https_url(website_url):
            errors.append("server.json 'websiteUrl' must be a valid https:// URL")
        else:
            srv_host = host_of(website_url)
            if canonical_host and srv_host != canonical_host:
                warnings.append(
                    f"server.json websiteUrl host ({srv_host}) differs from package.json homepage host ({canonical_host})"
                )
            elif not canonical_host:
                canonical_host = srv_host

        if pkg:
            if isinstance(pkg.get("mcpName"), str) and srv_name != pkg.get("mcpName"):
                errors.append(
                    f"Namespace mismatch: package.json mcpName '{pkg.get('mcpName')}' != server.json name '{srv_name}'"
                )
            if srv.get("version") != pkg.get("version"):
                errors.append(
                    f"Version mismatch: package.json version '{pkg.get('version')}' != server.json version '{srv.get('version')}'"
                )

        packages = srv.get("packages")
        if not isinstance(packages, list) or not packages:
            errors.append("server.json must declare a non-empty 'packages' array")
        else:
            npm_entries = [p for p in packages if isinstance(p, dict) and p.get("registryType") == "npm"]
            if not npm_entries:
                errors.append("server.json 'packages' must include an entry with registryType 'npm'")
            else:
                entry = npm_entries[0]
                if pkg and entry.get("identifier") != pkg.get("name"):
                    errors.append(
                        f"Package identifier mismatch: server.json '{entry.get('identifier')}' != package.json '{pkg.get('name')}'"
                    )
                if pkg and entry.get("version") != pkg.get("version"):
                    errors.append(
                        f"Package version mismatch: server.json packages[0].version '{entry.get('version')}' != package.json '{pkg.get('version')}'"
                    )
                transport = entry.get("transport")
                t_type = transport.get("type") if isinstance(transport, dict) else None
                if t_type != "stdio":
                    warnings.append(
                        f"Expected 'stdio' transport for zero-load local MCP execution; found '{t_type}'"
                    )

    return pkg, srv, canonical_host


def check_licenses_and_data(
    repo: Path, pkg: dict[str, Any] | None, canonical_host: str, errors: list[str], warnings: list[str]
) -> None:
    if not (repo / "LICENSE").is_file() and not (repo / "LICENSE.md").is_file():
        errors.append("Missing code LICENSE file")

    data_dir = repo / "data"
    has_data_files = data_dir.is_dir() and any(p.is_file() for p in data_dir.rglob("*"))
    lic_str = str(pkg.get("license", "")) if pkg else ""

    if has_data_files:
        sources_md = repo / "SOURCES.md"
        if not sources_md.is_file():
            warnings.append("data/ files present without SOURCES.md provenance ledger")
        else:
            src_text = sources_md.read_text(encoding="utf-8", errors="ignore")
            if SCRAPE_WARNING_RE.search(src_text):
                errors.append("SOURCES.md flags uncleaned/unauthorized scraped competitor data")

        if "CC-BY" in lic_str.upper():
            lic_data = repo / "LICENSE-DATA.md"
            if not lic_data.is_file():
                errors.append("Dual CC-BY license declared in package.json but LICENSE-DATA.md is missing")
            else:
                ld_text = lic_data.read_text(encoding="utf-8", errors="ignore")
                if canonical_host and canonical_host not in ld_text.lower():
                    warnings.append(
                        f"LICENSE-DATA.md does not include attribution link host '{canonical_host}'"
                    )

        for json_file in sorted(data_dir.rglob("*.json")):
            try:
                json.loads(json_file.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"Invalid JSON dataset '{json_file.relative_to(repo)}': {exc}")


def check_security(repo: Path, errors: list[str], warnings: list[str]) -> None:
    for env_name in (".env", ".env.local", ".env.production"):
        if (repo / env_name).exists():
            errors.append(f"Secret/environment file must not exist in open repo: {env_name}")

    for path in sorted(repo.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if path.stat().st_size > 2 * 1024 * 1024:
            continue
        rel = str(path.relative_to(repo))
        text = path.read_text(encoding="utf-8", errors="ignore")
        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"Potential secret/internal token ({label}) detected in {rel}")
        if INTERNAL_MCP_RE.search(text) and re.search(r"authorization|bearer|token", text, re.I):
            errors.append(
                f"Potential internal authenticated /api/mcp reference detected in {rel}; keep public MCP read-only and separate"
            )
        if path.name.lower() != "sources.md" and SCRAPE_WARNING_RE.search(text):
            warnings.append(f"Uncleaned competitor-scrape wording found in {rel}")


def check_markdown_doc(
    repo: Path,
    md_path: Path,
    canonical_host: str,
    errors: list[str],
    warnings: list[str],
    require_deep_links: bool,
) -> list[str]:
    rel = str(md_path.relative_to(repo))
    text = md_path.read_text(encoding="utf-8", errors="ignore")
    found_site_urls: list[str] = []

    for raw_url in URL_RE.findall(text):
        cleaned = raw_url.rstrip(".,;:")
        if UTM_RE.search(cleaned):
            errors.append(f"Tracking/UTM query parameter found in open-source doc {rel}: {cleaned}")
        if canonical_host and host_of(cleaned) == canonical_host:
            found_site_urls.append(cleaned)

    for target in MD_LINK_RE.findall(text):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean_target = target.split("#", 1)[0].split("?", 1)[0]
        if not clean_target:
            continue
        resolved = (md_path.parent / clean_target).resolve()
        try:
            resolved.relative_to(repo.resolve())
        except ValueError:
            errors.append(f"Relative link escapes repo root in {rel}: {target}")
            continue
        if not resolved.exists():
            errors.append(f"Broken relative link in {rel}: {target}")

    if require_deep_links and canonical_host:
        if not found_site_urls:
            errors.append(f"{rel} does not link to canonical host '{canonical_host}'")
        else:
            deep = [u for u in found_site_urls if urlparse(u).path not in ("", "/")]
            if not deep:
                warnings.append(
                    f"{rel} only links to the bare homepage of '{canonical_host}'; add canonical deep links to tool/reference pages"
                )

    return sorted(set(found_site_urls))


def check_live_urls(
    urls: list[str], errors: list[str], max_urls: int = 0
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    target_urls = urls[:max_urls] if max_urls > 0 else urls
    for url in target_urls:
        try:
            req = Request(url, headers={"User-Agent": "opc-open-mcp-asset-auditor/0.3"})
            with urlopen(req, timeout=10) as resp:
                status = getattr(resp, "status", 200)
                final_url = resp.geturl()
                x_robots = str(resp.headers.get("X-Robots-Tag", "") or "")
                body = resp.read(32768).decode("utf-8", "ignore")
                low_final = urlparse(final_url).path.lower()
                soft_404 = bool(re.search(r"<title[^>]*>[^<]*(404|not found)", body, re.I))
                login_redir = any(seg in low_final for seg in ("/login", "/signin", "/sign-in"))
                noindex = ("noindex" in x_robots.lower()) or bool(META_ROBOTS_NOINDEX_RE.search(body))
                ok = status == 200 and not soft_404 and not login_redir and not noindex
                results.append(
                    {
                        "url": url,
                        "status": status,
                        "final_url": final_url,
                        "noindex": noindex,
                        "ok": ok,
                    }
                )
                if not ok:
                    errors.append(
                        f"Live URL check failed for {url} "
                        f"(status={status}, final={final_url}, soft_404={soft_404}, "
                        f"login_redirect={login_redir}, noindex={noindex})"
                    )
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            results.append({"url": url, "status": None, "noindex": False, "error": str(exc), "ok": False})
            errors.append(f"Live URL unreachable: {url} ({exc})")
    return results


def audit_repo(
    repo_dir: Path, strict: bool = False, check_urls: bool = False, max_urls: int = 0
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not repo_dir.is_dir():
        return {
            "ok": False,
            "repo": str(repo_dir),
            "errors": [f"Repository directory does not exist: {repo_dir}"],
            "warnings": [],
            "site_urls": [],
        }

    pkg, srv, canonical_host = check_package_and_server(repo_dir, errors, warnings)
    check_licenses_and_data(repo_dir, pkg, canonical_host, errors, warnings)
    check_security(repo_dir, errors, warnings)

    site_urls: set[str] = set()
    if pkg and is_https_url(pkg.get("homepage")):
        site_urls.add(pkg["homepage"])
    if srv and is_https_url(srv.get("websiteUrl")):
        site_urls.add(srv["websiteUrl"])

    readme = repo_dir / "README.md"
    if not readme.is_file():
        errors.append("Missing README.md")
    else:
        site_urls.update(
            check_markdown_doc(repo_dir, readme, canonical_host, errors, warnings, require_deep_links=True)
        )

    i18n_dir = repo_dir / "i18n"
    i18n_files: list[str] = []
    if i18n_dir.is_dir():
        for doc in sorted(i18n_dir.glob("*.md")):
            i18n_files.append(doc.name)
            site_urls.update(
                check_markdown_doc(repo_dir, doc, canonical_host, errors, warnings, require_deep_links=False)
            )

    url_checks: list[dict[str, Any]] = []
    if check_urls and site_urls:
        url_checks = check_live_urls(sorted(site_urls), errors, max_urls=max_urls)

    effective_errors = list(errors)
    if strict:
        effective_errors.extend(f"[strict] {w}" for w in warnings)

    return {
        "ok": len(effective_errors) == 0,
        "repo": str(repo_dir.resolve()),
        "canonical_host": canonical_host,
        "mcp_name": srv.get("name") if srv else None,
        "version": pkg.get("version") if pkg else None,
        "i18n_readmes": i18n_files,
        "site_urls": sorted(site_urls),
        "live_url_checks": url_checks,
        "errors": errors,
        "warnings": warnings,
        "strict": strict,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic pre-publish QA auditor for open-data + stdio MCP asset repos."
    )
    parser.add_argument("repo_dir", help="Path to the standalone open-data + MCP repository")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail on warnings as well as errors (recommended before public release)",
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Perform live HTTP 200, soft-404, login-redirect, and noindex checks against all canonical site URLs",
    )
    parser.add_argument(
        "--max-urls",
        type=int,
        default=0,
        help="Optional cap on live URLs checked when --check-urls is enabled (default: 0 = check all)",
    )
    args = parser.parse_args(argv)
    report = audit_repo(
        Path(args.repo_dir),
        strict=args.strict,
        check_urls=args.check_urls,
        max_urls=max(0, args.max_urls),
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
