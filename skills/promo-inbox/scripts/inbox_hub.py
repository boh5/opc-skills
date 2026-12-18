#!/usr/bin/env python3
"""Local SQLite ledger, multi-project router, and reply compliance linter for promo-inbox."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

VALID_CHANNELS = ("youtube", "x", "tiktok", "instagram", "threads", "xiaohongshu", "pinterest")
VALID_SURFACES = ("comments", "mentions", "dm", "requests")
VALID_MODES = ("auto-reply", "draft-only", "paused", "disabled")
VALID_TIERS = ("cold", "warming", "established")
VALID_CATEGORIES = (
    "specific_request",
    "product_question",
    "praise_or_story",
    "debate_or_banter",
    "skeptic_or_criticism",
    "bug_or_feature_request",
    "high_risk_escalate",
    "noise_or_spam",
)
VALID_STATUSES = (
    "new",
    "drafted",
    "needs-user",
    "ignored",
    "already-replied",
    "send-pending",
    "replied",
    "failed",
)

COLD_SENSITIVE_CHANNELS = {"instagram", "threads", "xiaohongshu"}
ZERO_LINK_CHANNELS = {"tiktok", "instagram", "xiaohongshu"}
HIGH_INTENT_CATEGORIES = {"specific_request", "product_question", "bug_or_feature_request"}
URL_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "ow.ly", "goo.gl", "rb.gy", "is.gd", "buff.ly")

DEFAULT_CHANNEL_POLICIES: dict[str, dict[str, Any]] = {
    "youtube": {
        "mode": "draft-only",
        "account_tier": "warming",
        "allow_cold_auto": 0,
        "max_per_run": 5,
        "min_gap_sec": 15,
        "bio_link_active": 1,
        "scan_comments": 1,
        "scan_dm": 0,
    },
    "x": {
        "mode": "draft-only",
        "account_tier": "warming",
        "allow_cold_auto": 0,
        "max_per_run": 5,
        "min_gap_sec": 20,
        "bio_link_active": 1,
        "scan_comments": 1,
        "scan_dm": 1,
    },
    "tiktok": {
        "mode": "draft-only",
        "account_tier": "warming",
        "allow_cold_auto": 0,
        "max_per_run": 5,
        "min_gap_sec": 20,
        "bio_link_active": 0,
        "scan_comments": 1,
        "scan_dm": 1,
    },
    "instagram": {
        "mode": "draft-only",
        "account_tier": "cold",
        "allow_cold_auto": 0,
        "max_per_run": 2,
        "min_gap_sec": 30,
        "bio_link_active": 0,
        "scan_comments": 1,
        "scan_dm": 1,
    },
    "threads": {
        "mode": "draft-only",
        "account_tier": "cold",
        "allow_cold_auto": 0,
        "max_per_run": 2,
        "min_gap_sec": 30,
        "bio_link_active": 0,
        "scan_comments": 1,
        "scan_dm": 1,
    },
    "xiaohongshu": {
        "mode": "draft-only",
        "account_tier": "cold",
        "allow_cold_auto": 0,
        "max_per_run": 2,
        "min_gap_sec": 30,
        "bio_link_active": 0,
        "scan_comments": 1,
        "scan_dm": 1,
    },
    "pinterest": {
        "mode": "draft-only",
        "account_tier": "cold",
        "allow_cold_auto": 0,
        "max_per_run": 3,
        "min_gap_sec": 25,
        "bio_link_active": 0,
        "scan_comments": 1,
        "scan_dm": 1,
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    channel_locks_path TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    workspace TEXT NOT NULL,
    promo_profile TEXT NOT NULL,
    domain TEXT,
    marketing_doc TEXT,
    keywords TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS channel_policies (
    channel TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    account_tier TEXT NOT NULL,
    allow_cold_auto INTEGER NOT NULL DEFAULT 0,
    max_per_run INTEGER NOT NULL DEFAULT 5,
    min_gap_sec INTEGER NOT NULL DEFAULT 20,
    bio_link_active INTEGER NOT NULL DEFAULT 0,
    scan_comments INTEGER NOT NULL DEFAULT 1,
    scan_dm INTEGER NOT NULL DEFAULT 1,
    paused_reason TEXT,
    paused_until TEXT,
    paused_at TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checkpoints (
    channel TEXT NOT NULL,
    surface TEXT NOT NULL,
    account_key TEXT NOT NULL DEFAULT 'default',
    marker TEXT,
    last_scan_status TEXT,
    last_scan_note TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (channel, surface, account_key)
);

CREATE TABLE IF NOT EXISTS items (
    item_key TEXT PRIMARY KEY,
    channel TEXT NOT NULL,
    surface TEXT NOT NULL,
    account_key TEXT NOT NULL DEFAULT 'default',
    post_url TEXT,
    post_id TEXT,
    item_url TEXT,
    author_handle TEXT,
    project_slug TEXT,
    category TEXT,
    status TEXT NOT NULL,
    summary TEXT,
    feedback_note TEXT,
    reply_hash TEXT,
    reply_shingles TEXT,
    reply_url TEXT,
    evidence TEXT,
    sent_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_items_channel_status ON items(channel, status);
CREATE INDEX IF NOT EXISTS idx_items_channel_sent ON items(channel, sent_at);
CREATE INDEX IF NOT EXISTS idx_items_project ON items(project_slug);
"""

