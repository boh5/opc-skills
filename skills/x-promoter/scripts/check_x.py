#!/usr/bin/env python3
"""Deterministic linter for x-promoter dispatches (visual-card, native-video, thread, quote-tweet, listening-reply).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


X_FORMATS = ("visual-card", "native-video", "thread", "quote-tweet", "listening-reply")
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
EXPECTED_UTM_SOURCE = "x"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}

URL_RE = re.compile(
    r"https?://[^\s<>()\[\]\"'`“”‘’\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+",
    re.I,
)
BARE_LINK_RE = re.compile(
    r"(?<![@\w/])(?:www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
    r"(?:co\.uk|com\.au|com\.sg|co\.jp|com\.tw|com\.hk|org\.uk|"
    r"com|org|net|io|app|dev|ai|co|gg|me|tools|site|xyz|so|page|test|studio|pro|online|live|store|info|tv|cc|"
    r"sg|jp|ca|uk|de|au|fr|kr|tw|cn|hk|eu|nl|se|ch|us|tech|club|design|build|works|cloud)"
    r"(?:/[^\s<>()\[\]\"'`]*)?",
    re.I,
)
HASHTAG_RE = re.compile(r"(?:^|[\s(])#(?!\d+(?:\b|$))([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
X_STATUS_RE = re.compile(r"^https?://(?:x\.com|twitter\.com)/[^/\s]+/status/\d+", re.I)
X_MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S", re.M)
X_MARKDOWN_BOLD_RE = re.compile(r"\*\*[^*\n]{2,}\*\*")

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


def _weighted_non_url(chunk: str) -> int:
    total = 0
    for ch in chunk:
        cp = ord(ch)
        if cp <= 0x10FF or (0x2000 <= cp <= 0x200D) or (0x2010 <= cp <= 0x201F) or (0x2032 <= cp <= 0x2037):
            total += 1
        else:
            total += 2
    return total


def _find_bare_domains(text: str, verified_hosts: set[str]) -> list[str]:
    found = list(BARE_LINK_RE.findall(text))
    lower = text.lower()
    for host in verified_hosts:
        if re.search(rf"(?<![@\w/]){re.escape(host)}(?![\w-])", lower):
            found.append(host)
    return found


def x_weighted_length(text: str) -> int:
    if not text:
        return 0
    # X wraps both http(s) URLs and bare domains via t.co (23 weighted chars)
    spans: list[tuple[int, int, str]] = []
    for m in URL_RE.finditer(text):
        spans.append((m.start(), m.end(), m.group(0)))
    for m in BARE_LINK_RE.finditer(text):
        if any(s <= m.start() < e for s, e, _ in spans):
            continue
        spans.append((m.start(), m.end(), m.group(0)))
    spans.sort(key=lambda item: item[0])

    total = 0
    cursor = 0
    for start, end, raw in spans:
        if start < cursor:
            continue
        total += _weighted_non_url(text[cursor:start])
        clean = raw.rstrip(".,;:!?)\"'`]")
        trailing = raw[len(clean) :]
        total += 23 + _weighted_non_url(trailing)
        cursor = end
    total += _weighted_non_url(text[cursor:])
    return total


def check_tweet_hygiene(
    text: str,
    field: str,
    errors: list[str],
    warnings: list[str],
    *,
    allow_synthetic: bool,
    content_lang: str,
    check_tags: bool = True,
) -> int:
    wlen = x_weighted_length(text)
    if wlen > 280:
        errors.append(f"{field}: exceeds 280 weighted chars ({wlen})")
    elif wlen > 275:
        warnings.append(f"{field}: very close to 280 limit ({wlen}/280 weighted chars)")
    if PLACEHOLDER_RE.search(text):
        errors.append(f"{field}: unresolved placeholder token")
    if not allow_synthetic and re.search(r"https?://(?:www\.)?example\.(?:com|org|net|test)\b", text, re.I):
        errors.append(f"{field}: example.* placeholder URL in non-synthetic draft")
    if X_MARKDOWN_HEADING_RE.search(text):
        errors.append(f"{field}: Markdown headings are not native X copy")
    if X_MARKDOWN_BOLD_RE.search(text):
        errors.append(f"{field}: Markdown bold (**text**) is not native X copy")
    for pat, msg in HARD_HYPE_PATTERNS:
        if pat.search(text):
            errors.append(f"{field}: {msg}")
    for pat, msg in SOFT_AI_PATTERNS:
        if pat.search(text):
            warnings.append(f"{field}: {msg}")
    if check_tags:
        tags = HASHTAG_RE.findall(text)
        if len(tags) > 3:
            errors.append(f"{field}: too many hashtags ({len(tags)} > 3)")
        elif content_lang.startswith("en") and len(tags) > 2:
            warnings.append(f"{field}: {len(tags)} hashtags in English (recommend 0-2)")
    return wlen


def lint_x(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "visual-card")).strip().lower()
    if fmt not in X_FORMATS:
        errors.append(f"format must be one of {X_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    content_lang = str(data.get("content_language", "en")).strip().lower()
    review_lang = str(data.get("review_language", "")).strip().lower()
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

    # Fail-closed media QA gate
    media_status = str(data.get("media_status", "")).strip().lower()
    media_path = str(data.get("media_path") or "").strip()
    media_paths = [str(p).strip() for p in data.get("media_paths", []) if str(p).strip()] if isinstance(data.get("media_paths"), list) else []
    has_media = bool(media_path or media_paths)
    media_qa = data.get("media_qa_passed")
    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks publishing failed-QA media")
    if has_media and media_qa is False:
        errors.append("media_path(s) set but media_qa_passed is false; fail-closed gate blocks failed-QA assets")
    elif effective_publish and fmt in ("visual-card", "native-video"):
        if not has_media:
            errors.append(f"format '{fmt}' requires media_path/media_paths for live publishing (--for-publish)")
        if media_qa is not True:
            errors.append(f"format '{fmt}' requires media_qa_passed=true for live publishing (--for-publish)")
    elif media_qa is False and not has_media and fmt in ("visual-card", "native-video", "thread"):
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live media upload)")

    all_media = ([media_path] if media_path else []) + media_paths
    if fmt == "native-video":
        audio_mode = str(data.get("audio_mode") or "muted-native").strip().lower()
        if audio_mode not in ("embedded", "muted-native"):
            errors.append(f"audio_mode for X native-video must be 'muted-native' or 'embedded', got '{audio_mode}'")
        elif audio_mode == "embedded" and data.get("has_audio") is False:
            errors.append("native-video has audio_mode='embedded' with has_audio=false (embed audio or set audio_mode='muted-native')")
        elif audio_mode == "embedded" and effective_publish and data.get("has_audio") is not True:
            errors.append("native-video with audio_mode='embedded' requires has_audio=true for live publish (or set audio_mode='muted-native')")
    if fmt == "native-video" and all_media:
        bad_vids = [p for p in all_media if Path(p).suffix.lower() not in VIDEO_EXTS]
        if bad_vids:
            errors.append(
                f"format 'native-video' requires video media ({', '.join(sorted(VIDEO_EXTS))}), got: {', '.join(bad_vids)}"
            )
    elif fmt == "visual-card" and all_media:
        bad_imgs = [p for p in all_media if Path(p).suffix.lower() not in IMAGE_EXTS]
        if bad_imgs:
            errors.append(
                f"format 'visual-card' requires image media ({', '.join(sorted(IMAGE_EXTS))}), got: {', '.join(bad_imgs)}"
            )

    def check_urls(text: str, field: str, *, require_utm: bool = True) -> list[str]:
        urls = extract_urls(text)
        for u in urls:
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
                        f"(append ?utm_source={EXPECTED_UTM_SOURCE} so mobile in-app browser handoffs preserve X attribution)"
                    )
                elif src and src != EXPECTED_UTM_SOURCE:
                    errors.append(f"{field}: URL '{u}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")
        return urls

    if fmt == "listening-reply":
        replies = data.get("replies") if isinstance(data.get("replies"), list) else []
        if not replies:
            errors.append("listening-reply requires a non-empty 'replies' array")
        if len(replies) > 2:
            warnings.append(f"listening-reply batch has {len(replies)} replies (conservative cap is 1-2 per run to prevent reply deboosting)")
        lengths = []
        seen_texts: set[str] = set()
        for idx, rep in enumerate(replies):
            if not isinstance(rep, dict):
                errors.append(f"replies[{idx}] must be an object")
                continue
            turl = str(rep.get("target_tweet_url", "")).strip()
            if not X_STATUS_RE.match(turl):
                errors.append(f"replies[{idx}].target_tweet_url must be a valid x.com/.../status/<id> URL")
            if not str(rep.get("target_summary", "")).strip():
                warnings.append(f"replies[{idx}].target_summary is missing (include brief question summary for audit)")
            rtext = str(rep.get("reply_text", "")).strip()
            if not rtext:
                errors.append(f"replies[{idx}].reply_text is required")
            else:
                norm_r = re.sub(r"\s+", " ", rtext.lower())
                if norm_r in seen_texts:
                    errors.append(f"replies[{idx}].reply_text duplicates an earlier reply in this batch (avoid copy-paste spam)")
                seen_texts.add(norm_r)
                lengths.append(
                    check_tweet_hygiene(rtext, f"replies[{idx}].reply_text", errors, warnings, allow_synthetic=allow_synthetic, content_lang=content_lang)
                )
                rurls = check_urls(rtext, f"replies[{idx}].reply_text")
                rbare = _find_bare_domains(rtext, verified_hosts)
                if (rurls or rbare) and not bool(rep.get("link_requested", False)):
                    errors.append(
                        f"replies[{idx}].reply_text includes an external URL or bare domain without link_requested=true "
                        "(keep unsolicited X listening replies linkless to avoid Reply Deboosting; set link_requested=true only when the author explicitly asked for a tool/link)"
                    )
            if needs_tr:
                rtr = str(rep.get("review_translation", "")).strip()
                if not rtr:
                    errors.append(f"replies[{idx}].review_translation is required when review_language differs")
                else:
                    check_urls(rtr, f"replies[{idx}].review_translation", require_utm=False)
        metrics["reply_count"] = len(replies)
        metrics["reply_weighted_lengths"] = lengths
        return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}

    self_reply = str(data.get("self_reply", "")).strip()
    if "link_in_reply" in data:
        link_in_reply = bool(data.get("link_in_reply"))
    else:
        # Enforce link-in-reply checks when link_in_reply is true or when self_reply includes a URL
        # (product posts default to link_in_reply=true; linkless quote-tweets/cooldowns may omit it).
        link_in_reply = bool(self_reply and extract_urls(self_reply))
    metrics["link_in_reply"] = link_in_reply

    if fmt == "thread":
        tweets = data.get("tweets") if isinstance(data.get("tweets"), list) else []
        if len(tweets) < 2:
            errors.append("thread requires at least 2 tweets in 'tweets'")
        elif len(tweets) > 8:
            warnings.append(f"thread has {len(tweets)} tweets (recommend 3-7 tight tweets)")
        t_lens = []
        for idx, tw in enumerate(tweets):
            tw_s = str(tw).strip()
            if not tw_s:
                errors.append(f"tweets[{idx}] cannot be empty")
                continue
            t_lens.append(
                check_tweet_hygiene(tw_s, f"tweets[{idx}]", errors, warnings, allow_synthetic=allow_synthetic, content_lang=content_lang)
            )
            if idx == 0 and link_in_reply and (extract_urls(tw_s) or _find_bare_domains(tw_s, verified_hosts)):
                errors.append("tweets[0]: keep Tweet 1 free of external URLs or bare domains when link_in_reply is true")
            else:
                t_urls = check_urls(tw_s, f"tweets[{idx}]")
                if idx == 0 and (t_urls or _find_bare_domains(tw_s, verified_hosts)):
                    warnings.append(
                        "tweets[0]: contains an external URL or bare domain; keep Tweet 1 linkless to protect reach"
                    )
        metrics["tweet_count"] = len(tweets)
        metrics["tweet_weighted_lengths"] = t_lens
        if link_in_reply and not self_reply:
            errors.append("self_reply is required when link_in_reply is true")
        if needs_tr:
            tr_tweets = tr.get("tweets") if isinstance(tr.get("tweets"), list) else []
            if len(tr_tweets) != len(tweets) or any(not str(x).strip() for x in tr_tweets):
                errors.append("review_translation.tweets must provide verbatim translations matching every tweet in 'tweets'")
            else:
                for idx, x in enumerate(tr_tweets):
                    check_urls(str(x), f"review_translation.tweets[{idx}]", require_utm=False)
    else:
        if fmt == "quote-tweet":
            turl = str(data.get("target_tweet_url", "")).strip()
            if not X_STATUS_RE.match(turl):
                errors.append("quote-tweet requires a valid target_tweet_url (https://x.com/<user>/status/<id>)")
        main_post = str(data.get("main_post", "")).strip()
        if not main_post:
            errors.append("main_post is required")
        else:
            metrics["main_weighted_len"] = check_tweet_hygiene(
                main_post, "main_post", errors, warnings, allow_synthetic=allow_synthetic, content_lang=content_lang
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
                        "main_post contains an external URL or bare domain; X downranks external-link main tweets "
                        "(keep main_post linkless with plain BrandName and put the clickable ?utm_source=x URL in self_reply with link_in_reply=true)"
                    )
        if needs_tr:
            tr_main = str(tr.get("main_post", "")).strip()
            if not tr_main:
                errors.append("review_translation.main_post is required when review_language differs from content_language")
            else:
                check_urls(tr_main, "review_translation.main_post", require_utm=False)

    if self_reply:
        metrics["self_reply_weighted_len"] = check_tweet_hygiene(
            self_reply, "self_reply", errors, warnings, allow_synthetic=allow_synthetic, content_lang=content_lang, check_tags=False
        )
        rurls = check_urls(self_reply, "self_reply")
        if link_in_reply and not rurls:
            errors.append("self_reply must contain at least one verified http(s) URL when link_in_reply is true")
        if needs_tr:
            tr_rep = str(tr.get("self_reply", "")).strip()
            if not tr_rep:
                errors.append("review_translation.self_reply is required when self_reply is set")
            else:
                check_urls(tr_rep, "review_translation.self_reply", require_utm=False)

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    p = argparse.ArgumentParser(description="Deterministic linter for x-promoter JSON dispatches")
    p.add_argument("--file", required=True, help="Path to x.json")
    p.add_argument("--for-publish", action="store_true", help="Enforce live publish media_path(s) and media_qa_passed=true gates")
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
    res = lint_x(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
