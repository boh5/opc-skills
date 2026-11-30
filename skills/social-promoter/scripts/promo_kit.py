#!/usr/bin/env python3
"""Deterministic ledger, URL verifier, copy linter, media prober, and kit renderer for social-promoter.

Uses Python 3 standard library only (plus optional ffmpeg/ffprobe for video probing).
Browser actions and social publishing happen outside this helper.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import html
import json
from pathlib import Path
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


PLATFORMS = (
    "youtube-shorts",
    "youtube-video",
    "x",
    "threads",
    "tiktok",
    "instagram-reels",
)

MEDIA_TIERS = ("video_9x16", "video_16x9", "stills", "plan_only", "blocked")

ITEM_STATUSES = (
    "drafted",
    "ready-for-review",
    "send-pending",
    "published",
    "verified-public",
    "failed",
    "removed",
    "skipped",
)

ALLOWED_NEW_STATUSES = {"drafted", "ready-for-review", "send-pending", "skipped"}

ALLOWED_TRANSITIONS = {
    "drafted": {"drafted", "ready-for-review", "send-pending", "skipped"},
    "ready-for-review": {"ready-for-review", "send-pending", "skipped"},
    "send-pending": {"send-pending", "published", "failed", "removed"},
    "published": {"published", "verified-public", "removed", "failed"},
    "verified-public": {"verified-public", "removed"},
    "failed": {"drafted", "ready-for-review", "send-pending", "skipped", "failed"},
    "removed": {"removed"},
    "skipped": {"skipped", "drafted", "ready-for-review"},
}

ACTIVE_COOLDOWN_STATUSES = (
    "drafted",
    "ready-for-review",
    "send-pending",
    "published",
    "verified-public",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    project TEXT NOT NULL,
    origin TEXT NOT NULL,
    paused_reason TEXT,
    paused_until TEXT,
    paused_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    item_key TEXT PRIMARY KEY,
    topic_key TEXT NOT NULL,
    platform TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'en',
    canonical_url TEXT NOT NULL,
    normalized_url TEXT NOT NULL,
    status TEXT NOT NULL,
    media_tier TEXT,
    kit_dir TEXT,
    post_id TEXT,
    post_url TEXT,
    verified_logged_out INTEGER,
    notes TEXT,
    published_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_items_topic ON items(topic_key);
CREATE INDEX IF NOT EXISTS idx_items_norm_url ON items(normalized_url);
CREATE INDEX IF NOT EXISTS idx_items_platform ON items(platform);
CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
CREATE INDEX IF NOT EXISTS idx_items_created ON items(created_at);
"""

KIT_SCHEMA_EXAMPLE = {
    "project": "my-product",
    "title": "Human-readable campaign title",
    "topic_key": "feature-or-event-slug",
    "content_language": "en",
    "review_language": "zh-CN",
    "status": "ready-for-review",
    "rationale": "One sentence explaining why this topic is timely today.",
    "verified_urls": {
        "https://product.example/canonical-page": 200,
        "https://product.example/compare-or-tool": 200,
    },
    "media": {
        "tier": "video_9x16 | video_16x9 | stills | plan_only | blocked",
        "target_format": "1080x1920 @ 30fps (optional)",
        "duration_sec": 22,
        "files": ["assets/demo-9x16.mp4"],
        "qa_passed": True,
        "notes": "Optional QA or capture notes.",
    },
    "platforms": {
        "youtube": {
            "format": "shorts | video",
            "title": "<= 70 chars ideal (hard cap 100)",
            "description": "Line 1 MUST contain a verified HTTP 200 URL.\n\nConcrete facts...\n\n0:00 Hook\n0:06 Proof\n\n#Tag1 #Tag2 #Tag3",
            "pinned_comment": "Optional deep-link prompt",
            "review_translation": {
                "title": "Verbatim translation (required when review_language != content_language)",
                "description": "Complete verbatim description translation",
                "pinned_comment": "Complete verbatim pinned comment translation",
            },
        },
        "x": {
            "link_in_reply": True,
            "main_post": "<= 280 weighted chars; native media; NO URLs or bare domains when link_in_reply is true.",
            "self_reply": "<= 280 weighted chars with verified HTTP 200 URL(s).",
            "review_translation": {
                "main_post": "Complete verbatim main post translation",
                "self_reply": "Complete verbatim self-reply translation",
            },
        },
        "threads": {
            "post": "Optional (<= 500 chars; direct URLs allowed)",
            "review_translation": {"post": "Complete verbatim translation"},
        },
        "tiktok": {
            "caption": "Optional (<= 2200 chars; hook <= 125 chars on line 1; requires 9:16 video or plan_only)",
            "review_translation": {"caption": "Complete verbatim translation"},
        },
        "instagram_reels": {
            "caption": "Optional (<= 2200 chars; hook <= 125 chars on line 1; requires 9:16 video or plan_only)",
            "review_translation": {"caption": "Complete verbatim translation"},
        },
    },
    "shotlist": [
        {"time": "0:00-0:03", "visual": "Visual hook beat", "overlay": "Short safe-zone overlay", "narration": "Optional VO line"}
    ],
    "reddit_handoff": {
        "angle": "Optional brief angle pointer for $reddit-promoter",
        "url": "https://product.example/canonical-page",
        "communities": ["target hobby/builder community type"],
        "notes": "Execute via $reddit-promoter for subreddit rules and pacing.",
    },
}

URL_RE = re.compile(
    r"https?://[^\s<>()\[\]\"'`“”‘’\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+",
    re.I,
)
# Matches bare domains that X auto-links via t.co (excludes .sh to avoid shell filename false positives)
BARE_LINK_RE = re.compile(
    r"(?<![@\w/])(?:www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
    r"(?:com|org|net|io|app|dev|ai|co|gg|me|tools|site|xyz|so|page)"
    r"(?:/[^\s<>()\[\]\"'`]*)?",
    re.I,
)
HASHTAG_RE = re.compile(r"(?:^|[\s(])#([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)", re.U)
CHAPTER_LINE_RE = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s+\S")
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
STRICT_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
SOFT_404_TITLE_RE = re.compile(
    r"\b(?:404|page\s+not\s+found|not\s+found|error\s+404|sign\s+in|log\s+in)\b",
    re.I,
)
SOFT_ERROR_PATH_RE = re.compile(r"/(?:404|not-found|login|signin|sign-in|auth/login)(?:/|$)", re.I)

SHORTS_CLICKABLE_LINK_RE = re.compile(
    r"\b(?:tap|click)\s+(?:the\s+)?link\s+in\s+(?:the\s+)?(?:shorts?\s+)?(?:description|comments?|below)\b",
    re.I,
)

HARD_HYPE_PATTERNS = (
    (re.compile(r"\bgame[- ]changing\b", re.I), "AI hype cliché: 'game-changing'"),
    (re.compile(r"\brevolutionary\b", re.I), "AI hype cliché: 'revolutionary'"),
    (re.compile(r"\bunlock(?:ing)?\s+the\s+power\s+of\b", re.I), "AI hype cliché: 'unlock the power of'"),
    (re.compile(r"\btake\s+(?:your|it)\s+[^.!?\n]{0,30}\bto\s+the\s+next\s+level\b", re.I), "AI hype cliché: 'to the next level'"),
    (re.compile(r"\bin\s+today['’]s\s+fast[- ]paced\s+world\b", re.I), "AI hype cliché: 'in today's fast-paced world'"),
    (re.compile(r"\bdelve\s+into\b", re.I), "AI cliché: 'delve into'"),
    (re.compile(r"\b(?:dm|pm|message)\s+me\s+(?:for\s+the\s+link|['\"]?link['\"]?)\b", re.I), "Spam engagement bait: 'DM me for the link'"),
    (re.compile(r"\bcomment\s+['\"]?(?:link|info|send)['\"]?\s+(?:below|and\s+i['’]?ll)\b", re.I), "Spam engagement bait: 'comment LINK below'"),
    (re.compile(r"(?:^|\s)#1\s+(?:best|free|online|tool|app|website)\b", re.I), "Ungrounded superlative claim: '#1'"),
)