URL_RE = re.compile(r"https?://[^\s<>\"')\]}]+", re.I)
WWW_RE = re.compile(r"(?<!@)\bwww\.[a-z0-9][a-z0-9-]*\.[a-z]{2,}\b", re.I)
BARE_DOMAIN_RE = re.compile(
    r"(?<!@)(?<![A-Za-z0-9_/.])\b[a-z0-9][a-z0-9-]{1,61}\."
    r"(?:com|net|org|io|ai|app|co|de|gg|xyz|me|dev|site|shop|cn|cc|tv|uk|jp|kr|tw|hk|sg|to|ly)\b",
    re.I,
)
PLACEHOLDER_RE = re.compile(
    r"\[(?:link|url|product|brand|brandname|name|handle|tool|site|venue|pattern)\]|<(?:url|link|brand|handle)>|\b(?:TBD|TODO)\b",
    re.I,
)
SECRET_LEAK_RE = re.compile(
    r"(?:/Users/[A-Za-z0-9._-]+/|C:\\Users\\|\b(?:sk-[A-Za-z0-9]{12,}|ms-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{16,})\b|Bearer\s+[A-Za-z0-9._-]{16,}|\.env\.local)",
    re.I,
)
CORPORATE_OPENERS = (
    r"\bthank you for reaching out\b",
    r"\bthanks for reaching out\b",
    r"\bthank you for your feedback\b",
    r"\bthanks for your feedback\b",
    r"\bwe appreciate your feedback\b",
    r"\bwe appreciate your interest\b",
    r"\bgreat question\s*!",
    r"\bhope this helps\s*!?",
    r"\bi['’]d be happy to help\b",
    r"\bwe['’]d be happy to help\b",
    r"\bhappy to help\s*!",
    r"\byour (?:feedback|request) has been (?:noted|added to our backlog)\b",
    r"\bapologize for the inconvenience\b",
    r"\bsorry for the inconvenience\b",
    r"\bfeel free to reach out\b",
    r"感谢您的反馈",
    r"非常感谢您的关注",
    r"非常感谢您的支持",
    r"很高兴为您解答",
    r"为您带来不便",
    r"如有任何问题请随时联系",
    r"已将您的建议记录",
)
AI_ANTITHESIS_RE = re.compile(
    r"\b(?:it['’]?s\s+not\s+just|not\s+just|wasn['’]?t\s+just)\s+[^.!?\n]{2,50},\s*(?:it['’]?s|it\s+was|but\s+also)\b",
    re.I,
)
TIKTOK_BAIT_RE = re.compile(
    r"\b(?:dm\s+me|send\s+me\s+a\s+dm|comment\s+[\"']?(?:link|info|guide|me)[\"']?|whatsapp|telegram|wechat)\b",
    re.I,
)
THREADS_BAIT_RE = re.compile(
    r"\b(?:(?:dm|pm|message)\s+me\s+(?:for\s+(?:the\s+)?link|[\"']?link[\"']?)|comment\s+[\"']?(?:link|info|send)[\"']?\s+(?:below|and\s+i['’]?ll))\b",
    re.I,
)
THREADS_HASHTAG_RE = re.compile(
    r"(?<![A-Za-z0-9_/])#(?!#)(?!\d+(?:\b|$))([\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)",
    re.U,
)
THREADS_DOUBLE_HASH_RE = re.compile(
    r"(?<![A-Za-z0-9_/])(##+[\w\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)",
    re.U,
)
BIO_LINK_RE = re.compile(r"\b(?:link\s+in\s+(?:my\s+)?bio|bio\s+link|check\s+(?:my\s+)?bio\s+link)\b", re.I)
PROFILE_POINTER_RE = re.compile(
    r"\b(?:(?:on|in|check|see)\s+(?:my|our|the)\s+(?:channel\s+)?(?:profile|bio)|channel\s+profile)\b|主页|简介",
    re.I,
)
XHS_REDIRECT_RE = re.compile(
    r"(?:微信|微信号|加\s*[vV]|[\+＋]\s*[vV]|[vV][xX]|私信|私聊|加我|扣\s*1|评论区?扣|主页链接|简介链接|二维码|扫码|QQ群|拉群|加群|搬运自|外链)",
    re.I,
)
XHS_ADLAW_RE = re.compile(
    r"(?:全网第一|全网最[好低强全]|最好用|100%\s*还原|100%\s*准确|绝对最|顶级神器|国家级|天花板级别唯一)",
    re.I,
)
EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF]",
)
EMOJI_CLUSTER_RE = re.compile(
    r"(?:[\U0001F300-\U0001FAFF\u2600-\u27BF]\ufe0f?){3,}",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def nonempty(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def validate_channel(channel: str) -> str:
    ch = nonempty(channel, "channel").lower()
    if ch == "reddit":
        raise ValueError("reddit is handled by the dedicated reddit-inbox skill, not promo-inbox")
    if ch not in VALID_CHANNELS:
        raise ValueError(f"unsupported channel '{channel}'; expected one of {', '.join(VALID_CHANNELS)}")
    return ch


def validate_surface(surface: str) -> str:
    s = nonempty(surface, "surface").lower()
    if s not in VALID_SURFACES:
        raise ValueError(f"unsupported surface '{surface}'; expected one of {', '.join(VALID_SURFACES)}")
    return s


def validate_slug(value: str, label: str = "slug") -> str:
    slug = nonempty(value, label).lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", slug):
        raise ValueError(f"{label} must be a lowercase slug (a-z, 0-9, -, _)")
    return slug


def runtime_dir(workspace: str, profile: str) -> Path:
    ws = Path(nonempty(workspace, "workspace"))
    if not ws.is_absolute() or not ws.is_dir():
        raise ValueError("--workspace must be an existing absolute directory")
    prof = validate_slug(profile, "profile")
    base = ws.resolve() / ".promo-inbox"
    directory = base / prof
    for p in (base, directory, directory / "state.sqlite"):
        if p.is_symlink():
            raise ValueError("promo-inbox state paths must not be symbolic links")
    return directory


def connect_db(directory: Path, require_exists: bool = True) -> sqlite3.Connection:
    db_path = directory / "state.sqlite"
    if require_exists and not db_path.is_file():
        raise ValueError(f"promo-inbox database not initialized at {db_path}; run init first")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_default_policies(conn: sqlite3.Connection, now: str) -> None:
    for ch, cfg in DEFAULT_CHANNEL_POLICIES.items():
        conn.execute(
            """
            INSERT OR IGNORE INTO channel_policies (
                channel, mode, account_tier, allow_cold_auto, max_per_run, min_gap_sec,
                bio_link_active, scan_comments, scan_dm, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ch,
                cfg["mode"],
                cfg["account_tier"],
                cfg["allow_cold_auto"],
                cfg["max_per_run"],
                cfg["min_gap_sec"],
                cfg["bio_link_active"],
                cfg["scan_comments"],
                cfg["scan_dm"],
                now,
            ),
        )


def load_shared_locks(locks_path: str | None) -> dict[str, Any]:
    if not locks_path:
        return {}
    p = Path(locks_path)
    if not p.is_file():
        return {"_missing": str(p)}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        return {"_error": f"failed reading channel locks {p}: {err}"}


def resolve_locks_path(conn: sqlite3.Connection, cli_locks: str | None) -> str | None:
    if cli_locks:
        return str(Path(cli_locks).resolve())
    row = conn.execute("SELECT channel_locks_path FROM meta WHERE id = 1").fetchone()
    if row and row["channel_locks_path"]:
        return row["channel_locks_path"]
    return None


def normalize_url(raw: str | None) -> str | None:
    if not raw or not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if not re.match(r"^https?://", text, re.I):
        return text.rstrip("/").lower()
    parsed = urlparse(text)
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host in ("twitter.com", "mobile.twitter.com", "mobile.x.com"):
        host = "x.com"
    if host in ("threads.net", "m.threads.net", "m.threads.com"):
        host = "threads.com"
    if host == "youtu.be":
        vid = parsed.path.strip("/").split("/")[0]
        return f"youtube.com/watch?v={vid}" if vid else "youtube.com"
    path = parsed.path.rstrip("/")
    if host in ("youtube.com", "m.youtube.com"):
        host = "youtube.com"
        if path == "/watch":
            vid = parse_qs(parsed.query).get("v", [""])[0]
            if vid:
                return f"youtube.com/watch?v={vid}"
        m = re.match(r"^/shorts/([A-Za-z0-9_-]{6,20})", path)
        if m:
            return f"youtube.com/watch?v={m.group(1)}"
    return f"{host}{path}".lower()


def extract_post_id(channel: str, post_url: str | None, explicit_id: str | None = None) -> str | None:
    if explicit_id and explicit_id.strip():
        return explicit_id.strip()
    if not post_url:
        return None
    u = post_url.strip()
    if channel == "youtube":
        m = re.search(r"(?:[?&]v=|/shorts/|youtu\.be/|/video/)([A-Za-z0-9_-]{8,20})", u)
        return m.group(1) if m else None
    if channel == "x":
        m = re.search(r"/status/(\d{10,25})", u)
        return m.group(1) if m else None
    if channel == "tiktok":
        m = re.search(r"/(?:video|photo)/(\d{10,25})", u)
        return m.group(1) if m else None
    if channel == "instagram":
        m = re.search(r"/(?:p|reel|reels)/([A-Za-z0-9_-]{5,25})", u)
        return m.group(1) if m else None
    if channel == "threads":
        m = re.search(r"/(?:post|t)/([A-Za-z0-9_-]{5,64})", u)
        return m.group(1) if m else None
    if channel == "xiaohongshu":
        m = re.search(r"/(?:explore|discovery/item)/([0-9a-f]{16,32})", u, re.I)
        return m.group(1) if m else None
    if channel == "pinterest":
        m = re.search(r"/pin/(\d{6,25})", u)
        return m.group(1) if m else None
    return None


def x_weighted_length(text: str) -> int:
    # X weights URLs as 23 chars; CJK / emoji / wide glyphs as 2; basic Latin as 1.
    masked = URL_RE.sub("X" * 23, text)
    total = 0
    for ch in masked:
        code = ord(ch)
        if (
            0x1100 <= code <= 0x11FF
            or 0x2E80 <= code <= 0x9FFF
            or 0xAC00 <= code <= 0xD7AF
            or 0xF900 <= code <= 0xFAFF
            or 0xFE10 <= code <= 0xFE6F
            or 0xFF00 <= code <= 0xFF60
            or code >= 0x1F000
        ):
            total += 2
        else:
            total += 1
    return total


def threads_char_length(text: str) -> int:
    # Threads caps posts at 500 chars; astral emoji codepoints count toward UTF-8 byte budget (4).
    return sum(4 if ord(ch) > 0xFFFF else 1 for ch in text)


def compute_reply_fingerprint(text: str) -> tuple[str, list[str]]:
    norm = re.sub(r"\s+", " ", text.strip().lower())
    compact = re.sub(r"[^a-z0-9\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+", "", norm)
    digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]
    shingles: set[str] = set()
    if len(compact) >= 4:
        for i in range(len(compact) - 3):
            shingles.add(hashlib.sha256(compact[i : i + 4].encode("utf-8")).hexdigest()[:10])
    elif compact:
        shingles.add(hashlib.sha256(compact.encode("utf-8")).hexdigest()[:10])
    words = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]{2,}", norm)
    for i in range(len(words) - 1):
        bg = f"{words[i]} {words[i+1]}"
        shingles.add(hashlib.sha256(bg.encode("utf-8")).hexdigest()[:10])
    return digest, sorted(shingles)[:120]


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def inspect_project_channel_locks(projects: list[sqlite3.Row]) -> dict[str, list[dict[str, Any]]]:
    """Read-only inspect each registered project's promo-studio state.sqlite channel_settings."""
    per_ch: dict[str, list[dict[str, Any]]] = {ch: [] for ch in VALID_CHANNELS}
    for proj in projects:
        db = Path(proj["workspace"]) / ".promo-studio" / proj["promo_profile"] / "state.sqlite"
        if not db.is_file():
            continue
        try:
            with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as pconn:
                pconn.row_factory = sqlite3.Row
                rows = pconn.execute("SELECT channel, state, reason, until FROM channel_settings").fetchall()
                for r in rows:
                    ch = str(r["channel"]).lower()
                    if ch in per_ch:
                        per_ch[ch].append(
                            {
                                "project": proj["slug"],
                                "state": r["state"],
                                "reason": r["reason"],
                                "until": r["until"],
                            }
                        )
        except sqlite3.Error:
            continue
    return per_ch


def evaluate_channel_state(
    conn: sqlite3.Connection,
    channel: str,
    shared_locks: dict[str, Any],
    projects: list[sqlite3.Row],
    project_locks: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM channel_policies WHERE channel = ?", (channel,)).fetchone()
    if row is None:
        if channel in DEFAULT_CHANNEL_POLICIES:
            cfg = DEFAULT_CHANNEL_POLICIES[channel]
            row = {
                "channel": channel,
                "mode": cfg["mode"],
                "account_tier": cfg["account_tier"],
                "allow_cold_auto": cfg["allow_cold_auto"],
                "max_per_run": cfg["max_per_run"],
                "min_gap_sec": cfg["min_gap_sec"],
                "bio_link_active": cfg["bio_link_active"],
                "scan_comments": cfg["scan_comments"],
                "scan_dm": cfg["scan_dm"],
                "paused_reason": None,
                "paused_until": None,
                "paused_at": None,
            }
        else:
            raise ValueError(f"missing channel policy for {channel}")
    now_dt = datetime.now(timezone.utc)
    today_iso = now_dt.strftime("%Y-%m-%d")

    effective_blocked = False
    block_reasons: list[str] = []

    # 1. Shared lock (.promo-channels.json)
    shared_ch = (shared_locks.get("channels") or {}).get(channel) if isinstance(shared_locks, dict) else None
    if isinstance(shared_ch, dict):
        st = str(shared_ch.get("state", "enabled")).lower()
        until = shared_ch.get("until")
        if st in ("paused", "disabled") and (not until or str(until) > today_iso):
            effective_blocked = True
            block_reasons.append(f"shared_lock:{st} ({shared_ch.get('reason') or 'no reason'})")

    # 2. Local policy mode
    mode = row["mode"]
    if mode in ("paused", "disabled"):
        effective_blocked = True
        block_reasons.append(f"local_policy:{mode}")

    # 3. Local circuit breaker
    breaker_active = False
    if row["paused_reason"]:
        until_dt = parse_iso(row["paused_until"])
        if until_dt is None or until_dt > now_dt:
            breaker_active = True
            effective_blocked = True
            block_reasons.append(f"circuit_breaker:{row['paused_reason']} (until {row['paused_until'] or 'manual'})")

    # 4. If ALL registered projects paused this channel locally in promo-studio
    if project_locks is None:
        project_locks = inspect_project_channel_locks(projects)
    proj_entries = project_locks.get(channel, [])
    if projects and len(proj_entries) == len(projects):
        if all(str(e["state"]).lower() in ("paused", "disabled") for e in proj_entries):
            effective_blocked = True
            block_reasons.append("all_projects_paused_in_promo_studio")

    # 5. Effective write policy & remaining budget (last 20h rolling window)
    cutoff = (now_dt - timedelta(hours=20)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    sent_recent = conn.execute(
        """
        SELECT COUNT(*) FROM items
        WHERE channel = ? AND status IN ('send-pending', 'replied') AND COALESCE(sent_at, updated_at) >= ?
        """,
        (channel, cutoff),
    ).fetchone()[0]

    tier = row["account_tier"]
    allow_cold_auto = bool(row["allow_cold_auto"])
    effective_cap = min(int(row["max_per_run"]), 2) if (channel in COLD_SENSITIVE_CHANNELS and tier == "cold") else int(row["max_per_run"])

    if effective_blocked:
        effective_mode = "paused"
    elif mode == "auto-reply" and channel in COLD_SENSITIVE_CHANNELS and tier == "cold" and not allow_cold_auto:
        effective_mode = "draft-only"
        block_reasons.append("cold_account_guard:draft_only")
    else:
        effective_mode = mode

    return {
        "channel": channel,
        "configured_mode": mode,
        "effective_mode": effective_mode,
        "blocked": effective_blocked,
        "block_reasons": block_reasons,
        "account_tier": tier,
        "allow_cold_auto": allow_cold_auto,
        "bio_link_active": bool(row["bio_link_active"]),
        "scan_comments": bool(row["scan_comments"]),
        "scan_dm": bool(row["scan_dm"]),
        "max_per_run": effective_cap,
        "sent_last_20h": sent_recent,
        "remaining_budget": max(0, effective_cap - sent_recent),
        "min_gap_sec": int(row["min_gap_sec"]),
        "circuit_breaker_active": breaker_active,
        "paused_until": row["paused_until"],
    }


def run_check_reply(
    channel: str,
    surface: str,
    text: str,
    brand_name: str | None = None,
    domain: str | None = None,
    category: str | None = None,
    link_requested: bool = False,
    bio_link_active: bool = False,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    ch = validate_channel(channel)
    surf = validate_surface(surface)
    cat = category.strip().lower() if isinstance(category, str) and category.strip() else None
    if cat is not None and cat not in VALID_CATEGORIES:
        raise ValueError(f"invalid category '{category}'; expected one of {', '.join(VALID_CATEGORIES)}")
    high_intent = cat in HIGH_INTENT_CATEGORIES
    errors: list[str] = []
    warnings: list[str] = []

    raw = text if isinstance(text, str) else ""
    stripped = raw.strip()
    if not stripped:
        return {"ok": False, "errors": ["reply_empty"], "warnings": [], "stats": {"chars": 0}}

    # Basic hygiene
    if PLACEHOLDER_RE.search(stripped):
        errors.append("placeholder_token_detected")
    if SECRET_LEAK_RE.search(stripped):
        errors.append("possible_secret_or_local_path_leak")

    # Markdown / formatting clutter
    if re.search(r"(?:^|\n)\s{0,3}#{1,6}\s+\S", stripped):
        errors.append("markdown_heading_not_allowed")
    if "**" in stripped or "__" in stripped:
        errors.append("markdown_bold_not_allowed")
    bullet_lines = re.findall(r"(?:^|\n)\s*(?:[-*•]|\d+\.)\s+\S", stripped)
    if len(bullet_lines) >= 2:
        errors.append("markdown_bullet_list_not_allowed")

    # Corporate / AI-tell openers & phrasing
    for pat in CORPORATE_OPENERS:
        if re.search(pat, stripped, re.I):
            errors.append(f"corporate_or_ai_cliche:{pat}")
            break
    if AI_ANTITHESIS_RE.search(stripped):
        errors.append("ai_antithesis_cliche")

    em_dash_count = stripped.count("—") + len(re.findall(r"\s--\s", stripped))
    if em_dash_count >= 2:
        errors.append("excessive_em_dashes")

    emojis = EMOJI_RE.findall(stripped)
    if EMOJI_CLUSTER_RE.search(stripped) or len(emojis) >= 5:
        errors.append("emoji_spam_cluster")

    # URL & domain detection
    urls = URL_RE.findall(stripped)
    has_www = bool(WWW_RE.search(stripped))
    bare_domains = BARE_DOMAIN_RE.findall(stripped)
    explicit_domain_hit = False
    if domain:
        clean_dom = domain.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
        if clean_dom and re.search(re.escape(clean_dom), stripped, re.I):
            explicit_domain_hit = True

    # URL shorteners everywhere
    for u in urls:
        host = urlparse(u).netloc.lower().removeprefix("www.")
        if host in URL_SHORTENERS:
            errors.append(f"url_shortener_banned:{host}")

    # Platform-specific link / redirect / length rules
    weighted_len = (
        x_weighted_length(stripped)
        if ch == "x"
        else (threads_char_length(stripped) if ch == "threads" else len(stripped))
    )

    if ch in ZERO_LINK_CHANNELS:
        if urls:
            errors.append(f"url_banned_on_{ch}")
        if has_www or bare_domains or explicit_domain_hit:
            errors.append(f"bare_domain_banned_on_{ch}")
        if BIO_LINK_RE.search(stripped):
            if ch == "xiaohongshu" or not bio_link_active:
                errors.append(f"bio_link_cue_blocked_on_{ch}")
        if ch == "tiktok" and TIKTOK_BAIT_RE.search(stripped):
            errors.append("tiktok_offplatform_dm_or_bait_banned")
        if ch == "xiaohongshu":
            if XHS_REDIRECT_RE.search(stripped):
                errors.append("xiaohongshu_offplatform_redirect_cue_banned")
            if XHS_ADLAW_RE.search(stripped):
                errors.append("xiaohongshu_ad_law_superlative_banned")
            if len(stripped) > 300:
                errors.append("xiaohongshu_reply_too_long_gt_300")
            elif len(stripped) > 200:
                warnings.append("xiaohongshu_reply_verbose_gt_200")
        if ch == "tiktok":
            if surf == "comments":
                if len(stripped) > 150:
                    errors.append(f"tiktok_comment_reply_exceeds_150_char_studio_limit:{len(stripped)}")
            else:
                if len(stripped) > 300:
                    errors.append("tiktok_reply_too_long_gt_300")
                elif len(stripped) > 220:
                    warnings.append("tiktok_reply_verbose_gt_220")
        if ch == "instagram":
            if len(stripped) > 450:
                errors.append("instagram_reply_too_long_gt_450")
            elif len(stripped) > 300:
                warnings.append("instagram_reply_verbose_gt_300")
    elif ch == "x":
        allow_x_url = link_requested or high_intent
        if weighted_len > 280 and surf != "dm":
            errors.append(f"x_weighted_length_exceeds_280:{weighted_len}")
        if urls and not allow_x_url:
            errors.append("x_unsolicited_url_blocked_set_link_requested_only_when_asked")
        if (has_www or bare_domains or explicit_domain_hit) and not urls and not allow_x_url:
            errors.append("x_unsolicited_bare_domain_blocked")
        if urls and domain:
            clean_dom = domain.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
            for u in urls:
                if clean_dom and clean_dom in u.lower() and "utm_source=x" not in u.lower():
                    warnings.append("x_own_domain_url_missing_utm_source_x")
    elif ch == "threads":
        is_private = surf in ("dm", "requests")
        allow_threads_url = link_requested or high_intent
        prose_no_urls = URL_RE.sub(" ", stripped)
        if not is_private and weighted_len > 500:
            errors.append(f"threads_length_exceeds_500:{weighted_len}")
        elif is_private and len(stripped) > 1000:
            errors.append("threads_dm_too_long_gt_1000")
        if urls and not allow_threads_url:
            errors.append("threads_unsolicited_url_blocked_set_link_requested_only_when_asked")
        if (has_www or bare_domains or explicit_domain_hit) and not urls and not allow_threads_url:
            errors.append("threads_unsolicited_bare_domain_blocked")
        if THREADS_BAIT_RE.search(stripped):
            errors.append("threads_spam_bait_banned")
        if not is_private:
            if THREADS_DOUBLE_HASH_RE.search(prose_no_urls):
                errors.append("threads_double_hash_not_allowed")
            if len(THREADS_HASHTAG_RE.findall(prose_no_urls)) > 1:
                errors.append("threads_multiple_hashtags_not_supported")
        if urls and domain:
            clean_dom = domain.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
            for u in urls:
                parsed_u = urlparse(u)
                u_host = (parsed_u.hostname or "").lower().removeprefix("www.")
                if clean_dom and (u_host == clean_dom or u_host.endswith("." + clean_dom)):
                    utm_vals = [v.lower() for v in parse_qs(parsed_u.query).get("utm_source", [])]
                    if "threads" not in utm_vals:
                        warnings.append("threads_own_domain_url_missing_utm_source_threads")
    elif ch == "youtube":
        if len(stripped) > 800:
            errors.append("youtube_reply_too_long_gt_800")
        elif len(stripped) > 450:
            warnings.append("youtube_reply_verbose_gt_450")
        if urls and not (link_requested or high_intent):
            warnings.append("youtube_url_in_comment_unrequested_consider_description_pointer")
        if urls and domain:
            clean_dom = domain.strip().lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
            for u in urls:
                if clean_dom and clean_dom in u.lower() and "utm_source=youtube" not in u.lower():
                    warnings.append("youtube_own_domain_url_missing_utm_source_youtube")
    elif ch == "pinterest":
        if len(stripped) > 500:
            errors.append("pinterest_reply_too_long_gt_500")

    # Brand stuffing check (ignore brand strings embedded inside URLs)
    brand_mentions = 0
    if brand_name and brand_name.strip():
        prose_without_urls = URL_RE.sub(" ", stripped)
        brand_mentions = len(re.findall(re.escape(brand_name.strip()), prose_without_urls, re.I))
        if brand_mentions > 2:
            errors.append(f"brand_name_stuffed:{brand_mentions}")
        elif brand_mentions > 1:
            warnings.append(f"brand_name_repeated:{brand_mentions}")

    # High-intent conversion exit reminder (warn if a specific_request/product_question/bug reply drops brand/URL/profile cue)
    has_profile_pointer = bool(PROFILE_POINTER_RE.search(stripped))
    if high_intent and not urls and brand_mentions == 0 and not has_profile_pointer:
        warnings.append("high_intent_reply_missing_website_or_profile_cue")

    # Anti-copy-paste similarity check against recent sent replies on same channel
    reply_hash, shingles = compute_reply_fingerprint(stripped)
    max_similarity = 0.0
    if conn is not None:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=14)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        recent_rows = conn.execute(
            """
            SELECT item_key, reply_hash, reply_shingles FROM items
            WHERE channel = ? AND status IN ('send-pending', 'replied')
              AND reply_hash IS NOT NULL AND COALESCE(sent_at, updated_at) >= ?
            ORDER BY COALESCE(sent_at, updated_at) DESC LIMIT 30
            """,
            (ch, cutoff),
        ).fetchall()
        cur_set = set(shingles)
        for r in recent_rows:
            if r["reply_hash"] == reply_hash:
                max_similarity = 1.0
                errors.append(f"copy_paste_duplicate_exact:{r['item_key']}")
                break
            if r["reply_shingles"] and len(stripped) >= 20:
                try:
                    prev_set = set(json.loads(r["reply_shingles"]))
                except json.JSONDecodeError:
                    prev_set = set()
                sim = jaccard_similarity(cur_set, prev_set)
                if sim > max_similarity:
                    max_similarity = sim
                if sim >= 0.85:
                    errors.append(f"copy_paste_near_duplicate:{r['item_key']} ({sim:.2f})")
                    break

    return {
        "ok": len(errors) == 0,
        "channel": ch,
        "surface": surf,
        "errors": errors,
        "warnings": warnings,
        "stats": {
            "chars": len(stripped),
            "weighted_chars": weighted_len,
            "urls": len(urls),
            "brand_mentions": brand_mentions,
            "emojis": len(emojis),
            "max_recent_similarity": round(max_similarity, 3),
            "reply_hash": reply_hash,
        },
        "_shingles": shingles,
    }


def cmd_init(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    directory.parent.mkdir(mode=0o700, exist_ok=True)
    directory.mkdir(mode=0o700, exist_ok=True)
    now = utc_now()
    locks = str(Path(args.channel_locks).resolve()) if args.channel_locks else None
    with closing(connect_db(directory, require_exists=False)) as conn, conn:
        conn.executescript(SCHEMA)
        existing = conn.execute("SELECT id, channel_locks_path FROM meta WHERE id = 1").fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO meta (id, channel_locks_path, created_at, updated_at) VALUES (1, ?, ?, ?)",
                (locks, now, now),
            )
        elif locks is not None:
            conn.execute("UPDATE meta SET channel_locks_path = ?, updated_at = ? WHERE id = 1", (locks, now))
        ensure_default_policies(conn, now)
        meta = dict(conn.execute("SELECT * FROM meta WHERE id = 1").fetchone())
    return {"initialized": True, "directory": str(directory), "meta": meta}


def cmd_project_add(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    slug = validate_slug(args.slug, "slug")
    name = nonempty(args.name, "name")
    proj_ws = Path(nonempty(args.project_workspace, "project_workspace"))
    if not proj_ws.is_absolute() or not proj_ws.is_dir():
        raise ValueError("--project-workspace must be an existing absolute directory")
    promo_profile = validate_slug(args.promo_profile or slug, "promo_profile")
    domain = args.domain.strip().lower() if args.domain else None
    marketing_doc = args.marketing_doc.strip() if args.marketing_doc else ".agents/product-marketing.md"
    keywords = ",".join(k.strip().lower() for k in (args.keywords or "").split(",") if k.strip())
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        conn.execute(
            """
            INSERT INTO projects (slug, name, workspace, promo_profile, domain, marketing_doc, keywords, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                name = excluded.name,
                workspace = excluded.workspace,
                promo_profile = excluded.promo_profile,
                domain = excluded.domain,
                marketing_doc = excluded.marketing_doc,
                keywords = excluded.keywords,
                updated_at = excluded.updated_at
            """,
            (slug, name, str(proj_ws.resolve()), promo_profile, domain, marketing_doc, keywords, now),
        )
        row = dict(conn.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone())
    return {"project": row}


def cmd_project_list(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    with closing(connect_db(directory)) as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()]
    return {"projects": rows}


def cmd_channel_policy(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        ensure_default_policies(conn, now)
        if args.policy_action == "list":
            locks_path = resolve_locks_path(conn, args.channel_locks)
            shared = load_shared_locks(locks_path)
            projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
            plocks = inspect_project_channel_locks(projects)
            return {
                "channel_locks_path": locks_path,
                "channels": [evaluate_channel_state(conn, ch, shared, projects, plocks) for ch in VALID_CHANNELS],
            }
        ch = validate_channel(args.channel)
        cur = conn.execute("SELECT * FROM channel_policies WHERE channel = ?", (ch,)).fetchone()
        mode = args.mode or cur["mode"]
        if mode not in VALID_MODES:
            raise ValueError(f"invalid mode '{mode}'")
        tier = args.account_tier or cur["account_tier"]
        if tier not in VALID_TIERS:
            raise ValueError(f"invalid account_tier '{tier}'")
        allow_cold = cur["allow_cold_auto"]
        if args.allow_cold_auto is not None:
            allow_cold = 1 if args.allow_cold_auto else 0
        max_per_run = args.max_per_run if args.max_per_run is not None else cur["max_per_run"]
        if max_per_run < 0 or max_per_run > 25:
            raise ValueError("--max-per-run must be between 0 and 25")
        min_gap_sec = args.min_gap_sec if args.min_gap_sec is not None else cur["min_gap_sec"]
        if min_gap_sec < 0 or min_gap_sec > 3600:
            raise ValueError("--min-gap-sec must be between 0 and 3600")
        bio_link_active = cur["bio_link_active"] if args.bio_link_active is None else (1 if args.bio_link_active else 0)
        scan_comments = cur["scan_comments"] if args.scan_comments is None else (1 if args.scan_comments else 0)
        scan_dm = cur["scan_dm"] if args.scan_dm is None else (1 if args.scan_dm else 0)
        conn.execute(
            """
            UPDATE channel_policies SET
                mode = ?, account_tier = ?, allow_cold_auto = ?, max_per_run = ?,
                min_gap_sec = ?, bio_link_active = ?, scan_comments = ?, scan_dm = ?, updated_at = ?
            WHERE channel = ?
            """,
            (mode, tier, allow_cold, max_per_run, min_gap_sec, bio_link_active, scan_comments, scan_dm, now, ch),
        )
        locks_path = resolve_locks_path(conn, args.channel_locks)
        shared = load_shared_locks(locks_path)
        projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
        return {"channel": evaluate_channel_state(conn, ch, shared, projects)}


def cmd_pause(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    ch = validate_channel(args.channel)
    reason = nonempty(args.reason, "reason")
    now_dt = datetime.now(timezone.utc)
    now = now_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    until = None
    if args.days is not None:
        if args.days < 1 or args.days > 90:
            raise ValueError("--days must be between 1 and 90")
        until = (now_dt + timedelta(days=args.days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    with closing(connect_db(directory)) as conn, conn:
        ensure_default_policies(conn, now)
        conn.execute(
            "UPDATE channel_policies SET paused_reason = ?, paused_until = ?, paused_at = ?, updated_at = ? WHERE channel = ?",
            (reason, until, now, now, ch),
        )
        locks_path = resolve_locks_path(conn, args.channel_locks)
        shared = load_shared_locks(locks_path)
        projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
        return {"paused": True, "channel": evaluate_channel_state(conn, ch, shared, projects)}


def cmd_resume(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    ch = validate_channel(args.channel)
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        ensure_default_policies(conn, now)
        conn.execute(
            "UPDATE channel_policies SET paused_reason = NULL, paused_until = NULL, paused_at = NULL, updated_at = ? WHERE channel = ?",
            (now, ch),
        )
        locks_path = resolve_locks_path(conn, args.channel_locks)
        shared = load_shared_locks(locks_path)
        projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
        return {"resumed": True, "channel": evaluate_channel_state(conn, ch, shared, projects)}


def cmd_status(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    days = args.days if args.days is not None else 7
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    with closing(connect_db(directory)) as conn:
        existing_chs = {r[0] for r in conn.execute("SELECT channel FROM channel_policies").fetchall()}
        if any(ch not in existing_chs for ch in DEFAULT_CHANNEL_POLICIES):
            with conn:
                ensure_default_policies(conn, utc_now())
        locks_path = resolve_locks_path(conn, args.channel_locks)
        shared = load_shared_locks(locks_path)
        projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
        plocks = inspect_project_channel_locks(projects)
        channels = [evaluate_channel_state(conn, ch, shared, projects, plocks) for ch in VALID_CHANNELS]
        send_pending = [
            dict(r)
            for r in conn.execute(
                "SELECT item_key, channel, surface, project_slug, post_url, item_url, author_handle, sent_at "
                "FROM items WHERE status = 'send-pending' ORDER BY updated_at ASC"
            ).fetchall()
        ]
        needs_user = [
            dict(r)
            for r in conn.execute(
                "SELECT item_key, channel, surface, project_slug, category, author_handle, summary, item_url, updated_at "
                "FROM items WHERE status = 'needs-user' ORDER BY updated_at DESC LIMIT 20"
            ).fetchall()
        ]
        recent_counts = [
            dict(r)
            for r in conn.execute(
                "SELECT channel, status, COUNT(*) AS count FROM items WHERE updated_at >= ? GROUP BY channel, status ORDER BY channel, status",
                (cutoff,),
            ).fetchall()
        ]
        checkpoints = [
            dict(r) for r in conn.execute("SELECT * FROM checkpoints ORDER BY channel, surface, account_key").fetchall()
        ]
    return {
        "directory": str(directory),
        "channel_locks_path": locks_path,
        "projects": [dict(p) for p in projects],
        "channels": channels,
        "send_pending_to_reconcile": send_pending,
        "needs_user_open": needs_user,
        "recent_counts": recent_counts,
        "checkpoints": checkpoints,
    }


def route_to_project(
    conn: sqlite3.Connection,
    channel: str,
    post_url: str | None = None,
    post_id: str | None = None,
    channel_id: str | None = None,
    text: str | None = None,
) -> dict[str, Any]:
    ch = validate_channel(channel)
    projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
    if not projects:
        return {"project": None, "status": "unknown", "confidence": "none", "reason": "no_registered_projects"}

    norm_post_url = normalize_url(post_url)
    extracted_id = extract_post_id(ch, post_url, post_id)

    def build_match(proj: sqlite3.Row, confidence: str, reason: str, matched_url: str | None = None) -> dict[str, Any]:
        doc_path = str((Path(proj["workspace"]) / (proj["marketing_doc"] or ".agents/product-marketing.md")).resolve())
        return {
            "project": proj["slug"],
            "brand_name": proj["name"],
            "domain": proj["domain"],
            "workspace": proj["workspace"],
            "marketing_doc": doc_path,
            "status": "matched",
            "confidence": confidence,
            "reason": reason,
            "matched_url": matched_url,
        }

    # Tier 1: Exact dispatch match in each project's promo-studio state.sqlite
    if norm_post_url or extracted_id:
        dispatch_hits: list[tuple[sqlite3.Row, str]] = []
        for proj in projects:
            db = Path(proj["workspace"]) / ".promo-studio" / proj["promo_profile"] / "state.sqlite"
            if not db.is_file():
                continue
            try:
                with closing(sqlite3.connect(f"file:{db}?mode=ro", uri=True)) as pconn:
                    pconn.row_factory = sqlite3.Row
                    rows = pconn.execute(
                        "SELECT post_url, post_id, canonical_url FROM dispatches WHERE channel = ? AND status IN ('published', 'verified-public')",
                        (ch,),
                    ).fetchall()
                    for r in rows:
                        r_url = normalize_url(r["post_url"])
                        r_id = extract_post_id(ch, r["post_url"], r["post_id"])
                        if (norm_post_url and r_url and norm_post_url == r_url) or (
                            extracted_id and r_id and extracted_id == r_id
                        ):
                            dispatch_hits.append((proj, r["post_url"] or r["canonical_url"] or ""))
                            break
            except sqlite3.Error:
                continue
        if len(dispatch_hits) == 1:
            return build_match(dispatch_hits[0][0], "high", "dispatch_exact_match", dispatch_hits[0][1])

    # Tier 2: Unique channel_id / handle binding in accounts.json (e.g., YouTube Brand sub-channels)
    if channel_id and channel_id.strip():
        cid = channel_id.strip().lower().lstrip("@")
        acct_hits: list[sqlite3.Row] = []
        for proj in projects:
            acct_file = Path(proj["workspace"]) / ".promo-studio" / proj["promo_profile"] / "accounts.json"
            if not acct_file.is_file():
                continue
            try:
                data = json.loads(acct_file.read_text(encoding="utf-8"))
                ch_cfg = (data.get("channels") or {}).get(ch) or {}
                candidates = {
                    str(ch_cfg.get(k) or "").strip().lower().lstrip("@")
                    for k in ("target_id", "target_handle", "target_name")
                    if ch_cfg.get(k)
                }
                if cid in candidates:
                    acct_hits.append(proj)
            except (OSError, json.JSONDecodeError):
                continue
        if len(acct_hits) == 1:
            return build_match(acct_hits[0], "high", "unique_account_binding")

    # Tier 3: Brand / domain / keyword matching on provided text snippet
    if text and text.strip():
        hay = text.lower()
        scored: list[tuple[int, sqlite3.Row, list[str]]] = []
        for proj in projects:
            tokens: list[str] = []
            if proj["name"]:
                tokens.append(proj["name"].lower())
            if proj["domain"]:
                dom = proj["domain"].lower().removeprefix("https://").removeprefix("http://").removeprefix("www.").rstrip("/")
                if dom:
                    tokens.append(dom)
            for kw in (proj["keywords"] or "").split(","):
                k = kw.strip().lower()
                if k:
                    tokens.append(k)
            hits = sorted({t for t in tokens if len(t) >= 2 and t in hay})
            if hits:
                scored.append((len(hits), proj, hits))
        if len(scored) == 1:
            return build_match(scored[0][1], "medium", f"keyword_match:{','.join(scored[0][2])}")
        if len(scored) > 1:
            scored.sort(key=lambda x: x[0], reverse=True)
            if scored[0][0] >= scored[1][0] + 2:
                return build_match(scored[0][1], "medium", f"dominant_keyword_match:{','.join(scored[0][2])}")
            return {
                "project": None,
                "status": "unknown",
                "confidence": "ambiguous",
                "reason": "multiple_projects_matched_escalate",
                "candidates": [s[1]["slug"] for s in scored],
            }

    # If only 1 project is registered at all, match with low confidence on non-shared single-project setup
    if len(projects) == 1:
        return build_match(projects[0], "medium", "single_registered_project")

    return {"project": None, "status": "unknown", "confidence": "none", "reason": "unmatched_shared_account_escalate"}


def cmd_route(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    with closing(connect_db(directory)) as conn:
        return route_to_project(
            conn,
            channel=args.channel,
            post_url=args.post_url,
            post_id=args.post_id,
            channel_id=args.channel_id,
            text=args.text,
        )


def cmd_observe(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    ch = validate_channel(args.channel)
    surf = validate_surface(args.surface)
    account_key = nonempty(args.account_key, "account_key") if args.account_key else "default"

    raw_input = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    payload = json.loads(raw_input) if raw_input.strip() else {}
    if not isinstance(payload, dict):
        raise ValueError("observe payload must be a JSON object")

    items_in = payload.get("items") or []
    if not isinstance(items_in, list):
        raise ValueError("observe payload 'items' must be a list")

    checkpoint = payload.get("checkpoint")
    scan_status = str(payload.get("scan_status") or "ok")
    scan_note = payload.get("scan_note")
    now = utc_now()

    new_items: list[dict[str, Any]] = []
    existing_items: list[dict[str, Any]] = []

    with closing(connect_db(directory)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        for entry in items_in:
            if not isinstance(entry, dict):
                raise ValueError("each observed item must be an object")
            raw_id = nonempty(entry.get("id") or entry.get("item_key"), "item.id")
            item_key = raw_id if raw_id.startswith(f"{ch}:{surf}:") else f"{ch}:{surf}:{raw_id}"
            post_url = entry.get("post_url")
            post_id = extract_post_id(ch, post_url, entry.get("post_id"))
            item_url = entry.get("item_url")
            author_handle = entry.get("author_handle")
            project_slug = entry.get("project_slug")
            if not project_slug:
                routed = route_to_project(
                    conn,
                    channel=ch,
                    post_url=post_url,
                    post_id=post_id,
                    channel_id=entry.get("channel_id") or (account_key if account_key != "default" else None),
                    text=entry.get("route_hint_text"),
                )
                project_slug = routed.get("project")

            existing = conn.execute("SELECT * FROM items WHERE item_key = ?", (item_key,)).fetchone()
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO items (
                        item_key, channel, surface, account_key, post_url, post_id, item_url,
                        author_handle, project_slug, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)
                    """,
                    (
                        item_key,
                        ch,
                        surf,
                        account_key,
                        post_url,
                        post_id,
                        item_url,
                        author_handle,
                        project_slug,
                        now,
                        now,
                    ),
                )
                new_items.append(dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (item_key,)).fetchone()))
            else:
                conn.execute(
                    """
                    UPDATE items SET
                        post_url = COALESCE(post_url, ?),
                        post_id = COALESCE(post_id, ?),
                        item_url = COALESCE(item_url, ?),
                        author_handle = COALESCE(author_handle, ?),
                        project_slug = COALESCE(project_slug, ?)
                    WHERE item_key = ?
                    """,
                    (post_url, post_id, item_url, author_handle, project_slug, item_key),
                )
                existing_items.append(
                    {
                        "item_key": item_key,
                        "status": existing["status"],
                        "project_slug": existing["project_slug"] or project_slug,
                    }
                )

        if checkpoint is not None or scan_status != "ok":
            conn.execute(
                """
                INSERT INTO checkpoints (channel, surface, account_key, marker, last_scan_status, last_scan_note, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(channel, surface, account_key) DO UPDATE SET
                    marker = COALESCE(excluded.marker, checkpoints.marker),
                    last_scan_status = excluded.last_scan_status,
                    last_scan_note = excluded.last_scan_note,
                    updated_at = excluded.updated_at
                """,
                (ch, surf, account_key, checkpoint, scan_status, scan_note, now),
            )

    return {
        "channel": ch,
        "surface": surf,
        "account_key": account_key,
        "new_count": len(new_items),
        "existing_count": len(existing_items),
        "new_items": new_items,
        "existing_items": existing_items,
        "scan_status": scan_status,
    }


def cmd_triage(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    key = nonempty(args.item_key, "item_key")
    status = nonempty(args.status, "status")
    if status not in ("drafted", "needs-user", "ignored", "already-replied"):
        raise ValueError("triage --status must be one of drafted, needs-user, ignored, already-replied")
    category = args.category
    if category is not None and category not in VALID_CATEGORIES:
        raise ValueError(f"invalid category '{category}'; expected one of {', '.join(VALID_CATEGORIES)}")
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone()
        if cur is None:
            raise ValueError(f"unknown item_key '{key}'; observe item before triage")
        if cur["status"] in ("send-pending", "replied"):
            raise ValueError(f"cannot triage item '{key}' while in status '{cur['status']}'")
        conn.execute(
            """
            UPDATE items SET
                status = ?,
                category = COALESCE(?, category),
                project_slug = COALESCE(?, project_slug),
                summary = COALESCE(?, summary),
                feedback_note = COALESCE(?, feedback_note),
                evidence = COALESCE(?, evidence),
                updated_at = ?
            WHERE item_key = ?
            """,
            (status, category, args.project, args.summary, args.feedback_note, args.evidence, now, key),
        )
        row = dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone())
    return {"item": row}


def cmd_check_reply(args: argparse.Namespace) -> dict[str, Any]:
    conn = None
    try:
        if args.workspace:
            directory = runtime_dir(args.workspace, args.profile)
            if (directory / "state.sqlite").is_file():
                conn = connect_db(directory)
        bio_active = bool(args.bio_link_active)
        if not bio_active and conn is not None:
            row = conn.execute(
                "SELECT bio_link_active FROM channel_policies WHERE channel = ?",
                (validate_channel(args.channel),),
            ).fetchone()
            if row and row["bio_link_active"]:
                bio_active = True
        res = run_check_reply(
            channel=args.channel,
            surface=args.surface,
            text=args.text,
            brand_name=args.brand_name,
            domain=args.domain,
            category=args.category,
            link_requested=bool(args.link_requested),
            bio_link_active=bio_active,
            conn=conn,
        )
    finally:
        if conn is not None:
            conn.close()
    res.pop("_shingles", None)
    return res


def cmd_reserve_send(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    key = nonempty(args.item_key, "item_key")
    ch = validate_channel(args.channel)
    surf = validate_surface(args.surface)
    reply_text = nonempty(args.reply_text, "reply_text")
    now_dt = datetime.now(timezone.utc)
    now = now_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")

    with closing(connect_db(directory)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        ensure_default_policies(conn, now)
        cur = conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone()
        if cur is None:
            raise ValueError(f"unknown item_key '{key}'; observe item first")
        if cur["channel"] != ch or cur["surface"] != surf:
            raise ValueError(f"item '{key}' belongs to {cur['channel']}:{cur['surface']}, not {ch}:{surf}")
        if cur["status"] in ("send-pending", "replied", "already-replied"):
            raise ValueError(f"item '{key}' already in terminal/pending status '{cur['status']}'")
        if cur["category"] == "high_risk_escalate" and not args.manual_approved:
            raise ValueError(f"item '{key}' is categorized high_risk_escalate; requires explicit --manual-approved")

        locks_path = resolve_locks_path(conn, args.channel_locks)
        shared = load_shared_locks(locks_path)
        projects = conn.execute("SELECT * FROM projects ORDER BY slug").fetchall()
        ch_state = evaluate_channel_state(conn, ch, shared, projects)

        if ch_state["blocked"]:
            raise ValueError(f"channel '{ch}' is blocked: {', '.join(ch_state['block_reasons'])}")
        if ch_state["effective_mode"] != "auto-reply" and not args.manual_approved:
            raise ValueError(
                f"channel '{ch}' effective_mode is '{ch_state['effective_mode']}' (reasons: {ch_state['block_reasons']}); "
                "cannot auto-send without --manual-approved"
            )
        if ch_state["remaining_budget"] <= 0:
            raise ValueError(
                f"channel '{ch}' reached send cap ({ch_state['sent_last_20h']}/{ch_state['max_per_run']} in last 20h)"
            )

        # Enforce min_gap_sec against most recent send on this channel
        last_sent_row = conn.execute(
            "SELECT sent_at FROM items WHERE channel = ? AND status IN ('send-pending', 'replied') AND sent_at IS NOT NULL ORDER BY sent_at DESC LIMIT 1",
            (ch,),
        ).fetchone()
        if last_sent_row and last_sent_row["sent_at"] and ch_state["min_gap_sec"] > 0:
            prev_dt = parse_iso(last_sent_row["sent_at"])
            if prev_dt is not None:
                elapsed = (now_dt - prev_dt).total_seconds()
                if elapsed < ch_state["min_gap_sec"]:
                    wait_more = int(ch_state["min_gap_sec"] - elapsed) + 1
                    raise ValueError(
                        f"channel '{ch}' pacing gate: only {int(elapsed)}s since last send (min_gap_sec={ch_state['min_gap_sec']}); wait {wait_more}s"
                    )

        # Look up brand/domain from routed project if not supplied explicitly
        proj_slug = args.project or cur["project_slug"]
        brand_name = args.brand_name
        domain = args.domain
        if proj_slug and (not brand_name or not domain):
            prow = conn.execute("SELECT name, domain FROM projects WHERE slug = ?", (proj_slug,)).fetchone()
            if prow:
                brand_name = brand_name or prow["name"]
                domain = domain or prow["domain"]

        lint = run_check_reply(
            channel=ch,
            surface=surf,
            text=reply_text,
            brand_name=brand_name,
            domain=domain,
            category=args.category or cur["category"],
            link_requested=bool(args.link_requested),
            bio_link_active=bool(args.bio_link_active or ch_state["bio_link_active"]),
            conn=conn,
        )
        if not lint["ok"]:
            raise ValueError(f"check-reply failed: {', '.join(lint['errors'])}")

        conn.execute(
            """
            UPDATE items SET
                status = 'send-pending',
                project_slug = COALESCE(?, project_slug),
                category = COALESCE(?, category),
                summary = COALESCE(?, summary),
                feedback_note = COALESCE(?, feedback_note),
                reply_hash = ?,
                reply_shingles = ?,
                sent_at = ?,
                updated_at = ?
            WHERE item_key = ?
            """,
            (
                proj_slug,
                args.category,
                args.summary,
                args.feedback_note,
                lint["stats"]["reply_hash"],
                json.dumps(lint["_shingles"]),
                now,
                now,
                key,
            ),
        )
        row = dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone())
    lint.pop("_shingles", None)
    return {"reserved": True, "item": row, "lint": lint}


def cmd_mark_sent(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    key = nonempty(args.item_key, "item_key")
    evidence = nonempty(args.evidence, "evidence")
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone()
        if cur is None:
            raise ValueError(f"unknown item_key '{key}'")
        if cur["status"] != "send-pending":
            raise ValueError(f"mark-sent requires item '{key}' to be in 'send-pending' (currently '{cur['status']}')")
        conn.execute(
            "UPDATE items SET status = 'replied', reply_url = COALESCE(?, reply_url), evidence = ?, updated_at = ? WHERE item_key = ?",
            (args.reply_url, evidence, now, key),
        )
        row = dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone())
    return {"marked_sent": True, "item": row}


def cmd_resolve_pending(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    key = nonempty(args.item_key, "item_key")
    evidence = nonempty(args.evidence, "evidence")
    if args.status not in ("drafted", "needs-user", "ignored", "failed"):
        raise ValueError("resolve-pending --status must be drafted, needs-user, ignored, or failed")
    now = utc_now()
    with closing(connect_db(directory)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone()
        if cur is None:
            raise ValueError(f"unknown item_key '{key}'")
        if cur["status"] != "send-pending":
            raise ValueError(f"resolve-pending requires 'send-pending' (currently '{cur['status']}')")
        conn.execute(
            "UPDATE items SET status = ?, evidence = ?, sent_at = NULL, updated_at = ? WHERE item_key = ?",
            (args.status, evidence, now, key),
        )
        row = dict(conn.execute("SELECT * FROM items WHERE item_key = ?", (key,)).fetchone())
    return {"resolved": True, "item": row}


def cmd_list(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    clauses: list[str] = []
    params: list[Any] = []
    if args.channel:
        clauses.append("channel = ?")
        params.append(validate_channel(args.channel))
    if args.status:
        if args.status not in VALID_STATUSES:
            raise ValueError(f"invalid status '{args.status}'")
        clauses.append("status = ?")
        params.append(args.status)
    if args.project:
        clauses.append("project_slug = ?")
        params.append(validate_slug(args.project, "project"))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    limit = max(1, min(int(args.limit), 200))
    params.append(limit)
    with closing(connect_db(directory)) as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT item_key, channel, surface, project_slug, category, status, author_handle, post_url, item_url, summary, feedback_note, reply_url, sent_at, updated_at "
                f"FROM items {where} ORDER BY updated_at DESC LIMIT ?",
                params,
            ).fetchall()
        ]
    return {"count": len(rows), "items": rows}


def cmd_feedback_report(args: argparse.Namespace) -> dict[str, Any]:
    directory = runtime_dir(args.workspace, args.profile)
    days = args.days if args.days is not None else 30
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    with closing(connect_db(directory)) as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT item_key, channel, project_slug, category, author_handle, post_url, item_url, feedback_note, updated_at
                FROM items
                WHERE feedback_note IS NOT NULL AND TRIM(feedback_note) != '' AND updated_at >= ?
                ORDER BY updated_at DESC
                """,
                (cutoff,),
            ).fetchall()
        ]
    return {"days": days, "count": len(rows), "feedback": rows}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="promo-inbox SQLite ledger, router, and reply compliance linter")
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(sp: argparse.ArgumentParser, required_ws: bool = True) -> None:
        sp.add_argument("--workspace", required=required_ws, help="Absolute path to local ops/project workspace")
        sp.add_argument("--profile", default="default", help="Profile slug (default: default)")

    sp_init = sub.add_parser("init", help="Initialize local .promo-inbox/<profile>/state.sqlite")
    add_common(sp_init)
    sp_init.add_argument("--channel-locks", help="Optional path to shared .promo-channels.json")

    sp_pa = sub.add_parser("project-add", help="Register or update a project for multi-project routing")
    add_common(sp_pa)
    sp_pa.add_argument("--slug", required=True)
    sp_pa.add_argument("--name", required=True, help="Plain BrandName")
    sp_pa.add_argument("--project-workspace", required=True, help="Absolute path to the project repository")
    sp_pa.add_argument("--promo-profile", help="promo-studio profile slug (defaults to --slug)")
    sp_pa.add_argument("--domain", help="Canonical brand domain (e.g. example.test)")
    sp_pa.add_argument("--marketing-doc", default=".agents/product-marketing.md")
    sp_pa.add_argument("--keywords", help="Comma-separated routing keywords")

    sp_pl = sub.add_parser("project-list", help="List registered projects")
    add_common(sp_pl)

    sp_cp = sub.add_parser("channel-policy", help="Inspect or configure per-channel inbox policy")
    cp_sub = sp_cp.add_subparsers(dest="policy_action", required=True)
    sp_cp_list = cp_sub.add_parser("list", help="List effective policies for all channels")
    add_common(sp_cp_list)
    sp_cp_list.add_argument("--channel-locks")

    sp_cp_set = cp_sub.add_parser("set", help="Update one channel policy")
    sp_cp_set.add_argument("channel")
    add_common(sp_cp_set)
    sp_cp_set.add_argument("--channel-locks")
    sp_cp_set.add_argument("--mode", choices=VALID_MODES)
    sp_cp_set.add_argument("--account-tier", choices=VALID_TIERS)
    sp_cp_set.add_argument("--allow-cold-auto", type=lambda x: x.lower() in ("1", "true", "yes"))
    sp_cp_set.add_argument("--max-per-run", type=int)
    sp_cp_set.add_argument("--min-gap-sec", type=int)
    sp_cp_set.add_argument("--bio-link-active", type=lambda x: x.lower() in ("1", "true", "yes"))
    sp_cp_set.add_argument("--scan-comments", type=lambda x: x.lower() in ("1", "true", "yes"))
    sp_cp_set.add_argument("--scan-dm", type=lambda x: x.lower() in ("1", "true", "yes"))

    sp_pause = sub.add_parser("pause", help="Trip anti-ban circuit breaker for a channel")
    sp_pause.add_argument("channel")
    add_common(sp_pause)
    sp_pause.add_argument("--channel-locks")
    sp_pause.add_argument("--days", type=int, default=7)
    sp_pause.add_argument("--reason", required=True)

    sp_resume = sub.add_parser("resume", help="Clear circuit breaker for a channel")
    sp_resume.add_argument("channel")
    add_common(sp_resume)
    sp_resume.add_argument("--channel-locks")

    sp_status = sub.add_parser("status", help="Show locks, policies, budgets, pending sends, and open escalations")
    add_common(sp_status)
    sp_status.add_argument("--channel-locks")
    sp_status.add_argument("--days", type=int, default=7)

    sp_route = sub.add_parser("route", help="Route an incoming post/comment/DM to the exact registered project")
    add_common(sp_route)
    sp_route.add_argument("--channel", required=True)
    sp_route.add_argument("--post-url")
    sp_route.add_argument("--post-id")
    sp_route.add_argument("--channel-id")
    sp_route.add_argument("--text")

    sp_obs = sub.add_parser("observe", help="Persist observed items and scan checkpoint (JSON via --file or stdin)")
    add_common(sp_obs)
    sp_obs.add_argument("--channel", required=True)
    sp_obs.add_argument("--surface", required=True)
    sp_obs.add_argument("--account-key", default="default")
    sp_obs.add_argument("--file")

    sp_tri = sub.add_parser("triage", help="Record triage category/status for an observed item")
    sp_tri.add_argument("item_key")
    add_common(sp_tri)
    sp_tri.add_argument("--status", required=True)
    sp_tri.add_argument("--category")
    sp_tri.add_argument("--project")
    sp_tri.add_argument("--summary")
    sp_tri.add_argument("--feedback-note")
    sp_tri.add_argument("--evidence")

    sp_chk = sub.add_parser("check-reply", help="Mechanically lint a candidate reply for platform and voice compliance")
    add_common(sp_chk, required_ws=False)
    sp_chk.add_argument("--channel", required=True)
    sp_chk.add_argument("--surface", default="comments")
    sp_chk.add_argument("--text", required=True)
    sp_chk.add_argument("--brand-name")
    sp_chk.add_argument("--domain")
    sp_chk.add_argument("--category", choices=VALID_CATEGORIES)
    sp_chk.add_argument("--link-requested", action="store_true")
    sp_chk.add_argument("--bio-link-active", action="store_true")

    sp_res = sub.add_parser("reserve-send", help="Atomically lint, check gates, and reserve send-pending before browser submit")
    sp_res.add_argument("item_key")
    add_common(sp_res)
    sp_res.add_argument("--channel", required=True)
    sp_res.add_argument("--surface", required=True)
    sp_res.add_argument("--reply-text", required=True)
    sp_res.add_argument("--channel-locks")
    sp_res.add_argument("--project")
    sp_res.add_argument("--category")
    sp_res.add_argument("--summary")
    sp_res.add_argument("--feedback-note")
    sp_res.add_argument("--brand-name")
    sp_res.add_argument("--domain")
    sp_res.add_argument("--link-requested", action="store_true")
    sp_res.add_argument("--bio-link-active", action="store_true")
    sp_res.add_argument("--manual-approved", action="store_true")

    sp_sent = sub.add_parser("mark-sent", help="Mark a send-pending item as verified replied")
    sp_sent.add_argument("item_key")
    add_common(sp_sent)
    sp_sent.add_argument("--evidence", required=True)
    sp_sent.add_argument("--reply-url")

    sp_rp = sub.add_parser("resolve-pending", help="Reconcile a confirmed-unsent send-pending item")
    sp_rp.add_argument("item_key")
    add_common(sp_rp)
    sp_rp.add_argument("--status", required=True)
    sp_rp.add_argument("--evidence", required=True)

    sp_list = sub.add_parser("list", help="List tracked inbox items")
    add_common(sp_list)
    sp_list.add_argument("--channel")
    sp_list.add_argument("--status")
    sp_list.add_argument("--project")
    sp_list.add_argument("--limit", type=int, default=50)

    sp_fb = sub.add_parser("feedback-report", help="List logged user feature requests, bugs, and video-reply ideas")
    add_common(sp_fb)
    sp_fb.add_argument("--days", type=int, default=30)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    dispatch = {
        "init": cmd_init,
        "project-add": cmd_project_add,
        "project-list": cmd_project_list,
        "channel-policy": cmd_channel_policy,
        "pause": cmd_pause,
        "resume": cmd_resume,
        "status": cmd_status,
        "route": cmd_route,
        "observe": cmd_observe,
        "triage": cmd_triage,
        "check-reply": cmd_check_reply,
        "reserve-send": cmd_reserve_send,
        "mark-sent": cmd_mark_sent,
        "resolve-pending": cmd_resolve_pending,
        "list": cmd_list,
        "feedback-report": cmd_feedback_report,
    }
    try:
        result = dispatch[args.command](args)
    except Exception as err:
        print(json.dumps({"ok": False, "error": str(err)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.command == "check-reply" and not result.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
