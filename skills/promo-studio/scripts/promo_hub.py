#!/usr/bin/env python3
"""Master promo pack validator, URL verifier, media prober, channel-lock controller, and ledger for promo-studio.

Python 3 standard library only (plus optional ffmpeg/ffprobe for video probing).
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
import statistics
import struct
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request


CHANNELS = ("youtube", "x", "reddit", "tiktok", "pinterest", "instagram", "threads", "xiaohongshu")
CHANNEL_UTM_SOURCE = {
    "youtube": "youtube",
    "x": "x",
    "reddit": "reddit",
    "tiktok": "tiktok",
    "pinterest": "pinterest",
    "instagram": "instagram",
    "threads": "threads",
    "xiaohongshu": "xiaohongshu",
}
UTM_PARAMS = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term")
UTM_PARAM_SET = set(UTM_PARAMS)
SAFE_UTM_VALUE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,99}$", re.I)
CHANNEL_STATES = ("enabled", "paused", "disabled")
ACCOUNT_CHANNEL_MODES = ("subchannel", "dedicated-account", "shared-account")
ACCOUNT_TIERS = ("cold", "warming", "established")
MEDIA_TIERS = ("video_9x16", "video_4x5", "video_16x9", "pin_2x3", "stills", "plan_only", "blocked")
AUDIO_MODES = ("embedded", "platform-native", "muted-native")
CREATIVE_ARCHETYPES = (
    "visual-shock-loop",
    "magic-moment-silent",
    "debate-vs-proof",
    "comment-reply",
    "photo-save-guide",
    "geo-explainer",
)
DISPATCH_STATUSES = (
    "drafted",
    "ready-for-review",
    "send-pending",
    "published",
    "verified-public",
    "failed",
    "removed",
    "skipped",
)
ALLOWED_NEW_DISPATCHES = {"drafted", "ready-for-review", "send-pending", "skipped"}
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
ACTIVE_COOLDOWN_STATUSES = ("send-pending", "published", "verified-public")
VIDEO_REQUIRED_DISPATCHES = {
    ("youtube", "shorts"),
    ("youtube", "video"),
    ("youtube", "long-to-shorts"),
    ("tiktok", "video"),
    ("pinterest", "video-pin"),
    ("x", "native-video"),
    ("reddit", "native-video"),
    ("instagram", "reels"),
    ("threads", "native-video"),
    ("xiaohongshu", "video-note"),
}
STILL_REQUIRED_DISPATCHES = {
    ("pinterest", "standard-pin"),
    ("tiktok", "photo-mode"),
    ("x", "visual-card"),
    ("reddit", "gallery"),
    ("instagram", "carousel"),
    ("threads", "carousel"),
    ("threads", "visual-post"),
    ("xiaohongshu", "image-note"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    project TEXT NOT NULL,
    origin TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS channel_settings (
    channel TEXT PRIMARY KEY,
    state TEXT NOT NULL DEFAULT 'enabled',
    reason TEXT,
    until TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dispatches (
    dispatch_key TEXT PRIMARY KEY,
    topic_key TEXT NOT NULL,
    channel TEXT NOT NULL,
    format TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'en',
    canonical_url TEXT NOT NULL,
    normalized_url TEXT NOT NULL,
    status TEXT NOT NULL,
    pack_dir TEXT,
    post_id TEXT,
    post_url TEXT,
    verified_logged_out INTEGER,
    notes TEXT,
    published_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_dispatches_topic ON dispatches(topic_key);
CREATE INDEX IF NOT EXISTS idx_dispatches_url ON dispatches(normalized_url);
CREATE INDEX IF NOT EXISTS idx_dispatches_channel ON dispatches(channel);
CREATE INDEX IF NOT EXISTS idx_dispatches_status ON dispatches(status);
CREATE INDEX IF NOT EXISTS idx_dispatches_created ON dispatches(created_at);
"""

PACK_SCHEMA_EXAMPLE = {
    "schema": "opc-promo-pack/v1",
    "project": "my-product",
    "brand_name": "My Product",
    "search_brand": "MyProduct",
    "topic_key": "feature-or-event-slug",
    "title": "Human-readable campaign title",
    "content_language": "en",
    "audience_locales": ["en"],
    "review_language": "zh-CN",
    "creative": {
        "archetype": "visual-shock-loop",
        "visual_hook_0_1s": "Concrete Frame-0 visual shock, pain point, or 1-tap transformation readable with sound off.",
        "hook_angle": "One plain-speech human tension, surprise, or genuine trade-off (never a feature changelog).",
        "conversion_mode": "in-ui-proof",
        "persona": "Real peer / hobbyist / fan sharing a concrete visual proof.",
    },
    "rationale": "One sentence explaining why this topic is timely today.",
    "primary_url": "https://product.example/canonical-page",
    "verified_urls": {
        "https://product.example/canonical-page": 200,
        "https://product.example/compare-or-tool": 200,
    },
    "key_facts": [
        "Concrete verified fact #1 with real numbers or dimensions.",
        "Concrete verified fact #2 with free/no-login scope.",
    ],
    "disclosures": {
        "independence": "Independent tool, not affiliated with third-party brands.",
        "limitations": "Honest caveat about accuracy or scope.",
    },
    "target_channels": ["youtube", "x", "reddit", "tiktok", "pinterest", "instagram", "threads"],
    "media": {
        "assets": [
            {
                "id": "main-vertical",
                "role": "primary_video",
                "tier": "video_9x16",
                "path": "assets/demo-9x16.mp4",
                "width": 1080,
                "height": 1920,
                "duration_sec": 12,
                "qa_passed": True,
                "qa_frames": ["qa-frames/frame-01.png"],
                "has_audio": True,
                "audio_mode": "embedded",
                "ocr_domain_free": True,
                "ai_modified": False,
                "ai_realistic_media": False,
                "notes": "Kinetic 12s seamless-loop capture with real beat-synced audio, 0.1s/0.7s/1.3s/loop QA frames and audio audited.",
            },
            {
                "id": "pin-cover",
                "role": "pin_vertical",
                "tier": "pin_2x3",
                "path": "assets/pin-2x3.png",
                "width": 1000,
                "height": 1500,
                "qa_passed": True,
                "ocr_domain_free": True,
                "ai_modified": False,
                "ai_realistic_media": False,
            },
        ],
        "shotlist": [
            {
                "time": "0:00-0:03",
                "visual": "Immediate visual payoff",
                "overlay": "Short safe-zone overlay",
                "narration": "Optional concise voiceover line",
            }
        ],
    },
    "listening_hints": {
        "x_queries": ["\"exact phrase\" question"],
        "reddit_queries": ["\"exact phrase\" help"],
        "target_communities": ["relevant niche hobby/builder communities"],
    },
}

STRICT_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
SOFT_404_TITLE_RE = re.compile(r"\b(?:404|page\s+not\s+found|not\s+found|error\s+404|sign\s+in|log\s+in)\b", re.I)
SOFT_ERROR_PATH_RE = re.compile(r"/(?:404|not-found|login|signin|sign-in|auth/login)(?:/|$)", re.I)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|INSERT_URL|YOUR_URL)\b|\{\{[^}]+\}\}|<(?:url|link|slug|handle|domain)>",
    re.I,
)
DOMAIN_TOKEN_RE = re.compile(
    r"https?://|(?<![@\w/])(?:www\.)?[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\."
    r"(?:co\.uk|com\.au|com\.sg|co\.jp|com\.tw|com\.hk|org\.uk|"
    r"com|org|net|io|app|dev|ai|co|gg|me|tools|site|xyz|so|page|test|example|studio|pro|online|live|store|info|tv|cc|"
    r"sg|jp|ca|uk|de|au|fr|kr|tw|cn|hk|eu|nl|se|ch|us|tech|club|design|build|works|cloud)(?:/|\b)",
    re.I,
)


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
    return urllib.parse.urlunparse((scheme, netloc, path, "", parsed.query, ""))


def has_utm_params(url: str) -> bool:
    parsed = urllib.parse.urlparse(url.strip())
    if not parsed.query:
        return False
    return any(k.lower() in UTM_PARAM_SET for k, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True))


def strip_utm_params(url: str) -> str:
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
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, query, ""))


def canonical_url_key(url: str) -> str:
    return normalize_url(strip_utm_params(url))


def build_tagged_url(
    url: str,
    channel: str,
    *,
    medium: str | None = None,
    campaign: str | None = None,
    content: str | None = None,
    term: str | None = None,
) -> tuple[str, list[str]]:
    ch = channel.strip().lower()
    if ch not in CHANNEL_UTM_SOURCE:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")
    raw = url.strip()
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        fail(f"URL must be an absolute http(s) URL, got '{url}'")

    utm_updates: list[tuple[str, str]] = [("utm_source", CHANNEL_UTM_SOURCE[ch])]
    optional_pairs = (
        ("utm_medium", medium),
        ("utm_campaign", campaign),
        ("utm_content", content),
        ("utm_term", term),
    )
    warnings: list[str] = []
    for key, val in optional_pairs:
        if val is None or not str(val).strip():
            continue
        cleaned = str(val).strip()
        if not SAFE_UTM_VALUE_RE.match(cleaned):
            fail(f"{key} value '{cleaned}' must match {SAFE_UTM_VALUE_RE.pattern}")
        utm_updates.append((key, cleaned))
        if key == "utm_medium":
            low = cleaned.lower()
            if low.startswith("p"):
                warnings.append(
                    f"utm_medium '{cleaned}' starts with 'p', which Umami classifies as paid traffic; prefer omitting utm_medium or using a non-p value"
                )
            elif "organic" in low:
                warnings.append(
                    f"utm_medium '{cleaned}' contains 'organic', which Umami classifies as organicSearch; prefer omitting utm_medium for social links"
                )

    kept = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in UTM_PARAM_SET
    ]
    query = urllib.parse.urlencode(kept + utm_updates, doseq=True)
    tagged = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, query, parsed.fragment))
    return tagged, warnings


def db_path_for(workspace: str, profile: str) -> Path:
    ws = Path(workspace).expanduser().resolve()
    prof = normalize_slug(profile, "profile")
    return ws / ".promo-studio" / prof / "state.sqlite"


def accounts_path_for(workspace: str, profile: str) -> Path:
    return db_path_for(workspace, profile).parent / "accounts.json"


def parse_bool_arg(value: str, flag: str) -> bool:
    low = str(value).strip().lower()
    if low in ("true", "1", "yes"):
        return True
    if low in ("false", "0", "no"):
        return False
    fail(f"{flag} must be 'true' or 'false', got '{value}'")
    return False


def load_accounts_manifest(path: Path) -> tuple[dict, bool]:
    if not path.is_file():
        return {"version": 1, "channels": {}}, False
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in account bindings file {path}: {exc}")
    if not isinstance(loaded, dict):
        fail(f"Account bindings file {path} root must be a JSON object")
    channels = loaded.get("channels")
    if channels is None:
        loaded["channels"] = {}
    elif not isinstance(channels, dict):
        fail(f"Account bindings file {path} 'channels' field must be a JSON object")
    loaded.setdefault("version", 1)
    return loaded, True


