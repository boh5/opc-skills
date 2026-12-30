#!/usr/bin/env python3
"""Deterministic linter for instagram-promoter dispatches (reels and carousel).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


INSTAGRAM_FORMATS = ("reels", "carousel")
EXPECTED_UTM_SOURCE = "instagram"
UTM_PARAM_SET = {"utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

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
HASHTAG_RE = re.compile(r"(?:^|[\s(])#([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
DOUBLE_HASH_RE = re.compile(r"(?:^|[\s(])##+[\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+", re.U)
BIO_LINK_CUE_RE = re.compile(r"\b(?:link\s+in\s+(?:my\s+|our\s+|the\s+)?bio|bio\s+link)\b", re.I)
LINE1_PROFILE_AD_CUE_RE = re.compile(
    r"\b(?:tool\s+on\s+(?:my|our)\s+profile|(?:on|check|see)\s+(?:my|our)\s+profile)\b",
    re.I,
)
GOOGLE_SEARCH_CTA_RE = re.compile(
    r"\b(?:google\s+[\"']?[a-z0-9][a-z0-9\s-]{1,28}|search\s+[\"']?[a-z0-9][a-z0-9\s-]{1,28}[\"']?\s+on\s+google)\b",
    re.I,
)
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
    (re.compile(r"\b(?:tap|click)\s+(?:the\s+)?link\s+(?:below|in\s+(?:(?:the|my|our)\s+)?(?:caption|comments?))\b", re.I), "Instagram captions and comments do not have clickable links"),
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


def _check_non_clickable_text(
    text: str,
    field: str,
    verified_hosts: set[str],
    bio_link_active: bool,
    errors: list[str],
    *,
    serp_unverified: bool = False,
) -> None:
    if not text:
        return
    if URL_RE.search(text):
        errors.append(
            f"{field}: contains raw http(s):// URL (Instagram captions, slides, overlays, and comments are not clickable; use plain brand name or profile bio_url instead)"
        )
    bare = _find_bare_domains(text, verified_hosts)
    if bare:
        errors.append(
            f"{field}: contains bare domain(s) ({', '.join(bare)}); use plain searchable brand name and route clicks through clickable bio_url / Story link sticker"
        )
    if BIO_LINK_CUE_RE.search(text) and not bio_link_active:
        errors.append(
            f"{field}: mentions 'link in bio' while bio_link_active is not true; confirm clickable profile bio link first or use plain brand name"
        )
    if serp_unverified and GOOGLE_SEARCH_CTA_RE.search(text):
        errors.append(
            f"{field}: directs viewers to Google the brand while search_brand_serp_verified is false (verify official site ranks top-3 on Google first; until then route viewers to your profile instead)"
        )


def _validate_clickable_url(
    url: str,
    field: str,
    verified: dict[str, int],
    allow_untagged_urls: bool,
    errors: list[str],
) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        errors.append(f"{field} '{url}' must be a valid http(s) URL")
        return
    if verified:
        nu = normalize_url(url)
        base = strip_utm_url(url)
        status = verified.get(nu) if nu in verified else verified.get(base)
        if status is None or status != 200:
            errors.append(f"{field} '{url}' must appear in verified_urls with status 200")
    if not allow_untagged_urls:
        src = extract_utm_params(url).get("utm_source", "").lower()
        if not src:
            errors.append(
                f"{field} '{url}' is missing utm_source={EXPECTED_UTM_SOURCE} "
                f"(append ?utm_source={EXPECTED_UTM_SOURCE} so Instagram in-app browser clicks preserve attribution)"
            )
        elif src != EXPECTED_UTM_SOURCE:
            errors.append(f"{field} '{url}' has wrong utm_source='{src}' (expected '{EXPECTED_UTM_SOURCE}')")


def lint_instagram(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    allow_untagged_urls = bool(data.get("allow_untagged_urls", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "carousel")).strip().lower()
    if fmt not in INSTAGRAM_FORMATS:
        errors.append(f"format must be one of {INSTAGRAM_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    verified = parse_verified_urls(data.get("verified_urls"))
    verified_hosts: set[str] = set()
    for u in verified:
        host = urllib.parse.urlparse(u).netloc.lower()
        if host:
            verified_hosts.add(host)
            if host.startswith("www."):
                verified_hosts.add(host[4:])
    brand_domain = str(data.get("brand_domain", "")).strip().lower()
    if brand_domain and "." in brand_domain and " " not in brand_domain:
        verified_hosts.add(brand_domain)
        if brand_domain.startswith("www."):
            verified_hosts.add(brand_domain[4:])

    brand_name = str(data.get("brand_name", "")).strip()
    search_brand = str(data.get("search_brand", "")).strip()
    brand_tokens: list[str] = []
    for tok in (brand_name, search_brand):
        if tok and tok.lower() not in {t.lower() for t in brand_tokens}:
            brand_tokens.append(tok)
    brand_token_re = (
        re.compile("|".join(re.escape(t) for t in sorted(brand_tokens, key=len, reverse=True)), re.I)
        if brand_tokens
        else None
    )
    account_tier = str(data.get("account_tier", "")).strip().lower()
    if account_tier and account_tier not in ("cold", "warming", "established"):
        errors.append(f"account_tier must be one of ('cold', 'warming', 'established'), got '{account_tier}'")

    bio_link_active = bool(data.get("bio_link_active", False))
    serp_unverified = data.get("search_brand_serp_verified") is False
    if search_brand:
        _check_non_clickable_text(search_brand, "search_brand", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)
    if account_tier == "cold" and bio_link_active:
        warnings.append(
            "account_tier is 'cold' with bio_link_active=true: keep the first 2-3 posts bio-link-free on newly active/repurposed accounts before pushing external bio clicks"
        )
    bio_url = str(data.get("bio_url", "")).strip()
    if bio_url:
        _validate_clickable_url(bio_url, "bio_url", verified, allow_untagged_urls, errors)
    story_link_url = str(data.get("story_link_url", "")).strip()
    if story_link_url:
        _validate_clickable_url(story_link_url, "story_link_url", verified, allow_untagged_urls, errors)

    if data.get("has_third_party_watermark") is True:
        errors.append(
            "has_third_party_watermark is true: Instagram actively demotes Reels/posts carrying TikTok, CapCut, or other platform watermarks; export a clean watermark-free master"
        )

    if "ai_modified" not in data or not isinstance(data.get("ai_modified"), bool):
        errors.append("ai_modified boolean is required for accurate Instagram AI label disclosure")
    elif data.get("ai_modified") is True and data.get("ai_realistic_media") is False:
        warnings.append(
            "ai_modified is true while ai_realistic_media is false: only enable Instagram's 'Add AI label' for realistic synthetic scenes/people/cloned voices (do not over-flag authentic 3D/UI/craft captures with standard narration)"
        )

    media_status = str(data.get("media_status", "")).strip().lower()
    media_paths = [str(p).strip() for p in data.get("media_paths", []) if str(p).strip()] if isinstance(data.get("media_paths"), list) else []
    media_path = str(data.get("media_path") or "").strip()
    if media_path and media_path not in media_paths:
        media_paths.insert(0, media_path)
    media_qa = data.get("media_qa_passed")

    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks Instagram publishing")
    if media_paths and media_qa is False:
        errors.append("media_paths set but media_qa_passed is false; fail-closed gate blocks failed-QA assets")
    elif effective_publish:
        if not media_paths:
            errors.append("media_paths is required for live Instagram publishing (--for-publish)")
        if media_qa is not True:
            errors.append("media_qa_passed must be true for live Instagram publishing (--for-publish)")
    elif media_qa is False and not media_paths:
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live upload)")

    if fmt == "reels":
        audio_mode = str(data.get("audio_mode") or "embedded").strip().lower()
        sound_track = str(data.get("sound_track") or data.get("music_plan") or "").strip()
        if audio_mode not in ("embedded", "platform-native"):
            errors.append(f"audio_mode for Instagram Reels must be 'embedded' or 'platform-native', got '{audio_mode}'")
        elif audio_mode == "platform-native":
            if not sound_track or sound_track.lower() in ("none", "silent", "mute", "muted"):
                errors.append(
                    "reels with audio_mode='platform-native' requires a non-empty non-silent sound_track/music_plan (attach native IG Reels audio on mobile upload)"
                )
        elif data.get("has_audio") is False:
            errors.append(
                "reels with audio_mode='embedded' has has_audio=false (require embedded audio, or switch to audio_mode='platform-native' + sound_track for mobile IG audio pairing)"
            )
        elif effective_publish and data.get("has_audio") is not True:
            errors.append(
                "reels with audio_mode='embedded' requires has_audio=true for live publish (or switch to audio_mode='platform-native' + sound_track for mobile IG audio pairing)"
            )
        dur = data.get("duration_sec")
        if dur is not None:
            try:
                dval = float(dur)
                if dval <= 0:
                    errors.append(f"duration_sec must be positive, got {dval}")
                elif dval > 90:
                    errors.append(f"reels duration_sec ({dval}s) exceeds 90s feed Reel cap")
                elif dval > 45:
                    warnings.append(f"reels duration_sec ({dval}s) is above the 15-45s retention sweet spot")
                elif dval < 5:
                    warnings.append(f"reels duration_sec ({dval}s) is very short")
            except (TypeError, ValueError):
                errors.append(f"duration_sec must be numeric, got '{dur}'")
        for mp in media_paths:
            ext = Path(mp).suffix.lower()
            if ext and ext not in VIDEO_EXTS:
                errors.append(f"reels format requires video media ({sorted(VIDEO_EXTS)}), got '{mp}'")
    elif fmt == "carousel":
        if media_paths:
            if len(media_paths) < 2:
                errors.append("carousel format requires at least 2 slides in media_paths")
            elif len(media_paths) > 20:
                errors.append(f"carousel has {len(media_paths)} slides (Instagram hard cap is 20)")
            elif len(media_paths) > 10:
                warnings.append(f"carousel has {len(media_paths)} slides (desktop web reliably handles <= 10 slides; verify composer limit or trim to <= 10)")
            for mp in media_paths:
                ext = Path(mp).suffix.lower()
                if ext and ext not in IMAGE_EXTS:
                    errors.append(f"carousel format requires image media ({sorted(IMAGE_EXTS)}), got '{mp}'")

    caption = str(data.get("caption", "")).strip()
    if not caption:
        errors.append("caption is required")
    else:
        metrics["caption_chars"] = len(caption)
        if len(caption) > 2200:
            errors.append(f"caption exceeds 2200 chars ({len(caption)})")
        first_line = caption.splitlines()[0].strip()
        metrics["first_line_chars"] = len(first_line)
        if len(first_line) > 125:
            warnings.append(f"caption first line is {len(first_line)} chars (> 125 chars gets folded before '...more')")
        if LINE1_PROFILE_AD_CUE_RE.search(first_line):
            warnings.append(
                "caption Line 1 includes a profile-pointer promo cue ('on my profile' / 'tool on my profile'): keep Line 1 a pure peer hook and place plain brand credit naturally in Line 2 or at the end of the caption"
            )
        _check_text_hygiene(caption, "caption", errors, warnings, allow_synthetic)
        _check_non_clickable_text(caption, "caption", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

        double_tags = DOUBLE_HASH_RE.findall(caption)
        if double_tags:
            errors.append(f"caption contains malformed double-hash tag(s): {', '.join(double_tags)}")

        tags = HASHTAG_RE.findall(caption)
        metrics["hashtag_count"] = len(tags)
        if len(tags) > 8:
            errors.append(f"caption has too many hashtags ({len(tags)} > 8); keep Instagram to 3-5 targeted tags")
        elif len(tags) > 5:
            warnings.append(f"caption has {len(tags)} hashtags (Instagram recommends 3-5 targeted tags)")
        if brand_token_re:
            bm_count = len(brand_token_re.findall(caption))
            metrics["brand_mentions"] = bm_count
            if bm_count > 2:
                label = search_brand or brand_name
                errors.append(
                    f"caption repeats brand_name '{label}' {bm_count} times (> 2); over-promotional repetition triggers Instagram spam suppression — mention naturally once"
                )

    hook_0_3s = str(data.get("hook_0_3s", "")).strip()
    if hook_0_3s:
        _check_text_hygiene(hook_0_3s, "hook_0_3s", errors, warnings, allow_synthetic)
        _check_non_clickable_text(hook_0_3s, "hook_0_3s", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

    on_screen_text = data.get("on_screen_text")
    if isinstance(on_screen_text, str) and on_screen_text.strip():
        _check_text_hygiene(on_screen_text.strip(), "on_screen_text", errors, warnings, allow_synthetic)
        _check_non_clickable_text(on_screen_text.strip(), "on_screen_text", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)
    elif isinstance(on_screen_text, list):
        for idx, line in enumerate(on_screen_text):
            s = str(line).strip()
            if not s:
                continue
            _check_text_hygiene(s, f"on_screen_text[{idx}]", errors, warnings, allow_synthetic)
            _check_non_clickable_text(s, f"on_screen_text[{idx}]", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

    slide_texts = [str(s).strip() for s in data.get("slide_texts", []) if str(s).strip()] if isinstance(data.get("slide_texts"), list) else []
    for idx, stext in enumerate(slide_texts):
        _check_text_hygiene(stext, f"slide_texts[{idx}]", errors, warnings, allow_synthetic)
        _check_non_clickable_text(stext, f"slide_texts[{idx}]", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

    # Alt text validation (important for carousel accessibility and Instagram SEO)
    alt_items: list[tuple[str, str]] = []
    if isinstance(data.get("alt_text"), str) and data["alt_text"].strip():
        alt_items.append(("alt_text", data["alt_text"].strip()))
    if isinstance(data.get("alt_texts"), list):
        for idx, item in enumerate(data["alt_texts"]):
            s = str(item).strip()
            if s:
                alt_items.append((f"alt_texts[{idx}]", s))
    if fmt == "carousel" and not alt_items:
        warnings.append("carousel is missing alt_text/alt_texts (add descriptive alt text in Instagram Accessibility settings for SEO & accessibility)")
    for field_name, aval in alt_items:
        if len(aval) > 1000:
            errors.append(f"{field_name} exceeds 1000 chars ({len(aval)})")
        if caption and aval.lower() == caption.lower():
            errors.append(f"{field_name} duplicates caption verbatim; describe what is visually shown in the image")
        _check_text_hygiene(aval, field_name, errors, warnings, allow_synthetic)
        if URL_RE.search(aval):
            errors.append(f"{field_name}: must not contain raw URLs")
        alt_domains = _find_bare_domains(aval, verified_hosts)
        if alt_domains:
            errors.append(f"{field_name}: contains bare domain(s) ({', '.join(alt_domains)}); keep alt text free of .com/TLD domains")

    first_comment = str(data.get("first_comment") or data.get("author_comment") or "").strip()
    if first_comment:
        _check_text_hygiene(first_comment, "first_comment", errors, warnings, allow_synthetic)
        _check_non_clickable_text(first_comment, "first_comment", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)
        if brand_token_re and brand_token_re.search(first_comment):
            matched_tok = next((t for t in brand_tokens if re.search(re.escape(t), first_comment, re.I)), brand_name or search_brand)
            errors.append(
                f"first_comment repeats brand_name '{matched_tok}': never self-comment brand promotions right after publishing on Instagram (automated self-commenting triggers Meta spam/automated-behavior flags)"
            )
        if account_tier == "cold":
            warnings.append(
                "account_tier is 'cold' with first_comment set: avoid automated immediate self-comments on cold IG accounts (only post manually if genuinely engaging)"
            )

    content_lang = str(data.get("content_language", "en")).strip().lower()
    review_lang = str(data.get("review_language", "")).strip().lower()
    if review_lang and review_lang != content_lang:
        tr = data.get("review_translation")
        if not isinstance(tr, dict) or not str(tr.get("caption", "")).strip():
            errors.append(f"review_translation.caption is required when review_language ('{review_lang}') != content_language ('{content_lang}')")
        if first_comment and (not isinstance(tr, dict) or not str(tr.get("first_comment", "")).strip()):
            errors.append(f"review_translation.first_comment is required when first_comment is present and review_language ('{review_lang}') != content_language ('{content_lang}')")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic linter for instagram-promoter dispatches")
    parser.add_argument("--file", required=True, help="Path to instagram.json dispatch file")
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
    res = lint_instagram(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
