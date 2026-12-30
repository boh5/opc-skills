#!/usr/bin/env python3
"""Deterministic linter for threads-promoter dispatches (native-video, carousel, visual-post, text-post, thread, quote-post, listening-reply).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


THREADS_FORMATS = (
    "native-video",
    "carousel",
    "visual-post",
    "text-post",
    "thread",
    "quote-post",
    "listening-reply",
)
EXPECTED_UTM_SOURCE = "threads"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
URL_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "ow.ly", "goo.gl", "rb.gy", "is.gd", "buff.ly"}

URL_RE = re.compile(
    r"https?://[^\s<>()\[\]\"'`“”‘’\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+",
    re.I,
)
BARE_LINK_RE = re.compile(
    r"(?<![@\w/])(?:www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
    r"(?:co\.uk|com\.au|com\.sg|co\.jp|com\.tw|com\.hk|org\.uk|"
    r"com|org|net|io|app|dev|ai|co|gg|me|tools|site|xyz|so|page|test|studio|pro|online|live|store|info|tv|cc|"
    r"sg|jp|ca|uk|de|au|fr|kr|tw|cn|hk|eu|nl|se|ch|us|tech|club|design|build|works|cloud)"
    r"(?![a-z0-9-])(?:/[^\s<>()\[\]\"'`]*)?",
    re.I,
)
HASHTAG_RE = re.compile(
    r"(?<![A-Za-z0-9_/])#(?!#)(?!\d+(?:\b|$))([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)",
    re.U,
)
DOUBLE_HASH_RE = re.compile(
    r"(?<![A-Za-z0-9_/])(##+[\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)",
    re.U,
)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
THREADS_POST_RE = re.compile(
    r"^https?://(?:(?:www|m)\.)?threads\.(?:com|net)/(?:@[^/\s]+/post/[A-Za-z0-9_-]+|t/[A-Za-z0-9_-]+)(?:/?(?:\?[^\s]*)?(?:#[^\s]*)?)?$",
    re.I,
)
MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S", re.M)
MARKDOWN_BOLD_RE = re.compile(r"\*\*[^*\n]{2,}\*\*")

HARD_HYPE_PATTERNS = (
    (re.compile(r"\bgame[- ]changing\b", re.I), "AI hype cliché: 'game-changing'"),
    (re.compile(r"\brevolutionary\b", re.I), "AI hype cliché: 'revolutionary'"),
    (re.compile(r"\bunlock(?:ing)?\s+the\s+power\s+of\b", re.I), "AI hype cliché: 'unlock the power of'"),
    (re.compile(r"\btake\s+(?:your|it)\s+[^.!?\n]{0,30}\bto\s+the\s+next\s+level\b", re.I), "AI hype cliché: 'to the next level'"),
    (re.compile(r"\bin\s+today['’]s\s+fast[- ]paced\s+world\b", re.I), "AI hype cliché: 'in today's fast-paced world'"),
    (re.compile(r"\bdelve\s+into\b", re.I), "AI cliché: 'delve into'"),
    (re.compile(r"\b(?:dm|pm|message)\s+me\s+(?:for\s+(?:the\s+)?link|['\"]?link['\"]?)\b", re.I), "Spam bait: 'DM me for the link'"),
    (re.compile(r"\bcomment\s+['\"]?(?:link|info|send)['\"]?\s+(?:below|and\s+i['’]?ll)\b", re.I), "Spam bait: 'comment LINK below'"),
    (re.compile(r"(?:^|\s)#1\s+(?:best|free|online|tool|app|website)\b", re.I), "Ungrounded superlative claim: '#1'"),
)
SOFT_AI_PATTERNS = (
    (re.compile(r"\bseamless(?:ly)?\b", re.I), "Soft AI cliché: 'seamless'"),
    (re.compile(r"\belevate\s+your\b", re.I), "Soft AI cliché: 'elevate your'"),
    (re.compile(r"\blet['’]s\s+dive\s+in\b", re.I), "Soft AI cliché: 'let's dive in'"),
    (re.compile(r"\bhere['’]s\s+why\b", re.I), "Soft AI cliché: 'here's why'"),
)


def _clean_str(val: object) -> str:
    return val.strip() if isinstance(val, str) else ""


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


def extract_urls(text: str) -> list[str]:
    if not text:
        return []
    return [m.rstrip(".,;:!?)\"'`]") for m in URL_RE.findall(text) if m.rstrip(".,;:!?)\"'`]")]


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


def _find_bare_domains(text: str, extra_hosts: set[str]) -> list[str]:
    found: list[str] = []
    stripped = URL_RE.sub(" ", text)
    for m in BARE_LINK_RE.findall(stripped):
        clean = m.rstrip(".,;:!?)\"'`]")
        if clean and clean not in found:
            found.append(clean)
    lower = stripped.lower()
    for host in extra_hosts:
        if host and "." in host and re.search(rf"(?<![@\w/]){re.escape(host)}(?![\w-])", lower):
            if host not in found:
                found.append(host)
    return found


def threads_char_length(text: str) -> int:
    """Count Threads character budget (500 max; astral emoji codepoints count as 4 UTF-8 bytes)."""
    total = 0
    for ch in text:
        total += 4 if ord(ch) > 0xFFFF else 1
    return total


def check_post_hygiene(
    text: str,
    field: str,
    errors: list[str],
    warnings: list[str],
    *,
    allow_synthetic: bool,
    brand_name: str = "",
    has_topic_tag: bool = False,
    check_tags: bool = True,
) -> int:
    tlen = threads_char_length(text)
    if tlen > 500:
        errors.append(f"{field}: exceeds 500-char Threads limit ({tlen}/500 weighted chars)")
    elif tlen > 450:
        warnings.append(f"{field}: very close to 500-char Threads limit ({tlen}/500)")

    if PLACEHOLDER_RE.search(text):
        errors.append(f"{field}: unresolved placeholder token")
    if not allow_synthetic and re.search(r"https?://(?:www\.)?example\.(?:com|org|net|test)\b", text, re.I):
        errors.append(f"{field}: example.* placeholder URL in non-synthetic draft")
    if MARKDOWN_HEADING_RE.search(text):
        errors.append(f"{field}: Markdown headings are not native Threads copy")
    if MARKDOWN_BOLD_RE.search(text):
        errors.append(f"{field}: Markdown bold (**text**) is not native Threads copy")

    for pat, msg in HARD_HYPE_PATTERNS:
        if pat.search(text):
            errors.append(f"{field}: {msg}")
    for pat, msg in SOFT_AI_PATTERNS:
        if pat.search(text):
            warnings.append(f"{field}: {msg}")

    prose_without_urls = URL_RE.sub(" ", text)

    if check_tags:
        double_tags = DOUBLE_HASH_RE.findall(prose_without_urls)
        if double_tags:
            errors.append(f"{field}: malformed double-hash tag(s): {', '.join(double_tags)}")
        tags = HASHTAG_RE.findall(prose_without_urls)
        if has_topic_tag and tags:
            errors.append(
                f"{field}: contains inline #hashtag(s) ({', '.join('#' + t for t in tags)}) while topic_tag is already set "
                "(Threads allows strictly 1 topic tag per post; extra #hashtags become dead plain text)"
            )
        elif len(tags) > 1:
            errors.append(
                f"{field}: has {len(tags)} #hashtags (Threads allows strictly 1 topic tag per post; remove Instagram-style hashtag blocks)"
            )

    if brand_name:
        bm_count = len(re.findall(re.escape(brand_name), prose_without_urls, re.I))
        if bm_count > 2:
            errors.append(
                f"{field}: repeats brand_name '{brand_name}' {bm_count} times (> 2); mention naturally once to avoid Meta spam suppression"
            )
    return tlen


def lint_threads(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or _clean_str(data.get("mode")).lower() == "publish"
    raw_fmt = data.get("format")
    fmt = _clean_str(raw_fmt).lower() if raw_fmt is not None else "visual-post"
    if fmt not in THREADS_FORMATS:
        errors.append(f"format must be one of {THREADS_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    content_lang = (_clean_str(data.get("content_language")) or "en").lower()
    review_lang = _clean_str(data.get("review_language")).lower()
    needs_tr = bool(review_lang and content_lang and review_lang != content_lang)
    tr = data.get("review_translation") if isinstance(data.get("review_translation"), dict) else {}

    verified = parse_verified_urls(data.get("verified_urls"))
    non_200 = [u for u, st in verified.items() if st != 200]
    if non_200:
        errors.append(f"verified_urls contains non-200 URL(s): {', '.join(non_200)}")

    verified_hosts: set[str] = set()
    for u in verified:
        host = urllib.parse.urlparse(u).netloc.lower()
        if host:
            verified_hosts.add(host)
            if host.startswith("www."):
                verified_hosts.add(host[4:])
    brand_domain = _clean_str(data.get("brand_domain")).lower()
    if brand_domain and "." in brand_domain and " " not in brand_domain:
        verified_hosts.add(brand_domain)
        if brand_domain.startswith("www."):
            verified_hosts.add(brand_domain[4:])

    brand_name = _clean_str(data.get("brand_name"))
    account_tier = _clean_str(data.get("account_tier")).lower()
    if account_tier and account_tier not in ("cold", "warming", "established"):
        errors.append(f"account_tier must be one of ('cold', 'warming', 'established'), got '{account_tier}'")

    if account_tier == "cold" and effective_publish:
        warnings.append(
            "account_tier is 'cold' with --for-publish: prefer prepare-only / mobile human-click posting on cold IG-linked Threads accounts to avoid Meta automation flags"
        )

    if data.get("has_third_party_watermark") is True:
        errors.append(
            "has_third_party_watermark is true: Meta demotes videos/images carrying TikTok, CapCut, or other platform watermarks; export a clean watermark-free master"
        )

    # Topic tag validation (optional, max 1 tag, <= 50 chars, no '.', '&', or embedded '#')
    raw_topic_tag = data.get("topic_tag")
    topic_tag = ""
    if raw_topic_tag is not None:
        if not isinstance(raw_topic_tag, str):
            errors.append("topic_tag must be a single string (Threads allows strictly 1 topic tag per post)")
        else:
            raw_clean = raw_topic_tag.strip()
            if raw_clean.startswith("##"):
                errors.append(f"topic_tag '{raw_clean}' contains malformed double hash")
            else:
                clean_tag = raw_clean[1:].strip() if raw_clean.startswith("#") else raw_clean
                if raw_clean and not clean_tag:
                    errors.append("topic_tag cannot be empty '#'")
                elif clean_tag:
                    if "#" in clean_tag:
                        errors.append(
                            f"topic_tag '{raw_clean}' contains multiple '#' tags (Threads allows strictly 1 native topic tag per post)"
                        )
                    topic_tag = clean_tag
                    metrics["topic_tag"] = topic_tag
                    if len(topic_tag) > 50:
                        errors.append(f"topic_tag exceeds 50 chars ({len(topic_tag)})")
                    if "\n" in topic_tag or "\r" in topic_tag:
                        errors.append("topic_tag must be a single-line phrase")
                    if "." in topic_tag or "&" in topic_tag:
                        errors.append(f"topic_tag '{topic_tag}' contains '.' or '&', which Threads rejects in topic tags")
                    if URL_RE.search(topic_tag):
                        errors.append("topic_tag must not contain a URL")
                    if PLACEHOLDER_RE.search(topic_tag):
                        errors.append("topic_tag contains an unresolved placeholder token")

    # Fail-closed media QA gate
    media_status = _clean_str(data.get("media_status")).lower()
    media_path = _clean_str(data.get("media_path"))
    raw_media_paths = data.get("media_paths")
    media_paths: list[str] = []
    if raw_media_paths is not None:
        if not isinstance(raw_media_paths, list):
            errors.append("media_paths must be an array of file paths when provided")
        else:
            for idx, item in enumerate(raw_media_paths):
                s = _clean_str(item)
                if not s:
                    errors.append(f"media_paths[{idx}] must be a non-empty path string")
                else:
                    media_paths.append(s)
    if media_path and media_path not in media_paths:
        media_paths.insert(0, media_path)
    has_media = bool(media_paths)
    media_qa = data.get("media_qa_passed")

    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks Threads publishing")
    if has_media and media_qa is False:
        errors.append("media_path(s) set but media_qa_passed is false; fail-closed gate blocks failed-QA assets")
    elif effective_publish and has_media and media_qa is not True:
        errors.append("media_qa_passed must be true whenever media_path(s) are set for live publishing (--for-publish)")
    if effective_publish and has_media and data.get("has_third_party_watermark") is not False:
        errors.append("has_third_party_watermark=false is required for live media publishing (--for-publish)")

    if effective_publish and fmt in ("native-video", "carousel", "visual-post"):
        if not has_media:
            errors.append(f"format '{fmt}' requires media_path/media_paths for live publishing (--for-publish)")
        elif media_qa is not True and not any("media_qa_passed" in e for e in errors):
            errors.append(f"format '{fmt}' requires media_qa_passed=true for live publishing (--for-publish)")
    elif media_qa is False and not has_media and fmt in ("native-video", "carousel", "visual-post"):
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live media upload)")

    if fmt == "native-video":
        audio_mode = _clean_str(data.get("audio_mode") or "embedded").lower()
        if audio_mode not in ("embedded", "muted-native"):
            errors.append(f"audio_mode for Threads native-video must be 'embedded' or 'muted-native', got '{audio_mode}'")
        if audio_mode == "embedded":
            if data.get("has_audio") is False:
                errors.append(
                    "native-video with audio_mode='embedded' has has_audio=false (require embedded audio, or explicitly set audio_mode='muted-native' for muted-first visual demos)"
                )
            elif effective_publish and data.get("has_audio") is not True:
                errors.append(
                    "native-video with audio_mode='embedded' requires has_audio=true for live publish (or explicitly set audio_mode='muted-native' for muted-first visual demos)"
                )
        if len(media_paths) > 1:
            errors.append(f"native-video expects 1 video file (got {len(media_paths)}; use format 'carousel' for multiple items)")
        dur = data.get("duration_sec")
        if dur is not None:
            try:
                dval = float(dur)
                if dval <= 0:
                    errors.append(f"duration_sec must be positive, got {dval}")
                elif dval > 300:
                    errors.append(f"native-video duration_sec ({dval}s) exceeds Threads 300s (5 min) limit")
                elif dval > 60:
                    warnings.append(f"native-video duration_sec ({dval}s) is above the 18-60s social feed sweet spot")
                elif dval < 5:
                    warnings.append(f"native-video duration_sec ({dval}s) is very short")
            except (TypeError, ValueError):
                errors.append(f"duration_sec must be numeric, got '{dur}'")
        for mp in media_paths:
            ext = Path(mp).suffix.lower()
            if ext and ext not in VIDEO_EXTS:
                errors.append(f"native-video format requires video media ({sorted(VIDEO_EXTS)}), got '{mp}'")
    elif fmt == "carousel" and media_paths:
        if len(media_paths) < 2:
            errors.append("carousel format requires at least 2 media items in media_paths")
        elif len(media_paths) > 20:
            errors.append(f"carousel has {len(media_paths)} items (Threads hard cap is 20)")
        elif len(media_paths) > 10:
            warnings.append(f"carousel has {len(media_paths)} items (recommend 2-6 tight slides for completion rate)")
        allowed_mixed = IMAGE_EXTS | VIDEO_EXTS
        for mp in media_paths:
            ext = Path(mp).suffix.lower()
            if ext and ext not in allowed_mixed:
                errors.append(f"carousel item has unsupported media extension: '{mp}'")
    elif fmt == "visual-post" and media_paths:
        if len(media_paths) > 1:
            errors.append(f"visual-post expects 1 image (got {len(media_paths)}; use format 'carousel' for 2-20 slides)")
        for mp in media_paths:
            ext = Path(mp).suffix.lower()
            if ext and ext not in IMAGE_EXTS:
                errors.append(f"visual-post format requires image media ({sorted(IMAGE_EXTS)}), got '{mp}'")

    def check_urls(text: str, field: str, *, require_utm: bool = True) -> list[str]:
        urls = extract_urls(text)
        if len(urls) > 5:
            errors.append(f"{field}: contains {len(urls)} links (Threads caps posts at 5 links max)")
        for u in urls:
            host = urllib.parse.urlparse(u).netloc.lower().removeprefix("www.")
            if host in URL_SHORTENERS:
                errors.append(f"{field}: URL shortener '{host}' is banned; use verified canonical URL")
                continue
            nu = normalize_url(u)
            base = strip_utm_url(u)
            status = verified.get(nu) if nu in verified else verified.get(base)
            if status is None:
                errors.append(f"{field}: URL '{u}' is not in verified_urls")
            elif status != 200:
                errors.append(f"{field}: URL '{u}' has non-200 status ({status})")
            elif not allow_untagged_urls:
                src = extract_utm_params(u).get("utm_source", "").lower()
                if require_utm and not src:
                    errors.append(
                        f"{field}: URL '{u}' is missing utm_source={EXPECTED_UTM_SOURCE} "
                        f"(append ?utm_source={EXPECTED_UTM_SOURCE} so Threads in-app browser clicks preserve attribution)"
                    )
                elif src and src != EXPECTED_UTM_SOURCE:
                    errors.append(f"{field}: URL '{u}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")
        return urls

    if fmt == "listening-reply":
        replies = data.get("replies") if isinstance(data.get("replies"), list) else []
        if not replies:
            errors.append("listening-reply requires a non-empty 'replies' array")
        if len(replies) > 2:
            warnings.append(f"listening-reply batch has {len(replies)} replies (conservative cap is 1-2 per run on Meta Threads)")
        lengths = []
        seen_texts: set[str] = set()
        for idx, rep in enumerate(replies):
            if not isinstance(rep, dict):
                errors.append(f"replies[{idx}] must be an object")
                continue
            turl = _clean_str(rep.get("target_post_url"))
            if not THREADS_POST_RE.match(turl):
                errors.append(f"replies[{idx}].target_post_url must be a valid threads.com/@user/post/<id> URL")
            if not _clean_str(rep.get("target_summary")):
                warnings.append(f"replies[{idx}].target_summary is missing (include brief question summary for audit)")
            rtext = _clean_str(rep.get("reply_text"))
            if not rtext:
                errors.append(f"replies[{idx}].reply_text is required")
            else:
                norm_r = re.sub(r"\s+", " ", rtext.lower())
                if norm_r in seen_texts:
                    errors.append(f"replies[{idx}].reply_text duplicates an earlier reply in this batch (avoid copy-paste spam)")
                seen_texts.add(norm_r)
                lengths.append(
                    check_post_hygiene(
                        rtext,
                        f"replies[{idx}].reply_text",
                        errors,
                        warnings,
                        allow_synthetic=allow_synthetic,
                        brand_name=brand_name,
                    )
                )
                rurls = check_urls(rtext, f"replies[{idx}].reply_text")
                rbare = _find_bare_domains(rtext, verified_hosts)
                if (rurls or rbare) and not bool(rep.get("link_requested", False)):
                    errors.append(
                        f"replies[{idx}].reply_text includes an external URL or bare domain without link_requested=true "
                        "(keep unsolicited Threads replies linkless; set link_requested=true only when asked)"
                    )
            if needs_tr:
                rtr = _clean_str(rep.get("review_translation"))
                if not rtr:
                    errors.append(f"replies[{idx}].review_translation is required when review_language differs")
                else:
                    check_urls(rtr, f"replies[{idx}].review_translation", require_utm=False)
        metrics["reply_count"] = len(replies)
        metrics["reply_char_lengths"] = lengths
        return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}

    self_reply = _clean_str(data.get("self_reply"))
    if "link_in_reply" in data and data.get("link_in_reply") is not None:
        link_in_reply = bool(data.get("link_in_reply"))
    else:
        link_in_reply = bool(self_reply and extract_urls(self_reply))
    metrics["link_in_reply"] = link_in_reply

    primary_copy = ""
    if fmt == "thread":
        posts = data.get("posts") if isinstance(data.get("posts"), list) else []
        if len(posts) < 2:
            errors.append("thread format requires at least 2 posts in 'posts'")
        elif len(posts) > 8:
            warnings.append(f"thread has {len(posts)} posts (recommend 2-6 tight posts)")
        p_lens = []
        for idx, post in enumerate(posts):
            ps = _clean_str(post)
            if not ps:
                errors.append(f"posts[{idx}] cannot be empty")
                continue
            if idx == 0:
                primary_copy = ps
            p_lens.append(
                check_post_hygiene(
                    ps,
                    f"posts[{idx}]",
                    errors,
                    warnings,
                    allow_synthetic=allow_synthetic,
                    brand_name=brand_name,
                    has_topic_tag=(bool(topic_tag) and idx == 0),
                )
            )
            if idx == 0 and link_in_reply and (extract_urls(ps) or _find_bare_domains(ps, verified_hosts)):
                errors.append("posts[0]: keep Post 1 free of external URLs or bare domains when link_in_reply is true")
            else:
                p_urls = check_urls(ps, f"posts[{idx}]")
                p_bare = _find_bare_domains(ps, verified_hosts)
                if idx == 0 and (p_urls or p_bare):
                    warnings.append(
                        "posts[0]: contains an external URL or bare domain; keeping Post 1 linkless with self_reply link protects For You reach"
                    )
                    if account_tier == "cold":
                        warnings.append(
                            "account_tier is 'cold' with links in posts[0]: keep the first 2-3 posts on a cold IG-linked Threads account link-free"
                        )
        metrics["post_count"] = len(posts)
        metrics["post_char_lengths"] = p_lens
        if link_in_reply and not self_reply:
            errors.append("self_reply is required when link_in_reply is true")
        if needs_tr:
            tr_posts = tr.get("posts") if isinstance(tr.get("posts"), list) else []
            if len(tr_posts) != len(posts) or any(not _clean_str(x) for x in tr_posts):
                errors.append("review_translation.posts must provide verbatim translations matching every post in 'posts'")
            else:
                for idx, x in enumerate(tr_posts):
                    check_urls(_clean_str(x), f"review_translation.posts[{idx}]", require_utm=False)
    else:
        if fmt == "quote-post":
            turl = _clean_str(data.get("target_post_url"))
            if not THREADS_POST_RE.match(turl):
                errors.append("quote-post requires a valid target_post_url (https://www.threads.com/@user/post/<id>)")
        main_post = _clean_str(data.get("main_post"))
        primary_copy = main_post
        if not main_post:
            errors.append("main_post is required")
        else:
            metrics["main_char_len"] = check_post_hygiene(
                main_post,
                "main_post",
                errors,
                warnings,
                allow_synthetic=allow_synthetic,
                brand_name=brand_name,
                has_topic_tag=bool(topic_tag),
            )
            if link_in_reply:
                if extract_urls(main_post) or _find_bare_domains(main_post, verified_hosts):
                    errors.append("main_post contains an external URL or bare domain while link_in_reply is true")
                if not self_reply:
                    errors.append("self_reply is required when link_in_reply is true")
            else:
                m_urls = check_urls(main_post, "main_post")
                m_bare = _find_bare_domains(main_post, verified_hosts)
                if m_urls or m_bare:
                    warnings.append(
                        "main_post contains an external URL or bare domain; keeping main_post linkless with plain BrandName and putting ?utm_source=threads in self_reply protects conversation reach"
                    )
                    if account_tier == "cold":
                        warnings.append(
                            "account_tier is 'cold' with links in main_post: keep the first 2-3 posts on a cold IG-linked Threads account link-free"
                        )
        if needs_tr:
            tr_main = _clean_str(tr.get("main_post"))
            if not tr_main:
                errors.append("review_translation.main_post is required when review_language differs from content_language")
            else:
                check_urls(tr_main, "review_translation.main_post", require_utm=False)

    if self_reply:
        metrics["self_reply_char_len"] = check_post_hygiene(
            self_reply,
            "self_reply",
            errors,
            warnings,
            allow_synthetic=allow_synthetic,
            brand_name=brand_name,
            check_tags=True,
        )
        rurls = check_urls(self_reply, "self_reply")
        if link_in_reply and not rurls:
            errors.append("self_reply must contain at least one verified http(s) URL when link_in_reply is true")
        if account_tier == "cold":
            warnings.append(
                "account_tier is 'cold' with self_reply set: keep the first 2-3 posts on a cold IG-linked Threads account link-free and prefer mobile human-click posting"
            )
        if needs_tr:
            tr_rep = _clean_str(tr.get("self_reply"))
            if not tr_rep:
                errors.append("review_translation.self_reply is required when self_reply is set")
            else:
                check_urls(tr_rep, "review_translation.self_reply", require_utm=False)

    # Alt text validation (must be configured before publishing on Threads web)
    alt_items: list[tuple[str, str]] = []
    single_alt = _clean_str(data.get("alt_text"))
    if single_alt:
        alt_items.append(("alt_text", single_alt))
    if isinstance(data.get("alt_texts"), list):
        for idx, item in enumerate(data["alt_texts"]):
            s = _clean_str(item)
            if s:
                alt_items.append((f"alt_texts[{idx}]", s))
    if fmt in ("carousel", "visual-post", "native-video") and not alt_items:
        warnings.append(
            f"{fmt} is missing alt_text/alt_texts (add descriptive Alt text in Threads composer before posting; it cannot be reliably added afterward)"
        )
    elif fmt == "carousel" and media_paths and alt_items and len(alt_items) < len(media_paths):
        warnings.append(
            f"carousel provides {len(alt_items)} alt text(s) for {len(media_paths)} media items; add descriptive Alt text for every slide before posting"
        )
    for field_name, aval in alt_items:
        if len(aval) > 1000:
            errors.append(f"{field_name} exceeds 1000 chars ({len(aval)})")
        if primary_copy and aval.lower() == primary_copy.lower():
            errors.append(f"{field_name} duplicates post copy verbatim; describe what is visually shown in the media")
        if PLACEHOLDER_RE.search(aval):
            errors.append(f"{field_name}: unresolved placeholder token")
        if URL_RE.search(aval):
            errors.append(f"{field_name}: must not contain raw URLs")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic linter for threads-promoter JSON dispatches")
    parser.add_argument("--file", required=True, help="Path to threads.json dispatch file")
    parser.add_argument("--for-publish", action="store_true", help="Enforce live-publish fail-closed media gates")
    args = parser.parse_args()
    p = Path(args.file).expanduser().resolve()
    if not p.is_file():
        print(json.dumps({"ok": False, "errors": [f"File not found: {p}"], "warnings": [], "metrics": {}}), file=sys.stderr)
        sys.exit(2)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "errors": [f"Invalid JSON: {exc}"], "warnings": [], "metrics": {}}), file=sys.stderr)
        sys.exit(2)
    res = lint_threads(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
