#!/usr/bin/env python3
"""
Deterministic QA linter for SEO page refreshes and high-intent organic/GEO drafts.

Zero-dependency Python 3 stdlib checker supporting Markdown and HTML inputs:
  - Placeholder / TODO / template-domain leaks (body + URLs)
  - AI-fluff cliché density
  - Stale freshness-year claims (preserving line boundaries & historical cues)
  - Heading hierarchy (missing/duplicate H1, skipped levels)
  - Embedded JSON-LD syntax and FAQPage/SoftwareApplication sanity
  - Baseline link & H2 preservation diff on refreshes (--baseline)
  - Sitemap membership check for same-origin internal links (--sitemap-urls, .json/.json.gz/.xml/.txt)
  - Optional live HTTP 200 & noindex check on extracted URLs (--check-urls, SSRF-guarded)
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import html as html_lib
import ipaddress
import json
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

USER_AGENT = "SEO-Page-Refresh-QA/0.1 (first-party draft verifier)"

PLACEHOLDER_PATTERNS = [
    (re.compile(r"\b(?:TODO|TBD|FIXME|XXX)\b"), "TODO/TBD/FIXME placeholder"),
    (re.compile(r"\blorem\s+ipsum\b", re.I), "Lorem ipsum placeholder"),
    (re.compile(r"\[(?:insert|add|your|placeholder)[^\]]{0,40}\]", re.I), "Bracketed template placeholder"),
    (re.compile(r"\byour(?:business|domain|brand|company)\.com\b", re.I), "Template domain placeholder"),
]

EXAMPLE_DOMAIN_RE = re.compile(r"\bexample\.(?:com|org|net)\b", re.I)

AI_FLUFF_PATTERNS = [
    re.compile(r"\bin today'?s fast-paced\b", re.I),
    re.compile(r"\bdigital landscape\b", re.I),
    re.compile(r"\bdelve\s+into\b", re.I),
    re.compile(r"\bgame-?changer\b", re.I),
    re.compile(r"\brevolutioniz(?:e|ing|ed)\b", re.I),
    re.compile(r"\bunlock the (?:full )?power of\b", re.I),
    re.compile(r"\bseamless(?:ly)?\s+(?:integrat|solution|experience)\b", re.I),
    re.compile(r"\bcomprehensive guide to everything\b", re.I),
    re.compile(r"\bin conclusion,?\s+it is important to note\b", re.I),
    re.compile(r"\bever-evolving\s+(?:world|landscape|realm)\b", re.I),
    re.compile(r"\btapestry of\b", re.I),
    re.compile(r"\bnavigating the complexities of\b", re.I),
]

FRESHNESS_YEAR_RE = re.compile(
    r"(?P<ctx>\b(?:best|top|guide|updated|pricing|review|comparison|state of|alternatives|ranked)\b[^.!?\n]{0,45}?\b(?P<year>20\d{2})\b)",
    re.I,
)
HISTORICAL_CUE_RE = re.compile(
    r"\b(?:founded|launched|started|since|established|released|published|archived|snapshot|historical|opened|built|back in|from\s+20\d{2}\s+to)\b",
    re.I,
)

JSONLD_SCRIPT_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json(?:\s*;[^"\']*)?["\'][^>]*>(.*?)</script>',
    re.S | re.I,
)

FENCED_CODE_RE = re.compile(r"(?m)^([`~]{3,})[^\n]*\n.*?^\1[ \t]*$", re.S)


class _SimpleHtmlExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.headings: list[tuple[int, str]] = []
        self.links: list[str] = []
        self.meta_robots: list[str] = []
        self.text_parts: list[str] = []
        self._cur_h: int | None = None
        self._h_buf: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap = {k.lower(): (v or "") for k, v in attrs}
        if t in ("script", "style", "noscript", "svg"):
            self._skip_depth += 1
            return
        if t in ("p", "div", "li", "br", "tr", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6") and self._skip_depth == 0:
            self.text_parts.append("\n")
        if t in ("h1", "h2", "h3", "h4", "h5", "h6") and self._skip_depth == 0:
            self._cur_h = int(t[1])
            self._h_buf = []
        elif t == "a":
            href = amap.get("href", "").strip()
            if href:
                self.links.append(href)
        elif t == "meta":
            name = amap.get("name", "").strip().lower()
            content = amap.get("content", "").strip()
            if name in ("robots", "googlebot") and content:
                self.meta_robots.append(content)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg") and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._cur_h is not None and t == f"h{self._cur_h}":
            txt = re.sub(r"\s+", " ", "".join(self._h_buf)).strip()
            if txt:
                self.headings.append((self._cur_h, txt))
            self._cur_h = None
            self._h_buf = []
        if t in ("p", "div", "li", "tr", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6") and self._skip_depth == 0:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._cur_h is not None:
            self._h_buf.append(data)
        self.text_parts.append(data)


def _strip_frontmatter(text: str) -> str:
    clean = text.lstrip("\ufeff")
    m = re.match(r"^---\s*\n.*?\n---\s*\n(.*)$", clean, re.S)
    return m.group(1) if m else clean


def _strip_fenced_code(text: str) -> str:
    return FENCED_CODE_RE.sub("", text)


def extract_document_signals(text: str, is_html: bool = False) -> dict[str, Any]:
    if is_html:
        jsonld_blocks = [m.strip() for m in JSONLD_SCRIPT_RE.findall(text)]
        parser = _SimpleHtmlExtractor()
        parser.feed(text)
        parser.close()
        headings = parser.headings
        links = parser.links
        prose_lines = "\n".join(
            re.sub(r"[ \t]+", " ", line).strip()
            for line in "".join(parser.text_parts).splitlines()
            if line.strip()
        )
        plain = re.sub(r"\s+", " ", prose_lines).strip()
    else:
        body = _strip_fenced_code(_strip_frontmatter(text))
        jsonld_blocks = [m.strip() for m in JSONLD_SCRIPT_RE.findall(body)]
        body_no_script = JSONLD_SCRIPT_RE.sub("", body)
        headings = []
        for line in body_no_script.splitlines():
            hm = re.match(r"^(#{1,6})\s+(.+?)(?:\s+#+)?\s*$", line.strip())
            if hm:
                headings.append((len(hm.group(1)), hm.group(2).strip()))
        md_links = re.findall(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", body_no_script)
        html_links = [html_lib.unescape(u) for u in re.findall(r'<a[^>]+href=["\']([^"\']+)["\']', body_no_script, re.I)]
        bare_links = re.findall(r"(?<![(\"'=])https?://[^\s<>\"'`]+", body_no_script)
        links = [*md_links, *html_links, *[u.rstrip(").,;]>`*:\"'。，；：") for u in bare_links]]

        # Preserve line boundaries for sentence/freshness scanning; also compute collapsed plain text.
        prose = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", body_no_script)
        prose = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", prose)
        prose = re.sub(r"<[^>]+>", " ", prose)
        prose_lines = "\n".join(
            re.sub(r"[ \t]+", " ", line).strip() for line in prose.splitlines() if line.strip()
        )
        plain = re.sub(r"\s+", " ", prose_lines).strip()

    dedup_links: list[str] = []
    seen_l: set[str] = set()
    for raw_l in links:
        u = raw_l.strip()
        if not u or u.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        if u not in seen_l:
            seen_l.add(u)
            dedup_links.append(u)

    words = re.findall(r"[A-Za-z0-9_'-]+|[\u4e00-\u9fff]", plain)
    return {
        "headings": headings,
        "links": dedup_links,
        "jsonldBlocks": jsonld_blocks,
        "plainText": plain,
        "proseLines": prose_lines,
        "wordCount": len(words),
    }


def _normalize_url(link: str, origin: str | None) -> str | None:
    if link.startswith(("http://", "https://")):
        return link
    if link.startswith("//"):
        scheme = urllib.parse.urlsplit(origin).scheme if origin else "https"
        return f"{scheme or 'https'}:{link}"
    if link.startswith("/") and origin:
        return origin.rstrip("/") + link
    return None


def _canonical_compare_key(url: str) -> str:
    """Normalize scheme/host case and trailing slash for baseline link preservation diffs."""
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((scheme, netloc, path, parts.query, ""))


def _is_same_origin(url: str, origin: str | None) -> bool:
    if not origin:
        return False
    u_host = (urllib.parse.urlsplit(url).hostname or "").lower()
    o_host = (urllib.parse.urlsplit(origin).hostname or "").lower()
    return bool(u_host and o_host and u_host == o_host)


def _validate_public_http_url(url: str) -> str | None:
    """Return error string if URL targets non-http(s) or private/loopback/link-local/reserved IPs."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return f"Refused non-http(s) URL: {url}"
    host = parts.hostname.lower().rstrip(".")
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return f"Refused local host: {host}"
    try:
        infos = socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as exc:
        return f"DNS resolution failed for {host}: {exc}"
    if not infos:
        return f"No IP addresses resolved for {host}"
    for info in infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            return f"Invalid resolved IP {ip_str}"
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return f"Refused non-public IP {ip_str} for host {host}"
    return None


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _decompress_partial_gzip(raw: bytes, limit: int = 65536) -> bytes:
    """Safely decompress truncated gzip payloads (e.g., first 64 KB of a large page)."""
    try:
        dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
        out = dec.decompress(raw, limit)
        if out:
            return out
    except zlib.error:
        pass
    try:
        return gzip.decompress(raw)
    except Exception:
        return raw