def validate_account_entry(channel: str, entry: object) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(entry, dict):
        return False, [f"channel '{channel}' binding must be a JSON object"]

    login_account = str(entry.get("login_account") or "").strip()
    target_handle = str(entry.get("target_handle") or "").strip()
    target_name = str(entry.get("target_name") or "").strip()
    target_id = str(entry.get("target_id") or "").strip()
    channel_mode = entry.get("channel_mode")

    if not login_account:
        errors.append("missing non-empty 'login_account'")
    elif PLACEHOLDER_RE.search(login_account):
        errors.append("'login_account' contains unresolved placeholder token")

    if not any((target_handle, target_name, target_id)):
        errors.append("at least one of 'target_handle', 'target_name', or 'target_id' is required")
    for field_name, field_val in (
        ("target_handle", target_handle),
        ("target_name", target_name),
        ("target_id", target_id),
    ):
        if field_val and PLACEHOLDER_RE.search(field_val):
            errors.append(f"'{field_name}' contains unresolved placeholder token")

    if channel_mode is not None and channel_mode not in ACCOUNT_CHANNEL_MODES:
        errors.append(f"'channel_mode' must be one of {ACCOUNT_CHANNEL_MODES}, got '{channel_mode}'")

    for flag_name in ("allow_switch_login_account", "allow_switch_subchannel", "allow_create_channel"):
        if not isinstance(entry.get(flag_name), bool):
            errors.append(f"'{flag_name}' must be a boolean (true/false)")

    if entry.get("confirmed_by_user") is not True:
        errors.append("'confirmed_by_user' must be true")

    return len(errors) == 0, errors


def resolve_account_bindings(workspace: str | None, profile: str) -> tuple[Path | None, bool, dict[str, dict | None], dict[str, list[str]], list[str], list[str]]:
    if not workspace:
        return None, False, {ch: None for ch in CHANNELS}, {}, [], list(CHANNELS)
    acc_path = accounts_path_for(workspace, profile)
    manifest, exists = load_accounts_manifest(acc_path)
    raw_channels = manifest.get("channels", {})
    bindings: dict[str, dict | None] = {}
    errors_by_channel: dict[str, list[str]] = {}
    bound: list[str] = []
    unbound: list[str] = []
    for ch in CHANNELS:
        entry = raw_channels.get(ch)
        if entry is None:
            bindings[ch] = None
            unbound.append(ch)
            continue
        ok, errs = validate_account_entry(ch, entry)
        if ok:
            bindings[ch] = entry
            bound.append(ch)
        else:
            bindings[ch] = None
            errors_by_channel[ch] = errs
            unbound.append(ch)
    return acc_path, exists, bindings, errors_by_channel, bound, unbound


def _enforce_account_binding_gate(workspace: str, profile: str, channel: str) -> dict:
    acc_path = accounts_path_for(workspace, profile)
    manifest, exists = load_accounts_manifest(acc_path)
    entry = manifest.get("channels", {}).get(channel)
    if not exists or entry is None:
        fail(
            f"Fail-closed account binding gate blocked send-pending for '{channel}': "
            f"no confirmed account binding in {acc_path}. "
            f"Inspect signed-in browser accounts read-only, confirm login_account, target channel/handle, "
            f"and switch/create boundaries with the user, then run `promo_hub.py account-set {channel} ...` before publishing."
        )
    ok, errs = validate_account_entry(channel, entry)
    if not ok:
        fail(
            f"Fail-closed account binding gate blocked send-pending for '{channel}': "
            f"invalid binding in {acc_path} ({'; '.join(errs)}). "
            f"Re-confirm with the user and update via `promo_hub.py account-set {channel} ...`."
        )
    return entry


def connect_db(path: Path, create: bool = False) -> sqlite3.Connection:
    if not create and not path.is_file():
        fail(f"Ledger not initialized at {path}. Run 'init' first.")
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _is_entry_active(entry: dict | None) -> tuple[str, bool]:
    if not entry:
        return "enabled", False
    state = str(entry.get("state", "enabled")).lower()
    if state == "disabled":
        return "disabled", False
    if state == "paused":
        until = entry.get("until")
        if until:
            today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            if today_str > str(until):
                return "enabled", True
        return "paused", False
    return "enabled", False


def load_shared_manifest(lock_path_str: str | None) -> tuple[dict, Path | None]:
    if not lock_path_str:
        return {"version": 1, "channels": {}, "shared_accounts": {}}, None
    lp = Path(lock_path_str).expanduser().resolve()
    if not lp.is_file():
        return {"version": 1, "channels": {}, "shared_accounts": {}}, lp
    try:
        data = json.loads(lp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in shared channel locks file {lp}: {exc}")
    if not isinstance(data, dict):
        fail(f"Shared channel locks file {lp} root must be a JSON object")
    if not isinstance(data.get("channels"), dict):
        data["channels"] = {}
    if not isinstance(data.get("shared_accounts"), dict):
        data["shared_accounts"] = {}
    data.setdefault("version", 1)
    return data, lp


def load_shared_locks(lock_path_str: str | None) -> dict[str, dict]:
    data, _ = load_shared_manifest(lock_path_str)
    return data["channels"]


def load_shared_accounts(lock_path_str: str | None) -> dict[str, dict]:
    data, _ = load_shared_manifest(lock_path_str)
    return data["shared_accounts"]


def parse_iso_utc(ts: str | None) -> datetime | None:
    if not ts or not isinstance(ts, str):
        return None
    raw = ts.strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def normalize_account_key(channel: str, identifier: str) -> str:
    ch = channel.strip().lower()
    if ch not in CHANNELS:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")
    ident = identifier.strip().lower().lstrip("@")
    if not ident:
        fail("Account identifier cannot be empty")
    return f"{ch}:{ident}"


def account_key_for_binding(channel: str, binding: dict | None) -> str | None:
    if not isinstance(binding, dict):
        return None
    for field in ("target_id", "target_handle", "login_account"):
        val = str(binding.get(field) or "").strip()
        if val:
            return normalize_account_key(channel, val)
    return None


def evaluate_account_pacing(
    shared_accounts: dict[str, dict],
    channel: str,
    binding: dict | None,
    *,
    exclude_dispatch_key: str | None = None,
    exclude_project: str | None = None,
    now: datetime | None = None,
) -> dict | None:
    account_key = account_key_for_binding(channel, binding)
    if not account_key or account_key not in shared_accounts:
        return None
    policy = shared_accounts.get(account_key)
    if not isinstance(policy, dict):
        return None

    now_dt = now or datetime.now(timezone.utc)
    min_gap_hours = float(policy.get("min_gap_hours") or 0)
    max_per_7d = int(policy.get("max_per_7d") or 0)
    raw_dispatches = policy.get("dispatches")
    if not isinstance(raw_dispatches, list):
        raw_dispatches = []

    active_entries: list[tuple[datetime, dict]] = []
    for item in raw_dispatches:
        if not isinstance(item, dict):
            continue
        if item.get("status") not in ACTIVE_COOLDOWN_STATUSES:
            continue
        if exclude_dispatch_key and item.get("dispatch_key") == exclude_dispatch_key:
            if exclude_project is None or item.get("project") == exclude_project:
                continue
        ts = parse_iso_utc(item.get("timestamp"))
        if ts is None:
            continue
        active_entries.append((ts, item))

    active_entries.sort(key=lambda pair: pair[0], reverse=True)
    cutoff_7d = now_dt - timedelta(days=7)
    in_7d = [(ts, item) for ts, item in active_entries if ts >= cutoff_7d]

    last_ts: datetime | None = active_entries[0][0] if active_entries else None
    last_item: dict | None = active_entries[0][1] if active_entries else None
    hours_since_last: float | None = None
    if last_ts is not None:
        hours_since_last = round(max(0.0, (now_dt - last_ts).total_seconds() / 3600.0), 2)

    reasons: list[str] = []
    unlock_candidates: list[datetime] = []

    if min_gap_hours > 0 and last_ts is not None:
        gap_unlock = last_ts + timedelta(hours=min_gap_hours)
        if now_dt < gap_unlock:
            unlock_candidates.append(gap_unlock)
            last_proj = last_item.get("project") if last_item else "unknown"
            reasons.append(
                f"shared account '{account_key}' last dispatched {hours_since_last:.1f}h ago by project "
                f"'{last_proj}' (< {min_gap_hours:g}h min_gap_hours)"
            )

    if max_per_7d > 0 and len(in_7d) >= max_per_7d:
        oldest_blocking_ts = in_7d[max_per_7d - 1][0]
        window_unlock = oldest_blocking_ts + timedelta(days=7)
        if now_dt < window_unlock:
            unlock_candidates.append(window_unlock)
            reasons.append(
                f"shared account '{account_key}' reached {len(in_7d)}/{max_per_7d} active dispatches in last 7d across projects"
            )

    next_eligible_at = max(unlock_candidates).strftime("%Y-%m-%dT%H:%M:%SZ") if unlock_candidates else None
    return {
        "account_key": account_key,
        "account": policy.get("account"),
        "tier": policy.get("tier"),
        "min_gap_hours": min_gap_hours,
        "max_per_7d": max_per_7d,
        "active_dispatches_7d": len(in_7d),
        "recent_projects_7d": sorted({str(item.get("project")) for _, item in in_7d if item.get("project")}),
        "last_dispatch": last_item,
        "hours_since_last": hours_since_last,
        "cooling_down": len(reasons) > 0,
        "next_eligible_at": next_eligible_at,
        "blocking_reasons": reasons,
    }


def sync_shared_account_dispatch(
    lock_path_str: str | None,
    channel: str,
    binding: dict | None,
    *,
    project: str,
    dispatch_key: str,
    status: str,
    timestamp: str,
) -> None:
    if not lock_path_str or not binding:
        return
    account_key = account_key_for_binding(channel, binding)
    if not account_key:
        return
    data, lp = load_shared_manifest(lock_path_str)
    if lp is None or account_key not in data["shared_accounts"]:
        return
    policy = data["shared_accounts"][account_key]
    if not isinstance(policy, dict):
        return
    existing = policy.get("dispatches")
    if not isinstance(existing, list):
        existing = []

    cutoff_30d = datetime.now(timezone.utc) - timedelta(days=30)
    kept: list[dict] = []
    for item in existing:
        if not isinstance(item, dict):
            continue
        if item.get("dispatch_key") == dispatch_key and item.get("project") == project:
            continue
        ts = parse_iso_utc(item.get("timestamp"))
        if ts is not None and ts < cutoff_30d:
            continue
        kept.append(item)

    if status in ACTIVE_COOLDOWN_STATUSES:
        kept.append(
            {
                "project": project,
                "dispatch_key": dispatch_key,
                "status": status,
                "timestamp": timestamp,
            }
        )
        kept.sort(key=lambda item: str(item.get("timestamp") or ""), reverse=True)

    policy["dispatches"] = kept
    policy["updated_at"] = utc_now()
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_shared_lock(lock_path_str: str, channel: str, state: str, reason: str | None, until: str | None) -> dict:
    data, lp = load_shared_manifest(lock_path_str)
    if lp is None:
        fail("--channel-locks <path> is required")
    lp.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "state": state,
        "reason": reason if state != "enabled" else None,
        "until": until if state == "paused" else None,
        "updated_at": utc_now(),
    }
    data["channels"][channel] = entry
    lp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def resolve_channels(conn: sqlite3.Connection | None, shared_locks_path: str | None) -> dict[str, dict]:
    local_map: dict[str, dict] = {}
    if conn is not None:
        for row in conn.execute("SELECT * FROM channel_settings").fetchall():
            local_map[row["channel"]] = dict(row)
    shared_map = load_shared_locks(shared_locks_path)

    priority = {"enabled": 0, "paused": 1, "disabled": 2}
    resolved: dict[str, dict] = {}
    for ch in CHANNELS:
        loc_entry = local_map.get(ch)
        sh_entry = shared_map.get(ch)
        loc_state, loc_expired = _is_entry_active(loc_entry)
        sh_state, sh_expired = _is_entry_active(sh_entry)

        if priority[sh_state] >= priority[loc_state] and sh_state != "enabled":
            eff = sh_state
            source = "shared"
            reason = sh_entry.get("reason") if sh_entry else None
            until = sh_entry.get("until") if sh_entry else None
        elif loc_state != "enabled":
            eff = loc_state
            source = "local"
            reason = loc_entry.get("reason") if loc_entry else None
            until = loc_entry.get("until") if loc_entry else None
        else:
            eff = "enabled"
            source = "default"
            reason = None
            until = None

        resolved[ch] = {
            "effective_state": eff,
            "allowed": eff == "enabled",
            "source": source,
            "reason": reason,
            "until": until,
            "local_expired": loc_expired,
            "shared_expired": sh_expired,
        }
    return resolved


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
                "channels": resolve_channels(conn, args.channel_locks),
            }
        conn.execute(
            "INSERT INTO profile (id, project, origin, created_at, updated_at) VALUES (1, ?, ?, ?, ?)",
            (project, origin, now, now),
        )
        conn.commit()
        ch_state = resolve_channels(conn, args.channel_locks)
    return {
        "ok": True,
        "initialized": True,
        "db_path": str(path),
        "project": project,
        "origin": origin,
        "channels": ch_state,
    }


