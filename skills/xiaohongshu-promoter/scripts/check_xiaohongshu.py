#!/usr/bin/env python3
"""Deterministic linter for xiaohongshu-promoter dispatches (image-note and video-note).

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import urllib.parse


XHS_FORMATS = ("image-note", "video-note")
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
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
INLINE_TAG_RE = re.compile(r"(?:^|[\s(（\[，。！？、；：])(?<!#)#([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
DOUBLE_HASH_RE = re.compile(r"(?:^|[\s(（\[，。！？、；：])##+[\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+", re.U)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
CN_MOBILE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")

OFFPLATFORM_REDIRECT_PATTERNS = (
    (re.compile(r"(?:微信|微信号|加微|威信|薇信|企微|企业微信|搜公众号|关注公众号|公众号)"), "Off-platform redirect cue (WeChat/公众号) triggers Xiaohongshu 站外引流 penalties"),
    (re.compile(r"(?<![a-zA-Z0-9])(?:\+\s*[vV]|加\s*[vV]|[vV][xX]|[wW][xX])(?![a-zA-Z])"), "Off-platform WeChat shorthand (+v/vx/wx/加V) triggers Xiaohongshu 站外引流 penalties"),
    (re.compile(r"(?:QQ号|扣扣|微信群|QQ群|加群领|进群领|拉群)"), "Off-platform contact/group redirect cue triggers Xiaohongshu 站外引流 penalties"),
    (re.compile(r"(?:私信我|私信领|私信发|私信获取|后台私信|评论扣\s*1|评论区扣|扣\s*1\s*发|留言领|踢我|滴滴我)"), "DM/comment-bait redirect cue triggers Xiaohongshu 站外引流 suppression"),
    (re.compile(r"(?:链接在主页|主页链接|简介链接|置顶链接|戳链接|点链接|官网链接|网址在|link\s+in\s+(?:my\s+|our\s+|the\s+)?bio|bio\s+link)", re.I), "Off-platform link-redirect phrasing triggers Xiaohongshu 站外引流 suppression"),
    (re.compile(r"(?:百度网盘|夸克网盘|网盘链接|淘宝|闲鱼|拼多多|微店|抖音|快手|哔哩哔哩|B站|微博)", re.I), "External marketplace/platform/cloud-drive name triggers Xiaohongshu 站外引流 suppression"),
    (re.compile(r"\b(?:dm|pm|message)\s+me\s+(?:for\s+(?:the\s+)?link|['\"]?link['\"]?)\b", re.I), "DM-for-link spam bait"),
    (re.compile(r"\bcomment\s+['\"]?(?:link|info|send)['\"]?\s+(?:below|and\s+i['’]?ll)\b", re.I), "Comment-for-link spam bait"),
)

AD_LAW_SUPERLATIVE_PATTERNS = (
    (re.compile(r"(?:全网第一|行业第一|全网最强|全网最好|全网唯一|史上最|国家级|最好用|顶级神器)"), "Ad-law absolute superlative (极限词) risks Xiaohongshu moderation rejection"),
    (re.compile(r"(?:100%\s*(?:还原|准确|有效|不踩雷)|绝对(?:准确|精准|不会))"), "Ungrounded absolute claim (100%/绝对) risks Xiaohongshu moderation rejection"),
    (re.compile(r"(?:^|\s)#1\s+(?:best|free|online|tool|app|website)\b", re.I), "Ungrounded superlative claim: '#1'"),
)

SOFT_CLICHE_PATTERNS = (
    (re.compile(r"(?:颠覆性|革命性|重磅来袭|天花板级|神器推荐)"), "Hard-ad / AI marketing cliché; rewrite in natural firsthand sharing tone"),
    (re.compile(r"(?:免费领|速冲|限时免费|立即体验|点击试用|强烈安利|赶紧收藏去用|冲就完了)"), "Hard-sell marketing phrasing risks Xiaohongshu 未报备商业营销 / 营销号 throttling; tone down to calm firsthand notes"),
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


def _check_xhs_text(
    text: str,
    field: str,
    verified_hosts: set[str],
    errors: list[str],
    warnings: list[str],
    allow_synthetic: bool,
) -> None:
    if not text:
        return
    if PLACEHOLDER_RE.search(text):
        errors.append(f"{field}: unresolved placeholder token")
    if not allow_synthetic and re.search(r"https?://(?:www\.)?example\.(?:com|org|net|test)\b", text, re.I):
        errors.append(f"{field}: example.* placeholder URL in non-synthetic draft")
    if URL_RE.search(text):
        errors.append(
            f"{field}: contains raw http(s):// URL (Xiaohongshu strictly bans off-platform links; remove URL and mention plain brand name only)"
        )
    bare = _find_bare_domains(text, verified_hosts)
    if bare:
        errors.append(
            f"{field}: contains bare domain(s) ({', '.join(bare)}); Xiaohongshu flags domains as 站外引流 — use plain brand name without TLD"
        )
    if CN_MOBILE_RE.search(text):
        errors.append(f"{field}: contains phone number (strictly forbidden on Xiaohongshu)")
    for pat, msg in OFFPLATFORM_REDIRECT_PATTERNS:
        if pat.search(text):
            errors.append(f"{field}: {msg}")
    for pat, msg in AD_LAW_SUPERLATIVE_PATTERNS:
        if pat.search(text):
            errors.append(f"{field}: {msg}")
    for pat, msg in SOFT_CLICHE_PATTERNS:
        if pat.search(text):
            warnings.append(f"{field}: {msg}")


def lint_xiaohongshu(data: dict, *, for_publish: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(data.get("synthetic", False))
    effective_publish = for_publish or str(data.get("mode", "")).strip().lower() == "publish"
    fmt = str(data.get("format", "image-note")).strip().lower()
    if fmt not in XHS_FORMATS:
        errors.append(f"format must be one of {XHS_FORMATS}, got '{fmt}'")
    metrics["format"] = fmt

    brand_name = str(data.get("brand_name", "")).strip()
    account_tier = str(data.get("account_tier", "")).strip().lower()
    if account_tier and account_tier not in ("cold", "warming", "established"):
        errors.append(f"account_tier must be one of ('cold', 'warming', 'established'), got '{account_tier}'")

    content_lang = str(data.get("content_language", "zh-CN")).strip().lower()
    if not content_lang.startswith("zh"):
        errors.append(
            f"content_language is '{content_lang}'; Xiaohongshu requires Chinese-localized content ('zh-CN'/'zh-TW') — natively rewrite English packs instead of posting raw English"
        )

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

    if data.get("has_qr_code") is True:
        errors.append(
            "has_qr_code is true: QR codes in exported charts/images trigger instant Xiaohongshu 站外引流 suppression; crop or re-render QR-free assets"
        )
    elif effective_publish and data.get("has_qr_code") is not False:
        warnings.append("has_qr_code is not explicitly set to false; visually verify zero QR codes or .com footers appear in any slide or video frame")

    if data.get("has_third_party_watermark") is True:
        errors.append(
            "has_third_party_watermark is true: remove TikTok, Douyin, CapCut, or Instagram watermarks before uploading to Xiaohongshu"
        )

    if "ai_modified" not in data or not isinstance(data.get("ai_modified"), bool):
        errors.append("ai_modified boolean is required for accurate Xiaohongshu 内容自主声明 (AI disclosure)")
    elif data.get("ai_modified") is True:
        warnings.append(
            "ai_modified is true: check Xiaohongshu Creator Platform '内容设置 -> 添加内容类型声明' (enable '笔记含AI合成内容' when AI-generated artwork or synthetic voiceover requires disclosure)"
        )

    media_status = str(data.get("media_status", "")).strip().lower()
    media_paths = [str(p).strip() for p in data.get("media_paths", []) if str(p).strip()] if isinstance(data.get("media_paths"), list) else []
    media_path = str(data.get("media_path") or "").strip()
    if media_path and media_path not in media_paths:
        media_paths.insert(0, media_path)
    media_qa = data.get("media_qa_passed")

    if media_status in ("failed_qa", "blocked"):
        errors.append(f"media_status is '{media_status}'; fail-closed gate blocks Xiaohongshu publishing")
    if media_paths and media_qa is False:
        errors.append("media_paths set but media_qa_passed is false; fail-closed gate blocks failed-QA assets")
    elif effective_publish:
        if not media_paths:
            errors.append("media_paths is required for live Xiaohongshu publishing (--for-publish)")
        if media_qa is not True:
            errors.append("media_qa_passed must be true for live Xiaohongshu publishing (--for-publish)")
    elif media_qa is False and not media_paths:
        warnings.append("media_qa_passed is false (dry-run plan_only; --for-publish blocks live upload)")

    if fmt == "image-note":
        if media_paths:
            if len(media_paths) > 18:
                errors.append(f"image-note has {len(media_paths)} images (Xiaohongshu hard cap is 18)")
            elif len(media_paths) > 9:
                warnings.append(f"image-note has {len(media_paths)} images (recommended 3-9 high-density 3:4 slides)")
            elif len(media_paths) < 2:
                warnings.append("image-note has only 1 image (recommended 3-9 swipeable 3:4 slides for higher save rate)")
            for mp in media_paths:
                ext = Path(mp).suffix.lower()
                if ext and ext not in IMAGE_EXTS:
                    errors.append(f"image-note format requires image media ({sorted(IMAGE_EXTS)}), got '{mp}'")
    elif fmt == "video-note":
        if data.get("has_audio") is False:
            errors.append("video-note has has_audio=false (mix clean Chinese voiceover or royalty-free BGM)")
        if not str(data.get("cover_path", "")).strip():
            warnings.append("video-note has no cover_path set (a crisp 3:4 or 9:16 Chinese cover image strongly affects Xiaohongshu feed CTR)")
        dur = data.get("duration_sec")
        if dur is not None:
            try:
                dval = float(dur)
                if dval <= 0:
                    errors.append(f"duration_sec must be positive, got {dval}")
                elif dval > 300:
                    warnings.append(f"video-note duration_sec ({dval}s) is long; keep discovery demos around 15-60s")
                elif dval < 5:
                    warnings.append(f"video-note duration_sec ({dval}s) is very short")
            except (TypeError, ValueError):
                errors.append(f"duration_sec must be numeric, got '{dur}'")
        for mp in media_paths:
            ext = Path(mp).suffix.lower()
            if ext and ext not in VIDEO_EXTS:
                errors.append(f"video-note format requires video media ({sorted(VIDEO_EXTS)}), got '{mp}'")

    title = str(data.get("title", "")).strip()
    if not title:
        errors.append("title is required")
    else:
        metrics["title_chars"] = len(title)
        if len(title) > 20:
            errors.append(f"title exceeds Xiaohongshu 20-char hard limit ({len(title)} > 20)")
        elif len(title) < 6:
            warnings.append(f"title is very short ({len(title)} chars); include concrete search keyword + contrast")
        _check_xhs_text(title, "title", verified_hosts, errors, warnings, allow_synthetic)

    body = str(data.get("body", "")).strip()
    long_article = bool(data.get("long_article", False))
    body_cap = 5000 if long_article else 1000
    if not body:
        errors.append("body is required")
    else:
        metrics["body_chars"] = len(body)
        if len(body) > body_cap:
            errors.append(
                f"body exceeds Xiaohongshu {body_cap}-char limit ({len(body)} > {body_cap})"
                + ("" if long_article else " (set long_article=true only when explicitly using 长文笔记)")
            )
        elif len(body) < 60:
            warnings.append(f"body is thin ({len(body)} chars < 60); add concrete firsthand details/data so the note stands on its own")
        elif not long_article and len(body) > 700:
            warnings.append(f"body is {len(body)} chars (> 700); standard Xiaohongshu notes read best around 150-600 chars")
        _check_xhs_text(body, "body", verified_hosts, errors, warnings, allow_synthetic)

        double_tags = DOUBLE_HASH_RE.findall(body)
        if double_tags:
            errors.append(f"body contains malformed double-hash tag(s): {', '.join(double_tags)}")

    if (title or body) and not CJK_RE.search(title + body):
        errors.append("title and body contain zero Chinese characters; natively localize copy into Chinese for Xiaohongshu")

    # Collect tags from explicit `tags` list and inline `#话题` in body
    tag_list: list[str] = []
    if isinstance(data.get("tags"), list):
        for idx, raw_tag in enumerate(data["tags"]):
            s = str(raw_tag).strip()
            if not s:
                continue
            if s.startswith("##"):
                errors.append(f"tags[{idx}] contains malformed double-hash '{s}'")
            cleaned = s.lstrip("#").strip()
            if cleaned:
                _check_xhs_text(cleaned, f"tags[{idx}]", verified_hosts, errors, warnings, allow_synthetic)
                if cleaned not in tag_list:
                    tag_list.append(cleaned)
    for inline_tag in INLINE_TAG_RE.findall(body):
        if inline_tag not in tag_list:
            tag_list.append(inline_tag)
    metrics["tag_count"] = len(tag_list)
    if len(tag_list) > 10:
        errors.append(f"too many #话题 tags ({len(tag_list)} > 10); keep Xiaohongshu to 3-8 focused topic tags")
    elif len(tag_list) < 3:
        warnings.append(f"only {len(tag_list)} #话题 tag(s) set (recommended 3-8 targeted Chinese topic tags selected via autocomplete)")

    cover_text = str(data.get("cover_text", "")).strip()
    if cover_text:
        _check_xhs_text(cover_text, "cover_text", verified_hosts, errors, warnings, allow_synthetic)

    slide_texts = [str(s).strip() for s in data.get("slide_texts", []) if str(s).strip()] if isinstance(data.get("slide_texts"), list) else []
    for idx, stext in enumerate(slide_texts):
        _check_xhs_text(stext, f"slide_texts[{idx}]", verified_hosts, errors, warnings, allow_synthetic)

    on_screen_text = data.get("on_screen_text")
    if isinstance(on_screen_text, str) and on_screen_text.strip():
        _check_xhs_text(on_screen_text.strip(), "on_screen_text", verified_hosts, errors, warnings, allow_synthetic)
    elif isinstance(on_screen_text, list):
        for idx, line in enumerate(on_screen_text):
            s = str(line).strip()
            if s:
                _check_xhs_text(s, f"on_screen_text[{idx}]", verified_hosts, errors, warnings, allow_synthetic)

    first_comment = str(data.get("first_comment") or data.get("author_comment") or "").strip()
    if first_comment:
        _check_xhs_text(first_comment, "first_comment", verified_hosts, errors, warnings, allow_synthetic)

    # Anti-ban brand-density & 未报备商业营销 protection
    if brand_name:
        brand_re = re.compile(re.escape(brand_name), re.I)
        title_hits = len(brand_re.findall(title))
        body_hits = len(brand_re.findall(body))
        comment_hits = len(brand_re.findall(first_comment))
        metrics["brand_mentions"] = title_hits + body_hits + comment_hits
        if title_hits > 0:
            errors.append(
                f"title mentions brand_name '{brand_name}': never put your own brand name in a Xiaohongshu title (triggers 营销号 / 未报备商业营销 filtering)"
            )
        if comment_hits > 0:
            errors.append(
                f"first_comment mentions brand_name '{brand_name}': never self-comment your own brand name right after posting on Xiaohongshu; reply with brand name only when a real reader asks"
            )
        if body_hits > 1:
            errors.append(
                f"body repeats brand_name '{brand_name}' {body_hits} times (> 1); keep Xiaohongshu notes <= 1 casual mention (or 0 on cold warmup) to avoid 未报备商业营销 / 营销号 throttling"
            )
        elif account_tier == "cold" and body_hits == 1:
            warnings.append(
                f"account_tier is 'cold' with brand_name '{brand_name}' in body: consider 0 brand mentions on the first 2-3 warmup notes (reply only if readers ask) to build clean >200 小眼睛 standing first"
            )

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "metrics": metrics}


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic linter for xiaohongshu-promoter dispatches")
    parser.add_argument("--file", required=True, help="Path to xiaohongshu.json dispatch file")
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
    res = lint_xiaohongshu(data, for_publish=args.for_publish)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["ok"] else 1)


if __name__ == "__main__":
    main()
