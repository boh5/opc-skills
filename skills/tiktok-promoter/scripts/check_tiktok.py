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


def _find_bare_domains(text: str, extra_hosts: set[str]) -> list[str]:
    found: list[str] = []
    # Strip explicit http(s) URLs first so they are reported separately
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


def _check_offplatform_text(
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
            f"{field}: contains raw http(s):// URL (TikTok suppresses off-platform links in text/OCR/ASR/comments; remove URLs completely and use plain brand name)"
        )
    bare = _find_bare_domains(text, verified_hosts)
    if bare:
        errors.append(
            f"{field}: contains bare domain(s) ({', '.join(bare)}): TikTok OCR/ASR/comment filters suppress off-platform domain redirects; use plain brand name without TLD"
        )
    if BIO_LINK_CUE_RE.search(text) and not bio_link_active:
        errors.append(
            f"{field}: mentions 'link in bio' while bio_link_active is not true; omit until a clickable bio link is active and use plain brand name only"
        )
    if serp_unverified and GOOGLE_SEARCH_CTA_RE.search(text):
        errors.append(
            f"{field}: directs viewers to Google the brand while search_brand_serp_verified is false (verify official site ranks top-3 on Google first; until then route viewers to your profile instead)"
        )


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

    bio_link_active = bool(data.get("bio_link_active", False))
    serp_unverified = data.get("search_brand_serp_verified") is False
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
    elif data.get("ai_modified") is True and data.get("ai_realistic_media") is False:
        warnings.append(
            "ai_modified is true while ai_realistic_media is false: only enable TikTok's realistic 'AI-generated content' toggle for realistic synthetic scenes/people/cloned voices (do not over-flag authentic 3D/UI/craft renders with standard narration)"
        )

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
        sound_track = str(data.get("sound_track") or data.get("music_plan") or "").strip()
        if sound_track.lower() in ("none", "silent", "mute", "muted"):
            errors.append(
                "photo-mode cannot be silent (sound_track/music_plan is 'none'/'silent'); attach a native TikTok Commercial Sound or royalty-free track in TikTok Studio/app"
            )
        elif not sound_track:
            warnings.append(
                "photo-mode has no sound_track/music_plan set; attach a native TikTok Commercial Sound or royalty-free music track in TikTok Studio/app before posting (silent slides suffer steep FYP drop-off)"
            )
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
                _check_offplatform_text(st, f"slide_texts[{idx}]", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)
            if media_paths and len(media_paths) != len(slide_texts):
                warnings.append(f"photo-mode media_paths ({len(media_paths)}) and slide_texts ({len(slide_texts)}) counts differ")
        elif not media_paths:
            errors.append("photo-mode requires either media_paths (>= 2 slides) or dry-run slide_texts (>= 2 slides)")
    elif fmt == "video":
        audio_mode = str(data.get("audio_mode") or "embedded").strip().lower()
        sound_track = str(data.get("sound_track") or data.get("music_plan") or "").strip()
        if audio_mode not in ("embedded", "platform-native"):
            errors.append(f"audio_mode for TikTok video must be 'embedded' or 'platform-native', got '{audio_mode}'")
        elif audio_mode == "platform-native":
            if not sound_track or sound_track.lower() in ("none", "silent", "mute", "muted"):
                errors.append(
                    "video with audio_mode='platform-native' requires a non-empty non-silent sound_track/music_plan (attach Commercial/trending sound in TikTok Studio or mobile app)"
                )
        elif data.get("has_audio") is False:
            errors.append(
                "video with audio_mode='embedded' has has_audio=false (require embedded audio, or switch to audio_mode='platform-native' with sound_track to pair native TikTok audio on upload)"
            )
        elif effective_publish and data.get("has_audio") is not True:
            errors.append(
                "video with audio_mode='embedded' requires has_audio=true for live publish (or switch to audio_mode='platform-native' with sound_track to pair native TikTok audio on upload)"
            )
        dur = data.get("duration_sec")
        if isinstance(dur, (int, float)):
            if dur <= 0:
                errors.append("duration_sec must be positive")
            elif dur > 180:
                warnings.append(f"duration_sec is {dur}s (TikTok viral sweet spot is 7-22s)")
        hook = str(data.get("hook_0_3s", "")).strip()
        if hook:
            _check_text_hygiene(hook, "hook_0_3s", errors, warnings, allow_synthetic)
            _check_offplatform_text(hook, "hook_0_3s", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)
        ost = data.get("on_screen_text")
        if isinstance(ost, list):
            for idx, item in enumerate(ost):
                txt = item.get("text", "") if isinstance(item, dict) else str(item)
                _check_text_hygiene(str(txt), f"on_screen_text[{idx}]", errors, warnings, allow_synthetic)
                _check_offplatform_text(str(txt), f"on_screen_text[{idx}]", verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

    for comment_key in ("first_comment", "author_comment", "pinned_comment"):
        c_val = str(data.get(comment_key, "")).strip()
        if c_val:
            _check_text_hygiene(c_val, comment_key, errors, warnings, allow_synthetic)
            _check_offplatform_text(c_val, comment_key, verified_hosts, bio_link_active, errors, serp_unverified=serp_unverified)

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
            errors.append(
                "caption contains raw http(s):// URL (TikTok captions are non-clickable and raw URLs trigger 0-view / search suppression; remove URLs completely)"
            )
        bare_domains = _find_bare_domains(caption, verified_hosts)
        if bare_domains:
            errors.append(
                f"caption contains bare domain(s) ({', '.join(bare_domains)}): TikTok suppresses off-platform domain redirects in captions; use plain brand name without TLD"
            )
        if DOUBLE_HASH_RE.search(caption):
            errors.append(
                "caption contains malformed double-hash tag (##...); use single #tags and select each from TikTok Studio's autocomplete dropdown"
            )
        if BIO_LINK_CUE_RE.search(caption) and not bio_link_active:
            errors.append(
                "caption mentions 'link in bio' while bio_link_active is not true (clickable bio links require >= 1,000 followers or verified Business Account; omit 'link in bio' and use plain brand name only)"
            )
        if serp_unverified and GOOGLE_SEARCH_CTA_RE.search(caption):
            errors.append(
                "caption directs viewers to Google the brand while search_brand_serp_verified is false (verify official site ranks top-3 on Google first; until then route viewers to your profile instead)"
            )

        if LINE1_PROFILE_AD_CUE_RE.search(first_line):
            warnings.append(
                "caption Line 1 includes a profile-pointer promo cue ('on my profile' / 'check my profile'): keep Line 1 a pure peer hook and place plain brand credit naturally at the end of the caption or on Line 2 so viewers do not swipe away on ad-speak"
            )

        tags = HASHTAG_RE.findall(caption)
        metrics["hashtag_count"] = len(tags)
        if len(tags) > 8:
            errors.append(f"caption has too many hashtags ({len(tags)} > 8)")
        elif len(tags) == 0:
            warnings.append("caption has 0 hashtags (add 2-5 targeted niche tags via TikTok Studio autocomplete)")

        brand_name = str(data.get("brand_name", "")).strip()
        search_brand = str(data.get("search_brand", "")).strip()
        conversion_mode = str(data.get("conversion_mode", "")).strip().lower()
        if search_brand:
            _check_offplatform_text(search_brand, "search_brand", verified_hosts, bio_link_active, errors)
        target_brand = search_brand or brand_name
        target_label = "search_brand" if search_brand else "brand_name"
        if target_brand:
            bn_low = target_brand.lower()
            cap_low = caption.lower()
            first_low = first_line.lower()
            metrics["brand_in_caption"] = bn_low in cap_low
            metrics["brand_in_first_line"] = bn_low in first_low
            if bn_low not in cap_low and conversion_mode not in ("comment-curiosity", "in-ui-proof", "last-slide-credit"):
                warnings.append(
                    f"caption does not mention plain {target_label} '{target_brand}' (include plain '{target_brand}' naturally at the end of the caption or set conversion_mode='comment-curiosity'/'in-ui-proof' when intentionally converting via comments/UI)"
                )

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
        for comment_key in ("first_comment", "author_comment", "pinned_comment"):
            if str(data.get(comment_key, "")).strip():
                tr_comment = str(tr.get(comment_key, "")).strip()
                if not tr_comment:
                    errors.append(
                        f"review_translation.{comment_key} is required when {comment_key} is set and review_language differs from content_language"
                    )
                else:
                    _check_text_hygiene(tr_comment, f"review_translation.{comment_key}", errors, warnings, allow_synthetic)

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