def fetch_url_status(url: str, timeout: float = 15.0, max_redirects: int = 5) -> dict[str, Any]:
    """Fetch URL live (SSRF-guarded on every redirect hop) to check HTTP status and noindex."""
    cur_url = url
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        _NoRedirectHandler(),
    )

    for _hop in range(max_redirects + 1):
        ssrf_err = _validate_public_http_url(cur_url)
        if ssrf_err:
            return {"url": url, "finalUrl": cur_url, "status": None, "noindex": False, "error": ssrf_err}
        req = urllib.request.Request(
            cur_url,
            headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"},
            method="GET",
        )
        try:
            with opener.open(req, timeout=timeout) as resp:
                raw = resp.read(65536)
                if (resp.headers.get("Content-Encoding") or "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = _decompress_partial_gzip(raw, 65536)
                body = raw.decode("utf-8", errors="replace")
                x_rob = ", ".join(resp.headers.get_all("X-Robots-Tag") or [])
                ctype = (resp.headers.get("Content-Type") or "").lower()
                is_html_resp = (not ctype) or ("html" in ctype) or ("xhtml" in ctype)
                meta_noindex = False
                if body and is_html_resp:
                    parser = _SimpleHtmlExtractor()
                    try:
                        parser.feed(body[:32768])
                        parser.close()
                    except Exception:
                        pass
                    meta_noindex = any("noindex" in r.lower() for r in parser.meta_robots)
                is_noindex = ("noindex" in x_rob.lower()) or meta_noindex
                return {
                    "url": url,
                    "finalUrl": cur_url,
                    "status": resp.status,
                    "noindex": is_noindex,
                    "error": None,
                }
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                loc = exc.headers.get("Location") if exc.headers else None
                if loc:
                    cur_url = urllib.parse.urljoin(cur_url, loc.strip())
                    continue
            return {
                "url": url,
                "finalUrl": cur_url,
                "status": exc.code,
                "noindex": False,
                "error": f"HTTP {exc.code}",
            }
        except Exception as exc:
            return {"url": url, "finalUrl": cur_url, "status": None, "noindex": False, "error": str(exc)}

    return {"url": url, "finalUrl": cur_url, "status": None, "noindex": False, "error": f"Too many redirects (> {max_redirects})"}


def check_draft(
    text: str,
    *,
    is_html: bool = False,
    origin: str | None = None,
    archetype: str = "refresh",
    baseline_text: str | None = None,
    baseline_is_html: bool = False,
    sitemap_urls: set[str] | None = None,
    reference_date: dt.date | None = None,
    allow_example_domain: bool = False,
    allow_link_drop: bool = False,
    check_urls: bool = False,
    max_url_checks: int = 25,
    url_fetcher=None,
) -> dict[str, Any]:
    ref_date = reference_date or dt.date.today()
    sig = extract_document_signals(text, is_html=is_html)
    plain = sig["plainText"]
    prose_lines = sig["proseLines"]
    headings: list[tuple[int, str]] = sig["headings"]
    links: list[str] = sig["links"]
    links_blob = " ".join(links)

    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def add_err(rule: str, detail: str) -> None:
        errors.append({"severity": "ERROR", "rule": rule, "detail": detail})

    def add_warn(rule: str, detail: str) -> None:
        warnings.append({"severity": "WARNING", "rule": rule, "detail": detail})

    # 1. Placeholder / template leaks (body AND link URLs).
    for pat, label in PLACEHOLDER_PATTERNS:
        m = pat.search(plain) or pat.search(links_blob)
        if m:
            add_err("placeholder_leak", f"{label}: matched {m.group(0)!r}")
    if not allow_example_domain:
        m_ex = EXAMPLE_DOMAIN_RE.search(plain) or EXAMPLE_DOMAIN_RE.search(links_blob)
        if m_ex:
            add_err("placeholder_leak", f"Example domain left in draft: {m_ex.group(0)!r}")

    # 2. Heading hierarchy.
    h1s = [t for lvl, t in headings if lvl == 1]
    if len(h1s) == 0:
        add_warn("missing_h1", "Document has no H1 heading.")
    elif len(h1s) > 1:
        add_err("duplicate_h1", f"Document has {len(h1s)} H1 headings: {h1s[:3]}")
    prev_lvl = 0
    for lvl, htext in headings:
        if prev_lvl and lvl > prev_lvl + 1:
            add_warn("skipped_heading_level", f"Heading jumps from H{prev_lvl} to H{lvl} ({htext!r}).")
            break
        prev_lvl = lvl

    # 3. Minimum substance check.
    min_words = 60 if archetype == "geo-entity-facts" else 150
    if sig["wordCount"] < min_words:
        add_warn("thin_content", f"Word/token count {sig['wordCount']} is below {min_words} for archetype '{archetype}'.")

    # 4. AI-fluff clichés.
    fluff_hits: list[str] = []
    for pat in AI_FLUFF_PATTERNS:
        m = pat.search(plain)
        if m:
            fluff_hits.append(m.group(0))
    if len(fluff_hits) >= 4:
        add_err("ai_fluff_excessive", f"Found {len(fluff_hits)} AI-fluff clichés: {', '.join(fluff_hits[:6])}")
    elif fluff_hits:
        add_warn("ai_fluff_cliches", f"Found {len(fluff_hits)} AI-fluff cliché(s): {', '.join(fluff_hits)}")

    # 5. Stale-year freshness claims (> 1 year behind reference year without historical cue).
    stale_hits: list[str] = []
    for m in FRESHNESS_YEAR_RE.finditer(prose_lines):
        yr = int(m.group("year"))
        ctx = m.group("ctx").strip()
        if yr <= ref_date.year - 2:
            window = prose_lines[max(0, m.start() - 40) : min(len(prose_lines), m.end() + 20)]
            if not HISTORICAL_CUE_RE.search(window):
                stale_hits.append(ctx)
    if stale_hits:
        add_warn(
            "stale_year_claim",
            f"Potentially stale freshness year(s) relative to {ref_date.year}: {'; '.join(stale_hits[:3])}",
        )

    # 6. JSON-LD syntax & FAQPage / SoftwareApplication sanity checks.
    jsonld_types: list[str] = []
    for idx, raw_ld in enumerate(sig["jsonldBlocks"], start=1):
        try:
            obj = json.loads(raw_ld)
        except json.JSONDecodeError as exc:
            add_err("invalid_jsonld", f"JSON-LD block #{idx} invalid JSON: {exc}")
            continue
        if isinstance(obj, dict) and isinstance(obj.get("@graph"), list):
            nodes = obj["@graph"]
        elif isinstance(obj, dict):
            nodes = [obj]
        elif isinstance(obj, list):
            nodes = obj
        else:
            add_err("invalid_jsonld", f"JSON-LD block #{idx} root must be an object or array")
            continue
        if not nodes:
            add_err("invalid_jsonld", f"JSON-LD block #{idx} contains no nodes")
            continue
        for node in nodes:
            if not isinstance(node, dict):
                add_err("invalid_jsonld", f"JSON-LD block #{idx} contains non-object node")
                continue
            ntype = node.get("@type")
            types = [ntype] if isinstance(ntype, str) else (list(ntype) if isinstance(ntype, list) else [])
            if not types:
                add_err("invalid_jsonld", f"JSON-LD block #{idx} node missing @type")
            jsonld_types.extend(str(t) for t in types)
            if "FAQPage" in types:
                me = node.get("mainEntity")
                if not isinstance(me, list) or len(me) == 0:
                    add_err("invalid_jsonld", f"JSON-LD FAQPage block #{idx} has empty mainEntity")
            if "SoftwareApplication" in types or "WebApplication" in types:
                if not node.get("name"):
                    add_err("invalid_jsonld", f"JSON-LD SoftwareApplication/WebApplication block #{idx} missing name")
                if "aggregateRating" in node:
                    add_warn(
                        "jsonld_unverified_rating",
                        f"JSON-LD block #{idx} includes aggregateRating; ensure it matches verified real user reviews.",
                    )

    # 7. Link normalization, relative-link hygiene & sitemap membership.
    normalized_links: list[str] = []
    internal_links: list[str] = []
    external_links: list[str] = []
    skipped_root_relative = 0
    for raw_l in links:
        norm = _normalize_url(raw_l, origin)
        if norm is None:
            if raw_l.startswith("/"):
                skipped_root_relative += 1
            else:
                add_warn("non_http_or_relative_link", f"Relative or non-HTTP link without leading slash: {raw_l!r}")
            continue
        normalized_links.append(norm)
        if _is_same_origin(norm, origin):
            internal_links.append(norm)
        else:
            external_links.append(norm)

    if skipped_root_relative > 0 and (sitemap_urls is not None or check_urls):
        add_warn(
            "origin_required_for_relative_links",
            f"Skipped {skipped_root_relative} root-relative link(s) during sitemap/URL checks because --origin was not supplied.",
        )

    unverified_internal: list[str] = []
    if sitemap_urls is not None:
        sm_keys = {_canonical_compare_key(u) for u in sitemap_urls}
        for u in internal_links:
            clean_u = u.split("#", 1)[0].split("?", 1)[0]
            if clean_u not in sitemap_urls and _canonical_compare_key(clean_u) not in sm_keys:
                unverified_internal.append(u)
        if unverified_internal:
            add_warn(
                "unverified_internal_links",
                f"{len(unverified_internal)} same-origin link(s) not found in supplied sitemap: {', '.join(unverified_internal[:5])}",
            )

    # 8. Baseline preservation diff (refreshes) with canonical URL normalization.
    dropped_links: list[str] = []
    dropped_h2s: list[str] = []
    if baseline_text is not None:
        base_sig = extract_document_signals(baseline_text, is_html=baseline_is_html)
        cur_raw_set = set(links)
        cur_norm_keys = {_canonical_compare_key(u) for u in normalized_links}
        for bl in base_sig["links"]:
            bl_norm = _normalize_url(bl, origin)
            if bl in cur_raw_set:
                continue
            if bl_norm is not None and _canonical_compare_key(bl_norm) in cur_norm_keys:
                continue
            dropped_links.append(bl)
        if dropped_links:
            msg = f"{len(dropped_links)} baseline link(s) missing from refreshed draft: {', '.join(dropped_links[:5])}"
            if allow_link_drop:
                add_warn("dropped_baseline_links", msg)
            else:
                add_err("dropped_baseline_links", msg)

        cur_h2_set = {t.lower() for lvl, t in headings if lvl == 2}
        for lvl, t in base_sig["headings"]:
            if lvl == 2 and t.lower() not in cur_h2_set:
                dropped_h2s.append(t)
        if dropped_h2s:
            add_warn(
                "dropped_baseline_h2s",
                f"{len(dropped_h2s)} baseline H2 heading(s) removed/renamed: {', '.join(dropped_h2s[:5])}",
            )

    # 9. Optional live URL check.
    url_checks: list[dict[str, Any]] = []
    if check_urls and normalized_links:
        fetcher = url_fetcher or fetch_url_status
        for u in normalized_links[: max(0, max_url_checks)]:
            res = fetcher(u)
            url_checks.append(res)
            if res.get("error") or (res.get("status") or 0) >= 400:
                add_err("broken_url", f"{u} failed live check (status={res.get('status')}, err={res.get('error')})")
            elif res.get("noindex") and _is_same_origin(u, origin):
                add_err("noindex_internal_link", f"Same-origin link {u} serves noindex")

    return {
        "ok": len(errors) == 0,
        "archetype": archetype,
        "wordCount": sig["wordCount"],
        "h1Count": len(h1s),
        "h2Count": sum(1 for lvl, _ in headings if lvl == 2),
        "internalLinkCount": len(internal_links),
        "externalLinkCount": len(external_links),
        "jsonLdTypes": jsonld_types,
        "droppedBaselineLinks": dropped_links,
        "droppedBaselineH2s": dropped_h2s,
        "unverifiedInternalLinks": unverified_internal,
        "urlChecks": url_checks,
        "errorCount": len(errors),
        "warningCount": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def _load_sitemap_urls(path: Path) -> set[str]:
    if path.suffix.lower() == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as gz:
            raw = gz.read()
        is_json = path.name.lower().endswith(".json.gz")
    else:
        raw = path.read_text(encoding="utf-8")
        is_json = path.suffix.lower() == ".json"
    if is_json:
        data = json.loads(raw)
        if isinstance(data, list):
            return {str(u).strip() for u in data if str(u).strip()}
        if isinstance(data, dict) and isinstance(data.get("urls"), list):
            return {str(u).strip() for u in data["urls"] if str(u).strip()}
    if "<loc>" in raw:
        return {u.strip() for u in re.findall(r"<loc>(.*?)</loc>", raw) if u.strip()}
    return {line.strip() for line in raw.splitlines() if line.strip().startswith(("http://", "https://"))}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Deterministic QA linter for SEO page refresh drafts.")
    p.add_argument("--file", required=True, help="Draft Markdown or HTML file to check.")
    p.add_argument("--origin", help="Canonical HTTPS site origin (e.g. https://mysite.com).")
    p.add_argument(
        "--archetype",
        default="refresh",
        choices=["refresh", "vs-comparison", "mini-tool", "data-study", "geo-entity-facts"],
    )
    p.add_argument("--baseline", help="Pre-edit Markdown/HTML file to detect dropped links or H2s.")
    p.add_argument("--sitemap-urls", help="JSON/JSON.GZ/XML/TXT file of live canonical sitemap URLs.")
    p.add_argument("--reference-date", help="ISO date YYYY-MM-DD for stale-year checks (default today).")
    p.add_argument("--allow-example-domain", action="store_true")
    p.add_argument("--allow-link-drop", action="store_true", help="Downgrade dropped baseline links from ERROR to WARNING.")
    p.add_argument("--check-urls", action="store_true", help="Verify extracted URLs live for HTTP 200 and noindex.")
    p.add_argument("--max-url-checks", type=int, default=25)
    p.add_argument("--strict", action="store_true", help="Exit non-zero on warnings as well as errors.")
    args = p.parse_args(argv)

    draft_path = Path(args.file)
    if not draft_path.is_file():
        print(json.dumps({"ok": False, "error": f"Draft file not found: {draft_path}"}), file=sys.stderr)
        return 2
    draft_text = draft_path.read_text(encoding="utf-8")
    is_html = draft_path.suffix.lower() in (".html", ".htm")

    baseline_text = None
    baseline_is_html = False
    if args.baseline:
        bp = Path(args.baseline)
        if not bp.is_file():
            print(json.dumps({"ok": False, "error": f"Baseline file not found: {bp}"}), file=sys.stderr)
            return 2
        baseline_text = bp.read_text(encoding="utf-8")
        baseline_is_html = bp.suffix.lower() in (".html", ".htm")

    sitemap_set = _load_sitemap_urls(Path(args.sitemap_urls)) if args.sitemap_urls else None
    ref_date = dt.date.fromisoformat(args.reference_date) if args.reference_date else None

    result = check_draft(
        draft_text,
        is_html=is_html,
        origin=args.origin,
        archetype=args.archetype,
        baseline_text=baseline_text,
        baseline_is_html=baseline_is_html,
        sitemap_urls=sitemap_set,
        reference_date=ref_date,
        allow_example_domain=bool(args.allow_example_domain),
        allow_link_drop=bool(args.allow_link_drop),
        check_urls=bool(args.check_urls),
        max_url_checks=args.max_url_checks,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["errorCount"] > 0:
        return 1
    if args.strict and result["warningCount"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
