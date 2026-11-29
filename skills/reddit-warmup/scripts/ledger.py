#!/usr/bin/env python3
"""Maintain the local Reddit warmup ledger and lint comment drafts. Browser actions happen outside this helper."""

import argparse
from contextlib import closing
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import sys


MODES = ("early-rising", "top-comment", "niche-help")
ACTION_STATUSES = (
    "drafted",
    "skipped",
    "send-pending",
    "posted",
    "verified-alive",
    "deleted-cleanup",
    "removed",
    "banned-incident",
)
ALLOWED_TRANSITIONS = {
    "drafted": {"drafted", "skipped", "send-pending"},
    "skipped": {"skipped"},
    "send-pending": {"posted", "removed", "banned-incident"},
    "posted": {"verified-alive", "deleted-cleanup", "removed", "banned-incident"},
    "verified-alive": {"verified-alive", "deleted-cleanup", "removed", "banned-incident"},
    "deleted-cleanup": set(),
    "removed": set(),
    "banned-incident": set(),
}
SUB_STATUSES = ("eligible", "cooldown", "banned", "excluded")

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    account TEXT NOT NULL,
    paused_reason TEXT,
    paused_until TEXT,
    paused_at TEXT
);
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at TEXT NOT NULL,
    comment_karma INTEGER NOT NULL,
    link_karma INTEGER NOT NULL,
    total_karma INTEGER NOT NULL,
    cqs TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS subreddits (
    name TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'eligible',
    joined INTEGER NOT NULL DEFAULT 0,
    cooldown_until TEXT,
    notes TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS actions (
    action_key TEXT PRIMARY KEY,
    thread_id TEXT NOT NULL,
    parent_id TEXT,
    subreddit TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    promotional INTEGER NOT NULL DEFAULT 0,
    url TEXT,
    comment_id TEXT,
    evidence TEXT,
    posted_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_actions_thread ON actions(thread_id);
CREATE INDEX IF NOT EXISTS idx_actions_sub ON actions(subreddit);
CREATE INDEX IF NOT EXISTS idx_actions_status ON actions(status);
CREATE INDEX IF NOT EXISTS idx_actions_posted_at ON actions(posted_at);
"""

EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E0-\U0001F1FF"
    "]",
    flags=re.UNICODE,
)

ANTITHESIS_PATTERNS = (
    re.compile(r"\b(?:it\s+wasn['’]t|wasn['’]t)\s+(?:just\s+|for\s+|about\s+)?[^.?!\n]{2,60}(?:\s*[—–,;:]\s*|\s+)(?:it['’]s|they|it\s+was)", re.I),
    re.compile(r"\b(?:it\s+isn['’]t|isn['’]t|not\s+just|it['’]s\s+not)\s+[^.?!\n]{2,60}\s*[—–,;:]\s*(?:it['’]s|that['’]s|you\s+just|they)", re.I),
    re.compile(r"\b(?:doesn['’]t|don['’]t)\s+just\s+[^.?!\n]{2,50}\s*[—–,;:]\s*it\b", re.I),
)

AI_PHRASE_PATTERNS = (
    re.compile(r"^\s*(?:great|good|awesome|excellent|fantastic)\s+(?:question|point|post)\b", re.I),
    re.compile(r"\b(?:hope this helps|in summary|in conclusion|to summarize|to sum up)\b", re.I),
    re.compile(r"\b(?:that said|it['’]s worth noting|worth noting that)\b", re.I),
    re.compile(r"(?:^|[.!?]\s+)overall,", re.I),
    re.compile(r"\b(?:game[- ]changing|seamless(?:ly)?|leverage\b|delve\b|testament to|tapestry|foster\b|navigate the)\b", re.I),
    re.compile(r"\bas someone who\b", re.I),
)

DM_BAIT_RE = re.compile(r"\b(?:dm|pm|message)\s+me\b|\blink in bio\b|\bcheck out my\b", re.I)
URL_RE = re.compile(r"https?://|www\.[a-z0-9-]+\.[a-z]{2,}", re.I)
PRICING_RE = re.compile(
    r"\$\s*\d+(?:\.\d+)?\s*/\s*(?:mo|month|yr|year)\b|\b(?:paid plan|pro tier|free tier|subscription tier|pricing tier)\b",
    re.I,
)
PEDANTIC_OPEN_RE = re.compile(r"^\s*(?:actually|technically|well,?\s+actually|fun fact)[,:]", re.I)
STIFF_TRANSITION_RE = re.compile(r"\b(?:furthermore|moreover|additionally|consequently|nevertheless)\b", re.I)
RULE_OF_THREE_RE = re.compile(r"\b[a-z][a-z0-9 -]{2,28},\s+[a-z][a-z0-9 -]{2,28},\s+and\s+[a-z][a-z0-9 -]{2,28}\b", re.I)


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")
    return value.strip()


def normalize_account(username):
    account = re.sub(r"^/?u/", "", nonempty(username, "account"), flags=re.I).strip("/").lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,32}", account):
        raise ValueError("--account must be a valid Reddit username")
    return account


def normalize_sub(subreddit):
    sub = re.sub(r"^/?r/", "", nonempty(subreddit, "subreddit"), flags=re.I).strip("/").lower()
    if not re.fullmatch(r"[a-z0-9_]{2,32}", sub):
        raise ValueError("subreddit must be a valid subreddit name")
    return sub


def normalize_thread_id(thread_id):
    raw = nonempty(thread_id, "thread_id").lower()
    if raw.startswith("t3_"):
        raw = raw[3:]
    if not re.fullmatch(r"[a-z0-9]{3,16}", raw):
        raise ValueError("thread_id must be a valid Reddit post ID (e.g. t3_abc123)")
    return f"t3_{raw}"


def normalize_parent_id(parent_id):
    raw = nonempty(parent_id, "parent_id").lower()
    if not re.fullmatch(r"t[13]_[a-z0-9]{3,16}", raw):
        raise ValueError("parent_id must be a valid Reddit fullname (e.g. t1_abc123)")
    return raw


def validate_iso_date(value):
    text = nonempty(value, "until")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError("--until must be strict YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(text)
    except ValueError as err:
        raise ValueError("--until must be a valid calendar date (YYYY-MM-DD)") from err
    return parsed.isoformat()


def runtime_dir(workspace, profile):
    workspace_path = Path(workspace)
    if not workspace_path.is_absolute() or not workspace_path.is_dir():
        raise ValueError("--workspace must be an existing absolute directory")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", profile):
        raise ValueError("--profile must be a lowercase slug")
    base = workspace_path.resolve() / ".reddit-warmup"
    directory = base / profile
    for path in (base, directory, directory / "state.sqlite"):
        if path.is_symlink():
            raise ValueError("warmup state paths must not be symbolic links")
    return directory


def ensure_schema_upgrades(conn):
    """Idempotently add newer columns for existing local databases."""
    profile_cols = {row[1] for row in conn.execute("PRAGMA table_info(profile)").fetchall()}
    for col in ("paused_reason", "paused_until", "paused_at"):
        if col not in profile_cols:
            conn.execute(f"ALTER TABLE profile ADD COLUMN {col} TEXT")
    action_cols = {row[1] for row in conn.execute("PRAGMA table_info(actions)").fetchall()}
    if "posted_at" not in action_cols:
        conn.execute("ALTER TABLE actions ADD COLUMN posted_at TEXT")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_actions_posted_at ON actions(posted_at)")


def initialize(directory, username):
    account = normalize_account(username)
    directory.parent.mkdir(mode=0o700, exist_ok=True)
    directory.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(directory / "state.sqlite")) as conn, conn:
        conn.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        ensure_schema_upgrades(conn)
        conn.execute("INSERT OR IGNORE INTO profile (id, account) VALUES (1, ?)", (account,))
        row = conn.execute("SELECT account FROM profile WHERE id = 1").fetchone()
        if row is None:
            raise ValueError("profile initialization failed")
        existing = row[0]
        if existing != account:
            raise ValueError(f"profile already belongs to u/{existing}")
    return {"account": account, "directory": str(directory)}


def get_profile_row(conn):
    row = conn.execute(
        "SELECT account, paused_reason, paused_until, paused_at FROM profile WHERE id = 1"
    ).fetchone()
    if row is None:
        raise ValueError("ledger profile missing; run init with the verified Reddit account")
    return row


def circuit_breaker_state(profile_row, current_day=None):
    reason = profile_row["paused_reason"]
    until = profile_row["paused_until"]
    paused_at = profile_row["paused_at"]
    if not reason:
        return {"active": False, "reason": None, "until": None, "paused_at": None}
    day = current_day or today_utc()
    if until and until <= day:
        return {
            "active": False,
            "expired": True,
            "reason": reason,
            "until": until,
            "paused_at": paused_at,
        }
    return {"active": True, "reason": reason, "until": until, "paused_at": paused_at}


def karma_tier(comment_karma):
    if comment_karma is None:
        return {"tier": "unknown", "max_promo_share": 0.0, "links_allowed": False, "max_per_run": 1}
    if comment_karma < 50:
        return {"tier": "warmup-only (<50)", "max_promo_share": 0.0, "links_allowed": False, "max_per_run": 1}
    if comment_karma < 150:
        return {"tier": "warmup-first (50-149)", "max_promo_share": 0.10, "links_allowed": False, "max_per_run": 2}
    if comment_karma < 500:
        return {"tier": "emerging (150-499)", "max_promo_share": 0.20, "links_allowed": True, "max_per_run": 2}
    return {"tier": "established (500+)", "max_promo_share": 0.20, "links_allowed": True, "max_per_run": 2}


def effective_sub_status(row, current_day=None):
    if row is None:
        return {"status": "untracked", "eligible": True, "joined": False, "cooldown_until": None, "notes": None}
    day = current_day or today_utc()
    status = row["status"]
    cooldown_until = row["cooldown_until"]
    if status == "cooldown" and cooldown_until and cooldown_until <= day:
        return {
            "status": "eligible",
            "eligible": True,
            "joined": bool(row["joined"]),
            "cooldown_until": cooldown_until,
            "cooldown_expired": True,
            "notes": row["notes"],
        }
    return {
        "status": status,
        "eligible": status == "eligible",
        "joined": bool(row["joined"]),
        "cooldown_until": cooldown_until,
        "notes": row["notes"],
    }


def latest_snapshot(conn):
    row = conn.execute(
        "SELECT recorded_at, comment_karma, link_karma, total_karma, cqs, notes "
        "FROM snapshots ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return dict(row) if row else None


def lint_draft(text, max_chars=480, allow_links=False, allow_pricing=False):
    clean = nonempty(text, "draft text")
    errors = []
    warnings = []

    if "\u2014" in clean or "\u2013" in clean or " -- " in clean:
        errors.append("contains em-dash/en-dash/spaced double-hyphen (top Reddit AI downvote trigger; use commas, periods, or parentheses)")

    if re.search(r"(?m)^\s*#{1,6}\s+", clean):
        errors.append("contains Markdown heading")
    if re.search(r"\*\*[^*\n]{2,40}:\*\*", clean):
        errors.append("contains bolded label prefix (**Label:**)")
    if re.search(r"(?m)^\s*(?:[-*•]|\d+\.)\s+", clean):
        errors.append("contains bullet or numbered list")
    if EMOJI_RE.search(clean):
        errors.append("contains emoji")

    if not allow_links and URL_RE.search(clean):
        errors.append("contains external URL while allow_links is disabled")
    if DM_BAIT_RE.search(clean):
        errors.append("contains DM/PM/self-promo bait phrase")
    if not allow_pricing and PRICING_RE.search(clean):
        errors.append("contains pricing or paid-plan phrasing (triggers spam filters during low-karma warmup)")

    for pat in ANTITHESIS_PATTERNS:
        if pat.search(clean):
            errors.append("uses LLM 'not X, it's Y' antithesis frame; state the point directly")
            break

    for pat in AI_PHRASE_PATTERNS:
        m = pat.search(clean)
        if m:
            errors.append(f"contains AI/corporate phrasing tell: '{m.group(0).strip()}'")
            break

    if len(clean) > max_chars:
        errors.append(f"comment too long for warmup ({len(clean)} chars > {max_chars} max); tighten to 1-3 natural sentences")

    if PEDANTIC_OPEN_RE.search(clean):
        warnings.append("opens with pedantic/explainer word ('Actually/Technically/Fun fact'); soften to peer voice")
    if STIFF_TRANSITION_RE.search(clean):
        warnings.append("uses stiff essay transition (furthermore/moreover/however/additionally)")
    if RULE_OF_THREE_RE.search(clean):
        warnings.append("contains rule-of-three parallel listing ('A, B, and C'); verify it sounds casual rather than polished")

    sentences = [s for s in re.split(r"[.!?]+(?:\s+|$)", clean) if s.strip()]
    return {
        "ok": len(errors) == 0,
        "char_count": len(clean),
        "sentence_count": len(sentences),
        "errors": errors,
        "warnings": warnings,
    }


def cmd_status(conn):
    prof = get_profile_row(conn)
    account = prof["account"]
    breaker = circuit_breaker_state(prof)
    latest_dict = latest_snapshot(conn)
    tier = karma_tier(latest_dict["comment_karma"] if latest_dict else None)

    day_prefix = today_utc() + "%"
    posted_today = conn.execute(
        "SELECT COUNT(*) FROM actions "
        "WHERE status IN ('posted', 'verified-alive', 'deleted-cleanup') "
        "AND COALESCE(posted_at, created_at) LIKE ?",
        (day_prefix,),
    ).fetchone()[0]

    recent_live = conn.execute(
        "SELECT promotional FROM actions WHERE status IN ('posted', 'verified-alive') "
        "ORDER BY COALESCE(posted_at, created_at) DESC, rowid DESC LIMIT 20"
    ).fetchall()
    promo_count = sum(row["promotional"] for row in recent_live)
    promo_share = round(promo_count / len(recent_live), 3) if recent_live else 0.0
    non_promo_share = round(1.0 - promo_share, 3) if recent_live else 1.0

    pending = [
        dict(row)
        for row in conn.execute(
            "SELECT action_key, thread_id, subreddit, mode, url, posted_at, updated_at "
            "FROM actions WHERE status = 'send-pending' ORDER BY updated_at DESC, rowid DESC"
        ).fetchall()
    ]
    needs_survival_audit = [
        dict(row)
        for row in conn.execute(
            "SELECT action_key, thread_id, subreddit, comment_id, url, posted_at, updated_at "
            "FROM actions WHERE status = 'posted' ORDER BY COALESCE(posted_at, updated_at) DESC, rowid DESC LIMIT 10"
        ).fetchall()
    ]
    recent_incidents = [
        dict(row)
        for row in conn.execute(
            "SELECT action_key, thread_id, subreddit, status, comment_id, evidence, updated_at "
            "FROM actions WHERE status IN ('removed', 'banned-incident', 'deleted-cleanup') "
            "ORDER BY updated_at DESC, rowid DESC LIMIT 5"
        ).fetchall()
    ]

    day = today_utc()
    blocked_subs = []
    for row in conn.execute("SELECT * FROM subreddits ORDER BY name").fetchall():
        eff = effective_sub_status(row, day)
        if not eff["eligible"]:
            blocked_subs.append({"subreddit": row["name"], **eff})

    return {
        "account": account,
        "circuit_breaker": breaker,
        "latest_snapshot": latest_dict,
        "karma_tier": tier,
        "posted_today": posted_today,
        "recent_live_sample": len(recent_live),
        "recent_promo_share": promo_share,
        "recent_non_promo_share": non_promo_share,
        "pending_sends": pending,
        "needs_survival_audit": needs_survival_audit,
        "recent_incidents": recent_incidents,
        "blocked_subreddits": blocked_subs,
    }


def cmd_pause(conn, args):
    reason = nonempty(args.reason, "reason")
    until = validate_iso_date(args.until) if args.until else None
    now = utc_now()
    conn.execute("BEGIN IMMEDIATE")
    get_profile_row(conn)
    conn.execute(
        "UPDATE profile SET paused_reason = ?, paused_until = ?, paused_at = ? WHERE id = 1",
        (reason, until, now),
    )
    return circuit_breaker_state(get_profile_row(conn))


def cmd_resume(conn, args):
    nonempty(args.reason, "reason")
    conn.execute("BEGIN IMMEDIATE")
    get_profile_row(conn)
    conn.execute(
        "UPDATE profile SET paused_reason = NULL, paused_until = NULL, paused_at = NULL WHERE id = 1"
    )
    return circuit_breaker_state(get_profile_row(conn))


def cmd_snapshot(conn, args):
    now = utc_now()
    total = args.comment_karma + args.link_karma
    notes = args.notes.strip() if args.notes is not None and args.notes.strip() else None
    cqs = args.cqs.strip() if args.cqs is not None and args.cqs.strip() else None
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        "INSERT INTO snapshots (recorded_at, comment_karma, link_karma, total_karma, cqs, notes) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (now, args.comment_karma, args.link_karma, total, cqs, notes),
    )
    return {
        "recorded_at": now,
        "comment_karma": args.comment_karma,
        "link_karma": args.link_karma,
        "total_karma": total,
        "cqs": cqs,
        "karma_tier": karma_tier(args.comment_karma),
    }


def cmd_sub_set(conn, args):
    sub = normalize_sub(args.subreddit)
    until = validate_iso_date(args.until) if args.until else None
    if args.status == "cooldown" and not until:
        raise ValueError("--until YYYY-MM-DD is required when --status cooldown")
    if args.status != "cooldown":
        until = None
    now = utc_now()
    conn.execute("BEGIN IMMEDIATE")
    existing = conn.execute("SELECT joined, notes FROM subreddits WHERE name = ?", (sub,)).fetchone()
    joined = args.joined if args.joined is not None else (existing["joined"] if existing else 0)
    if args.notes is not None:
        final_notes = args.notes.strip() or None
    else:
        final_notes = existing["notes"] if existing else None
    conn.execute(
        "INSERT INTO subreddits (name, status, joined, cooldown_until, notes, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(name) DO UPDATE SET status = excluded.status, joined = excluded.joined, "
        "cooldown_until = excluded.cooldown_until, notes = excluded.notes, updated_at = excluded.updated_at",
        (sub, args.status, joined, until, final_notes, now),
    )
    row = conn.execute("SELECT * FROM subreddits WHERE name = ?", (sub,)).fetchone()
    return {"subreddit": sub, **effective_sub_status(row)}


def count_sub_actions_today(conn, sub, exclude_key=None):
    day_prefix = today_utc() + "%"
    if exclude_key:
        row = conn.execute(
            "SELECT COUNT(*) FROM actions "
            "WHERE subreddit = ? AND action_key != ? "
            "AND status IN ('send-pending', 'posted', 'verified-alive', 'deleted-cleanup') "
            "AND COALESCE(posted_at, created_at) LIKE ?",
            (sub, exclude_key, day_prefix),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) FROM actions "
            "WHERE subreddit = ? "
            "AND status IN ('send-pending', 'posted', 'verified-alive', 'deleted-cleanup') "
            "AND COALESCE(posted_at, created_at) LIKE ?",
            (sub, day_prefix),
        ).fetchone()
    return row[0]


def cmd_check_target(conn, args):
    prof = get_profile_row(conn)
    breaker = circuit_breaker_state(prof)
    thread_id = normalize_thread_id(args.thread_id)
    existing = [
        dict(row)
        for row in conn.execute(
            "SELECT action_key, thread_id, parent_id, subreddit, mode, status, comment_id, url, posted_at, updated_at "
            "FROM actions WHERE thread_id = ? ORDER BY updated_at DESC, rowid DESC",
            (thread_id,),
        ).fetchall()
    ]
    sub_info = None
    sub_posted_today = 0
    if args.subreddit:
        sub = normalize_sub(args.subreddit)
        row = conn.execute("SELECT * FROM subreddits WHERE name = ?", (sub,)).fetchone()
        sub_info = {"subreddit": sub, **effective_sub_status(row)}
        sub_posted_today = count_sub_actions_today(conn, sub)
    already_engaged = any(
        item["status"] in ("send-pending", "posted", "verified-alive", "deleted-cleanup", "removed", "banned-incident")
        for item in existing
    )
    previously_skipped = any(item["status"] == "skipped" for item in existing)
    eligible = (
        not breaker["active"]
        and not already_engaged
        and not previously_skipped
        and (sub_info is None or sub_info["eligible"])
        and sub_posted_today == 0
    )
    return {
        "thread_id": thread_id,
        "eligible": eligible,
        "circuit_breaker_active": breaker["active"],
        "already_engaged": already_engaged,
        "previously_skipped": previously_skipped,
        "subreddit_status": sub_info,
        "subreddit_actions_today": sub_posted_today,
        "existing_actions": existing,
    }


def validate_send_pending_gates(conn, sub, thread_id, promo, exclude_key=None):
    prof = get_profile_row(conn)
    breaker = circuit_breaker_state(prof)
    if breaker["active"]:
        raise ValueError(f"circuit breaker active ({breaker['reason']}); resolve and resume before posting")

    sub_row = conn.execute("SELECT * FROM subreddits WHERE name = ?", (sub,)).fetchone()
    sub_eff = effective_sub_status(sub_row)
    if not sub_eff["eligible"]:
        raise ValueError(f"r/{sub} is not eligible (status={sub_eff['status']})")

    if count_sub_actions_today(conn, sub, exclude_key=exclude_key) >= 1:
        raise ValueError(f"daily subreddit cap reached for r/{sub} (max 1 comment per subreddit per UTC day)")

    if exclude_key:
        dup = conn.execute(
            "SELECT action_key, status FROM actions WHERE thread_id = ? AND action_key != ? "
            "AND status IN ('send-pending', 'posted', 'verified-alive', 'deleted-cleanup', 'removed', 'banned-incident')",
            (thread_id, exclude_key),
        ).fetchone()
    else:
        dup = conn.execute(
            "SELECT action_key, status FROM actions WHERE thread_id = ? "
            "AND status IN ('send-pending', 'posted', 'verified-alive', 'deleted-cleanup', 'removed', 'banned-incident')",
            (thread_id,),
        ).fetchone()
    if dup:
        raise ValueError(f"thread {thread_id} already has action '{dup['action_key']}' ({dup['status']})")

    if promo:
        snap = latest_snapshot(conn)
        if snap is not None and snap["comment_karma"] < 50:
            raise ValueError(
                f"promotional action blocked at comment_karma={snap['comment_karma']} (strict warmup-only < 50)"
            )


def cmd_record_action(conn, args):
    key = nonempty(args.action_key, "action_key")
    thread_id = normalize_thread_id(args.thread_id)
    sub = normalize_sub(args.subreddit)
    status = args.status
    evidence = nonempty(args.evidence, "evidence") if args.evidence is not None else None
    url = nonempty(args.url, "url") if args.url is not None else None
    parent_id = normalize_parent_id(args.parent_id) if args.parent_id is not None else None
    comment_id = nonempty(args.comment_id, "comment_id") if args.comment_id is not None else None
    promo = 1 if args.promotional else 0
    now = utc_now()

    if status in ("posted", "verified-alive", "deleted-cleanup", "removed", "banned-incident") and not evidence:
        raise ValueError(f"--evidence is required when recording status '{status}'")

    conn.execute("BEGIN IMMEDIATE")
    current = conn.execute("SELECT * FROM actions WHERE action_key = ?", (key,)).fetchone()

    if current is None:
        if status not in ("drafted", "skipped", "send-pending"):
            raise ValueError(f"initial action status cannot be '{status}'; start with drafted, skipped, or send-pending")
        posted_at = None
        if status == "send-pending":
            validate_send_pending_gates(conn, sub, thread_id, promo)
            posted_at = now
        conn.execute(
            "INSERT INTO actions (action_key, thread_id, parent_id, subreddit, mode, status, "
            "promotional, url, comment_id, evidence, posted_at, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (key, thread_id, parent_id, sub, args.mode, status, promo, url, comment_id, evidence, posted_at, now, now),
        )
    else:
        if current["thread_id"] != thread_id or current["subreddit"] != sub or current["mode"] != args.mode:
            raise ValueError(
                f"action '{key}' is bound to ({current['thread_id']}, r/{current['subreddit']}, {current['mode']}); "
                "cannot change target metadata on update"
            )
        cur_status = current["status"]
        allowed = ALLOWED_TRANSITIONS.get(cur_status, set())
        if status not in allowed:
            raise ValueError(f"invalid status transition for '{key}': {cur_status} -> {status}")

        effective_promo = promo if args.promotional is not None else current["promotional"]
        new_posted_at = current["posted_at"]
        if status == "send-pending":
            validate_send_pending_gates(conn, current["subreddit"], current["thread_id"], effective_promo, exclude_key=key)
            new_posted_at = now
        elif status == "posted" and new_posted_at is None:
            new_posted_at = now

        conn.execute(
            "UPDATE actions SET status = ?, promotional = ?, parent_id = COALESCE(?, parent_id), "
            "url = COALESCE(?, url), comment_id = COALESCE(?, comment_id), "
            "evidence = COALESCE(?, evidence), posted_at = ?, updated_at = ? WHERE action_key = ?",
            (status, effective_promo, parent_id, url, comment_id, evidence, new_posted_at, now, key),
        )

    row = conn.execute("SELECT * FROM actions WHERE action_key = ?", (key,)).fetchone()
    return dict(row)


def cmd_resolve(conn, args):
    key = nonempty(args.action_key, "action_key")
    evidence = nonempty(args.evidence, "evidence")
    now = utc_now()
    conn.execute("BEGIN IMMEDIATE")
    current = conn.execute("SELECT * FROM actions WHERE action_key = ?", (key,)).fetchone()
    if current is None:
        raise ValueError(f"unknown action_key '{key}'")
    if current["status"] != "send-pending":
        raise ValueError("resolve requires an action currently in 'send-pending'")
    conn.execute(
        "UPDATE actions SET status = ?, evidence = ?, posted_at = NULL, updated_at = ? WHERE action_key = ?",
        (args.status, evidence, now, key),
    )
    row = conn.execute("SELECT * FROM actions WHERE action_key = ?", (key,)).fetchone()
    return dict(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace")
    parser.add_argument("--profile", default="default")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_lint = subparsers.add_parser("check-draft")
    p_lint.add_argument("--text", help="Draft comment text; reads stdin when omitted")
    p_lint.add_argument("--max-chars", type=int, default=480)
    p_lint.add_argument("--allow-links", type=int, choices=(0, 1), default=0)
    p_lint.add_argument("--allow-pricing", type=int, choices=(0, 1), default=0)

    p_init = subparsers.add_parser("init")
    p_init.add_argument("--account", required=True)

    subparsers.add_parser("status")

    p_pause = subparsers.add_parser("pause")
    p_pause.add_argument("--reason", required=True)
    p_pause.add_argument("--until")

    p_resume = subparsers.add_parser("resume")
    p_resume.add_argument("--reason", required=True)

    p_snap = subparsers.add_parser("snapshot")
    p_snap.add_argument("--comment-karma", type=int, required=True)
    p_snap.add_argument("--link-karma", type=int, required=True)
    p_snap.add_argument("--cqs")
    p_snap.add_argument("--notes")

    p_sub = subparsers.add_parser("sub-set")
    p_sub.add_argument("subreddit")
    p_sub.add_argument("--status", choices=SUB_STATUSES, required=True)
    p_sub.add_argument("--joined", type=int, choices=(0, 1))
    p_sub.add_argument("--until")
    p_sub.add_argument("--notes")

    p_check = subparsers.add_parser("check-target")
    p_check.add_argument("thread_id")
    p_check.add_argument("--subreddit")

    p_act = subparsers.add_parser("record-action")
    p_act.add_argument("--action-key", required=True)
    p_act.add_argument("--thread-id", required=True)
    p_act.add_argument("--parent-id")
    p_act.add_argument("--subreddit", required=True)
    p_act.add_argument("--mode", choices=MODES, required=True)
    p_act.add_argument("--status", choices=ACTION_STATUSES, required=True)
    p_act.add_argument("--url")
    p_act.add_argument("--comment-id")
    p_act.add_argument("--promotional", type=int, choices=(0, 1), default=None)
    p_act.add_argument("--evidence")

    p_res = subparsers.add_parser("resolve")
    p_res.add_argument("--action-key", required=True)
    p_res.add_argument("--status", choices=("drafted", "skipped"), default="drafted")
    p_res.add_argument("--evidence", required=True)

    args = parser.parse_args()
    try:
        if args.command == "check-draft":
            draft_text = args.text if args.text is not None else sys.stdin.read()
            result = lint_draft(
                draft_text,
                max_chars=args.max_chars,
                allow_links=bool(args.allow_links),
                allow_pricing=bool(args.allow_pricing),
            )
            print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
            sys.exit(0 if result["ok"] else 1)

        if not args.workspace:
            raise ValueError("--workspace is required for ledger commands")
        directory = runtime_dir(args.workspace, args.profile)
        if args.command == "init":
            result = initialize(directory, args.account)
        else:
            db = directory / "state.sqlite"
            if not db.is_file():
                raise ValueError("ledger unavailable; run init with the verified Reddit account")
            with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True)) as conn, conn:
                conn.row_factory = sqlite3.Row
                ensure_schema_upgrades(conn)
                if args.command == "status":
                    result = cmd_status(conn)
                elif args.command == "pause":
                    result = cmd_pause(conn, args)
                elif args.command == "resume":
                    result = cmd_resume(conn, args)
                elif args.command == "snapshot":
                    result = cmd_snapshot(conn, args)
                elif args.command == "sub-set":
                    result = cmd_sub_set(conn, args)
                elif args.command == "check-target":
                    result = cmd_check_target(conn, args)
                elif args.command == "record-action":
                    result = cmd_record_action(conn, args)
                else:
                    result = cmd_resolve(conn, args)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"reddit-warmup: {error}\n")


if __name__ == "__main__":
    main()
