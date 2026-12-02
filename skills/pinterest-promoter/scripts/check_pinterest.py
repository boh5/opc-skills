#!/usr/bin/env python3
"""Deterministic linter for pinterest-promoter dispatches (standard-pin and video-pin).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


PINTEREST_FORMATS = ("standard-pin", "video-pin")
EXPECTED_UTM_SOURCE = "pinterest"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}
BLOCKED_SHORTENER_HOSTS = {
    "bit.ly",
    "www.bit.ly",
    "tinyurl.com",
    "www.tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "rb.gy",
    "shorturl.at",
    "cutt.ly",
    "is.gd",
    "rebrand.ly",
    "tiny.cc",
    "buff.ly",
    "linktr.ee",
    "www.linktr.ee",
}

URL_RE = re.compile(
    r"https?://[^\s<>()\[\]\"'`“”‘’\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+",
    re.I,
)
HASHTAG_RE = re.compile(r"(?:^|[\s(])#([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
HARD_HYPE_PATTERNS = (
    (re.compile(r"\bgame[- ]changing\b", re.I), "AI hype cliché: 'game-changing'"),
    (re.compile(r"\brevolutionary\b", re.I), "AI hype cliché: 'revolutionary'"),
    (re.compile(r"\bunlock(?:ing)?\s+the\s+power\s+of\b", re.I), "AI hype cliché: 'unlock the power of'"),
    (re.compile(r"\bdelve\s+into\b", re.I), "AI cliché: 'delve into'"),
    (re.compile(r"(?:^|\s)#1\s+(?:best|free|online|tool|app|website)\b", re.I), "Ungrounded superlative claim: '#1'"),
)
SOFT_AI_PATTERNS = (
    (re.compile(r"\bseamless(?:ly)?\b", re.I), "Soft AI cliché: 'seamless'"),
    (re.compile(r"\belevate\s+your\b", re.I), "Soft AI cliché: 'elevate your'"),
)


def normalize_url(url: str) -> str:
    raw = url.strip().rstrip(".,;:!?)")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return raw
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urllib.parse.urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, "", parsed.query, ""))


def strip_utm_url(url: str) -> str:
    raw = url.strip().rstrip(".,;:!?)")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return raw
    kept = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in UTM_PARAM_SET
    ]
    query = urllib.parse.urlencode(kept, doseq=True)
    return normalize_url(urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", query, "")))


def extract_utm_params(url: str) -> dict[str, str]:
    parsed = urllib.parse.urlparse(url.strip().rstrip(".,;:!?)"))
    out: dict[str, str] = {}
    for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        kl = k.lower()
        if kl in UTM_PARAM_SET and kl not in out and v.strip():
            out[kl] = v.strip()
    return out


def parse_verified_urls(raw: object) -> dict[str, int]:
    out: dict[str, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, int):
                out[normalize_url(str(k))] = v
            elif isinstance(v, dict) and "status" in v:
                out[normalize_url(str(v.get("url") or k))] = int(v["status"])
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and "url" in item and "status" in item:
                out[normalize_url(str(item["url"]))] = int(item["status"])
    return out


def check_hygiene(text: str, field: str, errors: list[str], warnings: list[str], allow_synthetic: bool) -> None:
    if not text:
        return
    if PLACEHOLDER_RE.search(text):
        errors.append(f"{field}: unresolved placeholder token")
    if not allow_synthetic and re.search(r"https?://(?:www\.)?example\.(?:com|org|net|test)\b", text, re.I):
        errors.append(f"{field}: example.* placeholder URL in non-synthetic draft")
    for pat, msg in HARD_HYPE_PATTERNS:
        if pat.search(text):
            errors.append(f"{field}: {msg}")
    for pat, msg in SOFT_AI_PATTERNS:
        if pat.search(text):
            warnings.append(f"{field}: {msg}")


def lint_pinterest(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "standard-pin")).strip().lower()
    if fmt not in PINTEREST_FORMATS:
        errors.append(f"format must be one of {PINTEREST_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    # Fail-closed media QA gate
    media_status = str(data.get("media_status", "")).strip().lower()
    media_path = str(data.get("media_path") or "").strip()
    media_qa = data.get("media_qa_passed")
    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks Pinterest publishing")
    if media_path and media_qa is False:
        errors.append("media_path is set but media_qa_passed is false; fail-closed gate blocks failed-QA Pin asset")
    elif effective_publish:
        if not media_path:
            errors.append("media_path is required for live Pinterest publishing (--for-publish)")
        if media_qa is not True:
            errors.append("media_qa_passed must be true for live Pinterest publishing (--for-publish)")
    elif media_qa is False and not media_path:
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live upload)")

    verified = parse_verified_urls(data.get("verified_urls"))
    if not verified:
        errors.append("verified_urls is missing or empty")
    else:
        non_200 = [u for u, st in verified.items() if st != 200]
        if non_200:
            errors.append(f"verified_urls contains non-200 URL(s): {', '.join(non_200)}")

    def check_url(u: str, field: str, *, require_utm: bool = True) -> None:
        host = urllib.parse.urlparse(u).netloc.lower()
        if host in BLOCKED_SHORTENER_HOSTS:
            errors.append(
                f"{field}: URL '{u}' uses blocked URL shortener/redirect host '{host}' "
                "(Pinterest spam filters penalize shorteners and redirect chains; link directly to the canonical claimed domain)"
            )
            return
        nu = normalize_url(u)
        base = strip_utm_url(u)
        status = verified.get(nu) if nu in verified else verified.get(base)
        if status is None or status != 200:
            errors.append(f"{field}: URL '{u}' must appear in verified_urls with status 200")
            return
        if not allow_untagged_urls:
            src = extract_utm_params(u).get("utm_source", "").lower()
            if require_utm and not src:
                errors.append(
                    f"{field}: URL '{u}' is missing utm_source={EXPECTED_UTM_SOURCE} "
                    f"(append ?utm_source={EXPECTED_UTM_SOURCE} so mobile in-app browser handoffs preserve Pinterest attribution)"
                )
            elif src and src != EXPECTED_UTM_SOURCE:
                errors.append(f"{field}: URL '{u}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")

    dest_url = str(data.get("destination_url", "")).strip()
    if not dest_url:
        errors.append("destination_url is required")
    else:
        check_url(dest_url, "destination_url", require_utm=True)

    domain_claimed = data.get("domain_claimed")
    if domain_claimed is False:
        msg = (
            "domain_claimed is false: claim the destination domain in Pinterest Business Settings "
            "before scaling outbound Pins to avoid domain-level spam blocks"
        )
        if effective_publish:
            errors.append(msg)
        else:
            warnings.append(msg)
    elif domain_claimed is None and effective_publish:
        warnings.append(
            "domain_claimed is not set in dispatch JSON; verify the destination domain is claimed in Pinterest Business Settings before publishing"
        )

    board = str(data.get("board", "")).strip()
    if not board:
        errors.append("board is required")

    topics = data.get("tagged_topics")
    if not isinstance(topics, list) or not topics:
        warnings.append("tagged_topics is empty (recommend 2-5 Pinterest tagged topics for search discovery)")
    elif len(topics) > 10:
        errors.append(f"tagged_topics has too many entries ({len(topics)} > 10)")
    elif len(topics) < 2 or len(topics) > 5:
        warnings.append(f"tagged_topics has {len(topics)} entries (recommend 2-5 focused Pinterest topics)")
    metrics["tagged_topic_count"] = len(topics) if isinstance(topics, list) else 0

    if "ai_modified" not in data or not isinstance(data.get("ai_modified"), bool):
        errors.append("ai_modified boolean is required for honest Pinterest AI disclosure")
    elif data.get("ai_modified") is True:
        if not str(data.get("ai_disclosure_note", "")).strip():
            warnings.append("ai_modified is true; add ai_disclosure_note explaining which elements are AI-generated or edited")
        warnings.append(
            "ai_modified is true: Pinterest applies an 'AI modified' label and users enabling 'See fewer Gen AI Pins' may filter it out; "
            "prefer authentic non-AI product/grid renders (ai_modified=false) for Standard Pins"
        )

    title = str(data.get("title", "")).strip()
    if not title:
        errors.append("title is required")
    else:
        metrics["title_len"] = len(title)
        if len(title) > 100:
            errors.append(f"title exceeds 100 chars ({len(title)})")
        check_hygiene(title, "title", errors, warnings, allow_synthetic)

    desc = str(data.get("description", "")).strip()
    if not desc:
        errors.append("description is required")
    else:
        metrics["description_len"] = len(desc)
        if len(desc) > 500:
            errors.append(f"description exceeds 500 chars ({len(desc)})")
        elif len(desc) < 100:
            warnings.append(f"description is short ({len(desc)} chars; recommend 150-450 keyword-rich chars)")
        check_hygiene(desc, "description", errors, warnings, allow_synthetic)
        tags = HASHTAG_RE.findall(desc)
        metrics["hashtag_count"] = len(tags)
        if len(tags) > 2:
            errors.append(f"description has too many hashtags ({len(tags)} > 2; Pinterest prefers natural keywords and tagged_topics)")
        elif len(tags) > 0:
            warnings.append("description contains hashtags; Pinterest visual search generally performs cleaner with 0 hashtags + tagged_topics")
        for u in URL_RE.findall(desc):
            clean = u.rstrip(".,;:!?)\"'`]")
            check_url(clean, "description", require_utm=True)

    alt_text = str(data.get("alt_text", "")).strip()
    if not alt_text:
        errors.append("alt_text is required for Pinterest accessibility and visual search")
    else:
        metrics["alt_text_len"] = len(alt_text)
        if len(alt_text) > 500:
            errors.append(f"alt_text exceeds 500 chars ({len(alt_text)})")
        check_hygiene(alt_text, "alt_text", errors, warnings, allow_synthetic)
        norm_alt = re.sub(r"\s+", " ", alt_text.lower())
        if title and norm_alt == re.sub(r"\s+", " ", title.lower()):
            errors.append("alt_text must describe the image visually instead of duplicating title verbatim")
        if desc and norm_alt == re.sub(r"\s+", " ", desc.lower()):
            errors.append("alt_text must describe the image visually instead of duplicating description verbatim")

    if fmt == "video-pin" and not data.get("cover_path") and not data.get("cover_note"):
        warnings.append("video-pin should specify cover_path or cover_note for a sharp grid thumbnail")

    content_lang = str(data.get("content_language", "en")).strip().lower()
    review_lang = str(data.get("review_language", "")).strip().lower()
    if review_lang and content_lang and review_lang != content_lang:
        tr = data.get("review_translation") if isinstance(data.get("review_translation"), dict) else {}
        for req_k in ("title", "description", "alt_text"):
            val = str(tr.get(req_k, "")).strip()
            if not val:
                errors.append(f"review_translation.{req_k} is required when review_language differs from content_language")
            else:
                check_hygiene(val, f"review_translation.{req_k}", errors, warnings, allow_synthetic)
                for u in URL_RE.findall(val):
                    clean = u.rstrip(".,;:!?)\"'`]")
                    check_url(clean, f"review_translation.{req_k}", require_utm=False)

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    p = argparse.ArgumentParser(description="Deterministic linter for pinterest-promoter JSON dispatches")
    p.add_argument("--file", required=True, help="Path to pinterest.json")
    p.add_argument("--for-publish", action="store_true", help="Enforce live publish media_path and media_qa_passed=true gates")
    args = p.parse_args()
    path = Path(args.file).expanduser().resolve()
    if not path.is_file():
        print(json.dumps({"ok": False, "error": f"File not found: {path}"}), file=sys.stderr)
        sys.exit(2)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "error": f"Invalid JSON: {exc}"}), file=sys.stderr)
        sys.exit(2)
    res = lint_pinterest(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