def cmd_channels(args: argparse.Namespace) -> dict:
    conn = None
    if args.workspace:
        p = db_path_for(args.workspace, args.profile)
        if p.is_file():
            conn = connect_db(p, create=False)
    try:
        resolved = resolve_channels(conn, args.channel_locks)
    finally:
        if conn is not None:
            conn.close()
    acc_path, acc_exists, bindings, acc_errors, bound, unbound = resolve_account_bindings(args.workspace, args.profile)
    shared_accounts = load_shared_accounts(args.channel_locks)
    for ch in CHANNELS:
        resolved[ch]["account_bound"] = bindings[ch] is not None
        resolved[ch]["account"] = bindings[ch]
        pacing = evaluate_account_pacing(shared_accounts, ch, bindings[ch])
        if pacing is not None:
            resolved[ch]["account_pacing"] = pacing
        if ch in acc_errors:
            resolved[ch]["account_errors"] = acc_errors[ch]
    enabled = [ch for ch, info in resolved.items() if info["allowed"]]
    blocked = {ch: info for ch, info in resolved.items() if not info["allowed"]}
    return {
        "ok": True,
        "enabled_channels": enabled,
        "blocked_channels": blocked,
        "channels": resolved,
        "accounts_file": str(acc_path) if acc_path else None,
        "accounts_file_exists": acc_exists,
        "bound_channels": bound,
        "unbound_channels": unbound,
        "shared_locks_file": str(Path(args.channel_locks).expanduser().resolve()) if args.channel_locks else None,
    }


def cmd_accounts(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'accounts'")
    acc_path, exists, bindings, errors_by_channel, bound, unbound = resolve_account_bindings(args.workspace, args.profile)
    if args.channel:
        ch = args.channel.strip().lower()
        return {
            "ok": True,
            "accounts_file": str(acc_path),
            "exists": exists,
            "channel": ch,
            "bound": bindings[ch] is not None,
            "account": bindings[ch],
            "errors": errors_by_channel.get(ch, []),
        }
    return {
        "ok": True,
        "accounts_file": str(acc_path),
        "exists": exists,
        "bound_channels": bound,
        "unbound_channels": unbound,
        "accounts": bindings,
        "errors_by_channel": errors_by_channel,
    }


def cmd_account_set(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'account-set'")
    channel = args.channel.strip().lower()
    if channel not in CHANNELS:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")

    login_account = (args.login_account or "").strip()
    target_handle = (args.target_handle or "").strip() or None
    target_name = (args.target_name or "").strip() or None
    target_id = (args.target_id or "").strip() or None
    notes = (args.notes or "").strip() or None
    channel_mode = args.channel_mode.strip().lower() if args.channel_mode else None

    entry = {
        "login_account": login_account,
        "target_handle": target_handle,
        "target_name": target_name,
        "target_id": target_id,
        "channel_mode": channel_mode,
        "allow_switch_login_account": parse_bool_arg(args.allow_switch_login_account, "--allow-switch-login-account"),
        "allow_switch_subchannel": parse_bool_arg(args.allow_switch_subchannel, "--allow-switch-subchannel"),
        "allow_create_channel": parse_bool_arg(args.allow_create_channel, "--allow-create-channel"),
        "confirmed_by_user": True,
        "notes": notes,
        "updated_at": utc_now(),
    }
    ok, errs = validate_account_entry(channel, entry)
    if not ok:
        fail(f"Invalid account binding for '{channel}': {'; '.join(errs)}")
    if notes and PLACEHOLDER_RE.search(notes):
        fail("notes contains unresolved placeholder token")

    acc_path = accounts_path_for(args.workspace, args.profile)
    manifest, _ = load_accounts_manifest(acc_path)
    acc_path.parent.mkdir(parents=True, exist_ok=True)
    manifest["channels"][channel] = entry
    acc_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "accounts_file": str(acc_path),
        "channel": channel,
        "account": entry,
    }


def cmd_account_clear(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'account-clear'")
    channel = args.channel.strip().lower()
    if channel not in CHANNELS:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")
    acc_path = accounts_path_for(args.workspace, args.profile)
    manifest, exists = load_accounts_manifest(acc_path)
    removed = manifest.get("channels", {}).pop(channel, None) is not None
    if exists:
        acc_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "accounts_file": str(acc_path),
        "channel": channel,
        "removed": removed,
    }


def cmd_account_pacing_set(args: argparse.Namespace) -> dict:
    if not args.channel_locks:
        fail("--channel-locks <path> is required for 'account-pacing-set'")
    channel = args.channel.strip().lower()
    if channel not in CHANNELS:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")
    if args.tier not in ACCOUNT_TIERS:
        fail(f"Unsupported tier '{args.tier}'; expected one of {ACCOUNT_TIERS}")
    if args.min_gap_hours < 0:
        fail("--min-gap-hours must be >= 0")
    if args.max_per_7d < 0:
        fail("--max-per-7d must be >= 0")

    account_ident = (args.account or "").strip()
    if not account_ident:
        if not args.workspace:
            fail("Provide --account <handle-or-id> or --workspace to infer from accounts.json")
        _, _, bindings, _, _, _ = resolve_account_bindings(args.workspace, args.profile)
        bound_entry = bindings.get(channel)
        if not bound_entry:
            fail(f"No confirmed account binding for '{channel}' in workspace; pass --account explicitly")
        account_ident = str(
            bound_entry.get("target_id") or bound_entry.get("target_handle") or bound_entry.get("login_account") or ""
        ).strip()
    account_key = normalize_account_key(channel, account_ident)

    data, lp = load_shared_manifest(args.channel_locks)
    assert lp is not None
    existing = data["shared_accounts"].get(account_key)
    dispatches = existing.get("dispatches", []) if isinstance(existing, dict) and isinstance(existing.get("dispatches"), list) else []
    entry = {
        "channel": channel,
        "account": account_ident,
        "tier": args.tier,
        "min_gap_hours": args.min_gap_hours,
        "max_per_7d": args.max_per_7d,
        "notes": (args.notes or "").strip() or None,
        "updated_at": utc_now(),
        "dispatches": dispatches,
    }
    data["shared_accounts"][account_key] = entry
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "shared_locks_file": str(lp),
        "account_key": account_key,
        "policy": entry,
    }


def cmd_account_pacing_clear(args: argparse.Namespace) -> dict:
    if not args.channel_locks:
        fail("--channel-locks <path> is required for 'account-pacing-clear'")
    account_key = normalize_account_key(args.channel, args.account)
    data, lp = load_shared_manifest(args.channel_locks)
    assert lp is not None
    removed = data["shared_accounts"].pop(account_key, None) is not None
    if lp.is_file():
        lp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "shared_locks_file": str(lp),
        "account_key": account_key,
        "removed": removed,
    }


def cmd_channel_set(args: argparse.Namespace) -> dict:
    channel = args.channel.strip().lower()
    if channel not in CHANNELS:
        fail(f"Unsupported channel '{channel}'; expected one of {CHANNELS}")
    if args.state not in CHANNEL_STATES:
        fail(f"Unsupported state '{args.state}'; expected one of {CHANNEL_STATES}")
    until = validate_strict_date(args.until) if args.until else None
    if until and args.state != "paused":
        fail("--until is only valid when --state is 'paused'")
    reason = args.reason.strip() if args.reason else None
    if args.state in ("paused", "disabled") and not reason:
        fail(f"--reason is required when setting channel '{channel}' to '{args.state}'")

    if args.scope == "shared":
        if not args.channel_locks:
            fail("--channel-locks <path> is required when --scope is 'shared'")
        saved = save_shared_lock(args.channel_locks, channel, args.state, reason, until)
        return {
            "ok": True,
            "scope": "shared",
            "channel": channel,
            "shared_locks_file": str(Path(args.channel_locks).expanduser().resolve()),
            "entry": saved,
        }

    if args.scope == "both":
        if not args.workspace or not args.channel_locks:
            fail("Both --workspace and --channel-locks <path> are required when --scope is 'both'")
        saved_shared = save_shared_lock(args.channel_locks, channel, args.state, reason, until)
        path = db_path_for(args.workspace, args.profile)
        now = utc_now()
        with closing(connect_db(path, create=False)) as conn:
            conn.execute(
                """
                INSERT INTO channel_settings (channel, state, reason, until, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(channel) DO UPDATE SET
                    state = excluded.state,
                    reason = excluded.reason,
                    until = excluded.until,
                    updated_at = excluded.updated_at
                """,
                (channel, args.state, reason if args.state != "enabled" else None, until, now),
            )
            conn.commit()
            resolved = resolve_channels(conn, args.channel_locks)
        return {
            "ok": True,
            "scope": "both",
            "channel": channel,
            "shared_locks_file": str(Path(args.channel_locks).expanduser().resolve()),
            "shared_entry": saved_shared,
            "effective": resolved[channel],
        }

    if not args.workspace:
        fail("--workspace is required when --scope is 'local'")
    path = db_path_for(args.workspace, args.profile)
    now = utc_now()
    with closing(connect_db(path, create=False)) as conn:
        conn.execute(
            """
            INSERT INTO channel_settings (channel, state, reason, until, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(channel) DO UPDATE SET
                state = excluded.state,
                reason = excluded.reason,
                until = excluded.until,
                updated_at = excluded.updated_at
            """,
            (channel, args.state, reason if args.state != "enabled" else None, until, now),
        )
        conn.commit()
        resolved = resolve_channels(conn, args.channel_locks)
    return {"ok": True, "scope": "local", "channel": channel, "effective": resolved[channel]}