SOFT_AI_PATTERNS = (
    (re.compile(r"\bseamless(?:ly)?\b", re.I), "Soft AI cliché: 'seamless'"),
    (re.compile(r"\belevate\s+your\b", re.I), "Soft AI cliché: 'elevate your'"),
    (re.compile(r"\blet['’]s\s+dive\s+in\b", re.I), "Soft AI cliché: 'let's dive in'"),
    (re.compile(r"\bhere['’]s\s+why\b", re.I), "Soft AI cliché: 'here's why'"),
    (re.compile(r"\b(?:furthermore|moreover|additionally|consequently)\b", re.I), "Stiff formal transition word"),
)

X_MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S", re.M)
X_MARKDOWN_BOLD_RE = re.compile(r"\*\*[^*\n]{2,}\*\*")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fail(message: str, code: int = 2) -> None:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False), file=sys.stderr)
    sys.exit(code)


def validate_strict_date(value: str) -> str:
    if not STRICT_DATE_RE.match(value):
        fail(f"Date '{value}' must be strict YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        fail(f"Invalid calendar date '{value}': {exc}")
    return value


def normalize_slug(value: str, label: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip().lower()).strip("-")
    if not cleaned:
        fail(f"{label} cannot be empty")
    return cleaned


def normalize_origin(origin: str) -> str:
    parsed = urllib.parse.urlparse(origin.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        fail(f"Origin must be an absolute http(s) URL, got '{origin}'")
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def normalize_url(url: str) -> str:
    raw = url.strip().rstrip(".,;:!?)")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return raw
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    query = parsed.query
    return urllib.parse.urlunparse((scheme, netloc, path, "", query, ""))


def extract_urls(text: str) -> list[str]:
    if not text:
        return []
    found = []
    for match in URL_RE.findall(text):
        cleaned = match.rstrip(".,;:!?)\"'`]")
        if cleaned:
            found.append(cleaned)
    return found


def x_weighted_length(text: str) -> int:
    """Compute X (Twitter) weighted character count (URLs=23, wide/CJK/emoji=2, basic=1)."""
    if not text:
        return 0
    total = 0
    cursor = 0
    for m in URL_RE.finditer(text):
        chunk = text[cursor : m.start()]
        total += _weighted_non_url_length(chunk)
        url_raw = m.group(0)
        url_clean = url_raw.rstrip(".,;:!?)\"'`]")
        trailing = url_raw[len(url_clean) :]
        total += 23
        total += _weighted_non_url_length(trailing)
        cursor = m.end()
    total += _weighted_non_url_length(text[cursor:])
    return total


def _weighted_non_url_length(chunk: str) -> int:
    count = 0
    for ch in chunk:
        cp = ord(ch)
        # X v3 weight-1 ranges: U+0000-U+10FF, U+2000-U+200D, U+2010-U+201F, U+2032-U+2037
        if (
            cp <= 0x10FF
            or (0x2000 <= cp <= 0x200D)
            or (0x2010 <= cp <= 0x201F)
            or (0x2032 <= cp <= 0x2037)
        ):
            count += 1
        else:
            count += 2
    return count


def db_path_for(workspace: str, profile: str) -> Path:
    ws = Path(workspace).expanduser().resolve()
    prof = normalize_slug(profile, "profile")
    return ws / ".social-promo" / prof / "state.sqlite"


def connect_db(path: Path, create: bool = False) -> sqlite3.Connection:
    if not create and not path.is_file():
        fail(f"Ledger not initialized at {path}. Run 'init' first.")
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def get_pause_state(prof_row: sqlite3.Row) -> dict:
    reason = prof_row["paused_reason"]
    until = prof_row["paused_until"]
    paused_at = prof_row["paused_at"]
    if not reason:
        return {"active": False, "reason": None, "until": None, "paused_at": None, "expired": False}
    if until:
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if today_str > until:
            return {
                "active": False,
                "reason": reason,
                "until": until,
                "paused_at": paused_at,
                "expired": True,
            }
    return {
        "active": True,
        "reason": reason,
        "until": until,
        "paused_at": paused_at,
        "expired": False,
    }


def _upsert_item(
    conn: sqlite3.Connection,
    *,
    item_key: str,
    topic_key: str,
    platform: str,
    locale: str,
    canonical_url: str,
    status: str,
    media_tier: str | None = None,
    kit_dir: str | None = None,
    post_id: str | None = None,
    post_url: str | None = None,
    verified_logged_out: int | None = None,
    notes: str | None = None,
) -> dict:
    prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    pause = get_pause_state(prof)
    if pause["active"] and status == "send-pending":
        fail(f"Cannot reserve send-pending while profile is paused: {pause['reason']}")

    norm_url = normalize_url(canonical_url)
    now = utc_now()
    existing = conn.execute("SELECT * FROM items WHERE item_key = ?", (item_key,)).fetchone()
    if existing is None:
        if status not in ALLOWED_NEW_STATUSES:
            fail(
                f"New item '{item_key}' cannot start at status '{status}'; "
                f"must start at one of {sorted(ALLOWED_NEW_STATUSES)} (reserve send-pending before publishing)."
            )
        conn.execute(
            """
            INSERT INTO items (
                item_key, topic_key, platform, locale, canonical_url, normalized_url,
                status, media_tier, kit_dir, post_id, post_url, verified_logged_out,
                notes, published_at, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item_key,
                topic_key,
                platform,
                locale,
                canonical_url.strip(),
                norm_url,
                status,
                media_tier,
                kit_dir,
                post_id,
                post_url,
                verified_logged_out,
                notes,
                None,
                now,
                now,
            ),
        )
    else:
        prev_status = existing["status"]
        if status not in ALLOWED_TRANSITIONS.get(prev_status, set()):
            fail(f"Invalid status transition for '{item_key}': '{prev_status}' -> '{status}'")
        if status in ("published", "verified-public") and not (
            post_url or existing["post_url"] or post_id or existing["post_id"]
        ):
            fail(f"Status '{status}' requires --post-url or --post-id evidence")
        published_at = existing["published_at"]
        if status == "published" and not published_at:
            published_at = now
        conn.execute(
            """
            UPDATE items SET
                status = ?,
                media_tier = COALESCE(?, media_tier),
                kit_dir = COALESCE(?, kit_dir),
                post_id = COALESCE(?, post_id),
                post_url = COALESCE(?, post_url),
                verified_logged_out = COALESCE(?, verified_logged_out),
                notes = COALESCE(?, notes),
                published_at = ?,
                updated_at = ?
            WHERE item_key = ?
            """,
            (
                status,
                media_tier,
                kit_dir,
                post_id,
                post_url,
                verified_logged_out,
                notes,
                published_at,
                now,
                item_key,
            ),
        )
    return dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (item_key,)).fetchone())


def cmd_init(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'init'")
    project = normalize_slug(args.project, "project")
    origin = normalize_origin(args.origin)
    path = db_path_for(args.workspace, args.profile)
    now = utc_now()
    with closing(connect_db(path, create=True)) as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if row:
            if row["project"] != project or row["origin"] != origin:
                fail(
                    f"Profile '{args.profile}' already belongs to project '{row['project']}' "
                    f"({row['origin']}); refusing to rebind to '{project}' ({origin})."
                )
            return {
                "ok": True,
                "initialized": False,
                "db_path": str(path),
                "project": row["project"],
                "origin": row["origin"],
                "pause": get_pause_state(row),
            }
        conn.execute(
            "INSERT INTO profile (id, project, origin, created_at, updated_at) VALUES (1, ?, ?, ?, ?)",
            (project, origin, now, now),
        )
        conn.commit()
    return {
        "ok": True,
        "initialized": True,
        "db_path": str(path),
        "project": project,
        "origin": origin,
        "pause": {"active": False, "reason": None, "until": None, "paused_at": None, "expired": False},
    }


def cmd_status(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'status'")
    path = db_path_for(args.workspace, args.profile)
    with closing(connect_db(path, create=False)) as conn:
        prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if not prof:
            fail("Ledger profile row missing; run 'init'")
        since = (datetime.now(timezone.utc) - timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = conn.execute(
            "SELECT * FROM items WHERE created_at >= ? ORDER BY updated_at DESC",
            (since,),
        ).fetchall()
        by_status: dict[str, int] = {}
        by_platform: dict[str, int] = {}
        recent = []
        for r in rows:
            by_status[r["status"]] = by_status.get(r["status"], 0) + 1
            by_platform[r["platform"]] = by_platform.get(r["platform"], 0) + 1
            if len(recent) < 20:
                recent.append(dict(r))
        pending_review = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM items WHERE status = 'ready-for-review' ORDER BY updated_at DESC"
            ).fetchall()
        ]
    return {
        "ok": True,
        "db_path": str(path),
        "project": prof["project"],
        "origin": prof["origin"],
        "pause": get_pause_state(prof),
        "window_days": args.days,
        "counts_by_status": by_status,
        "counts_by_platform": by_platform,
        "pending_review_count": len(pending_review),
        "recent_items": recent,
    }


def cmd_pause(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'pause'")
    reason = args.reason.strip()
    if not reason:
        fail("--reason cannot be empty")
    until = validate_strict_date(args.until) if args.until else None
    path = db_path_for(args.workspace, args.profile)
    now = utc_now()
    with closing(connect_db(path, create=False)) as conn:
        conn.execute(
            "UPDATE profile SET paused_reason = ?, paused_until = ?, paused_at = ?, updated_at = ? WHERE id = 1",
            (reason, until, now, now),
        )
        conn.commit()
        prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    return {"ok": True, "pause": get_pause_state(prof)}


def cmd_unpause(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'unpause'")
    path = db_path_for(args.workspace, args.profile)
    now = utc_now()
    with closing(connect_db(path, create=False)) as conn:
        conn.execute(
            "UPDATE profile SET paused_reason = NULL, paused_until = NULL, paused_at = NULL, updated_at = ? WHERE id = 1",
            (now,),
        )
        conn.commit()
        prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    return {"ok": True, "pause": get_pause_state(prof)}


def cmd_check_candidate(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'check-candidate'")
    topic_key = normalize_slug(args.topic_key, "topic-key")
    norm_url = normalize_url(args.url) if args.url else None
    cooldown_days = max(0, int(args.cooldown_days))
    since = (datetime.now(timezone.utc) - timedelta(days=cooldown_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = db_path_for(args.workspace, args.profile)
    with closing(connect_db(path, create=False)) as conn:
        prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        pause = get_pause_state(prof)
        placeholders = ",".join("?" for _ in ACTIVE_COOLDOWN_STATUSES)
        params: list[object] = [*ACTIVE_COOLDOWN_STATUSES, since, topic_key]
        where = f"status IN ({placeholders}) AND created_at >= ? AND (topic_key = ?"
        if norm_url:
            where += " OR normalized_url = ?"
            params.append(norm_url)
        where += ")"
        if args.platform:
            where += " AND platform = ?"
            params.append(args.platform)
        if args.locale:
            where += " AND locale = ?"
            params.append(args.locale)
        matches = [dict(r) for r in conn.execute(f"SELECT * FROM items WHERE {where} ORDER BY created_at DESC", params).fetchall()]

    reasons = []
    if pause["active"]:
        reasons.append(f"profile paused: {pause['reason']}")
    if matches:
        reasons.append(
            f"candidate already covered within {cooldown_days}d cooldown "
            f"({len(matches)} matching item(s))"
        )
    return {
        "ok": True,
        "eligible": len(reasons) == 0,
        "topic_key": topic_key,
        "normalized_url": norm_url,
        "cooldown_days": cooldown_days,
        "pause": pause,
        "reasons": reasons,
        "matching_items": matches,
    }


def cmd_record_item(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'record-item'")
    if args.platform not in PLATFORMS:
        fail(f"Unsupported platform '{args.platform}'; expected one of {PLATFORMS}")
    if args.status not in ITEM_STATUSES:
        fail(f"Unsupported status '{args.status}'; expected one of {ITEM_STATUSES}")
    if args.media_tier and args.media_tier not in MEDIA_TIERS:
        fail(f"Unsupported media_tier '{args.media_tier}'; expected one of {MEDIA_TIERS}")

    item_key = normalize_slug(args.item_key, "item-key")
    topic_key = normalize_slug(args.topic_key, "topic-key")
    path = db_path_for(args.workspace, args.profile)
    with closing(connect_db(path, create=False)) as conn:
        saved = _upsert_item(
            conn,
            item_key=item_key,
            topic_key=topic_key,
            platform=args.platform,
            locale=args.locale,
            canonical_url=args.canonical_url,
            status=args.status,
            media_tier=args.media_tier,
            kit_dir=args.kit_dir,
            post_id=args.post_id,
            post_url=args.post_url,
            verified_logged_out=args.verified_logged_out,
            notes=args.notes,
        )
        conn.commit()
    return {"ok": True, "item": saved}


def cmd_record_kit(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'record-kit'")
    if args.status not in ("drafted", "ready-for-review", "skipped"):
        fail("record-kit only accepts review-stage statuses: drafted, ready-for-review, or skipped")

    kit_path = Path(args.file).expanduser().resolve()
    if not kit_path.is_file():
        fail(f"Kit file not found: {kit_path}")
    try:
        kit = json.loads(kit_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {kit_path}: {exc}")

    if not args.skip_lint:
        lint_res = lint_kit_data(kit, kit_path=kit_path, strict_media=False)
        if not lint_res["ok"]:
            fail(f"Kit failed lint-kit ({len(lint_res['errors'])} error(s)): {'; '.join(lint_res['errors'][:3])}")

    topic_key = normalize_slug(str(kit.get("topic_key", "")), "topic_key")
    locale = str(kit.get("content_language", "en")).strip() or "en"
    media = kit.get("media") if isinstance(kit.get("media"), dict) else {}
    media_tier = media.get("tier")
    verified_map = _parse_verified_urls(kit.get("verified_urls"))
    canonical_url = args.canonical_url or next(iter(verified_map.keys()), None)
    if not canonical_url:
        fail("Could not determine canonical_url from kit.verified_urls; pass --canonical-url")

    platforms_obj = kit.get("platforms") if isinstance(kit.get("platforms"), dict) else {}
    date_prefix = validate_strict_date(args.date) if args.date else datetime.now(timezone.utc).strftime("%Y-%m-%d")

    target_platforms: list[str] = []
    if isinstance(platforms_obj.get("youtube"), dict):
        yt_fmt = str(platforms_obj["youtube"].get("format", "shorts")).strip().lower()
        target_platforms.append("youtube-video" if yt_fmt == "video" else "youtube-shorts")
    if isinstance(platforms_obj.get("x"), dict):
        target_platforms.append("x")
    if isinstance(platforms_obj.get("threads"), dict):
        target_platforms.append("threads")
    if isinstance(platforms_obj.get("tiktok"), dict):
        target_platforms.append("tiktok")
    if isinstance(platforms_obj.get("instagram_reels"), dict):
        target_platforms.append("instagram-reels")

    if not target_platforms:
        fail("kit.json contains no supported platforms to record")

    path = db_path_for(args.workspace, args.profile)
    saved_items = []
    with closing(connect_db(path, create=False)) as conn:
        for plat in target_platforms:
            item_key = normalize_slug(f"{date_prefix}-{topic_key}-{plat}", "item-key")
            saved = _upsert_item(
                conn,
                item_key=item_key,
                topic_key=topic_key,
                platform=plat,
                locale=locale,
                canonical_url=canonical_url,
                status=args.status,
                media_tier=media_tier if media_tier in MEDIA_TIERS else None,
                kit_dir=str(kit_path.parent),
                notes=args.notes,
            )
            saved_items.append(saved)
        conn.commit()
    return {"ok": True, "recorded_count": len(saved_items), "items": saved_items}


def verify_single_url(url: str, timeout: float) -> dict:
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {
            "url": url,
            "final_url": None,
            "status": 0,
            "ok": False,
            "redirected": False,
            "title": None,
            "soft_error": "Invalid http(s) URL",
            "content_type": None,
            "error": "Invalid http(s) URL",
        }
    req = urllib.request.Request(
        url.strip(),
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", resp.getcode()))
            final_url = resp.geturl()
            content_type = resp.headers.get("Content-Type", "")
            raw_bytes = resp.read(16384)
            non_empty = len(raw_bytes.strip()) > 0
            text_head = raw_bytes.decode("utf-8", errors="ignore")
            title_match = TITLE_RE.search(text_head)
            page_title = html.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip()) if title_match else None

            init_norm = normalize_url(url)
            final_norm = normalize_url(final_url)
            redirected = init_norm != final_norm
            final_path = urllib.parse.urlparse(final_url).path or "/"
            init_path = parsed.path or "/"

            soft_error = None
            if not non_empty:
                soft_error = "Empty response body"
            elif redirected and SOFT_ERROR_PATH_RE.search(final_path) and not SOFT_ERROR_PATH_RE.search(init_path):
                soft_error = f"Redirected to login/error path: {final_url}"
            elif page_title and SOFT_404_TITLE_RE.search(page_title):
                soft_error = f"Possible soft-404 or auth title: '{page_title}'"

            ok = status == 200 and soft_error is None
            return {
                "url": url.strip(),
                "final_url": final_url,
                "status": status,
                "ok": ok,
                "redirected": redirected,
                "title": page_title,
                "soft_error": soft_error,
                "content_type": content_type,
                "error": soft_error,
            }
    except urllib.error.HTTPError as exc:
        return {
            "url": url.strip(),
            "final_url": exc.geturl(),
            "status": int(exc.code),
            "ok": False,
            "redirected": normalize_url(url) != normalize_url(exc.geturl() or url),
            "title": None,
            "soft_error": None,
            "content_type": exc.headers.get("Content-Type", "") if exc.headers else None,
            "error": f"HTTP {exc.code}: {exc.reason}",
        }
    except Exception as exc:
        return {
            "url": url.strip(),
            "final_url": None,
            "status": 0,
            "ok": False,
            "redirected": False,
            "title": None,
            "soft_error": None,
            "content_type": None,
            "error": str(exc),
        }


def cmd_verify_urls(args: argparse.Namespace) -> tuple[dict, int]:
    results = [verify_single_url(u, args.timeout) for u in args.urls]
    all_ok = all(r["ok"] for r in results)
    payload = {
        "ok": all_ok,
        "checked_at": utc_now(),
        "results": results,
    }
    return payload, (0 if all_ok else 1)


def _parse_verified_urls(raw: object) -> dict[str, int]:
    out: dict[str, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, int):
                out[normalize_url(str(k))] = v
            elif isinstance(v, dict) and "status" in v:
                url = str(v.get("url") or k)
                out[normalize_url(url)] = int(v["status"])
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and "url" in item and "status" in item:
                out[normalize_url(str(item["url"]))] = int(item["status"])
    return out


def _check_text_hygiene(
    text: str,
    field_name: str,
    errors: list[str],
    warnings: list[str],
    allow_synthetic: bool = False,
) -> None:
    if not text:
        return
    if PLACEHOLDER_RE.search(text):
        errors.append(f"{field_name}: contains unresolved placeholder token")
    if not allow_synthetic and re.search(r"https?://(?:www\.)?example\.(?:com|org|net|test)\b", text, re.I):
        errors.append(f"{field_name}: contains example.* placeholder URL in non-synthetic kit")
    for pattern, msg in HARD_HYPE_PATTERNS:
        if pattern.search(text):
            errors.append(f"{field_name}: {msg}")
    for pattern, msg in SOFT_AI_PATTERNS:
        if pattern.search(text):
            warnings.append(f"{field_name}: {msg}")
    if text.count("!") >= 3:
        warnings.append(f"{field_name}: excessive exclamation marks ({text.count('!')})")
    if text.count("—") >= 3:
        warnings.append(f"{field_name}: em-dash overuse ({text.count('—')})")


def _parse_chapter_seconds(line: str) -> int | None:
    m = CHAPTER_LINE_RE.match(line)
    if not m:
        return None
    hours = int(m.group(1)) if m.group(1) else 0
    mins = int(m.group(2))
    secs = int(m.group(3))
    if secs >= 60 or (hours > 0 and mins >= 60):
        return -1
    return hours * 3600 + mins * 60 + secs


def lint_kit_data(kit: dict, kit_path: Path | None = None, strict_media: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    if not isinstance(kit, dict):
        return {"ok": False, "errors": ["kit.json root must be a JSON object"], "warnings": [], "metrics": {}}

    allow_synthetic = bool(kit.get("synthetic", False))
    for req in ("project", "topic_key", "content_language", "platforms"):
        if not kit.get(req):
            errors.append(f"Missing required top-level field: '{req}'")

    verified_map = _parse_verified_urls(kit.get("verified_urls"))
    if not verified_map:
        errors.append("Missing or empty 'verified_urls' (every outbound URL must be verified HTTP 200 before drafting)")
    else:
        non_200 = [u for u, st in verified_map.items() if st != 200]
        if non_200:
            errors.append(f"verified_urls contains non-200 URL(s): {', '.join(non_200)}")
    metrics["verified_url_count"] = len(verified_map)

    def check_urls_verified(text: str, field_name: str) -> list[str]:
        urls = extract_urls(text)
        for u in urls:
            nu = normalize_url(u)
            if nu not in verified_map:
                errors.append(f"{field_name}: URL '{u}' is not listed in verified_urls")
            elif verified_map[nu] != 200:
                errors.append(f"{field_name}: URL '{u}' has non-200 status ({verified_map[nu]})")
        return urls

    media = kit.get("media") if isinstance(kit.get("media"), dict) else {}
    media_tier = media.get("tier")
    if not media_tier or media_tier not in MEDIA_TIERS:
        errors.append(f"media.tier must be one of {MEDIA_TIERS}, got '{media_tier}'")
    duration_sec = media.get("duration_sec")
    media_files = media.get("files") if isinstance(media.get("files"), list) else []
    qa_passed = bool(media.get("qa_passed", False))
    shotlist = kit.get("shotlist") if isinstance(kit.get("shotlist"), list) else []

    if media_tier in ("video_9x16", "video_16x9", "stills"):
        if not media_files:
            errors.append(f"media.tier is '{media_tier}' but media.files is empty")
        if not qa_passed:
            errors.append(f"media.tier is '{media_tier}' but media.qa_passed is not true (inspect visuals/frames first)")
        if strict_media and kit_path is not None:
            for f in media_files:
                fp = Path(str(f))
                if not fp.is_absolute():
                    fp = kit_path.parent / fp
                if not fp.is_file():
                    errors.append(f"Declared media file does not exist on disk: {fp}")
    elif media_tier in ("plan_only", "blocked"):
        if qa_passed:
            errors.append(f"media.tier is '{media_tier}' so media.qa_passed must be false (no rendered media was QA-checked)")
        if media_files:
            errors.append(f"media.tier is '{media_tier}' so media.files must be empty")
        if media_tier == "plan_only" and not shotlist:
            errors.append("media.tier is 'plan_only' but top-level 'shotlist' is missing or empty")

    metrics["media_tier"] = media_tier
    metrics["media_file_count"] = len(media_files)
    metrics["media_qa_passed"] = qa_passed

    content_lang = str(kit.get("content_language", "")).strip().lower()
    review_lang = str(kit.get("review_language", "")).strip().lower()
    needs_translation = bool(review_lang and content_lang and review_lang != content_lang)

    platforms = kit.get("platforms") if isinstance(kit.get("platforms"), dict) else {}
    if not platforms:
        errors.append("platforms must include at least one target platform (e.g. 'youtube' or 'x')")

    # --- YouTube ---
    yt = platforms.get("youtube")
    if isinstance(yt, dict):
        yt_format = str(yt.get("format", "shorts")).strip().lower()
        title = str(yt.get("title", "")).strip()
        desc = str(yt.get("description", "")).strip()
        pinned = str(yt.get("pinned_comment", "")).strip()
        if not title:
            errors.append("youtube.title is required")
        else:
            metrics["youtube_title_len"] = len(title)
            if len(title) > 100:
                errors.append(f"youtube.title exceeds 100 chars ({len(title)})")
            elif len(title) > 70:
                warnings.append(f"youtube.title is {len(title)} chars (recommend <= 70 for mobile/Shorts legibility)")
            _check_text_hygiene(title, "youtube.title", errors, warnings, allow_synthetic)

        if not desc:
            errors.append("youtube.description is required")
        else:
            lines = [ln.strip() for ln in desc.splitlines() if ln.strip()]
            first_line = lines[0] if lines else ""
            first_line_urls = extract_urls(first_line)
            if not first_line_urls:
                errors.append("youtube.description: Line 1 must contain a verified canonical URL (GEO indexing rule)")
            check_urls_verified(desc, "youtube.description")
            _check_text_hygiene(desc, "youtube.description", errors, warnings, allow_synthetic)
            if yt_format != "video" and SHORTS_CLICKABLE_LINK_RE.search(desc):
                errors.append(
                    "youtube.description: do not tell mobile Shorts viewers to tap/click links in description/comments "
                    "(Shorts description/comment links are typically non-clickable on mobile)"
                )

            yt_tags = HASHTAG_RE.findall(desc)
            metrics["youtube_hashtag_count"] = len(yt_tags)
            if len(yt_tags) > 8:
                errors.append(f"youtube.description has too many hashtags ({len(yt_tags)} > 8)")

            chapters = []
            for ln in desc.splitlines():
                sec = _parse_chapter_seconds(ln)
                if sec is not None:
                    if sec < 0:
                        errors.append(f"youtube.description: invalid chapter timestamp '{ln.strip()}'")
                    else:
                        chapters.append((sec, ln.strip()))
            if chapters:
                metrics["youtube_chapter_count"] = len(chapters)
                if chapters[0][0] != 0:
                    errors.append(f"youtube.description: chapters must start at 0:00 (starts at '{chapters[0][1]}')")
                for idx in range(1, len(chapters)):
                    if chapters[idx][0] <= chapters[idx - 1][0]:
                        errors.append(
                            f"youtube.description: chapter timestamps must be strictly increasing "
                            f"('{chapters[idx - 1][1]}' -> '{chapters[idx][1]}')"
                        )
                if isinstance(duration_sec, (int, float)) and duration_sec > 0:
                    for sec, label in chapters:
                        if sec >= duration_sec:
                            errors.append(
                                f"youtube.description: chapter '{label}' ({sec}s) >= video duration ({duration_sec}s)"
                            )

        if pinned:
            check_urls_verified(pinned, "youtube.pinned_comment")
            _check_text_hygiene(pinned, "youtube.pinned_comment", errors, warnings, allow_synthetic)
            if yt_format != "video" and SHORTS_CLICKABLE_LINK_RE.search(pinned):
                errors.append(
                    "youtube.pinned_comment: do not tell mobile Shorts viewers to tap/click links in description/comments"
                )

        if needs_translation:
            tr = yt.get("review_translation") if isinstance(yt.get("review_translation"), dict) else {}
            tr_title = str(tr.get("title", "")).strip()
            tr_desc = str(tr.get("description", "")).strip()
            tr_pin = str(tr.get("pinned_comment", "")).strip()
            if not tr_title:
                errors.append("youtube.review_translation.title is required when review_language differs from content_language")
            if not tr_desc:
                errors.append("youtube.review_translation.description is required when review_language differs from content_language")
            else:
                check_urls_verified(tr_desc, "youtube.review_translation.description")
            if pinned:
                if not tr_pin:
                    errors.append("youtube.review_translation.pinned_comment is required when pinned_comment is set")
                else:
                    check_urls_verified(tr_pin, "youtube.review_translation.pinned_comment")

    # --- X (Twitter) ---
    xp = platforms.get("x")
    if isinstance(xp, dict):
        main_post = str(xp.get("main_post", "")).strip()
        self_reply = str(xp.get("self_reply", "")).strip()
        link_in_reply = bool(xp.get("link_in_reply", True))

        if not main_post:
            errors.append("x.main_post is required")
        else:
            main_w = x_weighted_length(main_post)
            metrics["x_main_weighted_len"] = main_w
            if main_w > 280:
                errors.append(f"x.main_post exceeds 280 weighted chars ({main_w})")
            elif main_w > 275:
                warnings.append(f"x.main_post is very close to the limit ({main_w}/280 weighted chars; consider leaving edit headroom)")
            _check_text_hygiene(main_post, "x.main_post", errors, warnings, allow_synthetic)
            if X_MARKDOWN_HEADING_RE.search(main_post):
                errors.append("x.main_post: Markdown headings are not native X copy")
            if X_MARKDOWN_BOLD_RE.search(main_post):
                errors.append("x.main_post: Markdown bold (**text**) is not native X copy")

            x_tags = HASHTAG_RE.findall(main_post)
            metrics["x_hashtag_count"] = len(x_tags)
            if len(x_tags) > 3:
                errors.append(f"x.main_post has too many hashtags ({len(x_tags)} > 3)")
            elif content_lang.startswith("en") and len(x_tags) > 2:
                warnings.append(f"x.main_post has {len(x_tags)} hashtags in English (recommend 0-2)")

            main_urls = extract_urls(main_post)
            bare_links = BARE_LINK_RE.findall(main_post)
            if link_in_reply:
                if main_urls or bare_links:
                    errors.append(
                        "x.main_post contains an external link or bare domain while link_in_reply is true "
                        "(move links to x.self_reply to avoid reach suppression)"
                    )
                if not self_reply:
                    errors.append("x.self_reply is required when link_in_reply is true")
            else:
                check_urls_verified(main_post, "x.main_post")

        if self_reply:
            reply_w = x_weighted_length(self_reply)
            metrics["x_reply_weighted_len"] = reply_w
            if reply_w > 280:
                errors.append(f"x.self_reply exceeds 280 weighted chars ({reply_w})")
            reply_urls = check_urls_verified(self_reply, "x.self_reply")
            if link_in_reply and not reply_urls:
                errors.append("x.self_reply must include at least one verified http(s) URL when link_in_reply is true")
            _check_text_hygiene(self_reply, "x.self_reply", errors, warnings, allow_synthetic)

        if needs_translation:
            tr = xp.get("review_translation") if isinstance(xp.get("review_translation"), dict) else {}
            tr_main = str(tr.get("main_post", "")).strip()
            tr_rep = str(tr.get("self_reply", "")).strip()
            if not tr_main:
                errors.append("x.review_translation.main_post is required when review_language differs from content_language")
            if self_reply:
                if not tr_rep:
                    errors.append("x.review_translation.self_reply is required when x.self_reply is set")
                else:
                    check_urls_verified(tr_rep, "x.review_translation.self_reply")

    # --- Threads ---
    th = platforms.get("threads")
    if isinstance(th, dict):
        post = str(th.get("post", "")).strip()
        if not post:
            errors.append("threads.post is required when platforms.threads is included")
        else:
            metrics["threads_len"] = len(post)
            if len(post) > 500:
                errors.append(f"threads.post exceeds 500 chars ({len(post)})")
            check_urls_verified(post, "threads.post")
            _check_text_hygiene(post, "threads.post", errors, warnings, allow_synthetic)
        if needs_translation:
            tr = th.get("review_translation") if isinstance(th.get("review_translation"), dict) else {}
            tr_post = str(tr.get("post", "")).strip()
            if not tr_post:
                errors.append("threads.review_translation.post is required when review_language differs from content_language")
            else:
                check_urls_verified(tr_post, "threads.review_translation.post")

    # --- TikTok & Instagram Reels ---
    for short_key in ("tiktok", "instagram_reels"):
        sp = platforms.get(short_key)
        if isinstance(sp, dict):
            caption = str(sp.get("caption", "")).strip()
            if not caption:
                errors.append(f"{short_key}.caption is required when platforms.{short_key} is included")
            else:
                metrics[f"{short_key}_len"] = len(caption)
                if len(caption) > 2200:
                    errors.append(f"{short_key}.caption exceeds 2200 chars ({len(caption)})")
                first_line = next((ln.strip() for ln in caption.splitlines() if ln.strip()), "")
                if len(first_line) > 125:
                    warnings.append(
                        f"{short_key}.caption first line is {len(first_line)} chars (recommend <= 125 before fold)"
                    )
                check_urls_verified(caption, f"{short_key}.caption")
                _check_text_hygiene(caption, f"{short_key}.caption", errors, warnings, allow_synthetic)
            if media_tier == "stills":
                warnings.append(f"{short_key} is included while media.tier is 'stills' (9:16 vertical video expected)")
            if needs_translation:
                tr = sp.get("review_translation") if isinstance(sp.get("review_translation"), dict) else {}
                tr_cap = str(tr.get("caption", "")).strip()
                if not tr_cap:
                    errors.append(
                        f"{short_key}.review_translation.caption is required when review_language differs from content_language"
                    )
                else:
                    check_urls_verified(tr_cap, f"{short_key}.review_translation.caption")

    # --- Reddit Handoff URL validation ---
    rh = kit.get("reddit_handoff")
    if isinstance(rh, dict) and rh.get("url"):
        check_urls_verified(str(rh["url"]), "reddit_handoff.url")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
    }


def cmd_lint_kit(args: argparse.Namespace) -> tuple[dict, int]:
    kit_path = Path(args.file).expanduser().resolve()
    if not kit_path.is_file():
        fail(f"Kit file not found: {kit_path}")
    try:
        kit = json.loads(kit_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {kit_path}: {exc}")
    result = lint_kit_data(kit, kit_path=kit_path, strict_media=args.strict_media)
    return result, (0 if result["ok"] else 1)


def _translation_labels(review_lang: str) -> dict[str, str]:
    if review_lang.lower().startswith("zh"):
        return {
            "title": "标题",
            "description": "简介逐字翻译",
            "pinned_comment": "置顶评论逐字翻译",
            "main_post": "主帖逐字翻译",
            "self_reply": "自回复逐字翻译",
            "post": "逐字翻译",
            "caption": "逐字翻译",
        }
    return {
        "title": "Title",
        "description": "Verbatim Description Translation",
        "pinned_comment": "Verbatim Pinned Comment Translation",
        "main_post": "Verbatim Main Post Translation",
        "self_reply": "Verbatim Self-Reply Translation",
        "post": "Verbatim Translation",
        "caption": "Verbatim Translation",
    }


def render_kit_markdown(kit: dict) -> str:
    title = kit.get("title") or f"{kit.get('project', 'Product')} — {kit.get('topic_key', 'promo')}"
    verified_map = _parse_verified_urls(kit.get("verified_urls"))
    media = kit.get("media") if isinstance(kit.get("media"), dict) else {}
    media_tier = str(media.get("tier", "unknown"))
    platforms = kit.get("platforms") if isinstance(kit.get("platforms"), dict) else {}
    content_lang = str(kit.get("content_language", "en"))
    review_lang = str(kit.get("review_language", ""))
    show_tr = bool(review_lang and review_lang.lower() != content_lang.lower())
    labels = _translation_labels(review_lang)

    lines = [
        f"# Overseas Social & GEO Promo Kit · {title}",
        "",
        f"- **Project**: `{kit.get('project', '')}`",
        f"- **Topic Key**: `{kit.get('topic_key', '')}`",
        f"- **Generated At**: {kit.get('generated_at') or utc_now()}",
        f"- **Content Language**: `{content_lang}`" + (f" (Review Translation: `{review_lang}`)" if show_tr else ""),
        f"- **Status**: `{kit.get('status', 'ready-for-review')}` (human review required before publishing)",
        f"- **Media Tier**: `{media_tier}` · QA Passed: `{bool(media.get('qa_passed', False))}`",
    ]
    if media.get("target_format"):
        lines.append(f"- **Target Format**: {media['target_format']}")
    if media.get("duration_sec"):
        if media_tier in ("plan_only", "blocked"):
            lines.append(f"- **Planned Duration**: {media['duration_sec']}s (not yet rendered)")
        else:
            lines.append(f"- **Video Duration**: {media['duration_sec']}s")
    if media.get("files"):
        lines.append(f"- **Media Files**: {', '.join(f'`{f}`' for f in media['files'])}")
    if media.get("notes"):
        lines.append(f"- **Media Notes**: {media['notes']}")
    if kit.get("rationale"):
        lines.append(f"- **Why Today**: {kit['rationale']}")

    lines.extend(["", "## Verified Outbound URLs", ""])
    for u, st in verified_map.items():
        lines.append(f"- HTTP `{st}` — {u}")

    section_num = 0

    if isinstance(platforms.get("youtube"), dict):
        section_num += 1
        yt = platforms["youtube"]
        yt_fmt = str(yt.get("format", "")).strip().lower()
        yt_heading = (
            "YouTube Shorts"
            if yt_fmt == "shorts"
            else ("YouTube Video" if yt_fmt == "video" else "YouTube Shorts / YouTube Video")
        )
        tr = yt.get("review_translation") if isinstance(yt.get("review_translation"), dict) else {}
        lines.extend([
            "",
            "---",
            "",
            f"## {section_num}. {yt_heading}",
            "",
            f"- **Title** (`{len(str(yt.get('title', '')))}` chars): `{yt.get('title', '')}`",
            "",
            "**Description (Line 1 canonical URL for GEO indexing):**",
            "```text",
            str(yt.get("description", "")).rstrip(),
            "```",
        ])
        if yt.get("pinned_comment"):
            lines.extend([
                "",
                "**Pinned Comment:**",
                "```text",
                str(yt["pinned_comment"]).rstrip(),
                "```",
            ])
        if show_tr and tr:
            lines.extend(["", f"### Verbatim Review Translation ({review_lang})", ""])
            if tr.get("title"):
                lines.append(f"- **{labels['title']}**: {tr['title']}")
            if tr.get("description"):
                lines.extend(["", f"**{labels['description']}:**", "```text", str(tr["description"]).rstrip(), "```"])
            if tr.get("pinned_comment"):
                lines.extend(["", f"**{labels['pinned_comment']}:**", "```text", str(tr["pinned_comment"]).rstrip(), "```"])

    if isinstance(platforms.get("x"), dict):
        section_num += 1
        xp = platforms["x"]
        tr = xp.get("review_translation") if isinstance(xp.get("review_translation"), dict) else {}
        main_post = str(xp.get("main_post", "")).rstrip()
        self_reply = str(xp.get("self_reply", "")).rstrip()
        lines.extend([
            "",
            "---",
            "",
            f"## {section_num}. X (Twitter)",
            "",
            f"**Main Post** (`{x_weighted_length(main_post)}/280` weighted chars; attach native media, "
            + ("no external URL or bare domain in main tweet):" if xp.get("link_in_reply", True) else "link in main post):"),
            "```text",
            main_post,
            "```",
        ])
        if self_reply:
            lines.extend([
                "",
                f"**Immediate Self-Reply** (`{x_weighted_length(self_reply)}/280` weighted chars):",
                "```text",
                self_reply,
                "```",
            ])
        if show_tr and tr:
            lines.extend(["", f"### Verbatim Review Translation ({review_lang})", ""])
            if tr.get("main_post"):
                lines.extend([f"**{labels['main_post']}:**", "```text", str(tr["main_post"]).rstrip(), "```"])
            if tr.get("self_reply"):
                lines.extend(["", f"**{labels['self_reply']}:**", "```text", str(tr["self_reply"]).rstrip(), "```"])

    if isinstance(platforms.get("threads"), dict):
        section_num += 1
        th = platforms["threads"]
        tr = th.get("review_translation") if isinstance(th.get("review_translation"), dict) else {}
        post = str(th.get("post", "")).rstrip()
        lines.extend([
            "",
            "---",
            "",
            f"## {section_num}. Threads",
            "",
            f"**Post** (`{len(post)}/500` chars):",
            "```text",
            post,
            "```",
        ])
        if show_tr and tr.get("post"):
            lines.extend(["", f"**{labels['post']} ({review_lang}):**", "```text", str(tr["post"]).rstrip(), "```"])

    for key, heading in (("tiktok", "TikTok"), ("instagram_reels", "Instagram Reels")):
        sp = platforms.get(key)
        if isinstance(sp, dict):
            section_num += 1
            tr = sp.get("review_translation") if isinstance(sp.get("review_translation"), dict) else {}
            cap = str(sp.get("caption", "")).rstrip()
            lines.extend([
                "",
                "---",
                "",
                f"## {section_num}. {heading}",
                "",
                "```text",
                cap,
                "```",
            ])
            if show_tr and tr.get("caption"):
                lines.extend(["", f"**{labels['caption']} ({review_lang}):**", "```text", str(tr["caption"]).rstrip(), "```"])

    if isinstance(kit.get("shotlist"), list) and kit["shotlist"]:
        lines.extend(["", "---", "", "## Visual / Video Shotlist", ""])
        for i, beat in enumerate(kit["shotlist"], start=1):
            if isinstance(beat, dict):
                t_range = beat.get("time", "")
                visual = beat.get("visual", "")
                overlay = beat.get("overlay", "")
                narration = beat.get("narration", "")
                parts = [f"{i}. **{t_range}**" if t_range else f"{i}."]
                if visual:
                    parts.append(visual)
                if overlay:
                    parts.append(f"Overlay: `{overlay}`")
                if narration:
                    parts.append(f"VO: \"{narration}\"")
                lines.append(" — ".join(parts))
            else:
                lines.append(f"{i}. {beat}")

    if isinstance(kit.get("reddit_handoff"), dict) and kit["reddit_handoff"]:
        rh = kit["reddit_handoff"]
        lines.extend([
            "",
            "---",
            "",
            "## Reddit Handoff (Execute via `$reddit-promoter`)",
            "",
            f"- **Angle**: {rh.get('angle', '')}",
            f"- **Canonical URL**: {rh.get('url', '')}",
        ])
        communities = rh.get("communities") or rh.get("target_communities")
        if isinstance(communities, list) and communities:
            lines.append(f"- **Suggested Communities**: {', '.join(f'`{c}`' for c in communities)}")
        elif isinstance(communities, str) and communities.strip():
            lines.append(f"- **Suggested Communities**: {communities.strip()}")
        lines.append(
            f"- **Notes**: {rh.get('notes', 'Use $reddit-promoter for subreddit rules, pacing, and visibility checks.')}"
        )

    return "\n".join(lines) + "\n"


def cmd_render_kit(args: argparse.Namespace) -> dict:
    kit_path = Path(args.file).expanduser().resolve()
    if not kit_path.is_file():
        fail(f"Kit file not found: {kit_path}")
    try:
        kit = json.loads(kit_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {kit_path}: {exc}")
    out_path = Path(args.out).expanduser().resolve() if args.out else kit_path.parent / "README.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rendered = render_kit_markdown(kit)
    out_path.write_text(rendered, encoding="utf-8")
    return {"ok": True, "kit": str(kit_path), "rendered": str(out_path), "bytes": len(rendered.encode("utf-8"))}


def _probe_png_dimensions(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as f:
        header = f.read(24)
    if len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR":
        w, h = struct.unpack(">II", header[16:24])
        return int(w), int(h)
    return None


def _parse_fps(rate_str: str | None) -> float | None:
    if not rate_str or rate_str == "0/0":
        return None
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return round(float(num) / d, 2) if d else None
        except ValueError:
            return None
    try:
        return round(float(rate_str), 2)
    except ValueError:
        return None


def cmd_probe_media(args: argparse.Namespace) -> tuple[dict, int]:
    media_path = Path(args.file).expanduser().resolve()
    if not media_path.is_file():
        fail(f"Media file not found: {media_path}")

    suffix = media_path.suffix.lower()
    if suffix == ".png":
        dims = _probe_png_dimensions(media_path)
        if not dims:
            return {"ok": False, "file": str(media_path), "error": "Invalid PNG header"}, 1
        w, h = dims
        return {
            "ok": True,
            "kind": "image",
            "file": str(media_path),
            "bytes": media_path.stat().st_size,
            "width": w,
            "height": h,
            "aspect": f"{w}:{h}",
            "extracted_frames": [],
        }, 0

    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        fail("ffprobe is not available on PATH; cannot probe video media")

    proc = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate",
            "-of",
            "json",
            str(media_path),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return {"ok": False, "file": str(media_path), "error": proc.stderr.strip() or "ffprobe failed"}, 1

    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not vstream:
        return {"ok": False, "file": str(media_path), "error": "No video stream found"}, 1

    width = int(vstream.get("width", 0))
    height = int(vstream.get("height", 0))
    codec = vstream.get("codec_name")
    pix_fmt = vstream.get("pix_fmt")
    fps = _parse_fps(vstream.get("avg_frame_rate")) or _parse_fps(vstream.get("r_frame_rate"))
    duration = float(data.get("format", {}).get("duration") or 0.0)
    is_image = suffix in (".jpg", ".jpeg", ".webp")
    aspect = "9:16" if height and abs((width / height) - (9 / 16)) < 0.03 else (
        "16:9" if height and abs((width / height) - (16 / 9)) < 0.03 else f"{width}x{height}"
    )

    warnings = []
    if not is_image:
        if codec != "h264":
            warnings.append(f"Video codec is '{codec}' (recommend 'h264' for social platform compatibility)")
        if pix_fmt != "yuv420p":
            warnings.append(f"Pixel format is '{pix_fmt}' (recommend 'yuv420p')")

    extracted: list[str] = []
    if args.extract_frames and not is_image and duration > 0:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            fail("ffmpeg is not available on PATH; cannot extract QA frames")
        out_dir = Path(args.extract_frames).expanduser().resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        count = max(1, min(12, int(args.count)))
        for idx in range(count):
            frac = (idx + 0.5) / count
            ts = max(0.05, min(duration - 0.05, duration * frac))
            frame_path = out_dir / f"frame-{idx + 1:02d}.png"
            res = subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-v",
                    "error",
                    "-ss",
                    f"{ts:.3f}",
                    "-i",
                    str(media_path),
                    "-frames:v",
                    "1",
                    str(frame_path),
                ],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and frame_path.is_file():
                extracted.append(str(frame_path))

    return {
        "ok": True,
        "kind": "image" if is_image else "video",
        "file": str(media_path),
        "bytes": media_path.stat().st_size,
        "width": width,
        "height": height,
        "aspect": aspect,
        "fps": fps,
        "duration_sec": round(duration, 2) if not is_image else None,
        "video_codec": codec,
        "pix_fmt": pix_fmt,
        "has_audio": astream is not None,
        "audio_codec": astream.get("codec_name") if astream else None,
        "warnings": warnings,
        "extracted_frames": extracted,
    }, 0


def build_parser() -> argparse.ArgumentParser:
    # Shared parent allows --workspace and --profile either before OR after the subcommand.
    ws_parent = argparse.ArgumentParser(add_help=False)
    ws_parent.add_argument("--workspace", default=argparse.SUPPRESS, help="Absolute path to caller workspace")
    ws_parent.add_argument("--profile", default=argparse.SUPPRESS, help="Ledger profile slug (default: default)")

    p = argparse.ArgumentParser(description="Social Promoter ledger, URL verifier, linter, and renderer")
    p.add_argument("--workspace", default=None, help="Absolute path to caller workspace (for ledger subcommands)")
    p.add_argument("--profile", default="default", help="Ledger profile slug (default: default)")

    sub = p.add_subparsers(dest="cmd", required=True)

    s_init = sub.add_parser("init", parents=[ws_parent], help="Initialize workspace ledger for one project")
    s_init.add_argument("--project", required=True, help="Project slug (e.g. meltdots, seatviewpoint)")
    s_init.add_argument("--origin", required=True, help="Canonical site origin (e.g. https://meltdots.com)")

    s_status = sub.add_parser("status", parents=[ws_parent], help="Show ledger status, active pauses, and recent items")
    s_status.add_argument("--days", type=int, default=30, help="Lookback window in days (default: 30)")

    s_pause = sub.add_parser("pause", parents=[ws_parent], help="Activate write circuit-breaker pause")
    s_pause.add_argument("--reason", required=True)
    s_pause.add_argument("--until", help="Optional resume date (strict YYYY-MM-DD); omit for indefinite")

    sub.add_parser("unpause", parents=[ws_parent], help="Clear active pause")

    s_chk = sub.add_parser("check-candidate", parents=[ws_parent], help="Check whether a topic or URL is eligible outside cooldown")
    s_chk.add_argument("--topic-key", required=True)
    s_chk.add_argument("--url", help="Canonical URL to check for recent reuse")
    s_chk.add_argument("--platform", choices=PLATFORMS, help="Optional platform filter")
    s_chk.add_argument("--locale", help="Optional locale filter")
    s_chk.add_argument("--cooldown-days", type=int, default=14)

    s_rec = sub.add_parser("record-item", parents=[ws_parent], help="Record or transition a single promotion item")
    s_rec.add_argument("--item-key", required=True)
    s_rec.add_argument("--topic-key", required=True)
    s_rec.add_argument("--platform", required=True, choices=PLATFORMS)
    s_rec.add_argument("--canonical-url", required=True)
    s_rec.add_argument("--status", required=True, choices=ITEM_STATUSES)
    s_rec.add_argument("--locale", default="en")
    s_rec.add_argument("--media-tier", choices=MEDIA_TIERS)
    s_rec.add_argument("--kit-dir")
    s_rec.add_argument("--post-id")
    s_rec.add_argument("--post-url")
    s_rec.add_argument("--verified-logged-out", type=int, choices=(0, 1))
    s_rec.add_argument("--notes")

    s_reckit = sub.add_parser("record-kit", parents=[ws_parent], help="Batch-record all platforms in a kit.json into the ledger")
    s_reckit.add_argument("--file", required=True, help="Path to kit.json")
    s_reckit.add_argument("--status", default="ready-for-review", choices=("drafted", "ready-for-review", "skipped"))
    s_reckit.add_argument("--canonical-url", help="Override primary canonical URL (defaults to first verified_urls entry)")
    s_reckit.add_argument("--date", help="Optional YYYY-MM-DD prefix for item keys (default: today UTC)")
    s_reckit.add_argument("--notes")
    s_reckit.add_argument("--skip-lint", action="store_true", help="Skip lint-kit check before recording")

    s_urls = sub.add_parser("verify-urls", help="Verify outbound URLs return live HTTP 200 without soft-404/login redirects")
    s_urls.add_argument("urls", nargs="+")
    s_urls.add_argument("--timeout", type=float, default=15.0)

    s_lint = sub.add_parser("lint-kit", help="Deterministically validate a structured kit.json")
    s_lint.add_argument("--file", required=True)
    s_lint.add_argument("--strict-media", action="store_true", help="Also verify declared media files exist on disk")

    s_ren = sub.add_parser("render-kit", help="Render a copy-ready Markdown README.md from kit.json")
    s_ren.add_argument("--file", required=True)
    s_ren.add_argument("--out", help="Output README.md path (default: sibling README.md)")

    s_probe = sub.add_parser("probe-media", help="Inspect image/video specs and optionally extract QA PNG frames")
    s_probe.add_argument("--file", required=True)
    s_probe.add_argument("--extract-frames", help="Directory to write evenly spaced QA PNG frames")
    s_probe.add_argument("--count", type=int, default=6, help="Number of QA frames to extract (default: 6)")

    sub.add_parser("schema", help="Print the canonical kit.json schema example")

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.cmd == "init":
        out, code = cmd_init(args), 0
    elif args.cmd == "status":
        out, code = cmd_status(args), 0
    elif args.cmd == "pause":
        out, code = cmd_pause(args), 0
    elif args.cmd == "unpause":
        out, code = cmd_unpause(args), 0
    elif args.cmd == "check-candidate":
        out, code = cmd_check_candidate(args), 0
    elif args.cmd == "record-item":
        out, code = cmd_record_item(args), 0
    elif args.cmd == "record-kit":
        out, code = cmd_record_kit(args), 0
    elif args.cmd == "verify-urls":
        out, code = cmd_verify_urls(args)
    elif args.cmd == "lint-kit":
        out, code = cmd_lint_kit(args)
    elif args.cmd == "render-kit":
        out, code = cmd_render_kit(args), 0
    elif args.cmd == "probe-media":
        out, code = cmd_probe_media(args)
    elif args.cmd == "schema":
        out, code = KIT_SCHEMA_EXAMPLE, 0
    else:
        fail(f"Unknown command: {args.cmd}")

    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(code)


if __name__ == "__main__":
    main()
