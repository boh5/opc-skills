#!/usr/bin/env python3
"""Deterministic linter for tiktok-promoter dispatches (video and photo-mode).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


TIKTOK_FORMATS = ("video", "photo-mode")
EXPECTED_UTM_SOURCE = "tiktok"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}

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
    (re.compile(r"\btake\s+(?:your|it)\s+[^.!?\n]{0,30}\bto\s+the\s+next\s+level\b", re.I), "AI hype cliché: 'to the next level'"),
    (re.compile(r"\bdelve\s+into\b", re.I), "AI cliché: 'delve into'"),
    (re.compile(r"\b(?:dm|pm|message)\s+me\s+(?:for\s+(?:the\s+)?link|['\"]?link['\"]?)\b", re.I), "Spam bait: 'DM me for the link'"),
    (re.compile(r"\bcomment\s+['\"]?(?:link|info|send)['\"]?\s+(?:below|and\s+i['’]?ll)\b", re.I), "Spam bait: 'comment LINK below'"),
    (re.compile(r"\b(?:tap|click)\s+(?:the\s+)?link\s+(?:below|in\s+(?:(?:the|my|our)\s+)?caption)\b", re.I), "TikTok captions do not have clickable links"),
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


def _check_text_hygiene(text: str, field: str, errors: list[str], warnings: list[str], allow_synthetic: bool) -> None:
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


def lint_tiktok(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "video")).strip().lower()
    if fmt not in TIKTOK_FORMATS:
        errors.append(f"format must be one of {TIKTOK_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    verified = parse_verified_urls(data.get("verified_urls"))
    bio_url = str(data.get("bio_url", "")).strip()
    if bio_url:
        parsed_bio = urllib.parse.urlparse(bio_url)
        if parsed_bio.scheme not in ("http", "https") or not parsed_bio.netloc:
            errors.append(f"bio_url '{bio_url}' must be a valid http(s) URL")
        else:
            if verified:
                nu = normalize_url(bio_url)
                base = strip_utm_url(bio_url)
                status = verified.get(nu) if nu in verified else verified.get(base)
                if status is None or status != 200:
                    errors.append(f"bio_url '{bio_url}' must appear in verified_urls with status 200")
            if not allow_untagged_urls:
                src = extract_utm_params(bio_url).get("utm_source", "").lower()
                if not src:
                    errors.append(
                        f"bio_url '{bio_url}' is missing utm_source={EXPECTED_UTM_SOURCE} "
                        f"(append ?utm_source={EXPECTED_UTM_SOURCE} so TikTok bio clicks preserve attribution)"
                    )
                elif src != EXPECTED_UTM_SOURCE:
                    errors.append(f"bio_url '{bio_url}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")

    if "ai_modified" not in data or not isinstance(data.get("ai_modified"), bool):
        errors.append("ai_modified boolean is required for accurate TikTok AI content disclosure")

    media_status = str(data.get("media_status", "")).strip().lower()
    media_paths = [str(p).strip() for p in data.get("media_paths", []) if str(p).strip()] if isinstance(data.get("media_paths"), list) else []
    media_path = str(data.get("media_path") or "").strip()
    if media_path and media_path not in media_paths:
        media_paths.insert(0, media_path)
    media_qa = data.get("media_qa_passed")

    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks TikTok publishing")
    if media_paths and media_qa is False:
        errors.append("media_paths set but media_qa_passed is false; fail-closed gate blocks failed-QA assets")
    elif effective_publish:
        if not media_paths:
            errors.append("media_paths is required for live TikTok publishing (--for-publish)")
        if media_qa is not True:
            errors.append("media_qa_passed must be true for live TikTok publishing (--for-publish)")
    elif media_qa is False and not media_paths:
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live upload)")

    slide_texts = [str(s).strip() for s in data.get("slide_texts", []) if str(s).strip()] if isinstance(data.get("slide_texts"), list) else []
    if fmt == "photo-mode":
        if media_paths and len(media_paths) < 2:
            errors.append(f"photo-mode requires at least 2 slides in media_paths (got {len(media_paths)})")
        elif media_paths and len(media_paths) > 10:
            warnings.append(f"photo-mode has {len(media_paths)} slides (recommend 3-8 swipeable slides)")
        if slide_texts:
            metrics["slide_text_count"] = len(slide_texts)
            if len(slide_texts) < 2:
                errors.append(f"photo-mode slide_texts must have at least 2 slides (got {len(slide_texts)})")
            for idx, st in enumerate(slide_texts):
                _check_text_hygiene(st, f"slide_texts[{idx}]", errors, warnings, allow_synthetic)
            if media_paths and len(media_paths) != len(slide_texts):
                warnings.append(f"photo-mode media_paths ({len(media_paths)}) and slide_texts ({len(slide_texts)}) counts differ")
        elif not media_paths:
            errors.append("photo-mode requires either media_paths (>= 2 slides) or dry-run slide_texts (>= 2 slides)")
    elif fmt == "video":
        dur = data.get("duration_sec")
        if isinstance(dur, (int, float)):
            if dur <= 0:
                errors.append("duration_sec must be positive")
            elif dur > 180:
                warnings.append(f"duration_sec is {dur}s (TikTok promo sweet spot is 15-60s)")
        hook = str(data.get("hook_0_3s", "")).strip()
        if hook:
            _check_text_hygiene(hook, "hook_0_3s", errors, warnings, allow_synthetic)
        ost = data.get("on_screen_text")
        if isinstance(ost, list):
            for idx, item in enumerate(ost):
                txt = item.get("text", "") if isinstance(item, dict) else str(item)
                _check_text_hygiene(str(txt), f"on_screen_text[{idx}]", errors, warnings, allow_synthetic)

    caption = str(data.get("caption", "")).strip()
    if not caption:
        errors.append("caption is required")
    else:
        metrics["caption_len"] = len(caption)
        if len(caption) > 2200:
            errors.append(f"caption exceeds 2200 chars ({len(caption)})")
        first_line = next((ln.strip() for ln in caption.splitlines() if ln.strip()), "")
        metrics["first_line_len"] = len(first_line)
        if len(first_line) > 125:
            warnings.append(f"caption first line is {len(first_line)} chars (recommend <= 125 before fold)")
        _check_text_hygiene(caption, "caption", errors, warnings, allow_synthetic)
        if URL_RE.search(caption):
            warnings.append("caption contains raw https:// URL (TikTok captions are not clickable; prefer clean domain + link in bio)")
        if caption.count("!") >= 3:
            warnings.append(f"caption: excessive exclamation marks ({caption.count('!')})")

        tags = HASHTAG_RE.findall(caption)
        metrics["hashtag_count"] = len(tags)
        if len(tags) > 8:
            errors.append(f"caption has too many hashtags ({len(tags)} > 8)")
        elif len(tags) < 3:
            warnings.append(f"caption has only {len(tags)} hashtag(s) (recommend 3-6 targeted niche tags on TikTok)")

    content_lang = str(data.get("content_language", "en")).strip().lower()
    review_lang = str(data.get("review_language", "")).strip().lower()
    if review_lang and content_lang and review_lang != content_lang:
        tr = data.get("review_translation") if isinstance(data.get("review_translation"), dict) else {}
        tr_cap = str(tr.get("caption", "")).strip()
        if not tr_cap:
            errors.append("review_translation.caption is required when review_language differs from content_language")
        else:
            _check_text_hygiene(tr_cap, "review_translation.caption", errors, warnings, allow_synthetic)
        if fmt == "photo-mode" and slide_texts:
            tr_slides = tr.get("slide_texts") if isinstance(tr.get("slide_texts"), list) else []
            if len(tr_slides) != len(slide_texts) or any(not str(x).strip() for x in tr_slides):
                errors.append("review_translation.slide_texts must match slide_texts count when review_language differs")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    p = argparse.ArgumentParser(description="Deterministic linter for tiktok-promoter JSON dispatches")
    p.add_argument("--file", required=True, help="Path to tiktok.json")
    p.add_argument("--for-publish", action="store_true", help="Enforce live publish media_paths and media_qa_passed=true gates")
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
    res = lint_tiktok(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