def cmd_status(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'status'")
    path = db_path_for(args.workspace, args.profile)
    with closing(connect_db(path, create=False)) as conn:
        prof = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if not prof:
            fail("Ledger profile missing; run 'init'")
        since = (datetime.now(timezone.utc) - timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = conn.execute(
            "SELECT * FROM dispatches WHERE created_at >= ? ORDER BY updated_at DESC",
            (since,),
        ).fetchall()
        by_status: dict[str, int] = {}
        by_channel: dict[str, int] = {}
        recent = []
        for r in rows:
            by_status[r["status"]] = by_status.get(r["status"], 0) + 1
            by_channel[r["channel"]] = by_channel.get(r["channel"], 0) + 1
            if len(recent) < 20:
                recent.append(dict(r))
        channels = resolve_channels(conn, args.channel_locks)
    acc_path, acc_exists, bindings, _, bound, unbound = resolve_account_bindings(args.workspace, args.profile)
    shared_accounts = load_shared_accounts(args.channel_locks)
    shared_pacing: dict[str, dict] = {}
    for ch in CHANNELS:
        pacing = evaluate_account_pacing(shared_accounts, ch, bindings[ch])
        if pacing is not None:
            channels[ch]["account_pacing"] = pacing
            shared_pacing[ch] = pacing
    return {
        "ok": True,
        "db_path": str(path),
        "accounts_file": str(acc_path) if acc_path else None,
        "accounts_file_exists": acc_exists,
        "project": prof["project"],
        "origin": prof["origin"],
        "channels": channels,
        "bound_channels": bound,
        "unbound_channels": unbound,
        "accounts": bindings,
        "shared_account_pacing": shared_pacing,
        "window_days": args.days,
        "counts_by_status": by_status,
        "counts_by_channel": by_channel,
        "recent_dispatches": recent,
    }


def cmd_check_candidate(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'check-candidate'")
    topic_key = normalize_slug(args.topic_key, "topic-key")
    norm_url = canonical_url_key(args.url) if args.url else None
    cooldown_days = max(0, int(args.cooldown_days))
    since = (datetime.now(timezone.utc) - timedelta(days=cooldown_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = db_path_for(args.workspace, args.profile)
    with closing(connect_db(path, create=False)) as conn:
        channels = resolve_channels(conn, args.channel_locks)
        placeholders = ",".join("?" for _ in ACTIVE_COOLDOWN_STATUSES)
        params: list[object] = [*ACTIVE_COOLDOWN_STATUSES, since, topic_key]
        where = f"status IN ({placeholders}) AND created_at >= ? AND (topic_key = ?"
        if norm_url:
            where += " OR normalized_url = ?"
            params.append(norm_url)
        where += ")"
        if args.channel:
            where += " AND channel = ?"
            params.append(args.channel)
        if getattr(args, "format", None) and args.format.strip():
            where += " AND format = ?"
            params.append(args.format.strip().lower())
        if args.locale:
            where += " AND locale = ?"
            params.append(args.locale)
        matches = [
            dict(r)
            for r in conn.execute(f"SELECT * FROM dispatches WHERE {where} ORDER BY created_at DESC", params).fetchall()
        ]

    reasons = []
    account_pacing = None
    if args.channel:
        if not channels[args.channel]["allowed"]:
            info = channels[args.channel]
            reasons.append(f"channel '{args.channel}' is {info['effective_state']} ({info['source']}): {info['reason']}")
        _, _, bindings, _, _, _ = resolve_account_bindings(args.workspace, args.profile)
        account_pacing = evaluate_account_pacing(load_shared_accounts(args.channel_locks), args.channel, bindings.get(args.channel))
        if account_pacing and account_pacing["cooling_down"]:
            reasons.extend(account_pacing["blocking_reasons"])
    if matches:
        reasons.append(f"candidate already covered within {cooldown_days}d cooldown ({len(matches)} matching dispatch(es))")
    return {
        "ok": True,
        "eligible": len(reasons) == 0,
        "topic_key": topic_key,
        "normalized_url": norm_url,
        "cooldown_days": cooldown_days,
        "reasons": reasons,
        "matching_dispatches": matches,
        "account_pacing": account_pacing,
        "enabled_channels": [ch for ch, info in channels.items() if info["allowed"]],
    }


def _enforce_pack_media_gate(pack_dir_str: str | None, channel: str, fmt: str) -> None:
    if not pack_dir_str:
        return
    pack_file = Path(pack_dir_str).expanduser().resolve() / "pack.json"
    if not pack_file.is_file():
        return
    try:
        pack = json.loads(pack_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Cannot verify fail-closed media gate: invalid JSON in {pack_file}: {exc}")
    assets = pack.get("media", {}).get("assets", []) if isinstance(pack, dict) else []
    if not isinstance(assets, list):
        assets = []
    pair = (channel, fmt.strip().lower())

    if channel == "xiaohongshu" and isinstance(pack, dict):
        eff_locales = pack.get("audience_locales")
        if not isinstance(eff_locales, list) or not eff_locales:
            cl = str(pack.get("content_language") or "").strip()
            eff_locales = [cl] if cl else []
        if eff_locales and not any(isinstance(x, str) and x.strip().lower().startswith("zh") for x in eff_locales):
            fail(
                f"Fail-closed market-routing gate blocked send-pending for '{channel}/{fmt}': "
                f"{pack_file} has no 'zh*' locale in audience_locales/content_language ({eff_locales})"
            )

    def _asset_clean_for_channel(asset: dict) -> bool:
        if channel in ("tiktok", "instagram", "xiaohongshu") and asset.get("ocr_domain_free") is False:
            return False
        if channel == "xiaohongshu":
            if asset.get("qr_free") is False or asset.get("has_qr_code") is True:
                return False
            loc = str(asset.get("locale") or "").strip().lower()
            if loc and not loc.startswith("zh"):
                return False
        return True

    def _asset_audio_ok(asset: dict) -> bool:
        amode = str(asset.get("audio_mode") or "embedded").strip().lower()
        if amode == "muted-native":
            return pair in (("x", "native-video"), ("threads", "native-video"))
        if amode == "platform-native":
            return pair in (("tiktok", "video"), ("instagram", "reels"), ("youtube", "shorts"), ("youtube", "long-to-shorts"))
        if amode != "embedded":
            return False
        # Strict gate: embedded audio mode cannot pass if has_audio is explicitly false
        return asset.get("has_audio") is not False

    if pair in VIDEO_REQUIRED_DISPATCHES:
        if pair == ("youtube", "video"):
            required_video_tiers = ("video_16x9",)
        elif pair in (("youtube", "shorts"), ("youtube", "long-to-shorts")):
            required_video_tiers = ("video_9x16",)
        else:
            required_video_tiers = ("video_9x16", "video_4x5", "video_16x9")
        ok_video = any(
            isinstance(a, dict)
            and a.get("tier") in required_video_tiers
            and bool(a.get("qa_passed"))
            and _asset_audio_ok(a)
            and _asset_clean_for_channel(a)
            for a in assets
        )
        if not ok_video:
            tier_label = "/".join(required_video_tiers)
            fail(
                f"Fail-closed media gate blocked send-pending for '{channel}/{fmt}': "
                f"{pack_file} has no qa_passed=true audio-valid channel-clean {tier_label} asset"
            )
    elif pair in STILL_REQUIRED_DISPATCHES:
        ok_still = any(
            isinstance(a, dict)
            and a.get("tier") in ("pin_2x3", "stills")
            and bool(a.get("qa_passed"))
            and _asset_clean_for_channel(a)
            for a in assets
        )
        if not ok_still:
            fail(
                f"Fail-closed media gate blocked send-pending for '{channel}/{fmt}': "
                f"{pack_file} has no qa_passed=true channel-clean pin_2x3/stills asset"
            )


def cmd_record_dispatch(args: argparse.Namespace) -> dict:
    if not args.workspace:
        fail("--workspace is required for 'record-dispatch'")
    if args.channel not in CHANNELS:
        fail(f"Unsupported channel '{args.channel}'; expected one of {CHANNELS}")
    if args.status not in DISPATCH_STATUSES:
        fail(f"Unsupported status '{args.status}'; expected one of {DISPATCH_STATUSES}")

    fmt = (args.format or "").strip().lower()
    canonical_url = (args.canonical_url or "").strip()
    if args.status == "skipped":
        if not fmt:
            fmt = "skipped"
    else:
        if not fmt:
            fail("--format is required unless --status is 'skipped'")
        if not canonical_url:
            fail("--canonical-url is required unless --status is 'skipped'")

    dispatch_key = normalize_slug(args.dispatch_key, "dispatch-key")
    topic_key = normalize_slug(args.topic_key, "topic-key")
    norm_url = canonical_url_key(canonical_url) if canonical_url else ""
    path = db_path_for(args.workspace, args.profile)
    now = utc_now()

    with closing(connect_db(path, create=False)) as conn:
        channels = resolve_channels(conn, args.channel_locks)
        if (
            args.status in ("drafted", "ready-for-review", "send-pending", "published", "verified-public")
            and not channels[args.channel]["allowed"]
            and not getattr(args, "allow_paused_reconcile", False)
        ):
            info = channels[args.channel]
            fail(
                f"Cannot record '{args.status}' on '{args.channel}': channel is {info['effective_state']} "
                f"({info['source']}): {info['reason']}"
            )

        if args.status == "send-pending":
            bound_entry = _enforce_account_binding_gate(args.workspace, args.profile, args.channel)
            prof_check = conn.execute("SELECT project FROM profile WHERE id = 1").fetchone()
            cur_project = prof_check["project"] if prof_check else args.profile
            pacing = evaluate_account_pacing(
                load_shared_accounts(args.channel_locks),
                args.channel,
                bound_entry,
                exclude_dispatch_key=dispatch_key,
                exclude_project=cur_project,
            )
            if pacing and pacing["cooling_down"]:
                fail(
                    f"Fail-closed shared-account pacing gate blocked send-pending for '{args.channel}': "
                    f"{'; '.join(pacing['blocking_reasons'])}. "
                    f"Next eligible at {pacing['next_eligible_at']}."
                )
            _enforce_pack_media_gate(args.pack_dir, args.channel, fmt)

        existing = conn.execute("SELECT * FROM dispatches WHERE dispatch_key = ?", (dispatch_key,)).fetchone()
        if existing is None:
            if args.status not in ALLOWED_NEW_DISPATCHES:
                fail(
                    f"New dispatch '{dispatch_key}' cannot start at '{args.status}'; "
                    f"must start at one of {sorted(ALLOWED_NEW_DISPATCHES)} (reserve send-pending before publishing)."
                )
            conn.execute(
                """
                INSERT INTO dispatches (
                    dispatch_key, topic_key, channel, format, locale, canonical_url, normalized_url,
                    status, pack_dir, post_id, post_url, verified_logged_out,
                    notes, published_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dispatch_key,
                    topic_key,
                    args.channel,
                    fmt,
                    args.locale,
                    canonical_url,
                    norm_url,
                    args.status,
                    args.pack_dir,
                    args.post_id,
                    args.post_url,
                    args.verified_logged_out,
                    args.notes,
                    None,
                    now,
                    now,
                ),
            )
        else:
            if args.channel != existing["channel"]:
                fail(
                    f"Dispatch '{dispatch_key}' belongs to channel '{existing['channel']}', "
                    f"cannot update with channel '{args.channel}'"
                )
            prev_status = existing["status"]
            if args.status not in ALLOWED_TRANSITIONS.get(prev_status, set()):
                fail(f"Invalid dispatch transition for '{dispatch_key}': '{prev_status}' -> '{args.status}'")
            if args.status in ("published", "verified-public") and not (
                args.post_url or existing["post_url"] or args.post_id or existing["post_id"]
            ):
                fail(f"Status '{args.status}' requires --post-url or --post-id evidence")
            effective_vlo = (
                args.verified_logged_out if args.verified_logged_out is not None else existing["verified_logged_out"]
            )
            if args.status == "verified-public" and effective_vlo != 1:
                fail(
                    "Status 'verified-public' requires confirmed logged-out/incognito visibility "
                    "(--verified-logged-out 1); keep status 'published' with --verified-logged-out 0 when blocked by login wall"
                )
            published_at = existing["published_at"]
            if args.status == "published" and not published_at:
                published_at = now
            conn.execute(
                """
                UPDATE dispatches SET
                    status = ?,
                    format = COALESCE(?, format),
                    pack_dir = COALESCE(?, pack_dir),
                    post_id = COALESCE(?, post_id),
                    post_url = COALESCE(?, post_url),
                    verified_logged_out = COALESCE(?, verified_logged_out),
                    notes = COALESCE(?, notes),
                    published_at = ?,
                    updated_at = ?
                WHERE dispatch_key = ?
                """,
                (
                    args.status,
                    fmt if fmt else None,
                    args.pack_dir,
                    args.post_id,
                    args.post_url,
                    args.verified_logged_out,
                    args.notes,
                    published_at,
                    now,
                    dispatch_key,
                ),
            )
        conn.commit()
        saved = dict(conn.execute("SELECT * FROM dispatches WHERE dispatch_key = ?", (dispatch_key,)).fetchone())
        prof_row = conn.execute("SELECT project FROM profile WHERE id = 1").fetchone()
        project_slug = prof_row["project"] if prof_row else args.profile
    if args.channel_locks and args.status in (*ACTIVE_COOLDOWN_STATUSES, "failed", "removed"):
        _, _, bindings, _, _, _ = resolve_account_bindings(args.workspace, args.profile)
        sync_ts = saved.get("published_at") or now
        sync_shared_account_dispatch(
            args.channel_locks,
            args.channel,
            bindings.get(args.channel),
            project=project_slug,
            dispatch_key=dispatch_key,
            status=args.status,
            timestamp=sync_ts,
        )
    return {"ok": True, "dispatch": saved}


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


def cmd_tag_url(args: argparse.Namespace) -> dict:
    tagged, warnings = build_tagged_url(
        args.url,
        args.channel,
        medium=args.medium,
        campaign=args.campaign,
        content=args.content,
        term=args.term,
    )
    return {
        "ok": True,
        "channel": args.channel.strip().lower(),
        "utm_source": CHANNEL_UTM_SOURCE[args.channel.strip().lower()],
        "canonical_url": canonical_url_key(args.url),
        "tagged_url": tagged,
        "warnings": warnings,
    }


def cmd_verify_urls(args: argparse.Namespace) -> tuple[dict, int]:
    results = [verify_single_url(u, args.timeout) for u in args.urls]
    all_ok = all(r["ok"] for r in results)
    return {"ok": all_ok, "checked_at": utc_now(), "results": results}, (0 if all_ok else 1)


def _parse_verified_urls(raw: object) -> dict[str, int]:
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


def validate_pack_data(pack: dict, pack_path: Path | None = None, strict_media: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(pack, dict):
        return {"ok": False, "errors": ["pack.json root must be a JSON object"], "warnings": []}

    if pack.get("schema") != "opc-promo-pack/v1":
        errors.append(f"schema must be 'opc-promo-pack/v1', got '{pack.get('schema')}'")

    for req in ("project", "brand_name", "topic_key", "title", "content_language", "primary_url", "key_facts", "media"):
        if not pack.get(req):
            errors.append(f"Missing required field: '{req}'")

    if "search_brand" in pack and pack.get("search_brand") is not None:
        sb = pack.get("search_brand")
        if not isinstance(sb, str) or not sb.strip():
            errors.append("search_brand must be a non-empty string when provided")
        else:
            sb_clean = sb.strip()
            sb_low = sb_clean.lower()
            known_hosts = set()
            for u in [pack.get("primary_url", ""), *(_parse_verified_urls(pack.get("verified_urls")).keys())]:
                h = urllib.parse.urlparse(str(u)).netloc.lower()
                if h:
                    known_hosts.add(h)
                    if h.startswith("www."):
                        known_hosts.add(h[4:])
            if DOMAIN_TOKEN_RE.search(sb_clean) or any(
                h and "." in h and re.search(rf"(?<![@\w/]){re.escape(h)}(?![\w-])", sb_low) for h in known_hosts
            ):
                errors.append(
                    f"search_brand '{sb_clean}' must be a domain-free searchable token (no URLs or .com/TLD domains)"
                )

    raw_text = json.dumps(pack, ensure_ascii=False)
    if PLACEHOLDER_RE.search(raw_text):
        errors.append("pack.json contains unresolved placeholder tokens (TODO/TBD/{{...}}/<url>)")

    verified = _parse_verified_urls(pack.get("verified_urls"))
    if not verified:
        errors.append("verified_urls is missing or empty")
    else:
        non_200 = [u for u, st in verified.items() if st != 200]
        if non_200:
            errors.append(f"verified_urls contains non-200 URL(s): {', '.join(non_200)}")

    primary_url = str(pack.get("primary_url", "")).strip()
    if primary_url and normalize_url(primary_url) not in verified:
        errors.append(f"primary_url '{primary_url}' must appear in verified_urls with status 200")
    if primary_url and has_utm_params(primary_url):
        warnings.append(
            "primary_url contains utm_* query params; keep pack.json URLs canonical/UTM-free and append utm_source=<channel> in platform dispatches"
        )
    utm_verified = [u for u in verified if has_utm_params(u)]
    if utm_verified:
        warnings.append(
            f"verified_urls contains utm_* query params ({', '.join(utm_verified)}); prefer canonical UTM-free URLs in pack.json"
        )

    key_facts = pack.get("key_facts")
    if not isinstance(key_facts, list) or len(key_facts) < 2:
        errors.append("key_facts must be an array with at least 2 concrete verified facts")

    target_channels = pack.get("target_channels")
    if target_channels is not None:
        if not isinstance(target_channels, list) or not target_channels:
            errors.append("target_channels must be a non-empty list when provided")
        else:
            invalid_ch = [c for c in target_channels if c not in CHANNELS]
            if invalid_ch:
                errors.append(f"Unsupported target_channels: {invalid_ch}")

    audience_locales = pack.get("audience_locales")
    effective_locales: list[str] = []
    if audience_locales is not None:
        if (
            not isinstance(audience_locales, list)
            or not audience_locales
            or any(not isinstance(x, str) or not x.strip() for x in audience_locales)
        ):
            errors.append("audience_locales must be a non-empty list of non-empty locale strings when provided")
        else:
            effective_locales = [x.strip() for x in audience_locales]
    else:
        cl = str(pack.get("content_language") or "").strip()
        if cl:
            effective_locales = [cl]

    if target_channels and "xiaohongshu" in target_channels and effective_locales:
        if not any(loc.lower().startswith("zh") for loc in effective_locales):
            errors.append(
                "xiaohongshu is in target_channels while audience_locales contains no 'zh*' locale "
                "(skip Xiaohongshu or run an independent Chinese-audience topic pack instead of force-translating)"
            )

    creative = pack.get("creative")
    if creative is not None:
        if not isinstance(creative, dict):
            errors.append("creative must be a JSON object when provided")
        else:
            arch = creative.get("archetype")
            if arch is not None and str(arch).strip().lower() not in CREATIVE_ARCHETYPES:
                errors.append(f"creative.archetype must be one of {CREATIVE_ARCHETYPES}, got '{arch}'")

    media = pack.get("media") if isinstance(pack.get("media"), dict) else {}
    assets = media.get("assets") if isinstance(media.get("assets"), list) else []
    shotlist = media.get("shotlist") if isinstance(media.get("shotlist"), list) else []
    if not assets:
        errors.append("media.assets must contain at least one asset entry (use tier 'plan_only' or 'blocked' when unrendered)")

    has_plan_only = False
    qa_passed_count = 0
    for idx, asset in enumerate(assets):
        if not isinstance(asset, dict):
            errors.append(f"media.assets[{idx}] must be an object")
            continue
        tier = asset.get("tier")
        if tier not in MEDIA_TIERS:
            errors.append(f"media.assets[{idx}].tier must be one of {MEDIA_TIERS}, got '{tier}'")
            continue
        amode = asset.get("audio_mode")
        if amode is not None and str(amode).strip().lower() not in AUDIO_MODES:
            errors.append(f"media.assets[{idx}].audio_mode must be one of {AUDIO_MODES}, got '{amode}'")
        qa_ok = bool(asset.get("qa_passed", False))
        apath = asset.get("path")
        if tier in ("plan_only", "blocked"):
            if tier == "plan_only":
                has_plan_only = True
            if qa_ok:
                errors.append(f"media.assets[{idx}] has tier '{tier}' so qa_passed must be false")
            if apath:
                errors.append(f"media.assets[{idx}] has tier '{tier}' so path must be empty/omitted")
        else:
            if not apath:
                errors.append(f"media.assets[{idx}] has rendered tier '{tier}' but is missing path")
            elif strict_media and pack_path is not None:
                fp = Path(str(apath))
                if not fp.is_absolute():
                    fp = pack_path.parent / fp
                if not fp.is_file():
                    errors.append(f"media.assets[{idx}].path does not exist on disk: {fp}")
            if qa_ok:
                qa_passed_count += 1
            else:
                warnings.append(f"media.assets[{idx}] ({tier}) has qa_passed=false; fail-closed gate blocks live publishing of this asset")

    if has_plan_only and not shotlist:
        errors.append("media.shotlist is required when any media asset uses tier 'plan_only'")
    if strict_media and qa_passed_count == 0:
        errors.append("--strict-media requires at least one media asset with qa_passed=true")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "verified_url_count": len(verified),
            "fact_count": len(key_facts) if isinstance(key_facts, list) else 0,
            "asset_count": len(assets),
            "qa_passed_asset_count": qa_passed_count,
        },
    }


def cmd_validate_pack(args: argparse.Namespace) -> tuple[dict, int]:
    pack_path = Path(args.file).expanduser().resolve()
    if not pack_path.is_file():
        fail(f"Pack file not found: {pack_path}")
    try:
        pack = json.loads(pack_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {pack_path}: {exc}")
    res = validate_pack_data(pack, pack_path=pack_path, strict_media=args.strict_media)
    return res, (0 if res["ok"] else 1)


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


def _analyze_video_motion(
    ffmpeg_bin: str,
    media_path: Path,
    duration: float,
    fps: float | None,
) -> dict | None:
    """Detect interleaved frame-drop stutter and linear-blend ghosting (e.g. ffmpeg 'framerate' upsampling)."""
    if duration < 1.2:
        return None

    w, h = 320, 180
    fsz = w * h
    stride = 7  # prime stride avoids row alignment artifacts (~8,200 px/frame)

    if duration <= 6.0:
        starts = [max(0.0, duration * 0.12)]
        win_sec = min(2.5, max(1.0, duration * 0.76))
    else:
        win_sec = 2.0
        n_win = min(6, max(3, int(duration // 8)))
        starts = [duration * (0.08 + 0.76 * i / (n_win - 1)) for i in range(n_win)]

    dup_ratios: list[float] = []
    osc_ratios: list[float] = []
    low_d2_fracs: list[float] = []

    for st in starts:
        proc = subprocess.run(
            [
                ffmpeg_bin,
                "-v",
                "error",
                "-ss",
                f"{st:.2f}",
                "-t",
                f"{win_sec:.2f}",
                "-i",
                str(media_path),
                "-vf",
                f"scale={w}:{h}:flags=area,format=gray",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "gray",
                "-",
            ],
            capture_output=True,
        )
        if proc.returncode != 0:
            continue
        buf = proc.stdout
        n = len(buf) // fsz
        if n < 12:
            continue
        fs = [buf[i * fsz : (i + 1) * fsz : stride] for i in range(n)]
        d1 = [sum(abs(a - b) for a, b in zip(fs[i], fs[i + 1])) / len(fs[i]) for i in range(n - 1)]
        moving_indices = [i for i, v in enumerate(d1) if v >= 0.18]
        if len(moving_indices) < max(6, int(0.15 * len(d1))):
            continue

        # Exclude intentional static holds (>= 10 consecutive near-identical frames) and leading/trailing pauses
        first_m, last_m = moving_indices[0], moving_indices[-1]
        is_hold = [False] * len(d1)
        idx = first_m
        while idx <= last_m:
            if d1[idx] < 0.08:
                run_start = idx
                while idx <= last_m and d1[idx] < 0.08:
                    idx += 1
                if idx - run_start >= 10:
                    for k in range(run_start, idx):
                        is_hold[k] = True
            else:
                idx += 1

        active_span = [d1[k] for k in range(first_m, last_m + 1) if not is_hold[k]]
        if len(active_span) >= 10:
            near_dup = sum(1 for v in active_span if v < 0.08)
            dup_ratios.append(near_dup / len(active_span))

        # Temporal 2nd-derivative oscillation ratio: linear alpha-blending yields near-zero d2 inside keyframe gaps and sharp spikes on keyframes
        med_d1 = statistics.median(d1[i] for i in moving_indices)
        ratios: list[float] = []
        for i in range(1, n - 1):
            if d1[i - 1] < 0.18 or d1[i] < 0.18:
                continue
            if d1[i - 1] > 3.0 * med_d1 or d1[i] > 3.0 * med_d1:
                continue
            m1 = 0.5 * (d1[i - 1] + d1[i])
            d2 = sum(abs(a + c - 2 * b) for a, b, c in zip(fs[i - 1], fs[i], fs[i + 1])) / len(fs[i])
            ratios.append(d2 / m1)

        if len(ratios) >= 12:
            sr = sorted(ratios)
            p15 = sr[int(0.15 * len(sr))]
            p85 = sr[int(0.85 * len(sr))]
            osc_ratios.append(p85 / max(p15, 0.01))
            low_d2_fracs.append(sum(1 for r in ratios if r < 0.45) / len(ratios))

    if not dup_ratios and not osc_ratios:
        return {"sampled_windows": len(starts), "active_windows": 0}

    med_dup = round(statistics.median(dup_ratios), 3) if dup_ratios else 0.0
    max_dup = round(max(dup_ratios), 3) if dup_ratios else 0.0
    eff_fps = round(fps * (1.0 - med_dup), 2) if (fps and dup_ratios) else None
    med_osc = round(statistics.median(osc_ratios), 2) if osc_ratios else None
    max_osc = round(max(osc_ratios), 2) if osc_ratios else None
    max_low_d2 = round(max(low_d2_fracs), 3) if low_d2_fracs else None
    return {
        "sampled_windows": len(starts),
        "active_windows": max(len(dup_ratios), len(osc_ratios)),
        "median_dup_ratio": med_dup,
        "max_dup_ratio": max_dup,
        "effective_active_fps": eff_fps,
        "median_blend_oscillation": med_osc,
        "max_blend_oscillation": max_osc,
        "max_low_d2_frac": max_low_d2,
    }


SCDET_TIME_RE = re.compile(r"lavfi\.scd\.time:\s*([0-9.]+)")
SIL_START_RE = re.compile(r"silence_start:\s*([0-9.]+)")
SIL_END_RE = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")
EBUR_I_RE = re.compile(r"^\s*I:\s*(-?[0-9.]+)\s+LUFS", re.M)
EBUR_TP_RE = re.compile(r"^\s*Peak:\s*(-?[0-9.]+)\s+dBFS", re.M)


def _analyze_video_pacing(ffmpeg_bin: str, media_path: Path, duration: float) -> dict | None:
    """Measure real visual cut rhythm (cut count, first cut, avg & max shot duration) via ffmpeg scdet."""
    if duration < 1.5:
        return None
    proc = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-i",
            str(media_path),
            "-vf",
            "scale=320:-2:flags=area,scdet=t=11.0",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    raw_times = [float(m.group(1)) for m in SCDET_TIME_RE.finditer(proc.stderr)]
    # Debounce rapid flash/transition multi-frame detections within 0.35s
    cuts: list[float] = []
    for t in raw_times:
        if t < 0.25 or t > duration - 0.20:
            continue
        if not cuts or (t - cuts[-1]) >= 0.35:
            cuts.append(round(t, 2))
    boundaries = [0.0, *cuts, duration]
    shots = [round(boundaries[i + 1] - boundaries[i], 2) for i in range(len(boundaries) - 1)]
    return {
        "cut_count": len(cuts),
        "cut_times_sec": cuts,
        "first_cut_sec": cuts[0] if cuts else None,
        "avg_shot_sec": round(sum(shots) / len(shots), 2) if shots else round(duration, 2),
        "max_shot_sec": round(max(shots), 2) if shots else round(duration, 2),
    }


def _analyze_audio_qa(ffmpeg_bin: str, media_path: Path, duration: float) -> dict | None:
    """Measure dead-air ratio, longest internal silence, trailing silence, and EBU R128 loudness."""
    if duration < 1.0:
        return None
    proc_sil = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-i",
            str(media_path),
            "-vn",
            "-af",
            "silencedetect=noise=-38dB:d=0.18",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    silences: list[tuple[float, float, float]] = []
    if proc_sil.returncode == 0:
        cur_start: float | None = None
        for line in proc_sil.stderr.splitlines():
            ms = SIL_START_RE.search(line)
            if ms:
                cur_start = float(ms.group(1))
                continue
            me = SIL_END_RE.search(line)
            if me:
                end_s = float(me.group(1))
                dur_s = float(me.group(2))
                st_s = cur_start if cur_start is not None else max(0.0, end_s - dur_s)
                silences.append((st_s, end_s, dur_s))
                cur_start = None
        if cur_start is not None:
            silences.append((cur_start, duration, max(0.0, duration - cur_start)))

    total_sil = sum(d for _, _, d in silences)
    trailing_sil = 0.0
    internal_durs: list[float] = []
    for st_s, end_s, dur_s in silences:
        if end_s >= duration - 0.12:
            trailing_sil = max(trailing_sil, dur_s)
        elif st_s > 0.15:
            internal_durs.append(dur_s)

    proc_loud = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-i",
            str(media_path),
            "-vn",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    lufs = None
    peak_db = None
    if proc_loud.returncode == 0:
        mi = EBUR_I_RE.findall(proc_loud.stderr)
        mp = EBUR_TP_RE.findall(proc_loud.stderr)
        if mi:
            lufs = float(mi[-1])
        if mp:
            peak_db = float(mp[-1])

    return {
        "integrated_lufs": lufs,
        "true_peak_dbtp": peak_db,
        "silence_ratio": round(min(1.0, total_sil / max(0.1, duration)), 3),
        "max_internal_silence_sec": round(max(internal_durs), 2) if internal_durs else 0.0,
        "trailing_silence_sec": round(trailing_sil, 2),
    }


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
        ratio = round(w / h, 3) if h else 0
        aspect = (
            "2:3"
            if abs(ratio - (2 / 3)) < 0.03
            else (
                "3:4"
                if abs(ratio - (3 / 4)) < 0.03
                else (
                    "4:5"
                    if abs(ratio - (4 / 5)) < 0.03
                    else (
                        "9:16"
                        if abs(ratio - (9 / 16)) < 0.03
                        else ("16:9" if abs(ratio - (16 / 9)) < 0.03 else ("1:1" if abs(ratio - 1.0) < 0.03 else f"{w}x{h}"))
                    )
                )
            )
        )
        return {
            "ok": True,
            "kind": "image",
            "file": str(media_path),
            "bytes": media_path.stat().st_size,
            "width": w,
            "height": h,
            "aspect": aspect,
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
            "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,r_frame_rate,bit_rate",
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
    raw_br = vstream.get("bit_rate") or data.get("format", {}).get("bit_rate")
    video_bitrate_kbps: int | None = None
    if raw_br is not None:
        try:
            video_bitrate_kbps = int(round(float(raw_br) / 1000.0))
        except (TypeError, ValueError):
            video_bitrate_kbps = None
    is_image = suffix in (".jpg", ".jpeg", ".webp")
    ratio = width / height if height else 0
    aspect = (
        "9:16"
        if abs(ratio - (9 / 16)) < 0.03
        else (
            "16:9"
            if abs(ratio - (16 / 9)) < 0.03
            else (
                "2:3"
                if abs(ratio - (2 / 3)) < 0.03
                else (
                    "3:4"
                    if abs(ratio - (3 / 4)) < 0.03
                    else ("4:5" if abs(ratio - (4 / 5)) < 0.03 else ("1:1" if abs(ratio - 1.0) < 0.03 else f"{width}x{height}"))
                )
            )
        )
    )

    warnings = []
    motion_qa: dict | None = None
    pacing_qa: dict | None = None
    audio_qa: dict | None = None
    probe_audio_mode = str(getattr(args, "audio_mode", None) or "embedded").strip().lower()
    continuous_shot = bool(getattr(args, "continuous_shot", False))
    probe_profile = str(getattr(args, "media_profile", None) or "auto").strip().lower()
    is_short_profile = (
        probe_profile == "short"
        or (probe_profile == "auto" and not is_image and duration <= 45.0 and aspect in ("9:16", "4:5", "1:1"))
    )

    if not is_image:
        if codec != "h264":
            warnings.append(f"Video codec is '{codec}' (recommend 'h264')")
        if pix_fmt != "yuv420p":
            warnings.append(f"Pixel format is '{pix_fmt}' (recommend 'yuv420p')")
        if astream is None and probe_audio_mode == "embedded":
            warnings.append(
                "Video has no audio stream (embed voiceover/curated audio, or explicitly pass --audio-mode muted-native|platform-native)"
            )
        if duration < 4.0:
            warnings.append(f"Video duration is very short ({duration:.2f}s)")
        if fps is not None and fps < 23.9:
            warnings.append(f"Video frame rate is {fps} fps (recommend true 24–30+ fps capture)")
        ffmpeg_bin_qa = shutil.which("ffmpeg")
        if ffmpeg_bin_qa and duration >= 1.2:
            motion_qa = _analyze_video_motion(ffmpeg_bin_qa, media_path, duration, fps)
            if motion_qa and motion_qa.get("active_windows", 0) > 0:
                med_dup = float(motion_qa.get("median_dup_ratio") or 0.0)
                max_dup = float(motion_qa.get("max_dup_ratio") or 0.0)
                eff_fps = motion_qa.get("effective_active_fps")
                if med_dup >= 0.30 or max_dup >= 0.45:
                    warnings.append(
                        f"Interleaved duplicate/dropped frames detected during active motion "
                        f"(effective ~{eff_fps} fps vs {fps} fps container; median dup {med_dup:.0%}, max {max_dup:.0%}) "
                        "— capture true 1:1 24–30 fps frames instead of stretching low-FPS captures"
                    )
                med_osc = motion_qa.get("median_blend_oscillation")
                max_osc = motion_qa.get("max_blend_oscillation")
                max_low_d2 = float(motion_qa.get("max_low_d2_frac") or 0.0)
                if med_osc is not None and (med_osc >= 1.95 or (max_osc is not None and max_osc >= 2.35 and max_low_d2 >= 0.10)):
                    warnings.append(
                        f"Periodic frame-blending ghosting/judder detected "
                        f"(temporal oscillation median={med_osc:.2f}, max={max_osc:.2f}) "
                        "— remove ffmpeg 'framerate' linear alpha-blending and capture true 1:1 24–30 fps source frames"
                    )
                if video_bitrate_kbps is not None and width * height >= 1280 * 720 and video_bitrate_kbps < 400:
                    warnings.append(
                        f"Video bitrate is critically low ({video_bitrate_kbps} kbps for {width}x{height} motion footage)"
                    )

            pacing_qa = _analyze_video_pacing(ffmpeg_bin_qa, media_path, duration)
            if is_short_profile and pacing_qa and not continuous_shot:
                if duration > 8.0 and pacing_qa["cut_count"] == 0:
                    warnings.append(
                        f"Short-form pacing warning: 0 visual cuts detected in {duration:.1f}s "
                        "(add kinetic cuts/reveals every 1.2–2.8s, or pass --continuous-shot for single-take live UI interactions)"
                    )
                elif pacing_qa["max_shot_sec"] > 4.2:
                    warnings.append(
                        f"Short-form pacing warning: longest shot is {pacing_qa['max_shot_sec']:.2f}s (> 4.2s risks feed swipe-away; keep shots punchy at 1.0–3.2s)"
                    )
                elif pacing_qa["cut_count"] >= 1 and pacing_qa["avg_shot_sec"] > 3.5:
                    warnings.append(
                        f"Short-form pacing warning: average shot length is {pacing_qa['avg_shot_sec']:.2f}s (> 3.5s documentary pace)"
                    )

            if astream is not None:
                audio_qa = _analyze_audio_qa(ffmpeg_bin_qa, media_path, duration)
                # Only enforce dead-air warnings on full embedded audio mixes (platform-native foley beds are intentionally sparse)
                if is_short_profile and audio_qa and probe_audio_mode == "embedded":
                    if audio_qa["silence_ratio"] > 0.22:
                        warnings.append(
                            f"Short-form audio dead-air warning: {audio_qa['silence_ratio']:.0%} silence (> 22% kills feed momentum)"
                        )
                    if audio_qa["max_internal_silence_sec"] > 0.55:
                        warnings.append(
                            f"Short-form audio pause warning: {audio_qa['max_internal_silence_sec']:.2f}s internal silence gap (> 0.55s; clamp pauses with jump cuts)"
                        )
                    if audio_qa["trailing_silence_sec"] > 1.2:
                        warnings.append(
                            f"Short-form trailing dead-air warning: {audio_qa['trailing_silence_sec']:.2f}s trailing silence (> 1.2s billboard tail hurts loop AVD)"
                        )

    extracted: list[str] = []
    if args.extract_frames and not is_image and duration > 0:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            fail("ffmpeg is not available on PATH; cannot extract QA frames")
        out_dir = Path(args.extract_frames).expanduser().resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        count = max(1, min(12, int(args.count)))
        if duration <= 45.0 and count >= 4:
            # Always inspect the real 0.1s / 0.7s / 1.3s scroll-stop hook window AND the ending/loop seam
            anchors = [
                min(0.10, duration * 0.05),
                min(0.70, duration * 0.18),
                min(1.30, duration * 0.32),
            ]
            tail_ts = max(anchors[-1] + 0.15, duration - 0.25)
            mid_slots = count - 4
            mids = []
            if mid_slots > 0 and tail_ts > anchors[-1] + 0.2:
                span = tail_ts - anchors[-1]
                for j in range(1, mid_slots + 1):
                    mids.append(anchors[-1] + span * (j / (mid_slots + 1)))
            timestamps = [*anchors, *mids, min(duration - 0.05, tail_ts)]
        else:
            timestamps = [max(0.05, min(duration - 0.05, duration * ((idx + 0.5) / count))) for idx in range(count)]

        for idx, ts in enumerate(timestamps):
            frame_path = out_dir / f"frame-{idx + 1:02d}.png"
            res = subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(media_path), "-frames:v", "1", str(frame_path)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and frame_path.is_file():
                extracted.append(str(frame_path))

    extracted_audio: str | None = None
    if getattr(args, "extract_audio", None) and not is_image:
        if astream is None:
            warnings.append("--extract-audio requested but video contains no audio stream")
        else:
            ffmpeg_bin = shutil.which("ffmpeg")
            if not ffmpeg_bin:
                fail("ffmpeg is not available on PATH; cannot extract QA audio")
            audio_out = Path(args.extract_audio).expanduser().resolve()
            audio_out.parent.mkdir(parents=True, exist_ok=True)
            res = subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-i", str(media_path), "-vn", "-ac", "2", "-ar", "48000", str(audio_out)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and audio_out.is_file():
                extracted_audio = str(audio_out)
            else:
                warnings.append(f"Failed to extract QA audio: {res.stderr.strip() or 'ffmpeg error'}")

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
        "video_bitrate_kbps": video_bitrate_kbps if not is_image else None,
        "has_audio": astream is not None,
        "audio_mode": probe_audio_mode,
        "audio_codec": astream.get("codec_name") if astream else None,
        "motion_qa": motion_qa,
        "pacing_qa": pacing_qa,
        "audio_qa": audio_qa,
        "warnings": warnings,
        "extracted_frames": extracted,
        "extracted_audio": extracted_audio,
    }, 0


def cmd_render_summary(args: argparse.Namespace) -> dict:
    pack_path = Path(args.file).expanduser().resolve()
    if not pack_path.is_file():
        fail(f"Pack file not found: {pack_path}")
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    verified = _parse_verified_urls(pack.get("verified_urls"))

    dispatches = []
    channels_state = {}
    bindings: dict[str, dict | None] = {}
    if args.workspace:
        dbp = db_path_for(args.workspace, args.profile)
        if dbp.is_file():
            with closing(connect_db(dbp, create=False)) as conn:
                channels_state = resolve_channels(conn, args.channel_locks)
                rows = conn.execute(
                    "SELECT * FROM dispatches WHERE topic_key = ? ORDER BY channel, updated_at DESC",
                    (normalize_slug(str(pack.get("topic_key", "")), "topic_key"),),
                ).fetchall()
                dispatches = [dict(r) for r in rows]
        _, _, bindings, _, _, _ = resolve_account_bindings(args.workspace, args.profile)

    lines = [
        f"# Promo Campaign Summary · {pack.get('title', pack.get('topic_key', ''))}",
        "",
        f"- **Project**: `{pack.get('project', '')}` ({pack.get('brand_name', '')})",
        f"- **Topic Key**: `{pack.get('topic_key', '')}`",
        f"- **Language**: `{pack.get('content_language', 'en')}`",
        f"- **Primary URL**: {pack.get('primary_url', '')}",
        f"- **Why Today**: {pack.get('rationale', '')}",
        "",
        "## Verified URLs",
        "",
    ]
    for u, st in verified.items():
        lines.append(f"- HTTP `{st}` — {u}")

    lines.extend(["", "## Key Facts", ""])
    for fact in pack.get("key_facts", []):
        lines.append(f"- {fact}")

    lines.extend(["", "## Master Media Assets", ""])
    for asset in pack.get("media", {}).get("assets", []):
        dur = f", {asset['duration_sec']}s" if asset.get("duration_sec") else ""
        path_str = f" (`{asset['path']}`)" if asset.get("path") else " (not rendered)"
        lines.append(
            f"- `{asset.get('id', 'asset')}` — `{asset.get('tier')}` / `{asset.get('role', '')}`{dur} · QA Passed: `{bool(asset.get('qa_passed'))}`{path_str}"
        )

    if channels_state:
        lines.extend(["", "## Channel States", ""])
        for ch, info in channels_state.items():
            extra = f" ({info['source']}: {info['reason']})" if not info["allowed"] else ""
            lines.append(f"- `{ch}`: `{info['effective_state']}`{extra}")

    if args.workspace and bindings:
        shared_accounts = load_shared_accounts(args.channel_locks)
        summary_channels = [
            ch for ch in CHANNELS
            if (channels_state.get(ch, {}).get("allowed", False) or bindings.get(ch) is not None)
        ]
        if summary_channels:
            lines.extend(["", "## Target Accounts (Confirmed Bindings)", ""])
            for ch in summary_channels:
                acc = bindings.get(ch)
                if acc:
                    target_parts = [p for p in (acc.get("target_name"), acc.get("target_handle"), acc.get("target_id")) if p]
                    target_str = " / ".join(target_parts)
                    mode_str = f" [{acc['channel_mode']}]" if acc.get("channel_mode") else ""
                    policies = (
                        f"switch-login=`{str(acc['allow_switch_login_account']).lower()}`, "
                        f"switch-subchannel=`{str(acc['allow_switch_subchannel']).lower()}`, "
                        f"create-channel=`{str(acc['allow_create_channel']).lower()}`"
                    )
                    pacing = evaluate_account_pacing(shared_accounts, ch, acc)
                    pacing_str = ""
                    if pacing:
                        state_label = f"COOLING DOWN until `{pacing['next_eligible_at']}`" if pacing["cooling_down"] else "eligible"
                        pacing_str = (
                            f"; shared-pacing=`{pacing['tier']}` "
                            f"(`{pacing['active_dispatches_7d']}/{pacing['max_per_7d']}` in 7d, "
                            f"min gap `{pacing['min_gap_hours']:g}h`, {state_label})"
                        )
                    lines.append(f"- `{ch}`: login `{acc['login_account']}` → `{target_str}`{mode_str} ({policies}{pacing_str})")
                else:
                    lines.append(
                        f"- `{ch}`: **UNBOUND** — confirm login account, target channel/handle, and switch/create policies with the user via `promo_hub.py account-set {ch}` before publishing."
                    )

    if dispatches:
        lines.extend(["", "## Platform Dispatches", ""])
        for d in dispatches:
            link = f" — {d['post_url']}" if d.get("post_url") else ""
            note = f" ({d['notes']})" if d.get("notes") else ""
            lines.append(f"- `{d['channel']}` (`{d['format']}`): **{d['status']}**{link}{note}")

    out_path = Path(args.out).expanduser().resolve() if args.out else pack_path.parent / "SUMMARY.md"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"ok": True, "rendered": str(out_path), "bytes": out_path.stat().st_size}


def build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--workspace", default=argparse.SUPPRESS, help="Absolute path to project workspace")
    shared.add_argument("--profile", default=argparse.SUPPRESS, help="Ledger profile slug (default: default)")
    shared.add_argument("--channel-locks", default=argparse.SUPPRESS, help="Optional shared account-level .promo-channels.json path")

    p = argparse.ArgumentParser(description="Promo Studio hub: channel locks, URL verifier, media prober, pack validator, and ledger")
    p.add_argument("--workspace", default=None)
    p.add_argument("--profile", default="default")
    p.add_argument("--channel-locks", default=None)

    sub = p.add_subparsers(dest="cmd", required=True)

    s_init = sub.add_parser("init", parents=[shared], help="Initialize workspace ledger for one project")
    s_init.add_argument("--project", required=True)
    s_init.add_argument("--origin", required=True)

    sub.add_parser("channels", parents=[shared], help="Show resolved enabled/paused/disabled state for every channel")

    s_cset = sub.add_parser("channel-set", parents=[shared], help="Enable, pause, or disable a channel locally or across shared accounts")
    s_cset.add_argument("channel", choices=CHANNELS)
    s_cset.add_argument("--state", required=True, choices=CHANNEL_STATES)
    s_cset.add_argument("--reason", help="Reason for pausing or disabling")
    s_cset.add_argument("--until", help="Optional resume date YYYY-MM-DD (paused only)")
    s_cset.add_argument("--scope", default="local", choices=("local", "shared", "both"))

    s_accs = sub.add_parser("accounts", parents=[shared], help="Inspect user-confirmed per-channel account bindings in accounts.json")
    s_accs.add_argument("--channel", choices=CHANNELS, help="Optional single channel to inspect")

    s_aset = sub.add_parser("account-set", parents=[shared], help="Persist user-confirmed login account, target channel/handle, and switch/create policies in accounts.json")
    s_aset.add_argument("channel", choices=CHANNELS)
    s_aset.add_argument("--login-account", required=True, help="Top-level browser login account (e.g., Google email or platform login handle)")
    s_aset.add_argument("--target-handle", help="Public @handle / username on the platform")
    s_aset.add_argument("--target-name", help="Display channel name or default board name")
    s_aset.add_argument("--target-id", help="Stable platform channel/account ID (e.g., YouTube UC... channel ID)")
    s_aset.add_argument("--channel-mode", choices=ACCOUNT_CHANNEL_MODES, help="Account topology chosen by the user")
    s_aset.add_argument("--allow-switch-login-account", default="false", help="Allow switching top-level login accounts (true|false, default false)")
    s_aset.add_argument("--allow-switch-subchannel", default="false", help="Allow switching sub-channels/Brand Accounts inside the bound login account (true|false, default false)")
    s_aset.add_argument("--allow-create-channel", default="false", help="Allow creating a new channel/board without asking again (true|false, default false)")
    s_aset.add_argument("--notes", help="Optional operator notes")

    s_aclr = sub.add_parser("account-clear", parents=[shared], help="Remove a channel's binding from accounts.json so onboarding asks again")
    s_aclr.add_argument("channel", choices=CHANNELS)

    s_pset = sub.add_parser(
        "account-pacing-set",
        parents=[shared],
        help="Configure cross-project shared-account pacing limits (min gap hours & 7-day cap) in --channel-locks JSON",
    )
    s_pset.add_argument("channel", choices=CHANNELS)
    s_pset.add_argument("--account", help="Shared account @handle or stable ID (optional if --workspace has a bound account)")
    s_pset.add_argument("--tier", default="cold", choices=ACCOUNT_TIERS, help="Account maturity tier (cold|warming|established)")
    s_pset.add_argument("--min-gap-hours", type=float, required=True, help="Minimum hours required between dispatches across ALL projects sharing this account")
    s_pset.add_argument("--max-per-7d", type=int, required=True, help="Maximum active dispatches allowed in any rolling 7-day window across ALL projects")
    s_pset.add_argument("--notes", help="Optional pacing notes")

    s_pclr = sub.add_parser(
        "account-pacing-clear",
        parents=[shared],
        help="Remove a shared-account pacing policy from --channel-locks JSON",
    )
    s_pclr.add_argument("channel", choices=CHANNELS)
    s_pclr.add_argument("--account", required=True, help="Shared account @handle or stable ID")

    s_st = sub.add_parser("status", parents=[shared], help="Show project status, channel switches, and recent dispatches")
    s_st.add_argument("--days", type=int, default=30)

    s_chk = sub.add_parser("check-candidate", parents=[shared], help="Check topic/URL cooldown and channel eligibility")
    s_chk.add_argument("--topic-key", required=True)
    s_chk.add_argument("--url")
    s_chk.add_argument("--channel", choices=CHANNELS)
    s_chk.add_argument("--format", help="Optional platform format scope (e.g. 'shorts' vs 'video') so cross-format bridges do not self-block")
    s_chk.add_argument("--locale")
    s_chk.add_argument("--cooldown-days", type=int, default=14)

    s_rec = sub.add_parser("record-dispatch", parents=[shared], help="Record or advance a per-channel dispatch in the ledger")
    s_rec.add_argument("--dispatch-key", required=True)
    s_rec.add_argument("--topic-key", required=True)
    s_rec.add_argument("--channel", required=True, choices=CHANNELS)
    s_rec.add_argument("--format", help="Platform-specific format (optional when --status is 'skipped')")
    s_rec.add_argument("--canonical-url", help="Canonical target URL (optional when --status is 'skipped')")
    s_rec.add_argument("--status", required=True, choices=DISPATCH_STATUSES)
    s_rec.add_argument("--locale", default="en")
    s_rec.add_argument("--pack-dir")
    s_rec.add_argument("--post-id")
    s_rec.add_argument("--post-url")
    s_rec.add_argument("--verified-logged-out", type=int, choices=(0, 1))
    s_rec.add_argument("--allow-paused-reconcile", action="store_true", help="Allow reconciling an already-live dispatch after pausing a channel")
    s_rec.add_argument("--notes")

    s_urls = sub.add_parser("verify-urls", help="Verify outbound URLs return live HTTP 200 without soft-404/login redirects")
    s_urls.add_argument("urls", nargs="+")
    s_urls.add_argument("--timeout", type=float, default=15.0)

    s_tag = sub.add_parser("tag-url", help="Append clean utm_source=<channel> (and optional UTM params) to a verified canonical URL")
    s_tag.add_argument("--url", required=True, help="Verified canonical http(s) URL")
    s_tag.add_argument("--channel", required=True, choices=CHANNELS, help="Target platform channel")
    s_tag.add_argument("--medium", help="Optional utm_medium (default omitted to keep social links clean)")
    s_tag.add_argument("--campaign", help="Optional utm_campaign slug")
    s_tag.add_argument("--content", help="Optional utm_content slug")
    s_tag.add_argument("--term", help="Optional utm_term slug")

    s_val = sub.add_parser("validate-pack", help="Validate an opc-promo-pack/v1 pack.json")
    s_val.add_argument("--file", required=True)
    s_val.add_argument("--strict-media", action="store_true")

    s_probe = sub.add_parser("probe-media", help="Probe PNG/JPEG/MP4 specs, motion/pacing/audio QA, and extract hook/loop QA frames & mixed WAV audio")
    s_probe.add_argument("--file", required=True)
    s_probe.add_argument("--extract-frames")
    s_probe.add_argument("--extract-audio", help="Optional output WAV path to extract final mixed audio for auditory QA")
    s_probe.add_argument("--count", type=int, default=6)
    s_probe.add_argument("--audio-mode", choices=AUDIO_MODES, default="embedded", help="Declared audio mode (default: embedded)")
    s_probe.add_argument("--continuous-shot", action="store_true", help="Allow single unbroken live interaction/flythrough without shot-pacing warning")
    s_probe.add_argument("--media-profile", choices=("auto", "short", "long"), default="auto", help="QA pacing/silence strictness profile (default: auto)")

    s_sum = sub.add_parser("render-summary", parents=[shared], help="Render local SUMMARY.md from pack.json and ledger")
    s_sum.add_argument("--file", required=True)
    s_sum.add_argument("--out")

    sub.add_parser("schema", help="Print the canonical opc-promo-pack/v1 pack.json template")

    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.cmd == "init":
        out, code = cmd_init(args), 0
    elif args.cmd == "channels":
        out, code = cmd_channels(args), 0
    elif args.cmd == "channel-set":
        out, code = cmd_channel_set(args), 0
    elif args.cmd == "accounts":
        out, code = cmd_accounts(args), 0
    elif args.cmd == "account-set":
        out, code = cmd_account_set(args), 0
    elif args.cmd == "account-clear":
        out, code = cmd_account_clear(args), 0
    elif args.cmd == "account-pacing-set":
        out, code = cmd_account_pacing_set(args), 0
    elif args.cmd == "account-pacing-clear":
        out, code = cmd_account_pacing_clear(args), 0
    elif args.cmd == "status":
        out, code = cmd_status(args), 0
    elif args.cmd == "check-candidate":
        out, code = cmd_check_candidate(args), 0
    elif args.cmd == "record-dispatch":
        out, code = cmd_record_dispatch(args), 0
    elif args.cmd == "verify-urls":
        out, code = cmd_verify_urls(args)
    elif args.cmd == "tag-url":
        out, code = cmd_tag_url(args), 0
    elif args.cmd == "validate-pack":
        out, code = cmd_validate_pack(args)
    elif args.cmd == "probe-media":
        out, code = cmd_probe_media(args)
    elif args.cmd == "render-summary":
        out, code = cmd_render_summary(args), 0
    elif args.cmd == "schema":
        out, code = PACK_SCHEMA_EXAMPLE, 0
    else:
        fail(f"Unknown command: {args.cmd}")

    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(code)


if __name__ == "__main__":
    main()
