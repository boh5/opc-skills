#!/usr/bin/env python3
"""Deterministic linter for youtube-promoter dispatches (Shorts, standard video, long-to-shorts, community-post).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


YOUTUBE_FORMATS = ("shorts", "video", "long-to-shorts", "community-post")
EXPECTED_UTM_SOURCE = "youtube"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}

URL_RE = re.compile(
    r"https?://[^\s<>()\[\]\"'`“”‘’\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+",
    re.I,
)
HASHTAG_RE = re.compile(r"(?:^|[\s(])#([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
CHAPTER_LINE_RE = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s+\S")
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
SHORTS_CLICKABLE_LINK_RE = re.compile(
    r"\b(?:tap|click)\s+(?:the\s+)?link\s+in\s+(?:(?:the|my|our)\s+)?(?:shorts?\s+)?(?:description|comments?|below)\b",
    re.I,
)
SHORTS_META_LINK_RE = re.compile(
    r"\b(?:links?\s+(?:are\s+)?(?:not|non)[- ]?clickable|youtube\s+disables?\s+clickable\s+links?)\b",
    re.I,
)
HARD_HYPE_PATTERNS = (
    (re.compile(r"\bgame[- ]changing\b", re.I), "AI hype cliché: 'game-changing'"),
    (re.compile(r"\brevolutionary\b", re.I), "AI hype cliché: 'revolutionary'"),
    (re.compile(r"\bunlock(?:ing)?\s+the\s+power\s+of\b", re.I), "AI hype cliché: 'unlock the power of'"),
    (re.compile(r"\btake\s+(?:your|it)\s+[^.!?\n]{0,30}\bto\s+the\s+next\s+level\b", re.I), "AI hype cliché: 'to the next level'"),
    (re.compile(r"\bin\s+today['’]s\s+fast[- ]paced\s+world\b", re.I), "AI hype cliché: 'in today's fast-paced world'"),
    (re.compile(r"\bdelve\s+into\b", re.I), "AI cliché: 'delve into'"),
    (re.compile(r"(?:^|\s)#1\s+(?:best|free|online|tool|app|website)\b", re.I), "Ungrounded superlative claim: '#1'"),
)
SOFT_AI_PATTERNS = (
    (re.compile(r"\bseamless(?:ly)?\b", re.I), "Soft AI cliché: 'seamless'"),
    (re.compile(r"\belevate\s+your\b", re.I), "Soft AI cliché: 'elevate your'"),
    (re.compile(r"\blet['’]s\s+dive\s+in\b", re.I), "Soft AI cliché: 'let's dive in'"),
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


def parse_chapter_seconds(line: str) -> int | None:
    m = CHAPTER_LINE_RE.match(line)
    if not m:
        return None
    hours = int(m.group(1)) if m.group(1) else 0
    mins = int(m.group(2))
    secs = int(m.group(3))
    if secs >= 60 or (hours > 0 and mins >= 60):
        return -1
    return hours * 3600 + mins * 60 + secs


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


def lint_youtube(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "shorts")).strip().lower()
    if fmt not in YOUTUBE_FORMATS:
        errors.append(f"format must be one of {YOUTUBE_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    verified = parse_verified_urls(data.get("verified_urls"))
    if verified:
        non_200 = [u for u, st in verified.items() if st != 200]
        if non_200:
            errors.append(f"verified_urls contains non-200 URL(s): {', '.join(non_200)}")
    elif fmt != "community-post":
        errors.append("verified_urls is missing or empty")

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
                host = urllib.parse.urlparse(u).netloc.lower()
                if host not in YOUTUBE_HOSTS:
                    src = extract_utm_params(u).get("utm_source", "").lower()
                    if require_utm and not src:
                        errors.append(
                            f"{field}: URL '{u}' is missing utm_source={EXPECTED_UTM_SOURCE} "
                            f"(append ?utm_source={EXPECTED_UTM_SOURCE} so mobile app handoffs preserve YouTube attribution)"
                        )
                    elif src and src != EXPECTED_UTM_SOURCE:
                        errors.append(f"{field}: URL '{u}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")
        return urls

    content_lang = str(data.get("content_language", "en")).strip().lower()
    review_lang = str(data.get("review_language", "")).strip().lower()
    needs_tr = bool(review_lang and content_lang and review_lang != content_lang)
    tr = data.get("review_translation") if isinstance(data.get("review_translation"), dict) else {}

    if fmt == "community-post":
        post_text = str(data.get("post_text", "")).strip()
        if not post_text:
            errors.append("post_text is required for community-post")
        else:
            metrics["post_len"] = len(post_text)
            check_urls(post_text, "post_text")
            check_hygiene(post_text, "post_text", errors, warnings, allow_synthetic)
        if needs_tr:
            tr_post = str(tr.get("post_text", "")).strip()
            if not tr_post:
                errors.append("review_translation.post_text is required when review_language differs from content_language")
            else:
                check_urls(tr_post, "review_translation.post_text", require_utm=False)
                check_hygiene(tr_post, "review_translation.post_text", errors, warnings, allow_synthetic)
        return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}

    # Fail-closed media QA gate for video formats
    media_status = str(data.get("media_status", "")).strip().lower()
    media_path = str(data.get("media_path") or "").strip()
    media_qa = data.get("media_qa_passed")
    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks YouTube video publishing")
    if media_path and media_qa is False:
        errors.append("media_path is set but media_qa_passed is false; fail-closed gate blocks failed-QA video")
    elif effective_publish:
        if not media_path:
            errors.append("media_path is required for live YouTube video publishing (--for-publish)")
        if media_qa is not True:
            errors.append("media_qa_passed must be true for live YouTube video publishing (--for-publish)")
    elif media_qa is False and not media_path:
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live upload)")

    audio_mode = str(data.get("audio_mode") or "embedded").strip().lower()
    sound_track = str(data.get("sound_track") or data.get("music_plan") or "").strip()
    if fmt == "video":
        if audio_mode != "embedded":
            errors.append(f"YouTube long-form 16:9 'video' requires audio_mode='embedded', got '{audio_mode}'")
        if data.get("has_audio") is False:
            errors.append("has_audio is false (YouTube 16:9 'video' requires embedded audio)")
        elif effective_publish and data.get("has_audio") is not True:
            errors.append("has_audio=true is required for live YouTube 16:9 'video' publish")
    else:
        if audio_mode not in ("embedded", "platform-native"):
            errors.append(f"audio_mode for YouTube {fmt} must be 'embedded' or 'platform-native', got '{audio_mode}'")
        elif audio_mode == "platform-native":
            if not sound_track or sound_track.lower() in ("none", "silent", "mute", "muted"):
                errors.append(
                    f"{fmt} with audio_mode='platform-native' requires a non-empty non-silent sound_track/music_plan"
                )
        elif data.get("has_audio") is False:
            errors.append(
                f"{fmt} with audio_mode='embedded' has_audio is false (require embedded audio, or switch to audio_mode='platform-native' + sound_track on mobile Shorts)"
            )
        elif effective_publish and data.get("has_audio") is not True:
            errors.append(
                f"{fmt} with audio_mode='embedded' requires has_audio=true for live publish (or switch to audio_mode='platform-native' + sound_track on mobile Shorts)"
            )
    if data.get("ai_modified") is True and data.get("ai_realistic_media") is False:
        warnings.append(
            "ai_modified is true while ai_realistic_media is false: YouTube Studio's 'Altered or synthetic content' checkbox is only required for realistic synthetic scenes/people/cloned voices — do not over-flag authentic 3D/UI/craft renders with standard narration"
        )

    # Video formats: shorts, video, long-to-shorts
    title = str(data.get("title", "")).strip()
    desc = str(data.get("description", "")).strip()
    pinned = str(data.get("pinned_comment", "")).strip()
    duration_sec = data.get("duration_sec")
    thumb_text = str(data.get("thumbnail_text", "")).strip()

    if not isinstance(duration_sec, (int, float)) or duration_sec <= 0:
        errors.append("duration_sec must be a positive number for YouTube video formats (prevents invalid chapter timestamps)")

    if not title:
        errors.append("title is required")
    else:
        metrics["title_len"] = len(title)
        if len(title) > 100:
            errors.append(f"title exceeds 100 chars ({len(title)})")
        elif len(title) > 70:
            warnings.append(f"title is {len(title)} chars (recommend <= 70 for mobile legibility)")
        check_hygiene(title, "title", errors, warnings, allow_synthetic)

    if thumb_text and title:
        t_norm = re.sub(r"\s+", " ", title.lower()).strip()
        th_norm = re.sub(r"\s+", " ", thumb_text.lower()).strip()
        t_words = set(re.findall(r"[a-z0-9]{2,}", t_norm))
        th_words = set(re.findall(r"[a-z0-9]{2,}", th_norm))
        cjk_t = set(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", title))
        cjk_th = set(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", thumb_text))
        if (
            th_norm in t_norm
            or (th_words and len(th_words) >= 2 and len(th_words & t_words) / len(th_words) >= 0.85)
            or (cjk_th and len(cjk_th) >= 4 and len(cjk_th & cjk_t) / len(cjk_th) >= 0.85)
        ):
            warnings.append("thumbnail_text mostly duplicates title words; make thumbnail text complement the title")

    if not desc:
        errors.append("description is required")
    else:
        metrics["description_len"] = len(desc)
        if len(desc) > 5000:
            errors.append(f"description exceeds YouTube's 5000-char limit ({len(desc)})")
        lines = [ln.strip() for ln in desc.splitlines() if ln.strip()]
        first_line = lines[0] if lines else ""
        if not extract_urls(first_line):
            errors.append("description: Line 1 must contain a verified canonical URL (GEO indexing rule)")
        desc_urls = check_urls(desc, "description")
        check_hygiene(desc, "description", errors, warnings, allow_synthetic)

        if fmt in ("shorts", "long-to-shorts"):
            if SHORTS_CLICKABLE_LINK_RE.search(desc):
                errors.append("description: do not tell mobile Shorts viewers to tap/click links in the description or comments")
            if SHORTS_META_LINK_RE.search(desc):
                warnings.append("description: avoid awkward meta-commentary about Shorts links being non-clickable; state domain naturally")
            desc_ext_urls = [u for u in desc_urls if urllib.parse.urlparse(u).netloc.lower() not in YOUTUBE_HOSTS]
            if len(desc_ext_urls) > 2:
                warnings.append(
                    f"description has {len(desc_ext_urls)} external URLs; conservative Shorts hygiene recommends 1 clean ?utm_source=youtube URL on Line 1 (max 2) on new/small channels"
                )

        tags = HASHTAG_RE.findall(desc)
        metrics["hashtag_count"] = len(tags)
        if len(tags) > 8:
            errors.append(f"description has too many hashtags ({len(tags)} > 8)")

        chapters = []
        for ln in desc.splitlines():
            sec = parse_chapter_seconds(ln)
            if sec is not None:
                if sec < 0:
                    errors.append(f"description: invalid chapter timestamp '{ln.strip()}'")
                else:
                    chapters.append((sec, ln.strip()))
        if chapters:
            metrics["chapter_count"] = len(chapters)
            if chapters[0][0] != 0:
                errors.append(f"description: chapters must start at 0:00 (starts at '{chapters[0][1]}')")
            if fmt == "video" and len(chapters) < 3:
                warnings.append(f"description has only {len(chapters)} chapters (YouTube long-form videos require >= 3 chapters to render chapter bars)")
            for i in range(1, len(chapters)):
                if chapters[i][0] <= chapters[i - 1][0]:
                    errors.append(f"description: chapters must be strictly increasing ('{chapters[i - 1][1]}' -> '{chapters[i][1]}')")
                elif fmt == "video" and chapters[i][0] - chapters[i - 1][0] < 10:
                    warnings.append(f"description: chapter '{chapters[i][1]}' is < 10s after previous chapter (YouTube requires >= 10s intervals)")
            if isinstance(duration_sec, (int, float)) and duration_sec > 0:
                for sec, label in chapters:
                    if sec >= duration_sec:
                        errors.append(f"description: chapter '{label}' ({sec}s) >= video duration ({duration_sec}s)")
        elif fmt == "video":
            metrics["chapter_count"] = 0
            warnings.append("long-form video description has 0 chapters (recommend >= 3 chapters starting at 0:00 for search key moments)")

    if fmt in ("shorts", "long-to-shorts"):
        if isinstance(duration_sec, (int, float)) and duration_sec > 60:
            warnings.append(f"duration_sec is {duration_sec}s (Shorts sweet spot is 15-58s)")
        related_video_url = str(data.get("related_video_url") or "").strip()
        metrics["has_related_video"] = bool(related_video_url)
        if related_video_url:
            rel_parsed = urllib.parse.urlparse(related_video_url)
            if rel_parsed.scheme not in ("http", "https") or rel_parsed.netloc.lower() not in YOUTUBE_HOSTS:
                errors.append(
                    f"related_video_url '{related_video_url}' must be a valid YouTube video URL (youtube.com / youtu.be) linking to a channel 16:9 video"
                )

    if fmt == "video":
        if isinstance(duration_sec, (int, float)) and duration_sec < 60:
            warnings.append(
                f"duration_sec is {duration_sec}s (16:9 GEO explainer sweet spot is 60-180s for full spoken transcript, >=3 chapters, and AI search citation depth)"
            )
        captions_path = str(data.get("captions_path") or "").strip()
        transcript_verified = data.get("transcript_verified") is True
        metrics["has_captions_check"] = bool(captions_path or transcript_verified)
        if not captions_path and not transcript_verified:
            warnings.append(
                "long-form video has no captions_path or transcript_verified=true (AI search engines cite the spoken transcript/captions layer — upload clean .srt captions or verify Studio captions)"
            )
        if not pinned:
            warnings.append(
                "long-form video has empty pinned_comment (recommend a concise numbered summary + clickable ?utm_source=youtube URL as an extra liftable GEO text block)"
            )

    if pinned:
        pinned_urls = check_urls(pinned, "pinned_comment")
        check_hygiene(pinned, "pinned_comment", errors, warnings, allow_synthetic)
        if fmt == "video":
            pinned_ext_urls = [u for u in pinned_urls if urllib.parse.urlparse(u).netloc.lower() not in YOUTUBE_HOSTS]
            if not pinned_ext_urls:
                warnings.append(
                    "long-form video pinned_comment has no clickable external URL (append a verified ?utm_source=youtube URL for mobile conversion and GEO citation)"
                )
        elif fmt in ("shorts", "long-to-shorts"):
            if SHORTS_CLICKABLE_LINK_RE.search(pinned):
                errors.append("pinned_comment: do not tell mobile Shorts viewers to tap/click links in description/comments")
            pinned_ext_urls = [u for u in pinned_urls if urllib.parse.urlparse(u).netloc.lower() not in YOUTUBE_HOSTS]
            if pinned_ext_urls:
                warnings.append(
                    "pinned_comment contains an external URL on Shorts; external links in Shorts comments are non-clickable on mobile and duplicate URLs can trigger spam filters on new/small channels — prefer a link-free question in pinned_comment while keeping 1 clean URL on Line 1 of description"
                )

    if needs_tr:
        tr_title = str(tr.get("title", "")).strip()
        if not tr_title:
            errors.append("review_translation.title is required when review_language differs from content_language")
        else:
            check_hygiene(tr_title, "review_translation.title", errors, warnings, allow_synthetic)
        tr_desc = str(tr.get("description", "")).strip()
        if not tr_desc:
            errors.append("review_translation.description is required when review_language differs from content_language")
        else:
            check_urls(tr_desc, "review_translation.description", require_utm=False)
            check_hygiene(tr_desc, "review_translation.description", errors, warnings, allow_synthetic)
        if pinned:
            tr_pin = str(tr.get("pinned_comment", "")).strip()
            if not tr_pin:
                errors.append("review_translation.pinned_comment is required when pinned_comment is set")
            else:
                check_urls(tr_pin, "review_translation.pinned_comment", require_utm=False)
                check_hygiene(tr_pin, "review_translation.pinned_comment", errors, warnings, allow_synthetic)

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    p = argparse.ArgumentParser(description="Deterministic linter for youtube-promoter JSON dispatches")
    p.add_argument("--file", required=True, help="Path to youtube.json")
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
    res = lint_youtube(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
