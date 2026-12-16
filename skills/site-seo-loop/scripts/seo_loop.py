#!/usr/bin/env python3
"""
Site SEO Loop — Zero-dependency Python 3 stdlib engine for API-first SEO audits,
sitemap diffing, HTML/schema/hygiene baseline drift detection, optional GA4/CrUX/
Cloudflare crawler logs, and 28-day experiment ledger management.

Subcommands:
  auth-check   Verify Google OAuth/API credentials and list accessible GSC sites.
  run          Run deterministic collection, sitemap diff, HTML/drift audit,
               capped URL Inspection, optional GA4/CrUX/cf-sql, and opportunity mining.
  ledger       Inspect or update workspace experiments, decisions, and indexQueue.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import gzip
import hashlib
import json
import os
import random
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

USER_AGENT = "Site-SEO-Loop/0.4 (first-party site owner audit)"

SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"ya29\.[0-9A-Za-z\-_.]{20,}"),
    re.compile(r"1//[0-9A-Za-z\-_.]{20,}"),
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-_.~+/]+=*", re.I),
    re.compile(r'("(?:access_token|refresh_token|client_secret|api_key)"\s*:\s*")([^"]+)(")', re.I),
]

GSC_BASE = "https://www.googleapis.com/webmasters/v3"
GSC_INSPECT_URL = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
GA4_BASE = "https://analyticsdata.googleapis.com/v1beta"
CRUX_URL = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"
CRUX_HISTORY_URL = "https://chromeuxreport.googleapis.com/v1/records:queryHistoryRecord"
OAUTH_TOKEN_URI = "https://oauth2.googleapis.com/token"

DEFAULT_SEARCH_TYPES = [
    {
        "type": "web",
        "posRange": [5, 20],
        "minImpressions": 100,
        "minClicks": 5,
        "decayDropPct": 20,
        "lowCtrMaxPos": 8,
        "lowCtrRatio": 0.6,
    }
]

DEFAULT_QUOTAS = {
    "maxInspectionsPerRun": 60,
    "maxUiIndexSubmitsPerDay": 3,
    "maxHttpConcurrency": 3,
    "observationDays": 28,
    "retainRuns": 12,
    "maxGscRows": 100000,
    "maxSamplePages": 30,
    "circuitBreakerThreshold": 5,
}

BOT_FAMILIES = [
    ("Googlebot", "Googlebot"),
    ("GoogleOther", "GoogleOther"),
    ("bingbot", "Bingbot"),
    ("OAI-SearchBot", "OAI-SearchBot"),
    ("ChatGPT-User", "ChatGPT-User"),
    ("GPTBot", "GPTBot"),
    ("PerplexityBot", "PerplexityBot"),
    ("Perplexity-User", "Perplexity-User"),
    ("ClaudeBot", "ClaudeBot"),
    ("Claude-SearchBot", "Claude-SearchBot"),
    ("Claude-User", "Claude-User"),
    ("Applebot", "Applebot"),
    ("Brave", "BraveBot"),
]

ROBOTS_SEARCH_BOTS = [
    "Googlebot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "Claude-SearchBot",
    "Claude-User",
    "PerplexityBot",
    "Perplexity-User",
]

ROBOTS_TRAINING_BOTS = [
    "GPTBot",
    "ClaudeBot",
    "Google-Extended",
    "Applebot-Extended",
]

DEFAULT_INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
ALLOWED_INDEXNOW_HOSTS = frozenset(
    {
        "api.indexnow.org",
        "www.bing.com",
        "yandex.com",
        "searchadvisor.naver.com",
        "search.seznam.cz",
        "indexnow.yep.com",
    }
)
INDEXNOW_KEY_RE = re.compile(r"^[A-Za-z0-9-]{8,128}$")
MAX_INDEXNOW_URLS_PER_CALL = 100

SAFE_HOST_RE = re.compile(r"^[a-z0-9.-]+$")


# ---------------------------------------------------------------------------
# General helpers & secret hygiene
# ---------------------------------------------------------------------------


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso_utc(ts: dt.datetime | None = None) -> str:
    return (ts or utc_now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact_secrets(text: str) -> str:
    out = str(text or "")
    for pat in SECRET_PATTERNS:
        if pat.groups == 3:
            out = pat.sub(r"\1[REDACTED]\3", out)
        elif pat.groups == 1:
            out = pat.sub(r"\1[REDACTED]", out)
        else:
            out = pat.sub("[REDACTED]", out)
    return out


def atomic_write_bytes(path: Path, data: bytes, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if mode is not None:
            os.chmod(tmp_name, mode)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_write_text(path: Path, text: str, mode: int | None = None) -> None:
    atomic_write_bytes(path, text.encode("utf-8"), mode=mode)


def atomic_write_json(path: Path, data: Any, mode: int | None = None) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n", mode=mode)


def load_json_file(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_short(text: str, length: int = 16) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:length]


def check_git_ignored(workspace: Path, target_dir: Path) -> dict[str, Any]:
    """Check whether target_dir is ignored by Git when workspace is inside a Git repo."""
    try:
        inside = subprocess.run(
            ["git", "-C", str(workspace), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except Exception:
        return {"inGitRepo": False, "ignored": True, "note": "git unavailable"}
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return {"inGitRepo": False, "ignored": True, "note": "not a git repository"}
    try:
        rel = str(target_dir.resolve().relative_to(workspace.resolve()))
    except ValueError:
        return {"inGitRepo": True, "ignored": True, "note": "state dir outside workspace"}
    chk = subprocess.run(
        ["git", "-C", str(workspace), "check-ignore", "-q", rel],
        capture_output=True,
        text=True,
        timeout=5,
    )
    return {
        "inGitRepo": True,
        "ignored": chk.returncode == 0,
        "relativePath": rel,
    }


def _git_cmd(workspace: Path, args: list[str], timeout: float = 5.0) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", "-C", str(workspace), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )


def collect_git_freshness(
    workspace: Path,
    *,
    fetch: bool = True,
    remote: str = "origin",
    lookback_days: int = 35,
    max_commits: int = 25,
) -> dict[str, Any]:
    """Read-only-on-working-tree Git freshness check and recent remote commit log.

    Optionally runs `git fetch --quiet` (updates remote-tracking refs only; never
    mutates HEAD, index, or working tree) so audits can reconcile CrUX/GSC lag
    against recently shipped commits on origin/<default-branch>.
    """
    try:
        inside = _git_cmd(workspace, ["rev-parse", "--is-inside-work-tree"], timeout=5.0)
    except Exception:
        return {"inGitRepo": False, "status": "skipped", "reason": "git_unavailable"}
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return {"inGitRepo": False, "status": "skipped", "reason": "not_a_git_repo"}

    def _commit_meta(ref: str) -> dict[str, str | None]:
        res = _git_cmd(workspace, ["log", "-1", "--format=%h\x1f%cs\x1f%s", ref], timeout=5.0)
        if res.returncode != 0 or not res.stdout.strip():
            return {"sha": None, "date": None, "subject": None}
        parts = res.stdout.strip().split("\x1f", 2)
        return {
            "sha": parts[0] if len(parts) > 0 else None,
            "date": parts[1] if len(parts) > 1 else None,
            "subject": parts[2] if len(parts) > 2 else None,
        }

    branch_res = _git_cmd(workspace, ["rev-parse", "--abbrev-ref", "HEAD"], timeout=5.0)
    local_branch = branch_res.stdout.strip() if branch_res.returncode == 0 else None
    local_meta = _commit_meta("HEAD")

    dirty_res = _git_cmd(workspace, ["status", "--porcelain"], timeout=5.0)
    dirty_count = len([ln for ln in dirty_res.stdout.splitlines() if ln.strip()]) if dirty_res.returncode == 0 else 0

    remote_url_res = _git_cmd(workspace, ["remote", "get-url", remote], timeout=5.0)
    has_remote = remote_url_res.returncode == 0 and bool(remote_url_res.stdout.strip())

    fetched = False
    fetch_error: str | None = None
    if has_remote and fetch:
        try:
            f_res = _git_cmd(
                workspace,
                ["fetch", "--quiet", "--no-recurse-submodules", remote],
                timeout=25.0,
            )
            if f_res.returncode == 0:
                fetched = True
            else:
                fetch_error = redact_secrets((f_res.stderr or f_res.stdout or f"exit {f_res.returncode}").strip())[:240]
        except subprocess.TimeoutExpired:
            fetch_error = f"git fetch {remote} timed out after 25s"
        except Exception as exc:
            fetch_error = redact_secrets(str(exc))[:240]

    remote_ref: str | None = None
    if has_remote:
        sym = _git_cmd(workspace, ["symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD"], timeout=5.0)
        if sym.returncode == 0 and sym.stdout.strip():
            remote_ref = sym.stdout.strip()
        else:
            for cand in (f"{remote}/main", f"{remote}/master"):
                chk = _git_cmd(workspace, ["rev-parse", "--verify", "--quiet", f"refs/remotes/{cand}"], timeout=5.0)
                if chk.returncode == 0:
                    remote_ref = cand
                    break
        if not remote_ref:
            up = _git_cmd(workspace, ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"], timeout=5.0)
            if up.returncode == 0 and up.stdout.strip():
                remote_ref = up.stdout.strip()

    remote_meta = _commit_meta(remote_ref) if remote_ref else {"sha": None, "date": None, "subject": None}
    ahead_count = 0
    behind_count = 0
    missing_shas: set[str] = set()
    if remote_ref:
        cnt = _git_cmd(workspace, ["rev-list", "--left-right", "--count", f"HEAD...{remote_ref}"], timeout=5.0)
        if cnt.returncode == 0:
            bits = cnt.stdout.strip().split()
            if len(bits) == 2 and bits[0].isdigit() and bits[1].isdigit():
                ahead_count = int(bits[0])
                behind_count = int(bits[1])
        if behind_count > 0:
            miss = _git_cmd(workspace, ["log", "-n", "100", "--format=%h", f"HEAD..{remote_ref}"], timeout=5.0)
            if miss.returncode == 0:
                missing_shas = {ln.strip() for ln in miss.stdout.splitlines() if ln.strip()}

    is_stale = bool(remote_ref and behind_count > 0)
    latest_ref = remote_ref if is_stale and remote_ref else "HEAD"

    recent_commits: list[dict[str, Any]] = []
    if latest_ref:
        log_args = [
            "log",
            "-n",
            str(max_commits),
            f"--since={lookback_days} days ago",
            "--format=%h\x1f%cs\x1f%D\x1f%s",
            latest_ref,
        ]
        log_res = _git_cmd(workspace, log_args, timeout=5.0)
        lines = [ln for ln in (log_res.stdout.splitlines() if log_res.returncode == 0 else []) if ln.strip()]
        if len(lines) < min(behind_count, max_commits):
            fallback = _git_cmd(
                workspace,
                ["log", "-n", str(max_commits), "--format=%h\x1f%cs\x1f%D\x1f%s", latest_ref],
                timeout=5.0,
            )
            if fallback.returncode == 0:
                lines = [ln for ln in fallback.stdout.splitlines() if ln.strip()]
        for ln in lines:
            parts = ln.split("\x1f", 3)
            sha = parts[0] if len(parts) > 0 else ""
            recent_commits.append(
                {
                    "sha": sha,
                    "date": parts[1] if len(parts) > 1 else "",
                    "refs": parts[2].strip() if len(parts) > 2 else "",
                    "subject": parts[3].strip() if len(parts) > 3 else "",
                    "missingFromLocalHead": sha in missing_shas,
                }
            )

    return {
        "inGitRepo": True,
        "status": "ok" if not fetch_error else "degraded",
        "remote": remote if has_remote else None,
        "hasRemote": has_remote,
        "fetched": fetched,
        "fetchSkipped": not fetch,
        "fetchError": fetch_error,
        "localBranch": local_branch,
        "localHeadSha": local_meta["sha"],
        "localHeadDate": local_meta["date"],
        "localHeadSubject": local_meta["subject"],
        "remoteRef": remote_ref,
        "remoteHeadSha": remote_meta["sha"],
        "remoteHeadDate": remote_meta["date"],
        "remoteHeadSubject": remote_meta["subject"],
        "aheadCount": ahead_count,
        "behindCount": behind_count,
        "dirtyFileCount": dirty_count,
        "isStaleCheckout": is_stale,
        "latestCodeRef": latest_ref,
        "lookbackDays": lookback_days,
        "recentRemoteCommits": recent_commits,
    }


def build_git_freshness_alerts(repo_freshness: dict[str, Any]) -> list[dict[str, Any]]:
    """Return a WARNING alert when the local checkout lags behind origin/<default-branch>."""
    if not repo_freshness.get("inGitRepo") or not repo_freshness.get("isStaleCheckout"):
        return []
    behind = int(repo_freshness.get("behindCount") or 0)
    remote_ref = repo_freshness.get("remoteRef") or "origin/main"
    local_branch = repo_freshness.get("localBranch") or "HEAD"
    local_sha = repo_freshness.get("localHeadSha") or "?"
    remote_sha = repo_freshness.get("remoteHeadSha") or "?"
    return [
        {
            "severity": "WARNING",
            "type": "local_checkout_behind_origin",
            "behindCount": behind,
            "remoteRef": remote_ref,
            "detail": (
                f"Local checkout ({local_branch} @ {local_sha}) is {behind} commit(s) behind "
                f"{remote_ref} ({remote_sha}). Reconcile repoFreshness.recentRemoteCommits before "
                f"flagging CrUX/GSC lag as unfixed, and read latest code via `git show {remote_ref}:<path>` "
                "instead of stale working-tree files."
            ),
        }
    ]


def resolve_state_dir(workspace: Path, state_dir_arg: str | None) -> Path:
    if state_dir_arg:
        return Path(os.path.expanduser(state_dir_arg)).resolve()
    return (workspace / ".local" / "site-seo-loop").resolve()


def resolve_config_path(workspace: Path, state_dir: Path, config_arg: str | None) -> Path:
    if config_arg:
        return Path(os.path.expanduser(config_arg)).resolve()
    return state_dir / "config.json"


def resolve_credentials_dir(cli_dir: str | None, config: dict[str, Any] | None) -> Path:
    for candidate in [
        cli_dir,
        os.environ.get("SITE_SEO_CREDENTIALS_DIR"),
        os.environ.get("GSC_CREDENTIALS_DIR"),
        (config or {}).get("credentialsDir"),
    ]:
        if candidate and str(candidate).strip():
            return Path(os.path.expanduser(str(candidate).strip())).resolve()
    return (Path.home() / ".config" / "site-seo-loop").resolve()


def load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(
            f"Site config not found at {config_path}. Create it using references/methodology-and-config.md."
        )
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("Config file must be a JSON object.")
    origin = str(cfg.get("origin") or "").strip().rstrip("/")
    gsc_prop = str(cfg.get("gscProperty") or "").strip()
    if not origin or not origin.startswith(("http://", "https://")):
        raise ValueError("Config requires explicit 'origin' starting with https:// (no global defaults).")
    if not gsc_prop:
        raise ValueError("Config requires explicit 'gscProperty' (e.g. 'sc-domain:example.com').")
    cfg["origin"] = origin
    cfg["gscProperty"] = gsc_prop
    quotas = dict(DEFAULT_QUOTAS)
    quotas.update(cfg.get("quotas") or {})
    quotas["maxInspectionsPerRun"] = min(int(quotas.get("maxInspectionsPerRun", 60)), 150)
    quotas["maxUiIndexSubmitsPerDay"] = min(int(quotas.get("maxUiIndexSubmitsPerDay", 3)), 5)
    quotas["maxHttpConcurrency"] = max(1, min(int(quotas.get("maxHttpConcurrency", 3)), 4))
    cfg["quotas"] = quotas
    if not cfg.get("searchTypes"):
        cfg["searchTypes"] = list(DEFAULT_SEARCH_TYPES)
    if not cfg.get("maturityStage"):
        cfg["maturityStage"] = "growth"
    return cfg


# ---------------------------------------------------------------------------
# Google OAuth & REST client (stdlib only, flock + atomic write + 401 retry)
# ---------------------------------------------------------------------------


def _http_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | bytes | None = None,
    timeout: float = 30.0,
    retries: int = 3,
) -> tuple[int | None, Any]:
    """Return (http_status, parsed_json_or_error). Never raises on network/parse failures."""
    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept-Encoding": "gzip",
    }
    if headers:
        req_headers.update(headers)
    data_bytes: bytes | None = None
    if isinstance(body, dict):
        data_bytes = json.dumps(body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json; charset=utf-8")
    elif isinstance(body, bytes):
        data_bytes = body

    ctx = ssl.create_default_context()
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                raw = resp.read()
                if (resp.headers.get("Content-Encoding") or "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    try:
                        raw = gzip.decompress(raw)
                    except Exception:
                        pass
                text = raw.decode("utf-8", errors="replace")
                try:
                    return resp.status, (json.loads(text) if text.strip() else {})
                except json.JSONDecodeError as exc:
                    return resp.status, {"error": redact_secrets(f"Invalid JSON response: {exc}: {text[:300]}")}
        except urllib.error.HTTPError as exc:
            raw = exc.read() if exc.fp else b""
            if ((exc.headers and (exc.headers.get("Content-Encoding") or "").lower() == "gzip") or raw[:2] == b"\x1f\x8b") and raw:
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            text = raw.decode("utf-8", errors="replace")
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep((1.5 * (2**attempt)) + random.uniform(0.1, 0.6))
                last_err = exc
                continue
            try:
                parsed = json.loads(text) if text.strip() else {"error": f"HTTP {exc.code}"}
            except Exception:
                parsed = {"error": redact_secrets(text[:500])}
            return exc.code, parsed
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep((1.5 * (2**attempt)) + random.uniform(0.1, 0.5))
                continue
            return None, {"error": redact_secrets(f"Network/TLS error for {url}: {exc}")}
    return None, {"error": redact_secrets(f"HTTP retries exhausted for {url}: {last_err}")}


def _parse_token_expiry(token_data: dict[str, Any]) -> float:
    exp = token_data.get("expires_at")
    if isinstance(exp, (int, float)):
        return float(exp)
    expiry_str = token_data.get("expiry")
    if isinstance(expiry_str, str) and expiry_str:
        try:
            normalized = expiry_str.replace("Z", "+00:00")
            parsed = dt.datetime.fromisoformat(normalized)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.timestamp()
        except Exception:
            pass
    return 0.0


def _load_oauth_client_info(creds_dir: Path, google_api_cfg: dict[str, Any]) -> dict[str, str]:
    candidates: list[Path] = []
    if google_api_cfg.get("oauth_client_path"):
        candidates.append(Path(os.path.expanduser(str(google_api_cfg["oauth_client_path"]))))
    candidates.append(creds_dir / "oauth-client.json")
    for p in candidates:
        if p.exists():
            raw = json.loads(p.read_text(encoding="utf-8"))
            section = raw.get("installed") or raw.get("web") or raw
            if section.get("client_id") and section.get("client_secret"):
                return {
                    "client_id": str(section["client_id"]),
                    "client_secret": str(section["client_secret"]),
                    "token_uri": str(section.get("token_uri") or OAUTH_TOKEN_URI),
                }
    return {}


class GoogleAuthManager:
    """Thread- and process-safe Google OAuth2 + API-key credential manager."""

    def __init__(self, creds_dir: Path, token_refresher=None):
        self.creds_dir = creds_dir
        self._token_refresher = token_refresher or self._default_refresh
        self.google_api_path = creds_dir / "google-api.json"
        self.token_path = creds_dir / "oauth-token.json"
        self.lock_path = creds_dir / ".oauth-refresh.lock"

    def read_api_key(self) -> str | None:
        env_key = os.environ.get("GOOGLE_SEO_API_KEY") or os.environ.get("PAGESPEED_API_KEY")
        if env_key:
            return env_key.strip()
        cfg = load_json_file(self.google_api_path, {}) or {}
        # Deliberately ignore global default_property / ga4_property_id to prevent cross-site leaks.
        key = cfg.get("api_key")
        return str(key).strip() if key else None

    def _default_refresh(self, token_uri: str, payload: bytes) -> dict[str, Any]:
        status, data = _http_json(
            token_uri,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            body=payload,
            timeout=20.0,
            retries=2,
        )
        if status != 200 or not isinstance(data, dict) or not data.get("access_token"):
            raise RuntimeError(redact_secrets(f"OAuth token refresh failed (HTTP {status}): {data}"))
        return data

    def get_access_token(self, force_refresh: bool = False) -> str:
        if not self.token_path.exists():
            raise FileNotFoundError(
                f"OAuth token file not found at {self.token_path}. Configure Google OAuth credentials first."
            )
        token_data = load_json_file(self.token_path, {}) or {}
        now = time.time()
        if not force_refresh and token_data.get("access_token") and _parse_token_expiry(token_data) > now + 90:
            return str(token_data["access_token"])

        self.creds_dir.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "a+", encoding="utf-8") as lock_fh:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
            try:
                # Re-read under lock in case a sibling process already refreshed it.
                token_data = load_json_file(self.token_path, {}) or {}
                now = time.time()
                if not force_refresh and token_data.get("access_token") and _parse_token_expiry(token_data) > now + 90:
                    return str(token_data["access_token"])

                refresh_token = token_data.get("refresh_token")
                if not refresh_token:
                    raise RuntimeError("OAuth token expired and no refresh_token is present.")
                google_api_cfg = load_json_file(self.google_api_path, {}) or {}
                client = _load_oauth_client_info(self.creds_dir, google_api_cfg)
                if not client:
                    raise RuntimeError(f"OAuth client secret file not found under {self.creds_dir}.")

                form = urllib.parse.urlencode(
                    {
                        "client_id": client["client_id"],
                        "client_secret": client["client_secret"],
                        "refresh_token": refresh_token,
                        "grant_type": "refresh_token",
                    }
                ).encode("utf-8")
                refreshed = self._token_refresher(client["token_uri"], form)
                merged = dict(token_data)
                merged["access_token"] = refreshed["access_token"]
                if refreshed.get("refresh_token"):
                    merged["refresh_token"] = refreshed["refresh_token"]
                expires_in = int(refreshed.get("expires_in", 3600))
                merged["expires_in"] = expires_in
                merged["expires_at"] = int(time.time()) + expires_in
                merged.pop("expiry", None)
                if refreshed.get("scope"):
                    merged["scope"] = refreshed["scope"]
                if refreshed.get("token_type"):
                    merged["token_type"] = refreshed["token_type"]
                atomic_write_json(self.token_path, merged, mode=0o600)
                return str(merged["access_token"])
            finally:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

    def inspect_status(self) -> dict[str, Any]:
        token_data = load_json_file(self.token_path, {}) if self.token_path.exists() else {}
        scopes = str(token_data.get("scope") or "").split() if isinstance(token_data, dict) else []
        return {
            "credentialsDir": str(self.creds_dir),
            "hasOAuthToken": self.token_path.exists(),
            "hasRefreshToken": bool(isinstance(token_data, dict) and token_data.get("refresh_token")),
            "hasApiKey": bool(self.read_api_key()),
            "scopes": scopes,
            "hasGscScope": any("webmasters" in s for s in scopes) if scopes else None,
            "hasGa4Scope": any("analytics" in s for s in scopes) if scopes else None,
        }


def _authed_http_json(
    auth: GoogleAuthManager,
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    timeout: float = 30.0,
) -> tuple[int | None, Any]:
    """Authenticated Google REST call with automatic single 401 refresh retry."""
    try:
        token = auth.get_access_token()
    except Exception as exc:
        return None, {"error": redact_secrets(str(exc))}
    status, data = _http_json(
        url,
        method=method,
        headers={"Authorization": f"Bearer {token}"},
        body=body,
        timeout=timeout,
    )
    if status == 401:
        try:
            token = auth.get_access_token(force_refresh=True)
        except Exception as exc:
            return 401, {"error": redact_secrets(str(exc))}
        status, data = _http_json(
            url,
            method=method,
            headers={"Authorization": f"Bearer {token}"},
            body=body,
            timeout=timeout,
        )
    return status, data


# ---------------------------------------------------------------------------
# Explicit finalized date windowing
# ---------------------------------------------------------------------------


def compute_explicit_windows(finalized_date_str: str) -> dict[str, tuple[str, str]]:
    """Compute exact non-overlapping 28d recent, 28d previous, and 90d windows."""
    end = dt.date.fromisoformat(finalized_date_str)
    recent_start = end - dt.timedelta(days=27)
    prev_end = recent_start - dt.timedelta(days=1)
    prev_start = prev_end - dt.timedelta(days=27)
    d90_start = end - dt.timedelta(days=89)
    return {
        "recent": (recent_start.isoformat(), end.isoformat()),
        "previous": (prev_start.isoformat(), prev_end.isoformat()),
        "90d": (d90_start.isoformat(), end.isoformat()),
    }


# ---------------------------------------------------------------------------
# GSC / GA4 / CrUX API collectors
# ---------------------------------------------------------------------------


def gsc_list_sites(auth: GoogleAuthManager) -> dict[str, Any]:
    status, data = _authed_http_json(auth, f"{GSC_BASE}/sites")
    if status != 200 or not isinstance(data, dict):
        return {"sites": [], "error": redact_secrets(f"HTTP {status}: {data}")}
    sites = [
        {"url": s.get("siteUrl"), "permission": s.get("permissionLevel")}
        for s in (data.get("siteEntry") or [])
    ]
    return {"sites": sites, "error": None}


def gsc_query_paginated(
    auth: GoogleAuthManager,
    site_url: str,
    start_date: str,
    end_date: str,
    *,
    dimensions: list[str] | None = None,
    search_type: str = "web",
    max_rows: int = 100000,
    data_state: str = "final",
) -> dict[str, Any]:
    encoded = urllib.parse.quote(site_url, safe="")
    endpoint = f"{GSC_BASE}/sites/{encoded}/searchAnalytics/query"

    rows: list[dict[str, Any]] = []
    start_row = 0
    truncated = False

    while True:
        remaining = max_rows - len(rows)
        if remaining <= 0:
            truncated = True
            break
        page_size = min(25000, remaining) if dimensions else 1
        payload: dict[str, Any] = {
            "startDate": start_date,
            "endDate": end_date,
            "type": search_type,
            "dataState": data_state,
            "rowLimit": page_size,
            "startRow": start_row,
        }
        if dimensions:
            payload["dimensions"] = dimensions
        status, data = _authed_http_json(auth, endpoint, method="POST", body=payload, timeout=45.0)
        if status != 200 or not isinstance(data, dict):
            return {
                "rows": rows,
                "rowCount": len(rows),
                "truncated": truncated,
                "error": redact_secrets(f"HTTP {status}: {data}"),
            }
        batch = data.get("rows") or []
        for item in batch:
            row: dict[str, Any] = {
                "clicks": int(round(item.get("clicks", 0))),
                "impressions": int(round(item.get("impressions", 0))),
                "ctr": round(float(item.get("ctr", 0.0)) * 100.0, 2),
                "position": round(float(item.get("position", 0.0)), 2),
            }
            if dimensions:
                keys = item.get("keys") or []
                for dim, val in zip(dimensions, keys):
                    row[dim] = val
            rows.append(row)
        if not dimensions or len(batch) < page_size:
            break
        start_row += len(batch)
        if len(rows) >= max_rows:
            truncated = True
            break

    return {
        "rows": rows,
        "rowCount": len(rows),
        "truncated": truncated,
        "error": None,
    }


def gsc_detect_finalized_date(auth: GoogleAuthManager, site_url: str) -> tuple[str, str | None]:
    today = utc_now().date()
    start = (today - dt.timedelta(days=14)).isoformat()
    end = today.isoformat()
    res = gsc_query_paginated(
        auth,
        site_url,
        start,
        end,
        dimensions=["date"],
        search_type="web",
        max_rows=30,
        data_state="final",
    )
    dates = sorted(r["date"] for r in res.get("rows", []) if r.get("date"))
    if dates:
        return dates[-1], None
    return (today - dt.timedelta(days=3)).isoformat(), res.get("error")


def gsc_list_sitemaps(auth: GoogleAuthManager, site_url: str) -> dict[str, Any]:
    encoded = urllib.parse.quote(site_url, safe="")
    status, data = _authed_http_json(auth, f"{GSC_BASE}/sites/{encoded}/sitemaps")
    if status != 200 or not isinstance(data, dict):
        return {"sitemaps": [], "error": redact_secrets(f"HTTP {status}: {data}")}
    return {"sitemaps": data.get("sitemap") or [], "error": None}


def gsc_inspect_url(auth: GoogleAuthManager, site_url: str, inspection_url: str) -> dict[str, Any]:
    status, data = _authed_http_json(
        auth,
        GSC_INSPECT_URL,
        method="POST",
        body={"inspectionUrl": inspection_url, "siteUrl": site_url},
        timeout=30.0,
    )
    if status != 200 or not isinstance(data, dict):
        return {"url": inspection_url, "error": redact_secrets(f"HTTP {status}: {data}")}
    idx = (data.get("inspectionResult") or {}).get("indexStatusResult") or {}
    return {
        "url": inspection_url,
        "verdict": idx.get("verdict"),
        "coverageState": idx.get("coverageState"),
        "indexingState": idx.get("indexingState"),
        "pageFetchState": idx.get("pageFetchState"),
        "robotsTxtState": idx.get("robotsTxtState"),
        "lastCrawlTime": idx.get("lastCrawlTime"),
        "googleCanonical": idx.get("googleCanonical"),
        "userCanonical": idx.get("userCanonical"),
        "crawledAs": idx.get("crawledAs"),
        "error": None,
    }


def ga4_collect_organic(
    auth: GoogleAuthManager,
    ga4_property_id: str,
    start_date: str,
    end_date: str,
) -> dict[str, Any]:
    prop = ga4_property_id if ga4_property_id.startswith("properties/") else f"properties/{ga4_property_id}"
    endpoint = f"{GA4_BASE}/{prop}:runReport"
    organic_filter = {
        "filter": {
            "fieldName": "sessionDefaultChannelGroup",
            "stringFilter": {"matchType": "EXACT", "value": "Organic Search"},
        }
    }

    # Dimensionless aggregate totals (preserves accurate distinct totalUsers).
    st_tot, tot_data = _authed_http_json(
        auth,
        endpoint,
        method="POST",
        body={
            "dateRanges": [{"startDate": start_date, "endDate": end_date}],
            "metrics": [
                {"name": "sessions"},
                {"name": "totalUsers"},
                {"name": "screenPageViews"},
                {"name": "engagementRate"},
                {"name": "bounceRate"},
            ],
            "dimensionFilter": organic_filter,
        },
        timeout=30.0,
    )
    if st_tot != 200 or not isinstance(tot_data, dict):
        return {"status": "unavailable", "error": redact_secrets(f"HTTP {st_tot}: {tot_data}")}

    totals_row = (tot_data.get("rows") or [{}])[0].get("metricValues") or []
    totals = {}
    if len(totals_row) >= 5:
        totals = {
            "sessions": int(float(totals_row[0].get("value", 0))),
            "users": int(float(totals_row[1].get("value", 0))),
            "pageViews": int(float(totals_row[2].get("value", 0))),
            "engagementRatePct": round(float(totals_row[3].get("value", 0)) * 100.0, 1),
            "bounceRatePct": round(float(totals_row[4].get("value", 0)) * 100.0, 1),
        }

    st_pg, pg_data = _authed_http_json(
        auth,
        endpoint,
        method="POST",
        body={
            "dateRanges": [{"startDate": start_date, "endDate": end_date}],
            "dimensions": [{"name": "landingPagePlusQueryString"}],
            "metrics": [
                {"name": "sessions"},
                {"name": "totalUsers"},
                {"name": "engagementRate"},
            ],
            "dimensionFilter": organic_filter,
            "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}],
            "limit": 30,
        },
        timeout=30.0,
    )
    top_pages = []
    pages_error = None
    if st_pg == 200 and isinstance(pg_data, dict):
        for r in pg_data.get("rows") or []:
            dims = r.get("dimensionValues") or []
            mets = r.get("metricValues") or []
            if dims and len(mets) >= 3:
                top_pages.append(
                    {
                        "landingPage": dims[0].get("value"),
                        "sessions": int(float(mets[0].get("value", 0))),
                        "users": int(float(mets[1].get("value", 0))),
                        "engagementRatePct": round(float(mets[2].get("value", 0)) * 100.0, 1),
                    }
                )
    else:
        pages_error = redact_secrets(f"topLandingPages HTTP {st_pg}: {pg_data}")

    return {
        "status": "ok",
        "property": prop,
        "dateRange": [start_date, end_date],
        "totals": totals,
        "topLandingPages": top_pages,
        "topPagesError": pages_error,
        "error": None,
    }


def crux_collect_origin(api_key: str | None, origin: str) -> dict[str, Any]:
    if not api_key:
        return {"status": "skipped", "reason": "no Google API key configured"}
    api_headers = {"X-Goog-Api-Key": api_key}
    st, data = _http_json(
        CRUX_URL,
        method="POST",
        headers=api_headers,
        body={"origin": origin},
        timeout=20.0,
        retries=1,
    )
    if st == 404:
        return {"status": "insufficient_data", "origin": origin, "metrics": None}
    if st != 200 or not isinstance(data, dict):
        return {"status": "unavailable", "error": redact_secrets(f"HTTP {st}: {data}")}

    metrics_raw = (data.get("record") or {}).get("metrics") or {}
    parsed: dict[str, Any] = {}
    for key, short in [
        ("largest_contentful_paint", "lcpMs"),
        ("first_contentful_paint", "fcpMs"),
        ("interaction_to_next_paint", "inpMs"),
        ("cumulative_layout_shift", "cls"),
        ("experimental_time_to_first_byte", "ttfbMs"),
    ]:
        m = metrics_raw.get(key)
        if not m:
            continue
        p75 = (m.get("percentiles") or {}).get("p75")
        hist = m.get("histogram") or []
        good_pct = round(float(hist[0].get("density", 0)) * 100.0, 1) if hist else None
        parsed[short] = {
            "p75": float(p75) if p75 is not None else None,
            "goodPct": good_pct,
        }

    # Optional 25-week history summary.
    hist_trend: dict[str, Any] = {}
    st_h, h_data = _http_json(
        CRUX_HISTORY_URL,
        method="POST",
        headers=api_headers,
        body={"origin": origin},
        timeout=20.0,
        retries=1,
    )
    if st_h == 200 and isinstance(h_data, dict):
        h_metrics = (h_data.get("record") or {}).get("metrics") or {}
        for key, short in [
            ("largest_contentful_paint", "lcpMs"),
            ("cumulative_layout_shift", "cls"),
            ("interaction_to_next_paint", "inpMs"),
            ("experimental_time_to_first_byte", "ttfbMs"),
        ]:
            vals = ((h_metrics.get(key) or {}).get("percentilesTimeseries") or {}).get("p75s") or []
            clean_vals = [float(v) for v in vals if v is not None]
            if len(clean_vals) >= 2:
                hist_trend[short] = {
                    "latest": clean_vals[-1],
                    "prevWeek": clean_vals[-2],
                    "delta": round(clean_vals[-1] - clean_vals[-2], 3),
                    "weeksAvailable": len(clean_vals),
                }

    return {
        "status": "ok",
        "origin": origin,
        "collectionPeriod": (data.get("record") or {}).get("collectionPeriod"),
        "metrics": parsed,
        "historyTrend": hist_trend,
    }


# ---------------------------------------------------------------------------
# Optional Cloudflare `cf sql` bot-only crawler logs
# ---------------------------------------------------------------------------


def _match_bot_family(ua: str) -> str:
    low = ua.lower()
    for needle, label in BOT_FAMILIES:
        if needle.lower() in low:
            return label
    return "OtherBot"


def parse_cf_bot_logs(
    summary_rows: list[dict[str, Any]],
    waste_rows: list[dict[str, Any]],
    blocked_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Normalize raw `cf sql` bot log rows into structured search/AI crawler diagnostics."""
    bots: dict[str, dict[str, Any]] = {}
    for row in summary_rows:
        family = _match_bot_family(str(row.get("userAgent") or ""))
        status = int(row.get("edgeResponseStatus") or 0)
        reqs = int(float(row.get("reqs") or 0))
        edge_2xx = int(float(row.get("edgeServed2xx") or 0))
        tot_2xx = int(float(row.get("status2xx") or 0))
        dur_sum = float(row.get("originDurSum") or 0)
        dur_reqs = float(row.get("originDurReqs") or 0)

        entry = bots.setdefault(
            family,
            {
                "totalReqs": 0,
                "statusBreakdown": Counter(),
                "edgeServed2xx": 0,
                "status2xx": 0,
                "originDurSum": 0.0,
                "originDurReqs": 0.0,
            },
        )
        entry["totalReqs"] += reqs
        entry["statusBreakdown"][str(status)] += reqs
        entry["edgeServed2xx"] += edge_2xx
        entry["status2xx"] += tot_2xx
        entry["originDurSum"] += dur_sum
        entry["originDurReqs"] += dur_reqs

    # Also tally blocked_rows by bot family so low-volume blocked AI bots are never missed.
    blocked_by_family: Counter[str] = Counter()
    for r in blocked_rows:
        blocked_by_family[_match_bot_family(str(r.get("userAgent") or ""))] += int(float(r.get("reqs") or 0))

    bot_summary = {}
    alerts = []
    alerted_blocked_bots: set[str] = set()
    for family, entry in sorted(bots.items(), key=lambda kv: -kv[1]["totalReqs"]):
        s2 = entry["status2xx"]
        hit_pct = round((entry["edgeServed2xx"] / s2) * 100.0, 1) if s2 > 0 else None
        avg_ms = round(entry["originDurSum"] / entry["originDurReqs"]) if entry["originDurReqs"] > 0 else None
        breakdown = dict(entry["statusBreakdown"])
        bot_summary[family] = {
            "totalReqs": entry["totalReqs"],
            "statusBreakdown": breakdown,
            "edgeCacheHitPct": hit_pct,
            "avgOriginMs": avg_ms,
        }
        blocked_cnt = max(breakdown.get("403", 0) + breakdown.get("429", 0), blocked_by_family.get(family, 0))
        if blocked_cnt >= 10:
            alerted_blocked_bots.add(family)
            alerts.append(
                {
                    "severity": "CRITICAL",
                    "type": "crawler_blocked",
                    "bot": family,
                    "blockedReqs": blocked_cnt,
                    "detail": f"{family} received {blocked_cnt} HTTP 403/429 responses.",
                }
            )
        err5xx = sum(v for k, v in breakdown.items() if k.startswith("5"))
        if err5xx >= 5:
            alerts.append(
                {
                    "severity": "CRITICAL" if family == "Googlebot" else "WARNING",
                    "type": "crawler_5xx",
                    "bot": family,
                    "reqs5xx": err5xx,
                    "detail": f"{family} hit {err5xx} HTTP 5xx responses.",
                }
            )

    for family, cnt in blocked_by_family.items():
        if cnt >= 10 and family not in alerted_blocked_bots:
            alerts.append(
                {
                    "severity": "CRITICAL",
                    "type": "crawler_blocked",
                    "bot": family,
                    "blockedReqs": cnt,
                    "detail": f"{family} received {cnt} HTTP 403/429 responses.",
                }
            )

    googlebot_waste = [
        {
            "path": r.get("path"),
            "status": int(r.get("edgeResponseStatus") or 0),
            "reqs": int(float(r.get("reqs") or 0)),
        }
        for r in waste_rows
    ]
    blocked_detail = [
        {
            "userAgent": str(r.get("userAgent") or "")[:120],
            "path": r.get("path"),
            "status": int(r.get("edgeResponseStatus") or 0),
            "reqs": int(float(r.get("reqs") or 0)),
        }
        for r in blocked_rows
    ]
    return {
        "bots": bot_summary,
        "googlebotWastePaths": googlebot_waste,
        "blockedCrawlerSamples": blocked_detail,
        "alerts": alerts,
    }


def _cf_exec_json(cf_bin: str, args: list[str], timeout: int = 45) -> Any:
    proc = subprocess.run([cf_bin, *args], capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(redact_secrets((proc.stderr or proc.stdout).strip()[:400]))
    raw = proc.stdout
    idx_arr = raw.find("[")
    idx_obj = raw.find("{")
    starts = [i for i in (idx_arr, idx_obj) if i != -1]
    if not starts:
        raise RuntimeError("No JSON payload returned by cf CLI")
    return json.loads(raw[min(starts) :])


def collect_cf_bot_logs(config: dict[str, Any]) -> dict[str, Any]:
    zone_cfg = config.get("cloudflareZone")
    if not zone_cfg:
        return {"status": "skipped", "reason": "cloudflareZone not configured"}
    cf_bin = config.get("cfBin") or shutil.which("cf")
    if not cf_bin:
        return {"status": "skipped", "reason": "cf CLI not found in PATH"}

    try:
        zones = _cf_exec_json(cf_bin, ["-q", "zones", "list"])
    except Exception as exc:
        return {"status": "unavailable", "error": f"cf zones list failed: {exc}"}

    target_host = (urllib.parse.urlparse(config["origin"]).hostname or "").lower()
    if not target_host or not SAFE_HOST_RE.match(target_host):
        return {"status": "unavailable", "error": f"Unsafe origin host '{target_host}' for cf sql filter"}

    zone_id = None
    zone_name = None
    if isinstance(zones, list):
        if zone_cfg != "auto":
            for z in zones:
                if z.get("id") == zone_cfg or z.get("name") == zone_cfg:
                    zone_id, zone_name = z.get("id"), z.get("name")
                    break
        else:
            best_len = -1
            for z in zones:
                zn = str(z.get("name") or "").lower()
                if z.get("status") == "active" and (target_host == zn or target_host.endswith("." + zn)):
                    if len(zn) > best_len:
                        best_len = len(zn)
                        zone_id, zone_name = z.get("id"), zn
    if not zone_id:
        return {"status": "unavailable", "error": f"Cloudflare zone '{zone_cfg}' not found"}

    days = max(1, min(int(config.get("cfLookbackDays", 7)), 14))
    until = utc_now()
    since = until - dt.timedelta(days=days)
    since_iso, until_iso = iso_utc(since), iso_utc(until)

    host_filter = f"clientRequestHttpHost = '{target_host}'"
    bot_where = (
        "(userAgent LIKE '%Googlebot%' OR userAgent LIKE '%GoogleOther%' OR userAgent LIKE '%bingbot%' "
        "OR userAgent LIKE '%OAI-SearchBot%' OR userAgent LIKE '%ChatGPT-User%' OR userAgent LIKE '%GPTBot%' "
        "OR userAgent LIKE '%PerplexityBot%' OR userAgent LIKE '%Perplexity-User%' "
        "OR userAgent LIKE '%ClaudeBot%' OR userAgent LIKE '%Claude-SearchBot%' OR userAgent LIKE '%Claude-User%' "
        "OR userAgent LIKE '%Applebot%' OR userAgent LIKE '%Brave%')"
    )

    def _run_sql(sql: str, s_iso: str, u_iso: str) -> list[dict[str, Any]]:
        res = _cf_exec_json(
            cf_bin,
            ["-q", "sql", "query", " ".join(sql.split()), "--scope-zone", zone_id, "--time-since", s_iso, "--time-until", u_iso],
        )
        return res.get("data") if isinstance(res, dict) and isinstance(res.get("data"), list) else []

    q_summary = f"""
        SELECT userAgent, edgeResponseStatus,
               sum(sampleInterval) AS reqs,
               sum(CASE WHEN edgeResponseStatus >= 200 AND edgeResponseStatus < 300 THEN sampleInterval ELSE 0 END) AS status2xx,
               sum(CASE WHEN edgeResponseStatus >= 200 AND edgeResponseStatus < 300 AND originResponseStatus IN (0, 304) THEN sampleInterval ELSE 0 END) AS edgeServed2xx,
               sum(CASE WHEN originResponseStatus > 0 THEN originResponseDurationMs * sampleInterval ELSE 0 END) AS originDurSum,
               sum(CASE WHEN originResponseStatus > 0 THEN sampleInterval ELSE 0 END) AS originDurReqs
        FROM events.httpRequests
        WHERE requestSource = 'eyeball' AND {host_filter} AND {bot_where}
        GROUP BY userAgent, edgeResponseStatus
        ORDER BY reqs DESC
        LIMIT 100
        FORMAT JSON
    """
    q_waste = f"""
        SELECT clientRequestPath AS path, edgeResponseStatus, sum(sampleInterval) AS reqs
        FROM events.httpRequests
        WHERE requestSource = 'eyeball' AND {host_filter} AND userAgent LIKE '%Googlebot%'
          AND (edgeResponseStatus >= 300 OR clientRequestQuery != '')
        GROUP BY path, edgeResponseStatus
        ORDER BY reqs DESC
        LIMIT 25
        FORMAT JSON
    """
    q_blocked = f"""
        SELECT userAgent, clientRequestPath AS path, edgeResponseStatus, sum(sampleInterval) AS reqs
        FROM events.httpRequests
        WHERE requestSource = 'eyeball' AND {host_filter} AND {bot_where}
          AND edgeResponseStatus IN (403, 429)
        GROUP BY userAgent, path, edgeResponseStatus
        ORDER BY reqs DESC
        LIMIT 25
        FORMAT JSON
    """

    try:
        summary_rows = _run_sql(q_summary, since_iso, until_iso)
    except Exception:
        # Plan window fallback: retry with 24h window.
        days = 1
        since_iso = iso_utc(until - dt.timedelta(days=1))
        try:
            summary_rows = _run_sql(q_summary, since_iso, until_iso)
        except Exception as exc:
            return {"status": "unavailable", "error": f"cf sql query failed: {exc}"}

    waste_rows: list[dict[str, Any]] = []
    blocked_rows: list[dict[str, Any]] = []
    try:
        waste_rows = _run_sql(q_waste, since_iso, until_iso)
    except Exception:
        pass
    try:
        blocked_rows = _run_sql(q_blocked, since_iso, until_iso)
    except Exception:
        pass

    parsed = parse_cf_bot_logs(summary_rows, waste_rows, blocked_rows)
    return {
        "status": "ok",
        "zone": zone_name,
        "host": target_host,
        "lookbackDays": days,
        "window": [since_iso, until_iso],
        **parsed,
    }


# ---------------------------------------------------------------------------
# Live HTTP fetcher (host-allowlisted, redirect chain, multi-header safe, gzip)
# ---------------------------------------------------------------------------


def _allowed_hosts(config: dict[str, Any]) -> set[str]:
    hosts = set()
    origin_host = (urllib.parse.urlparse(config["origin"]).hostname or "").lower()
    if origin_host:
        hosts.add(origin_host)
        if origin_host.startswith("www."):
            hosts.add(origin_host[4:])
        else:
            hosts.add("www." + origin_host)
    for extra in config.get("allowedHosts") or []:
        hosts.add(str(extra).lower().strip())
    return hosts


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _collect_headers(msg_headers: Any) -> dict[str, str]:
    """Preserve multi-value headers (e.g. multiple X-Robots-Tag / Set-Cookie)."""
    grouped: dict[str, list[str]] = defaultdict(list)
    if msg_headers:
        for k, v in msg_headers.items():
            grouped[k.lower()].append(str(v).strip())
    return {k: ", ".join(vals) for k, vals in grouped.items()}


def fetch_live_url(
    url: str,
    *,
    allowed_hosts: set[str],
    timeout: float = 20.0,
    max_redirects: int = 5,
    retries: int = 2,
) -> dict[str, Any]:
    """Fetch an allowlisted public URL while recording full redirect hops and headers."""
    chain: list[dict[str, Any]] = []
    current = url
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        _NoRedirectHandler(),
    )

    for _hop in range(max_redirects + 1):
        parsed = urllib.parse.urlparse(current)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or host not in allowed_hosts:
            return {
                "url": url,
                "finalUrl": current,
                "status": None,
                "redirectChain": chain,
                "headers": {},
                "body": "",
                "error": f"Host '{host}' is outside configured allowedHosts",
            }

        last_err: Exception | None = None
        resp_status: int | None = None
        resp_headers: dict[str, str] = {}
        resp_body = ""
        elapsed_ms = 0

        for attempt in range(retries + 1):
            req = urllib.request.Request(
                current,
                headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"},
                method="GET",
            )
            t0 = time.monotonic()
            try:
                with opener.open(req, timeout=timeout) as resp:
                    elapsed_ms = int((time.monotonic() - t0) * 1000)
                    resp_status = resp.status
                    resp_headers = _collect_headers(resp.headers)
                    raw = resp.read()
                    if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                        try:
                            raw = gzip.decompress(raw)
                        except Exception:
                            pass
                    resp_body = raw.decode("utf-8", errors="replace")
                    last_err = None
                    break
            except urllib.error.HTTPError as exc:
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                resp_status = exc.code
                resp_headers = _collect_headers(exc.headers)
                if exc.code in (301, 302, 303, 307, 308):
                    last_err = None
                    break
                if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep((1.2 * (2**attempt)) + random.uniform(0.1, 0.4))
                    last_err = exc
                    continue
                raw = exc.read() if exc.fp else b""
                resp_body = raw.decode("utf-8", errors="replace")[:4000]
                last_err = None
                break
            except Exception as exc:
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                last_err = exc
                if attempt < retries:
                    time.sleep((1.2 * (2**attempt)) + random.uniform(0.1, 0.4))
                    continue

        if last_err is not None:
            return {
                "url": url,
                "finalUrl": current,
                "status": None,
                "elapsedMs": elapsed_ms,
                "redirectChain": chain,
                "headers": {},
                "body": "",
                "error": redact_secrets(str(last_err)),
            }

        if resp_status in (301, 302, 303, 307, 308) and resp_headers.get("location"):
            next_url = urllib.parse.urljoin(current, resp_headers["location"])
            chain.append({"url": current, "status": resp_status, "location": next_url})
            current = next_url
            continue

        return {
            "url": url,
            "finalUrl": current,
            "status": resp_status,
            "elapsedMs": elapsed_ms,
            "redirectChain": chain,
            "headers": resp_headers,
            "body": resp_body,
            "error": None,
        }

    return {
        "url": url,
        "finalUrl": current,
        "status": None,
        "redirectChain": chain,
        "headers": {},
        "body": "",
        "error": f"Exceeded max redirects ({max_redirects})",
    }


# ---------------------------------------------------------------------------
# URL classification, HTMLParser SEO extractor & Baseline Drift Engine
# ---------------------------------------------------------------------------


def classify_url_path(url: str, config: dict[str, Any]) -> dict[str, Any]:
    """Strip configured locale prefix and classify URL by configured urlClassifiers."""
    locales_cfg = config.get("locales") or {}
    default_locale = str(locales_cfg.get("default") or "en")
    supported = set(locales_cfg.get("supported") or [default_locale])

    parsed = urllib.parse.urlparse(url)
    path = parsed.path or "/"
    segs = [s for s in path.split("/") if s]
    if segs and segs[0] in supported and segs[0] != default_locale:
        locale = segs[0]
        stripped = "/" + "/".join(segs[1:]) if len(segs) > 1 else "/"
    else:
        locale = default_locale
        stripped = path if path.startswith("/") else "/" + path

    for rule in config.get("urlClassifiers") or []:
        pattern = rule.get("match")
        if pattern and re.search(pattern, stripped):
            return {
                "locale": locale,
                "strippedPath": stripped,
                "template": rule.get("name", "matched"),
                "lifecycle": rule.get("lifecycle", "evergreen"),
                "indexPolicy": rule.get("indexPolicy", "index"),
                "jsonLdTypes": list(rule.get("jsonLdTypes") or []),
                "checkEventDates": bool(rule.get("checkEventDates", False)),
                "forbidJsonLdFields": list(rule.get("forbidJsonLdFields") or []),
            }
    return {
        "locale": locale,
        "strippedPath": stripped,
        "template": "other",
        "lifecycle": "evergreen",
        "indexPolicy": "index",
        "jsonLdTypes": [],
        "checkEventDates": False,
        "forbidJsonLdFields": [],
    }


class _SeoHeadBodyParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.title_parts: list[str] = []
        self._title_captured = False
        self._in_title = False
        self._svg_depth = 0
        self.h1s: list[str] = []
        self._in_h1 = False
        self._h1_buf: list[str] = []
        self.meta_description: str | None = None
        self.meta_robots: list[str] = []
        self.canonicals: list[str] = []
        self.hreflangs: dict[str, str] = {}
        self.preloads: list[dict[str, str]] = []
        self.links: list[str] = []
        self.jsonld_raw: list[str] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t == "svg":
            self._svg_depth += 1
        elif t == "html" and self.html_lang is None:
            self.html_lang = attr_map.get("lang") or None
        elif t == "title" and self._svg_depth == 0 and not self._title_captured:
            self._in_title = True
        elif t == "h1" and self._svg_depth == 0:
            self._in_h1 = True
            self._h1_buf = []
        elif t == "meta":
            name = attr_map.get("name", "").lower()
            content = attr_map.get("content", "").strip()
            if name == "description" and self.meta_description is None:
                self.meta_description = content
            elif name in ("robots", "googlebot") and content:
                self.meta_robots.append(f"{name}:{content}")
        elif t == "link":
            rel_tokens = {tok.lower() for tok in attr_map.get("rel", "").split()}
            href = attr_map.get("href", "").strip()
            if "canonical" in rel_tokens and href:
                self.canonicals.append(href)
            if "alternate" in rel_tokens and attr_map.get("hreflang") and href:
                self.hreflangs[attr_map["hreflang"]] = href
            if "preload" in rel_tokens and href:
                self.preloads.append({"href": href, "as": attr_map.get("as", "")})
        elif t == "a":
            href = attr_map.get("href", "").strip()
            if href:
                self.links.append(href)
        elif t == "script":
            stype = attr_map.get("type", "").split(";")[0].strip().lower()
            if stype == "application/ld+json":
                self._in_jsonld = True
                self._jsonld_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "svg" and self._svg_depth > 0:
            self._svg_depth -= 1
        elif t == "title" and self._in_title:
            self._in_title = False
            self._title_captured = True
        elif t == "h1" and self._in_h1:
            self._in_h1 = False
            text = " ".join("".join(self._h1_buf).split()).strip()
            if text:
                self.h1s.append(text)
        elif t == "script" and self._in_jsonld:
            self._in_jsonld = False
            raw = "".join(self._jsonld_buf).strip()
            if raw:
                self.jsonld_raw.append(raw)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_h1:
            self._h1_buf.append(data)
        if self._in_jsonld:
            self._jsonld_buf.append(data)


def _flatten_jsonld_items(obj: Any) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if isinstance(obj, list):
        for elem in obj:
            items.extend(_flatten_jsonld_items(elem))
    elif isinstance(obj, dict):
        if isinstance(obj.get("@graph"), list):
            items.extend(_flatten_jsonld_items(obj["@graph"]))
        else:
            items.append(obj)
    return items


def _compare_event_dates(start_val: Any, end_val: Any) -> str | None:
    """Return error string if endDate precedes startDate (supports ISO datetime & date-only)."""
    if not isinstance(start_val, str) or not isinstance(end_val, str):
        return None
    s_raw, e_raw = start_val.strip(), end_val.strip()
    if not s_raw or not e_raw:
        return None
    # If both have full timestamps with time components, compare datetimes directly.
    if "T" in s_raw and "T" in e_raw:
        try:
            sd = dt.datetime.fromisoformat(s_raw.replace("Z", "+00:00"))
            ed = dt.datetime.fromisoformat(e_raw.replace("Z", "+00:00"))
            if sd.tzinfo is None:
                sd = sd.replace(tzinfo=dt.timezone.utc)
            if ed.tzinfo is None:
                ed = ed.replace(tzinfo=dt.timezone.utc)
            if ed < sd:
                return f"Event endDate ({e_raw}) precedes startDate ({s_raw})"
            return None
        except Exception:
            pass
    # Otherwise compare calendar date prefixes (allows local YYYY-MM-DD endDate matching startDate's local day).
    sm = re.match(r"^(\d{4}-\d{2}-\d{2})", s_raw)
    em = re.match(r"^(\d{4}-\d{2}-\d{2})", e_raw)
    if sm and em and em.group(1) < sm.group(1):
        return f"Event endDate ({em.group(1)}) precedes startDate ({sm.group(1)})"
    return None


def parse_html_seo_signals(
    html_text: str,
    headers: dict[str, str],
    url: str,
    final_url: str,
    status_code: int | None,
    redirect_chain: list[dict[str, Any]],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Parse HTML & HTTP headers into a deterministic SEO/drift snapshot."""
    parser = _SeoHeadBodyParser()
    if html_text:
        parser.feed(html_text)
        parser.close()

    classifier = classify_url_path(final_url or url, config)
    hygiene_cfg = config.get("hygieneProbes") or {}
    drift_cfg = config.get("driftRules") or {}

    title = " ".join("".join(parser.title_parts).split()).strip()
    mask_re = drift_cfg.get("maskTitleRegex")
    masked_title = re.sub(mask_re, "(#)", title) if (mask_re and title) else title

    x_robots = headers.get("x-robots-tag", "")
    robots_combined = " | ".join(filter(None, [*parser.meta_robots, f"x-robots-tag:{x_robots}" if x_robots else ""]))
    is_noindex = "noindex" in robots_combined.lower()

    # Parse JSON-LD blocks & run optional schema/event validations.
    jsonld_types: list[str] = []
    schema_errors: list[str] = []
    parsed_nodes: list[dict[str, Any]] = []
    for idx, raw_block in enumerate(parser.jsonld_raw):
        try:
            obj = json.loads(raw_block)
            nodes = _flatten_jsonld_items(obj)
            parsed_nodes.extend(nodes)
            for node in nodes:
                t_val = node.get("@type")
                if isinstance(t_val, list):
                    jsonld_types.extend(str(x) for x in t_val)
                elif t_val:
                    jsonld_types.append(str(t_val))
        except Exception as exc:
            schema_errors.append(f"Invalid JSON-LD block #{idx + 1}: {exc}")

    expected_types = set(classifier["jsonLdTypes"])
    if expected_types and not (expected_types & set(jsonld_types)):
        schema_errors.append(
            f"Expected JSON-LD @type in {sorted(expected_types)}, found {jsonld_types or 'none'}"
        )

    for node in parsed_nodes:
        ntype = node.get("@type")
        types_set = set(ntype) if isinstance(ntype, list) else ({str(ntype)} if ntype else set())
        if classifier["forbidJsonLdFields"] and (not expected_types or (types_set & expected_types)):
            for forbidden in classifier["forbidJsonLdFields"]:
                if forbidden in node and node[forbidden]:
                    schema_errors.append(f"Forbidden JSON-LD field '{forbidden}' present on {sorted(types_set)}")
        if classifier["checkEventDates"] and (types_set & {"Event", "MusicEvent", "SportsEvent"}):
            date_err = _compare_event_dates(node.get("startDate"), node.get("endDate"))
            if date_err:
                schema_errors.append(date_err)

    # Hygiene probes on SSR links & preloads.
    hygiene_violations: list[dict[str, Any]] = []
    for pat in hygiene_cfg.get("forbidSsrLinks") or []:
        rx = re.compile(pat)
        matched = [href for href in parser.links if rx.search(href)]
        if matched:
            hygiene_violations.append(
                {
                    "kind": "forbid_ssr_link",
                    "pattern": pat,
                    "count": len(matched),
                    "sample": matched[0][:160],
                }
            )
    for pat in hygiene_cfg.get("forbidSsrPreloads") or []:
        rx = re.compile(pat)
        matched = [p["href"] for p in parser.preloads if rx.search(p["href"])]
        if matched:
            hygiene_violations.append(
                {
                    "kind": "forbid_ssr_preload",
                    "pattern": pat,
                    "count": len(matched),
                    "sample": matched[0][:160],
                }
            )

    canonical = parser.canonicals[0] if parser.canonicals else None
    schema_hash = sha256_short(json.dumps(sorted(jsonld_types)) + "|" + "|".join(parser.jsonld_raw)) if parser.jsonld_raw else None

    return {
        "url": url,
        "finalUrl": final_url,
        "status": status_code,
        "redirectChain": redirect_chain,
        "template": classifier["template"],
        "locale": classifier["locale"],
        "lifecycle": classifier["lifecycle"],
        "indexPolicy": classifier["indexPolicy"],
        "htmlLang": parser.html_lang,
        "title": title,
        "maskedTitle": masked_title,
        "metaDescription": parser.meta_description,
        "h1": parser.h1s,
        "canonical": canonical,
        "canonicalCount": len(parser.canonicals),
        "robots": robots_combined or None,
        "isNoindex": is_noindex,
        "hreflangCount": len(parser.hreflangs),
        "hreflangs": parser.hreflangs,
        "jsonLdTypes": sorted(set(jsonld_types)),
        "schemaHash": schema_hash,
        "schemaErrors": schema_errors,
        "hygieneViolations": hygiene_violations,
        "headers": {
            "x-robots-tag": headers.get("x-robots-tag"),
            "cache-control": headers.get("cache-control"),
            "cf-cache-status": headers.get("cf-cache-status"),
            "age": headers.get("age"),
            "set-cookie": bool(headers.get("set-cookie")),
        },
    }


def _norm_url_for_canonical(
    url: str | None,
    preserve_trailing_slash: bool,
    normalize_bare_root: bool = False,
    allow_bare_root: bool = False,
) -> str:
    if not url:
        return ""
    u = urllib.parse.urldefrag(url.strip())[0]
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme and parsed.netloc and parsed.path in ("", "/"):
        if allow_bare_root:
            return urllib.parse.urlunparse(parsed._replace(path="/"))
        if normalize_bare_root and parsed.path == "":
            u = urllib.parse.urlunparse(parsed._replace(path="/"))
    if preserve_trailing_slash:
        return u
    return u.rstrip("/")


def diff_page_against_baseline(
    current: dict[str, Any],
    baseline: dict[str, Any] | None,
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    """Run deterministic indexability + baseline drift rules with severity levels."""
    findings: list[dict[str, Any]] = []
    drift_cfg = config.get("driftRules") or {}
    preserve_slash = bool(drift_cfg.get("preserveTrailingSlash", True))
    allow_bare_root = bool(drift_cfg.get("allowBareRootCanonical", False))
    url = current["url"]
    index_policy = current.get("indexPolicy", "index")

    def add(severity: str, rule: str, detail: str) -> None:
        findings.append({"severity": severity, "rule": rule, "url": url, "detail": detail})

    status = current.get("status")
    if status is None or status >= 400:
        add("CRITICAL", "http_error", f"HTTP status {status} on {url}")
        return findings

    # Always-on invariant checks (even on first run without baseline).
    if current.get("isNoindex") and index_policy == "index":
        add("CRITICAL", "unexpected_noindex", f"Robots directive contains noindex ({current.get('robots')})")
    if current.get("canonicalCount", 0) > 1:
        add("CRITICAL", "duplicate_canonical", f"Multiple canonical tags ({current['canonicalCount']})")
    if not current.get("canonical") and index_policy == "index":
        add("WARNING", "missing_canonical", "No canonical link tag found on indexable page")
    elif current.get("canonical") and index_policy == "index":
        c_norm = _norm_url_for_canonical(
            current["canonical"],
            preserve_slash,
            normalize_bare_root=False,
            allow_bare_root=allow_bare_root,
        )
        f_norm = _norm_url_for_canonical(
            current.get("finalUrl") or url,
            preserve_slash,
            normalize_bare_root=True,
            allow_bare_root=allow_bare_root,
        )
        if c_norm != f_norm:
            add("CRITICAL", "canonical_mismatch", f"Canonical '{current['canonical']}' != final URL '{current.get('finalUrl')}'")

    hreflangs = current.get("hreflangs") or {}
    if hreflangs and index_policy == "index":
        target_norm = _norm_url_for_canonical(
            current.get("canonical") or current.get("finalUrl") or url,
            preserve_slash,
            normalize_bare_root=True,
        )
        hl_vals = {_norm_url_for_canonical(v, preserve_slash, normalize_bare_root=True) for v in hreflangs.values()}
        if target_norm and target_norm not in hl_vals:
            add("CRITICAL", "hreflang_missing_self", f"Hreflang set ({len(hreflangs)}) does not self-reference '{target_norm}'")

    for err in current.get("schemaErrors") or []:
        add("CRITICAL", "schema_error", err)
    for viol in current.get("hygieneViolations") or []:
        add(
            "CRITICAL",
            viol["kind"],
            f"Matched {viol['count']} forbidden SSR element(s) for /{viol['pattern']}/ (sample: {viol['sample']})",
        )

    hdrs = current.get("headers") or {}
    if index_policy == "index" and hdrs.get("set-cookie"):
        add("WARNING", "public_set_cookie", "Public indexable page emitted Set-Cookie header")
    cc = str(hdrs.get("cache-control") or "").lower()
    if index_policy == "index" and ("no-store" in cc or "private" in cc):
        add("WARNING", "uncacheable_public_page", f"Public page cache-control is '{hdrs.get('cache-control')}'")

    if not baseline:
        return findings

    # Diff against stored baseline.
    b_can = _norm_url_for_canonical(baseline.get("canonical"), preserve_slash)
    c_can = _norm_url_for_canonical(current.get("canonical"), preserve_slash)
    if b_can and c_can and b_can != c_can:
        add("CRITICAL", "canonical_drifted", f"Canonical changed: '{baseline.get('canonical')}' -> '{current.get('canonical')}'")
    if not baseline.get("isNoindex") and current.get("isNoindex") and index_policy != "conditional":
        add("CRITICAL", "noindex_added", f"Page flipped to noindex ({current.get('robots')})")
    if len(current.get("redirectChain") or []) > len(baseline.get("redirectChain") or []):
        add("WARNING", "redirect_added", f"Redirect hops increased from {len(baseline.get('redirectChain') or [])} to {len(current.get('redirectChain') or [])}")
    if baseline.get("maskedTitle") and current.get("maskedTitle") and baseline["maskedTitle"] != current["maskedTitle"]:
        add("WARNING", "title_drifted", f"Masked title changed: '{baseline['maskedTitle']}' -> '{current['maskedTitle']}'")
    if (baseline.get("h1") or []) != (current.get("h1") or []):
        add("WARNING", "h1_drifted", f"H1 changed: {baseline.get('h1')} -> {current.get('h1')}")
    if baseline.get("jsonLdTypes") != current.get("jsonLdTypes"):
        add("WARNING", "schema_types_drifted", f"JSON-LD types changed: {baseline.get('jsonLdTypes')} -> {current.get('jsonLdTypes')}")
    elif baseline.get("schemaHash") and current.get("schemaHash") and baseline["schemaHash"] != current["schemaHash"]:
        add("INFO", "schema_content_changed", "JSON-LD payload hash changed")
    if baseline.get("hreflangCount", 0) > 0 and current.get("hreflangCount", 0) == 0:
        add("CRITICAL", "hreflang_removed", f"Hreflang links dropped from {baseline['hreflangCount']} to 0")

    return findings


# ---------------------------------------------------------------------------
# Sitemap XML parser (namespace-agnostic), shard-dupe check & run-to-run diff
# ---------------------------------------------------------------------------


def parse_sitemap_xml(xml_text: str) -> dict[str, Any]:
    """Parse sitemap or sitemapindex XML regardless of http/https/empty XML namespace."""
    root = ET.fromstring(xml_text)
    root_local = root.tag.split("}")[-1].lower()
    if root_local == "sitemapindex":
        child_sitemaps: list[str] = []
        for elem in root:
            if elem.tag.split("}")[-1].lower() == "sitemap":
                for sub in elem:
                    if sub.tag.split("}")[-1].lower() == "loc" and (sub.text or "").strip():
                        child_sitemaps.append(sub.text.strip())
                        break
        return {"kind": "index", "sitemaps": child_sitemaps, "urls": [], "imageTags": 0, "videoTags": 0}

    urls: list[str] = []
    img_cnt = 0
    vid_cnt = 0
    for elem in root:
        if elem.tag.split("}")[-1].lower() != "url":
            continue
        for sub in elem:
            local = sub.tag.split("}")[-1].lower()
            if local == "loc" and (sub.text or "").strip():
                urls.append(sub.text.strip())
            elif local == "image":
                img_cnt += 1
            elif local == "video":
                vid_cnt += 1
    return {"kind": "urlset", "sitemaps": [], "urls": urls, "imageTags": img_cnt, "videoTags": vid_cnt}


def analyze_sitemap_inventory(
    shard_records: list[dict[str, Any]],
    prev_urls: set[str] | None,
    gsc_active_urls: set[str],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Pure analyzer for cross-shard duplicates, run-to-run drops, and GSC gaps."""
    url_to_shards: dict[str, list[str]] = {}
    by_locale: Counter[str] = Counter()
    by_template: Counter[str] = Counter()
    total_images = 0
    total_videos = 0
    shard_summaries = []

    for sh in shard_records:
        shard_name = sh["sitemap"].rstrip("/").split("/")[-1]
        locs = sh.get("urls") or []
        for u in locs:
            url_to_shards.setdefault(u, []).append(shard_name)
        total_images += int(sh.get("imageTags", 0))
        total_videos += int(sh.get("videoTags", 0))
        shard_summaries.append(
            {
                "sitemap": sh["sitemap"],
                "http": sh.get("http"),
                "urlCount": len(locs),
                "imageTags": int(sh.get("imageTags", 0)),
                "videoTags": int(sh.get("videoTags", 0)),
                "cfCache": sh.get("cfCache"),
                "age": sh.get("age"),
                "first": locs[0] if locs else None,
                "last": locs[-1] if locs else None,
            }
        )

    current_urls = set(url_to_shards.keys())
    for u in current_urls:
        c = classify_url_path(u, config)
        by_locale[c["locale"]] += 1
        by_template[c["template"]] += 1

    dupes = {u: shs for u, shs in url_to_shards.items() if len(shs) > 1}
    dupe_pairs = Counter(" <-> ".join(shs) for shs in dupes.values())

    added_urls: list[str] = []
    dropped_urls: list[str] = []
    if prev_urls is not None:
        added_urls = sorted(current_urls - prev_urls)
        dropped_urls = sorted(prev_urls - current_urls)

    origin_scheme = urllib.parse.urlsplit(config.get("origin") or "").scheme.lower()
    gsc_not_in_sm = gsc_active_urls - current_urls
    gsc_missing_param: list[str] = []
    gsc_missing_clean: list[str] = []
    for u in sorted(gsc_not_in_sm):
        base_u, frag = urllib.parse.urldefrag(u)
        if frag and base_u in current_urls:
            gsc_missing_param.append(u)
            continue
        if origin_scheme == "https" and u.startswith("http://"):
            upgraded = "https://" + base_u[len("http://") :]
            if upgraded in current_urls or upgraded.rstrip("/") in current_urls:
                gsc_missing_param.append(u)
                continue
        if "?" in u or "#" in u:
            gsc_missing_param.append(u)
        else:
            gsc_missing_clean.append(u)

    alerts = []
    if dupes:
        alerts.append(
            {
                "severity": "CRITICAL",
                "type": "sitemap_cross_shard_duplicates",
                "count": len(dupes),
                "detail": f"{len(dupes)} URLs duplicated across sitemap shards ({dict(dupe_pairs.most_common(5))})",
            }
        )
    if prev_urls is not None and len(dropped_urls) > 0:
        drop_pct = (len(dropped_urls) / max(len(prev_urls), 1)) * 100.0
        sev = "CRITICAL" if (len(dropped_urls) >= 50 or drop_pct >= 5.0) else "WARNING"
        alerts.append(
            {
                "severity": sev,
                "type": "sitemap_urls_dropped",
                "count": len(dropped_urls),
                "dropPct": round(drop_pct, 2),
                "detail": f"{len(dropped_urls)} URLs ({drop_pct:.1f}%) disappeared from live sitemap since last run",
            }
        )
    if gsc_missing_clean:
        alerts.append(
            {
                "severity": "CRITICAL" if len(gsc_missing_clean) >= 20 else "WARNING",
                "type": "gsc_active_missing_from_sitemap",
                "count": len(gsc_missing_clean),
                "detail": f"{len(gsc_missing_clean)} clean-path GSC-active URLs are absent from live sitemaps",
            }
        )

    return {
        "shardCount": len(shard_summaries),
        "sumShardUrls": sum(s["urlCount"] for s in shard_summaries),
        "uniqueUrlCount": len(current_urls),
        "totalImageTags": total_images,
        "totalVideoTags": total_videos,
        "byLocale": dict(by_locale.most_common()),
        "byTemplate": dict(by_template.most_common()),
        "duplicateUrlCount": len(dupes),
        "duplicateShardPairs": dict(dupe_pairs.most_common(10)),
        "duplicateSample": list(dupes.items())[:15],
        "diffVsPreviousRun": {
            "hasPrevious": prev_urls is not None,
            "addedCount": len(added_urls),
            "droppedCount": len(dropped_urls),
            "droppedSample": dropped_urls[:30],
            "addedSample": added_urls[:20],
        },
        "gscActiveMissingFromSitemap": {
            "cleanCount": len(gsc_missing_clean),
            "paramCount": len(gsc_missing_param),
            "cleanSample": gsc_missing_clean[:30],
            "paramSample": gsc_missing_param[:15],
        },
        "shards": shard_summaries,
        "alerts": alerts,
        "_currentUrls": current_urls,
    }


def collect_live_sitemaps(
    config: dict[str, Any], allowed_hosts: set[str]
) -> tuple[str, int | None, list[dict[str, Any]], list[str], list[str]]:
    robots_errors: list[str] = []
    sitemap_errors: list[str] = []
    origin = config["origin"]
    robots_res = fetch_live_url(f"{origin}/robots.txt", allowed_hosts=allowed_hosts)
    robots_status = robots_res.get("status")
    robots_txt = (robots_res.get("body") or "") if (robots_status == 200 and not robots_res.get("error")) else ""
    if robots_res.get("error") or (robots_status or 0) >= 400:
        robots_errors.append(f"robots.txt fetch issue: status={robots_status} err={robots_res.get('error')}")

    index_url = ((config.get("sitemaps") or {}).get("indexUrl")) or f"{origin}/sitemap.xml"
    queue = [(index_url, 0)]
    seen_sitemaps: set[str] = set()
    shard_records: list[dict[str, Any]] = []

    while queue:
        sm_url, depth = queue.pop(0)
        if sm_url in seen_sitemaps or depth > 2:
            continue
        seen_sitemaps.add(sm_url)
        res = fetch_live_url(sm_url, allowed_hosts=allowed_hosts, timeout=30.0)
        if res.get("error") or (res.get("status") or 0) != 200:
            sitemap_errors.append(f"Sitemap fetch failed ({sm_url}): status={res.get('status')} err={res.get('error')}")
            shard_records.append(
                {
                    "sitemap": sm_url,
                    "http": res.get("status"),
                    "urls": [],
                    "imageTags": 0,
                    "videoTags": 0,
                    "cfCache": (res.get("headers") or {}).get("cf-cache-status"),
                    "age": (res.get("headers") or {}).get("age"),
                }
            )
            continue
        try:
            parsed = parse_sitemap_xml(res["body"])
        except Exception as exc:
            sitemap_errors.append(f"Sitemap XML parse error ({sm_url}): {exc}")
            continue
        if parsed["kind"] == "index":
            for child in parsed["sitemaps"]:
                queue.append((child, depth + 1))
        else:
            hdrs = res.get("headers") or {}
            shard_records.append(
                {
                    "sitemap": sm_url,
                    "http": res.get("status"),
                    "urls": parsed["urls"],
                    "imageTags": parsed["imageTags"],
                    "videoTags": parsed["videoTags"],
                    "cfCache": hdrs.get("cf-cache-status"),
                    "age": hdrs.get("age"),
                }
            )
    return robots_txt, robots_status, shard_records, sitemap_errors, robots_errors


def _robots_pattern_matches(pattern: str, path: str) -> bool:
    """RFC 9309 wildcard/end-anchor matching against a URL path."""
    if not pattern:
        return False
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    regex = "^" + ".*".join(re.escape(part) for part in body.split("*"))
    if anchored:
        regex += "$"
    return re.match(regex, path) is not None


def _robots_bot_allowed(groups: list[tuple[list[str], list[tuple[str, str]]]], bot: str, path: str = "/") -> tuple[bool, str | None, str | None]:
    """Return (allowed, matched_agent, winning_rule) for `bot` on `path`."""
    bot_l = bot.lower()
    matched_exact = False
    matched_wildcard = False
    exact_rules: list[tuple[str, str]] = []
    wildcard_rules: list[tuple[str, str]] = []
    for agents, rules in groups:
        agents_l = [a.lower() for a in agents]
        if bot_l in agents_l:
            matched_exact = True
            exact_rules.extend(rules)
        elif "*" in agents_l:
            matched_wildcard = True
            wildcard_rules.extend(rules)
    if matched_exact:
        active_rules, matched_agent = exact_rules, bot
    elif matched_wildcard:
        active_rules, matched_agent = wildcard_rules, "*"
    else:
        return True, None, None

    best_len = -1
    best_kind = "allow"
    best_pattern: str | None = None
    for kind, pattern in active_rules:
        if kind == "disallow" and pattern == "":
            continue
        if _robots_pattern_matches(pattern, path):
            plen = len(pattern)
            # Longest match wins; RFC 9309 resolves equal-length tie in favor of Allow.
            if plen > best_len or (plen == best_len and kind == "allow" and best_kind == "disallow"):
                best_len = plen
                best_kind = kind
                best_pattern = pattern
    if best_len < 0:
        return True, matched_agent, None
    return (best_kind == "allow"), matched_agent, f"{best_kind.capitalize()}: {best_pattern}"


def audit_robots_ai_bots(
    robots_txt: str,
    config: dict[str, Any],
    *,
    robots_status: int | None = 200,
    robots_error: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse robots.txt groups (RFC 9309) and detect silent blocks on search & AI retrieval bots."""
    origin = config["origin"]
    robots_url = f"{origin}/robots.txt"

    # RFC 9309 §2.3: 5xx or network outage suspends crawling (CRITICAL); 4xx means allow-all.
    if robots_error or (robots_status is not None and robots_status >= 500):
        alert = {
            "severity": "CRITICAL",
            "rule": "robots_txt_unavailable",
            "url": robots_url,
            "detail": f"robots.txt unavailable (status={robots_status}, err={robots_error}); search engines suspend crawling on 5xx/unreachable robots.txt",
        }
        return (
            {
                "robotsHttpStatus": robots_status,
                "robotsError": robots_error,
                "robotsTxtEmpty": True,
                "sitemapDirectives": [],
                "blockedSearchBots": [],
                "blockedTrainingBots": [],
                "bots": {},
            },
            [alert],
        )

    clean_text = (robots_txt or "").lstrip("\ufeff") if robots_status == 200 else ""
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    sitemap_directives: list[str] = []
    cur_agents: list[str] = []
    cur_rules: list[tuple[str, str]] = []
    seen_rule_in_group = False

    for raw_line in clean_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        key_l = key.lower()
        if key_l == "user-agent":
            if seen_rule_in_group and cur_agents:
                groups.append((cur_agents, cur_rules))
                cur_agents = []
                cur_rules = []
                seen_rule_in_group = False
            if val:
                cur_agents.append(val)
        elif key_l in ("allow", "disallow"):
            if cur_agents:
                cur_rules.append((key_l, val))
                seen_rule_in_group = True
        elif key_l == "sitemap" and val:
            sitemap_directives.append(val)
        else:
            # Non-group directives like Crawl-delay still terminate the User-agent header block.
            if cur_agents:
                seen_rule_in_group = True
    if cur_agents:
        groups.append((cur_agents, cur_rules))

    hp = config.get("hygieneProbes") or {}
    allow_blocked = {str(b).lower() for b in (hp.get("allowBlockedAiBots") or [])}
    require_allowed = {str(b).lower() for b in (hp.get("requireAllowedAiBots") or [])}
    custom_search = hp.get("aiSearchBots")
    search_bots = list(custom_search) if isinstance(custom_search, list) and custom_search else list(ROBOTS_SEARCH_BOTS)
    training_bots = list(ROBOTS_TRAINING_BOTS)
    all_bots: list[str] = []
    seen_bots_l: set[str] = set()
    for b in [*search_bots, *training_bots, *(hp.get("requireAllowedAiBots") or [])]:
        b_str = str(b).strip()
        if b_str and b_str.lower() not in seen_bots_l:
            seen_bots_l.add(b_str.lower())
            all_bots.append(b_str)

    bots_status: dict[str, dict[str, Any]] = {}
    alerts: list[dict[str, Any]] = []
    search_set = {b.lower() for b in search_bots}

    for bot in all_bots:
        allowed, matched_agent, rule = _robots_bot_allowed(groups, bot, "/")
        bots_status[bot] = {
            "allowed": allowed,
            "matchedUserAgent": matched_agent,
            "winningRule": rule,
            "category": "search" if bot.lower() in search_set else "training",
        }
        if not allowed and bot.lower() not in allow_blocked:
            if bot.lower() == "googlebot":
                alerts.append(
                    {
                        "severity": "CRITICAL",
                        "rule": "googlebot_disallowed_in_robots",
                        "url": robots_url,
                        "detail": f"robots.txt blocks Googlebot at '/' via User-agent '{matched_agent}' ({rule})",
                    }
                )
            elif bot.lower() in search_set:
                alerts.append(
                    {
                        "severity": "WARNING",
                        "rule": "ai_search_bot_disallowed_in_robots",
                        "url": robots_url,
                        "detail": f"robots.txt blocks AI search crawler {bot} at '/' via User-agent '{matched_agent}' ({rule})",
                    }
                )
            elif bot.lower() in require_allowed:
                alerts.append(
                    {
                        "severity": "WARNING",
                        "rule": "ai_bot_disallowed_in_robots",
                        "url": robots_url,
                        "detail": f"robots.txt blocks required AI crawler {bot} at '/' via User-agent '{matched_agent}' ({rule})",
                    }
                )

    if clean_text.strip() and not sitemap_directives:
        alerts.append(
            {
                "severity": "INFO",
                "rule": "robots_missing_sitemap_directive",
                "url": robots_url,
                "detail": "robots.txt has no Sitemap: directive",
            }
        )

    blocked_search = [b for b, info in bots_status.items() if info["category"] == "search" and not info["allowed"]]
    blocked_training = [b for b, info in bots_status.items() if info["category"] == "training" and not info["allowed"]]
    audit = {
        "robotsHttpStatus": robots_status,
        "robotsTxtEmpty": not bool(clean_text.strip()),
        "sitemapDirectives": sitemap_directives,
        "blockedSearchBots": blocked_search,
        "blockedTrainingBots": blocked_training,
        "bots": bots_status,
    }
    return audit, alerts


def audit_llms_txt(
    llms_url: str,
    body: str,
    config: dict[str, Any],
    allowed_hosts: set[str],
    *,
    cb_tripped: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Check /llms.txt substance, GEO signals, and same-origin link health."""
    text = body or ""
    raw_bytes = len(text.encode("utf-8"))
    headings = re.findall(r"^#{1,3}\s+\S+", text, re.M)
    md_links = re.findall(r"\[[^\]]+\]\((https?://[^)\s]+)\)", text)
    bare_links = re.findall(r"https?://[^\s<>\"'`]+", text)

    seen_urls: set[str] = set()
    extracted: list[str] = []
    for raw_u in [*md_links, *bare_links]:
        u = raw_u.rstrip(").,;]>`*:\"'。，；：")
        if u and u not in seen_urls:
            seen_urls.add(u)
            extracted.append(u)

    same_origin: list[str] = []
    external_count = 0
    for u in extracted:
        host = (urllib.parse.urlsplit(u).hostname or "").lower()
        if host in allowed_hosts:
            if u != llms_url:
                same_origin.append(u)
        else:
            external_count += 1

    has_date = bool(re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text))
    has_disambig = bool(
        re.search(r"(not to be confused|official|canonical|disambiguat|消歧|官方)", text, re.I)
    )
    alerts: list[dict[str, Any]] = []
    if raw_bytes < 100 or (len(headings) == 0 and len(extracted) == 0):
        alerts.append(
            {
                "severity": "WARNING",
                "rule": "llms_txt_thin_or_empty",
                "url": llms_url,
                "detail": f"llms.txt appears thin/placeholder ({raw_bytes} bytes, {len(headings)} headings, {len(extracted)} URLs)",
            }
        )

    hp = config.get("hygieneProbes") or {}
    max_checks = max(0, int(hp.get("maxLlmsLinkChecks", 15)))
    probed: list[dict[str, Any]] = []
    broken: list[dict[str, Any]] = []
    if not cb_tripped and max_checks > 0 and same_origin:
        consec_err = 0
        for target_url in same_origin[:max_checks]:
            if consec_err >= 5:
                break
            res = fetch_live_url(target_url, allowed_hosts=allowed_hosts, timeout=15.0, retries=1)
            status = res.get("status")
            err = res.get("error")
            if err:
                consec_err += 1
                item = {"url": target_url, "status": status, "error": err, "noindex": False}
                probed.append(item)
                broken.append(item)
                continue
            consec_err = 0
            hdrs = res.get("headers") or {}
            html_body = res.get("body") or ""
            x_rob = hdrs.get("x-robots-tag", "")
            ctype = (hdrs.get("content-type") or "").lower()
            is_html_resp = (not ctype) or ("html" in ctype) or ("xhtml" in ctype)
            meta_noindex = False
            if html_body and is_html_resp:
                lp = _SeoHeadBodyParser()
                try:
                    lp.feed(html_body[:32768])
                    lp.close()
                except Exception:
                    pass
                meta_noindex = any("noindex" in entry.lower() for entry in lp.meta_robots)
            is_noindex = ("noindex" in x_rob.lower()) or meta_noindex
            item = {"url": target_url, "status": status, "error": None, "noindex": is_noindex}
            probed.append(item)
            if (status or 0) >= 400 or is_noindex:
                broken.append(item)

    if broken:
        sample = ", ".join(
            f"{b['url']} ({'noindex' if b.get('noindex') else (b.get('status') or b.get('error'))})"
            for b in broken[:5]
        )
        alerts.append(
            {
                "severity": "WARNING",
                "rule": "llms_txt_broken_or_noindex_links",
                "url": llms_url,
                "detail": f"{len(broken)}/{len(probed)} probed same-origin URL(s) in llms.txt are broken or noindex: {sample}",
            }
        )

    result = {
        "status": "ok",
        "url": llms_url,
        "http": 200,
        "bytes": raw_bytes,
        "error": None,
        "geoSignals": {
            "headingCount": len(headings),
            "totalUrlCount": len(extracted),
            "sameOriginUrlCount": len(same_origin),
            "externalUrlCount": external_count,
            "hasDateStamp": has_date,
            "hasDisambiguationCue": has_disambig,
        },
        "linkChecks": {
            "checkedCount": len(probed),
            "brokenOrNoindexCount": len(broken),
            "brokenOrNoindex": broken,
        },
    }
    return result, alerts


def _redact_indexnow_key(text: str, key: str) -> str:
    out = redact_secrets(text)
    if key:
        out = out.replace(key, "[REDACTED_INDEXNOW_KEY]")
        q = urllib.parse.quote(key, safe="")
        if q != key:
            out = out.replace(q, "[REDACTED_INDEXNOW_KEY]")
    return out


def submit_indexnow(
    config: dict[str, Any],
    urls: list[str],
    *,
    dry_run: bool = False,
    skip_key_verify: bool = False,
) -> dict[str, Any]:
    """Submit authorized same-origin URLs to IndexNow (crawl ping only, not indexing proof)."""
    in_cfg = config.get("indexNow") or {}
    if not in_cfg.get("enabled"):
        return {"ok": False, "error": "indexNow.enabled is not true in workspace config (fail closed)."}

    endpoint = str(in_cfg.get("endpoint") or DEFAULT_INDEXNOW_ENDPOINT).strip()
    ep_parts = urllib.parse.urlsplit(endpoint)
    ep_host = (ep_parts.hostname or "").lower()
    if (
        ep_parts.scheme != "https"
        or ep_parts.username
        or ep_parts.password
        or ep_parts.port not in (None, 443)
        or ep_host not in ALLOWED_INDEXNOW_HOSTS
    ):
        return {
            "ok": False,
            "error": f"Refused IndexNow endpoint host '{ep_host}': must be HTTPS on an official IndexNow endpoint ({', '.join(sorted(ALLOWED_INDEXNOW_HOSTS))}).",
        }

    key_env = str(in_cfg.get("keyEnv") or "INDEXNOW_KEY")
    key = str(in_cfg.get("key") or os.environ.get(key_env) or "").strip()
    if not INDEXNOW_KEY_RE.fullmatch(key):
        return {
            "ok": False,
            "error": f"IndexNow key missing or invalid (must match [A-Za-z0-9-]{{8,128}}; set indexNow.key or env {key_env}).",
        }
    masked_key = f"***({len(key)} chars)"

    origin = config["origin"]
    orig_parts = urllib.parse.urlsplit(origin)
    origin_host = (orig_parts.hostname or "").lower()
    origin_netloc = orig_parts.netloc.lower()
    allowed_hosts = _allowed_hosts(config)
    key_location = str(in_cfg.get("keyLocation") or f"{origin}/{key}.txt").strip()
    kl_parts = urllib.parse.urlsplit(key_location)
    if (
        kl_parts.scheme != "https"
        or kl_parts.username
        or kl_parts.password
        or kl_parts.netloc.lower() != origin_netloc
    ):
        return {
            "ok": False,
            "error": f"indexNow.keyLocation must be https on exact origin '{origin_netloc}'",
        }

    dedup_urls: list[str] = []
    seen: set[str] = set()
    invalid_urls: list[str] = []
    for raw_u in urls:
        u = str(raw_u).strip()
        if not u or u in seen:
            continue
        parts = urllib.parse.urlsplit(u)
        if (
            parts.scheme != "https"
            or parts.username
            or parts.password
            or parts.netloc.lower() != origin_netloc
        ):
            invalid_urls.append(u)
            continue
        seen.add(u)
        dedup_urls.append(u)

    if invalid_urls:
        return {
            "ok": False,
            "error": f"Refused cross-host, userinfo, port-mismatched, or non-https IndexNow URL(s): {', '.join(invalid_urls[:5])}",
        }
    if not dedup_urls:
        return {"ok": False, "error": "No valid same-origin URLs supplied for IndexNow submission."}
    if len(dedup_urls) > MAX_INDEXNOW_URLS_PER_CALL:
        return {
            "ok": False,
            "error": f"Batch exceeds safety cap ({len(dedup_urls)} > {MAX_INDEXNOW_URLS_PER_CALL} URLs per call).",
        }

    key_verified: bool | None = None
    if not skip_key_verify:
        kres = fetch_live_url(key_location, allowed_hosts=allowed_hosts, timeout=15.0, retries=1)
        final_kl = urllib.parse.urlsplit(kres.get("finalUrl") or key_location)
        if kres.get("error") or kres.get("status") != 200:
            safe_err = _redact_indexnow_key(str(kres.get("error") or ""), key)
            return {
                "ok": False,
                "error": f"IndexNow keyLocation live check failed (HTTP {kres.get('status')}, err={safe_err})",
                "keyVerified": False,
            }
        if final_kl.scheme != "https" or final_kl.netloc.lower() != origin_netloc:
            return {
                "ok": False,
                "error": f"IndexNow keyLocation redirected off exact origin '{origin_netloc}'",
                "keyVerified": False,
            }
        live_key = (kres.get("body") or "").strip()
        if live_key != key:
            return {
                "ok": False,
                "error": "IndexNow keyLocation body does not match configured key.",
                "keyVerified": False,
            }
        key_verified = True

    if dry_run:
        return {
            "ok": True,
            "dryRun": True,
            "endpoint": endpoint,
            "host": origin_host,
            "keyMasked": masked_key,
            "keyVerified": key_verified,
            "urlCount": len(dedup_urls),
            "urlList": dedup_urls,
            "note": "Dry-run only; no IndexNow request was sent.",
        }

    payload = {
        "host": origin_host,
        "key": key,
        "keyLocation": key_location,
        "urlList": dedup_urls,
    }
    status, data = _http_json(endpoint, method="POST", body=payload, timeout=20.0, retries=1)
    accepted = status in (200, 202)
    err_detail = None
    if not accepted:
        if isinstance(data, dict):
            raw_err = data.get("error") or data.get("message") or (json.dumps(data, ensure_ascii=False)[:300] if data else f"HTTP {status}")
        else:
            raw_err = str(data or f"HTTP {status}")
        err_detail = _redact_indexnow_key(str(raw_err), key)
    return {
        "ok": accepted,
        "dryRun": False,
        "endpoint": endpoint,
        "host": origin_host,
        "keyMasked": masked_key,
        "keyVerified": key_verified,
        "httpStatus": status,
        "urlCount": len(dedup_urls),
        "urlList": dedup_urls,
        "submittedAt": iso_utc() if accepted else None,
        "error": err_detail,
        "note": "IndexNow 200/202 confirms crawl-ping receipt only; verify indexing separately via GSC/Bing.",
    }


# ---------------------------------------------------------------------------
# Deterministic Opportunity & Anomaly Miner
# ---------------------------------------------------------------------------


def _pct_delta(curr: float, prev: float) -> float | None:
    if prev == 0:
        return None
    return round(((curr - prev) / prev) * 100.0, 1)


def _bucket_calendar_weeks(recent_dates: list[dict[str, Any]], window_start_str: str | None) -> list[dict[str, Any]]:
    """Bucket daily GSC rows into 4 exact 7-day calendar weeks even when days are sparse."""
    if not recent_dates and not window_start_str:
        return []
    by_day = {r["date"]: r for r in recent_dates if r.get("date")}
    if window_start_str:
        start_d = dt.date.fromisoformat(window_start_str)
    else:
        start_d = dt.date.fromisoformat(min(by_day.keys()))
    weeks = []
    for wi in range(4):
        w_start = start_d + dt.timedelta(days=wi * 7)
        w_end = w_start + dt.timedelta(days=6)
        wc = 0
        wi_imp = 0
        for off in range(7):
            d_key = (w_start + dt.timedelta(days=off)).isoformat()
            row = by_day.get(d_key)
            if row:
                wc += int(row.get("clicks", 0))
                wi_imp += int(row.get("impressions", 0))
        weeks.append(
            {
                "week": f"W{wi + 1}",
                "range": [w_start.isoformat(), w_end.isoformat()],
                "clicks": wc,
                "impressions": wi_imp,
                "ctr": round((wc / wi_imp) * 100.0, 2) if wi_imp else 0.0,
            }
        )
    return weeks


def mine_opportunities(
    gsc_by_type: dict[str, dict[str, Any]],
    config: dict[str, Any],
    locked_urls: set[str],
    recent_start_date: str | None = None,
) -> dict[str, Any]:
    """Mine striking-distance, low-CTR, evergreen decay, and cannibalization per search type."""
    st_configs = {st["type"]: st for st in (config.get("searchTypes") or DEFAULT_SEARCH_TYPES)}
    results: dict[str, Any] = {}

    for st_name, payload in gsc_by_type.items():
        st_cfg = st_configs.get(st_name, DEFAULT_SEARCH_TYPES[0])
        pos_lo, pos_hi = st_cfg.get("posRange", [5, 20])
        min_impr = int(st_cfg.get("minImpressions", 100))
        min_clicks = int(st_cfg.get("minClicks", 5))
        decay_pct = float(st_cfg.get("decayDropPct", 20))
        low_ctr_max_pos = float(st_cfg.get("lowCtrMaxPos", 8))
        low_ctr_ratio = float(st_cfg.get("lowCtrRatio", 0.6))

        rec_tot = payload.get("recentTotals") or {"clicks": 0, "impressions": 0, "ctr": 0.0, "position": 0.0}
        prev_tot = payload.get("previousTotals") or {"clicks": 0, "impressions": 0, "ctr": 0.0, "position": 0.0}
        d90_tot = payload.get("d90Totals") or {"clicks": 0, "impressions": 0, "ctr": 0.0, "position": 0.0}

        rec_pages = payload.get("recentPages") or []
        prev_pages = payload.get("previousPages") or []
        rec_qp = payload.get("recentQueryPage") or []
        rec_dates = payload.get("recentDates") or []

        # Visible query-page share (exposes Google's anonymized-query filtering).
        qp_clicks = sum(r.get("clicks", 0) for r in rec_qp)
        qp_impr = sum(r.get("impressions", 0) for r in rec_qp)
        vis_click_pct = round((qp_clicks / rec_tot["clicks"]) * 100.0, 1) if rec_tot.get("clicks") else 0.0
        vis_impr_pct = round((qp_impr / rec_tot["impressions"]) * 100.0, 1) if rec_tot.get("impressions") else 0.0

        weekly_trend = _bucket_calendar_weeks(rec_dates, recent_start_date)

        # Page-level evergreen decay vs dated/seasonal movement.
        prev_map = {r["page"]: r for r in prev_pages if r.get("page")}
        rec_map = {r["page"]: r for r in rec_pages if r.get("page")}
        evergreen_decay = []
        dated_or_seasonal_drops = []
        top_gainers = []

        for page_url, prev_r in prev_map.items():
            if prev_r.get("impressions", 0) < min_impr:
                continue
            curr_r = rec_map.get(page_url, {"clicks": 0, "impressions": 0, "ctr": 0.0, "position": 0.0})
            impr_delta = _pct_delta(curr_r["impressions"], prev_r["impressions"]) or 0.0
            click_delta = _pct_delta(curr_r["clicks"], prev_r["clicks"])
            cls = classify_url_path(page_url, config)
            dropped = (impr_delta <= -decay_pct) or (
                prev_r.get("clicks", 0) >= min_clicks and click_delta is not None and click_delta <= -decay_pct
            )
            if dropped:
                rec_item = {
                    "url": page_url,
                    "template": cls["template"],
                    "locale": cls["locale"],
                    "lifecycle": cls["lifecycle"],
                    "lockedInObservation": page_url in locked_urls,
                    "prevClicks": prev_r["clicks"],
                    "currClicks": curr_r["clicks"],
                    "clickDeltaPct": click_delta,
                    "prevImpressions": prev_r["impressions"],
                    "currImpressions": curr_r["impressions"],
                    "imprDeltaPct": impr_delta,
                    "prevPos": prev_r["position"],
                    "currPos": curr_r["position"],
                }
                if cls["lifecycle"] == "evergreen":
                    evergreen_decay.append(rec_item)
                else:
                    dated_or_seasonal_drops.append(rec_item)

        for page_url, curr_r in rec_map.items():
            prev_r = prev_map.get(page_url, {"clicks": 0, "impressions": 0})
            gain = curr_r["clicks"] - prev_r["clicks"]
            if gain >= max(min_clicks, 3):
                top_gainers.append(
                    {
                        "url": page_url,
                        "clicks": curr_r["clicks"],
                        "prevClicks": prev_r["clicks"],
                        "clickGain": gain,
                        "impressions": curr_r["impressions"],
                        "position": curr_r["position"],
                    }
                )

        evergreen_decay.sort(key=lambda x: (x["currClicks"] - x["prevClicks"], x["currImpressions"] - x["prevImpressions"]))
        top_gainers.sort(key=lambda x: -x["clickGain"])

        # Striking-distance queries (per-search-type posRange & impression floor).
        striking_distance = []
        for r in rec_qp:
            if r.get("impressions", 0) >= min_impr and pos_lo <= float(r.get("position", 999)) <= pos_hi:
                striking_distance.append(
                    {
                        "query": r.get("query"),
                        "url": r.get("page"),
                        "clicks": r["clicks"],
                        "impressions": r["impressions"],
                        "ctr": r["ctr"],
                        "position": r["position"],
                        "lockedInObservation": r.get("page") in locked_urls,
                    }
                )
        striking_distance.sort(key=lambda x: (-x["impressions"], x["position"]))

        # High-impression, strong-position, low-CTR pages.
        site_ctr = float(rec_tot.get("ctr") or 0.0)
        ctr_threshold = site_ctr * low_ctr_ratio
        low_ctr_pages = []
        for r in rec_pages:
            if (
                r.get("impressions", 0) >= min_impr
                and float(r.get("position", 999)) <= low_ctr_max_pos
                and float(r.get("ctr", 0.0)) < ctr_threshold
            ):
                cls = classify_url_path(r["page"], config)
                low_ctr_pages.append(
                    {
                        "url": r["page"],
                        "template": cls["template"],
                        "locale": cls["locale"],
                        "clicks": r["clicks"],
                        "impressions": r["impressions"],
                        "ctr": r["ctr"],
                        "siteCtr": site_ctr,
                        "position": r["position"],
                        "lockedInObservation": r["page"] in locked_urls,
                    }
                )
        low_ctr_pages.sort(key=lambda x: (-x["impressions"], x["ctr"]))

        # Same-locale keyword cannibalization.
        by_query_locale: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for r in rec_qp:
            if r.get("impressions", 0) >= max(20, min_impr // 5) and r.get("query") and r.get("page"):
                cls = classify_url_path(r["page"], config)
                by_query_locale[(r["query"], cls["locale"])].append(r)
        cannibalization = []
        for (query, loc), entries in by_query_locale.items():
            if len(entries) < 2:
                continue
            entries.sort(key=lambda x: -x["impressions"])
            tot_i = sum(e["impressions"] for e in entries)
            if tot_i >= min_impr and entries[1]["impressions"] >= tot_i * 0.25:
                cannibalization.append(
                    {
                        "query": query,
                        "locale": loc,
                        "totalImpressions": tot_i,
                        "competingPages": [
                            {
                                "url": e["page"],
                                "impressions": e["impressions"],
                                "clicks": e["clicks"],
                                "position": e["position"],
                            }
                            for e in entries[:4]
                        ],
                    }
                )
        cannibalization.sort(key=lambda x: -x["totalImpressions"])

        results[st_name] = {
            "totals": {
                "recent": rec_tot,
                "previous": prev_tot,
                "d90": d90_tot,
                "clickDeltaPct": _pct_delta(rec_tot.get("clicks", 0), prev_tot.get("clicks", 0)),
                "imprDeltaPct": _pct_delta(rec_tot.get("impressions", 0), prev_tot.get("impressions", 0)),
            },
            "anonymizedQueryCoverage": {
                "visibleQueryPageClicks": qp_clicks,
                "visibleClickSharePct": vis_click_pct,
                "visibleQueryPageImpressions": qp_impr,
                "visibleImprSharePct": vis_impr_pct,
            },
            "weeklyTrend": weekly_trend,
            "evergreenDecay": evergreen_decay[:20],
            "datedOrSeasonalDrops": dated_or_seasonal_drops[:15],
            "topGainers": top_gainers[:15],
            "strikingDistance": striking_distance[:25],
            "lowCtrPages": low_ctr_pages[:20],
            "cannibalization": cannibalization[:15],
        }
    return results


GROWTH_INTENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "comparison_vs",
        re.compile(r"(?:\bvs\.?\b|\bversus\b|\balternatives?\b|\bcompar(?:e|ison)\b|对比|区别|替代|比較|違い)", re.I),
    ),
    (
        "mini_tool",
        re.compile(
            r"(?:\bcalculator\b|\bgenerator\b|\bconverter\b|\bmaker\b|\bbuilder\b|\btemplate\b|\bsize\s+chart\b|\bgrid\b|\bchecker\b|\bplanner\b|计算器|生成器|转换器|模板|空白|尺寸|サイズ|テンプレート|メーカー)",
            re.I,
        ),
    ),
    (
        "guide_or_data",
        re.compile(r"(?:\bbest\b|\bhow\s+to\b|\bguide\b|\breview\b|\bstats?\b|\bstatistics\b|\bbenchmark\b|攻略|指南|推荐|ベスト|おすすめ)", re.I),
    ),
]


def build_growth_signals(
    gsc_by_type: dict[str, dict[str, Any]],
    opportunities: dict[str, Any],
    config: dict[str, Any],
    locked_urls: set[str],
) -> dict[str, Any]:
    """Build Outrank-style offensive growth signals (refresh briefs, high-intent new pages, buyer prompts)."""
    web_payload = gsc_by_type.get("web") or {}
    web_opp = opportunities.get("web") or {}
    rec_qp = web_payload.get("recentQueryPage") or []
    rec_pages = {r["page"]: r for r in (web_payload.get("recentPages") or []) if r.get("page")}
    web_cfg = next(
        (st for st in (config.get("searchTypes") or DEFAULT_SEARCH_TYPES) if st.get("type") == "web"),
        DEFAULT_SEARCH_TYPES[0],
    )
    min_impr = int(web_cfg.get("minImpressions", 100))

    queries_by_url: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rec_qp:
        p = row.get("page")
        q = row.get("query")
        if p and q:
            queries_by_url[p].append(
                {
                    "query": q,
                    "clicks": int(row.get("clicks", 0)),
                    "impressions": int(row.get("impressions", 0)),
                    "ctr": float(row.get("ctr", 0.0)),
                    "position": float(row.get("position", 0.0)),
                }
            )
    for p in queries_by_url:
        queries_by_url[p].sort(key=lambda x: (-x["impressions"], -x["clicks"]))

    cand_map: dict[str, dict[str, Any]] = {}

    def _ensure_cand(url: str) -> dict[str, Any]:
        if url not in cand_map:
            cls = classify_url_path(url, config)
            pr = rec_pages.get(url) or {}
            cand_map[url] = {
                "url": url,
                "template": cls["template"],
                "locale": cls["locale"],
                "lifecycle": cls["lifecycle"],
                "reasons": [],
                "clicks": int(pr.get("clicks", 0)),
                "impressions": int(pr.get("impressions", 0)),
                "ctr": float(pr.get("ctr", 0.0)),
                "position": float(pr.get("position", 0.0)),
                "topQueries": queries_by_url.get(url, [])[:5],
                "score": 0.0,
            }
        return cand_map[url]

    for item in web_opp.get("evergreenDecay") or []:
        u = item.get("url")
        if not u or u in locked_urls or item.get("lifecycle") != "evergreen":
            continue
        c = _ensure_cand(u)
        if "evergreen_decay" not in c["reasons"]:
            c["reasons"].append("evergreen_decay")
        c["score"] += max(0, int(item.get("prevImpressions", 0)) - int(item.get("currImpressions", 0))) + 30 * max(
            0, int(item.get("prevClicks", 0)) - int(item.get("currClicks", 0))
        )

    for item in web_opp.get("lowCtrPages") or []:
        u = item.get("url")
        if not u or u in locked_urls:
            continue
        cls = classify_url_path(u, config)
        if cls["lifecycle"] != "evergreen":
            continue
        c = _ensure_cand(u)
        if "low_ctr" not in c["reasons"]:
            c["reasons"].append("low_ctr")
        c["score"] += int(item.get("impressions", 0)) * 1.2

    for item in web_opp.get("strikingDistance") or []:
        u = item.get("url")
        if not u or u in locked_urls:
            continue
        cls = classify_url_path(u, config)
        if cls["lifecycle"] != "evergreen":
            continue
        c = _ensure_cand(u)
        if "striking_distance" not in c["reasons"]:
            c["reasons"].append("striking_distance")
        c["score"] += int(item.get("impressions", 0))

    refresh_candidates = sorted(cand_map.values(), key=lambda x: (-x["score"], -x["impressions"]))[:8]
    for c in refresh_candidates:
        c["score"] = round(c["score"], 1)

    intent_floor = max(20, min_impr // 4)
    seen_q_bucket: set[tuple[str, str]] = set()
    new_page_signals: list[dict[str, Any]] = []
    for row in sorted(rec_qp, key=lambda x: (-int(x.get("impressions", 0)), float(x.get("position", 999)))):
        q = str(row.get("query") or "").strip()
        p = str(row.get("page") or "").strip()
        impr = int(row.get("impressions", 0))
        pos = float(row.get("position", 999))
        if not q or impr < intent_floor:
            continue
        bucket = None
        for bname, pat in GROWTH_INTENT_PATTERNS:
            if pat.search(q):
                bucket = bname
                break
        if not bucket:
            continue
        cls = classify_url_path(p, config)
        landing_is_generic = cls["template"] in ("home", "other") or cls["strippedPath"] in ("/", "")
        if not landing_is_generic and pos <= 5.0:
            continue
        key = (bucket, q.lower())
        if key in seen_q_bucket:
            continue
        seen_q_bucket.add(key)
        new_page_signals.append(
            {
                "archetype": bucket,
                "query": q,
                "currentLandingUrl": p,
                "currentTemplate": cls["template"],
                "locale": cls["locale"],
                "landingIsGeneric": landing_is_generic,
                "clicks": int(row.get("clicks", 0)),
                "impressions": impr,
                "ctr": float(row.get("ctr", 0.0)),
                "position": pos,
            }
        )
        if len(new_page_signals) >= 15:
            break

    growth_cfg = config.get("growthProbes") or {}
    buyer_prompts = [str(p).strip() for p in (growth_cfg.get("buyerPrompts") or []) if str(p).strip()]
    return {
        "topRefreshCandidates": refresh_candidates,
        "highIntentNewPageSignals": new_page_signals,
        "buyerPrompts": buyer_prompts,
    }


# ---------------------------------------------------------------------------
# Workspace JSON Ledger (experiments, decisions, indexQueue, baselines)
# ---------------------------------------------------------------------------


def default_ledger() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "runs": [],
        "experiments": [],
        "decisions": [],
        "indexQueue": [],
    }


def load_ledger(state_dir: Path) -> dict[str, Any]:
    data = load_json_file(state_dir / "ledger.json")
    if not isinstance(data, dict):
        return default_ledger()
    for k in ("runs", "experiments", "decisions", "indexQueue"):
        data.setdefault(k, [])
    return data


def save_ledger(state_dir: Path, ledger: dict[str, Any]) -> None:
    atomic_write_json(state_dir / "ledger.json", ledger)


def get_locked_urls(ledger: dict[str, Any], as_of_date: dt.date | None = None) -> set[str]:
    today = as_of_date or utc_now().date()
    locked: set[str] = set()
    for exp in ledger.get("experiments") or []:
        if exp.get("status") != "observing":
            continue
        due_str = exp.get("reviewDueAt")
        if not due_str:
            locked.update(exp.get("urls") or [])
            continue
        try:
            due = dt.date.fromisoformat(due_str[:10])
            if today < due:
                locked.update(exp.get("urls") or [])
        except Exception:
            locked.update(exp.get("urls") or [])
    return locked


def get_due_experiments(ledger: dict[str, Any], as_of_date: dt.date | None = None) -> list[dict[str, Any]]:
    today = as_of_date or utc_now().date()
    due_list: list[dict[str, Any]] = []
    for exp in ledger.get("experiments") or []:
        if exp.get("status") not in ("observing", "ready_for_review"):
            continue
        due_str = exp.get("reviewDueAt")
        if not due_str:
            continue
        try:
            due = dt.date.fromisoformat(due_str[:10])
            if today >= due:
                due_list.append(exp)
        except Exception:
            pass
    return due_list


def active_suppressed_decisions(ledger: dict[str, Any], as_of_date: dt.date | None = None) -> list[dict[str, Any]]:
    today = as_of_date or utc_now().date()
    active: list[dict[str, Any]] = []
    for dec in ledger.get("decisions") or []:
        if dec.get("action") not in ("rejected", "deferred", "resolved"):
            continue
        reopen = dec.get("reopenAfter")
        if reopen:
            try:
                if today >= dt.date.fromisoformat(reopen[:10]):
                    continue
            except Exception:
                pass
        active.append(dec)
    return active


def prune_old_runs(runs_dir: Path, retain: int) -> list[str]:
    if not runs_dir.exists() or retain <= 0:
        return []
    dirs = sorted([p for p in runs_dir.iterdir() if p.is_dir()], key=lambda p: p.name)
    removed = []
    while len(dirs) > retain:
        victim = dirs.pop(0)
        shutil.rmtree(victim, ignore_errors=True)
        removed.append(victim.name)
    return removed


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------


def cmd_auth_check(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_state_dir(workspace, args.state_dir)
    config_path = resolve_config_path(workspace, state_dir, args.config)
    config = load_json_file(config_path, {}) if config_path.exists() else {}
    creds_dir = resolve_credentials_dir(args.credentials_dir, config)
    auth = GoogleAuthManager(creds_dir)
    status = auth.inspect_status()
    sites_res: dict[str, Any] = {"sites": [], "error": None}
    if status["hasOAuthToken"]:
        sites_res = gsc_list_sites(auth)

    configured_prop = (config or {}).get("gscProperty")
    prop_authorized = None
    if configured_prop:
        prop_authorized = any(s.get("url") == configured_prop for s in sites_res.get("sites") or [])

    output = {
        "auth": status,
        "configuredGscProperty": configured_prop,
        "configuredPropertyAuthorized": prop_authorized,
        "gscSites": sites_res.get("sites"),
        "gscError": sites_res.get("error"),
        "gitIgnoreCheck": check_git_ignored(workspace, state_dir),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if not sites_res.get("error") else 1


def cmd_run(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_state_dir(workspace, args.state_dir)
    config_path = resolve_config_path(workspace, state_dir, args.config)
    config = load_config(config_path)

    git_check = check_git_ignored(workspace, state_dir)
    if git_check.get("inGitRepo") and not git_check.get("ignored") and not args.allow_unignored and not args.dry_run:
        print(
            json.dumps(
                {
                    "error": f"State directory '{git_check.get('relativePath')}' is NOT gitignored. "
                    "Use a gitignored path (default .local/site-seo-loop) or pass --allow-unignored.",
                },
                ensure_ascii=False,
                indent=2,
            ),
            file=sys.stderr,
        )
        return 2

    creds_dir = resolve_credentials_dir(args.credentials_dir, config)
    auth = GoogleAuthManager(creds_dir)
    ledger = load_ledger(state_dir)
    baselines = load_json_file(state_dir / "baselines.json", {}) or {}
    quotas = config["quotas"]
    allowed_hosts = _allowed_hosts(config)

    run_date = utc_now().strftime("%Y-%m-%d")
    run_id = f"{run_date}-{utc_now().strftime('%H%M%S')}"
    runs_dir = state_dir / "runs"
    run_dir = runs_dir / run_date
    if not args.dry_run:
        run_dir.mkdir(parents=True, exist_ok=True)

    degraded_sources: list[str] = []

    # 0. Non-mutating Git freshness sync (git fetch + recent remote commits for lag reconciliation).
    repo_freshness = collect_git_freshness(workspace, fetch=not args.skip_git_fetch)
    if repo_freshness.get("fetchError"):
        degraded_sources.append(f"git_fetch: {repo_freshness['fetchError']}")
    git_alerts = build_git_freshness_alerts(repo_freshness)

    # 1. Detect finalized GSC date & explicit windows.
    finalized_date, det_err = gsc_detect_finalized_date(auth, config["gscProperty"])
    if det_err:
        degraded_sources.append(f"gsc_finalized_date_fallback: {det_err}")
    windows = compute_explicit_windows(finalized_date)
    max_gsc_rows = int(quotas.get("maxGscRows", 100000))

    # 2. Collect GSC across configured searchTypes.
    gsc_by_type: dict[str, dict[str, Any]] = {}
    gsc_active_urls: set[str] = set()
    gsc_errors: list[str] = []

    for st_cfg in config["searchTypes"]:
        st_name = st_cfg["type"]
        rec_s, rec_e = windows["recent"]
        prv_s, prv_e = windows["previous"]
        d90_s, d90_e = windows["90d"]

        def _q(sd: str, ed: str, dims: list[str] | None, lim: int = max_gsc_rows) -> dict[str, Any]:
            r = gsc_query_paginated(
                auth,
                config["gscProperty"],
                sd,
                ed,
                dimensions=dims,
                search_type=st_name,
                max_rows=lim,
            )
            if r.get("error"):
                gsc_errors.append(f"{st_name} {sd}..{ed} {dims}: {r['error']}")
            return r

        rec_tot_r = _q(rec_s, rec_e, None, 1)
        prv_tot_r = _q(prv_s, prv_e, None, 1)
        d90_tot_r = _q(d90_s, d90_e, None, 1)
        rec_date_r = _q(rec_s, rec_e, ["date"], 60)
        rec_page_r = _q(rec_s, rec_e, ["page"])
        prv_page_r = _q(prv_s, prv_e, ["page"])
        rec_qp_r = _q(rec_s, rec_e, ["query", "page"])
        rec_country_r = _q(rec_s, rec_e, ["country"], 250)
        rec_device_r = _q(rec_s, rec_e, ["device"], 20)
        rec_sa_r = _q(rec_s, rec_e, ["searchAppearance"], 50)

        for r in rec_page_r.get("rows") or []:
            if r.get("page"):
                gsc_active_urls.add(r["page"])

        gsc_by_type[st_name] = {
            "recentTotals": (rec_tot_r.get("rows") or [{}])[0],
            "previousTotals": (prv_tot_r.get("rows") or [{}])[0],
            "d90Totals": (d90_tot_r.get("rows") or [{}])[0],
            "recentDates": rec_date_r.get("rows") or [],
            "recentPages": rec_page_r.get("rows") or [],
            "previousPages": prv_page_r.get("rows") or [],
            "recentQueryPage": rec_qp_r.get("rows") or [],
            "recentCountries": (rec_country_r.get("rows") or [])[:15],
            "recentDevices": rec_device_r.get("rows") or [],
            "recentSearchAppearance": rec_sa_r.get("rows") or [],
            "truncated": any(x.get("truncated") for x in (rec_page_r, prv_page_r, rec_qp_r)),
        }

    gsc_sitemaps = gsc_list_sitemaps(auth, config["gscProperty"])
    if gsc_sitemaps.get("error"):
        degraded_sources.append(f"gsc_sitemaps: {gsc_sitemaps['error']}")

    # 3. Live sitemaps + cross-shard dupes + run-to-run diff.
    prev_sitemap_urls: set[str] | None = None
    prev_sm_file = state_dir / "latest-sitemap-urls.json.gz"
    if prev_sm_file.exists():
        try:
            with gzip.open(prev_sm_file, "rt", encoding="utf-8") as gz:
                prev_sitemap_urls = set(json.load(gz))
        except Exception:
            prev_sitemap_urls = None

    robots_txt, robots_status, shard_records, sm_errors, robots_errors = collect_live_sitemaps(config, allowed_hosts)
    robots_ai_audit, robots_ai_alerts = audit_robots_ai_bots(
        robots_txt,
        config,
        robots_status=robots_status,
        robots_error=robots_errors[0] if (robots_errors and (robots_status is None or robots_status >= 500)) else None,
    )
    sitemap_analysis = analyze_sitemap_inventory(shard_records, prev_sitemap_urls, gsc_active_urls, config)
    current_sm_urls = sitemap_analysis.pop("_currentUrls")
    if robots_errors:
        degraded_sources.extend(robots_errors[:2])
    if sm_errors:
        degraded_sources.extend(sm_errors[:5])

    # 4. Live HTML/schema/hygiene/drift checks on fixed cohort + top pages + anomalies.
    sample_candidates: list[str] = []
    seen_cand: set[str] = set()
    origin_scheme = urllib.parse.urlsplit(config["origin"]).scheme.lower()

    def _add_cand(u: str) -> None:
        if not u:
            return
        clean_u = urllib.parse.urldefrag(u.strip())[0]
        if not clean_u:
            return
        if origin_scheme == "https" and clean_u.startswith("http://"):
            return
        if clean_u not in seen_cand:
            seen_cand.add(clean_u)
            sample_candidates.append(clean_u)

    _add_cand(config["origin"] + "/")
    for u in config.get("fixedCohortUrls") or []:
        _add_cand(u)
    web_pages = (gsc_by_type.get("web") or {}).get("recentPages") or []
    for r in sorted(web_pages, key=lambda x: (-x.get("clicks", 0), -x.get("impressions", 0)))[:10]:
        _add_cand(r["page"])
    for u in sitemap_analysis["gscActiveMissingFromSitemap"]["cleanSample"][:5]:
        _add_cand(u)
    sample_urls = sample_candidates[: int(quotas.get("maxSamplePages", 30))]

    page_snapshots: list[dict[str, Any]] = []
    drift_findings: list[dict[str, Any]] = []
    consec_failures = 0
    cb_limit = int(quotas.get("circuitBreakerThreshold", 5))
    cb_tripped = False

    for u in sample_urls:
        if consec_failures >= cb_limit:
            cb_tripped = True
            degraded_sources.append(f"HTTP probe circuit breaker tripped after {cb_limit} consecutive errors")
            break
        res = fetch_live_url(u, allowed_hosts=allowed_hosts)
        if res.get("error"):
            consec_failures += 1
            page_snapshots.append({"url": u, "status": None, "error": res["error"]})
            drift_findings.append({"severity": "CRITICAL", "rule": "fetch_error", "url": u, "detail": res["error"]})
            continue
        consec_failures = 0
        snap = parse_html_seo_signals(
            res.get("body") or "",
            res.get("headers") or {},
            u,
            res.get("finalUrl") or u,
            res.get("status"),
            res.get("redirectChain") or [],
            config,
        )
        page_snapshots.append(snap)
        drift_findings.extend(diff_page_against_baseline(snap, baselines.get(u), config))

    # Optional llms.txt (+ optional llms-full.txt) hygiene & link-health check.
    hp_cfg = config.get("hygieneProbes") or {}
    llms_path = hp_cfg.get("llmsTxtPath")
    llms_full_path = hp_cfg.get("llmsFullTxtPath")
    llms_check: dict[str, Any] = {
        "status": "skipped",
        "reason": "circuit_breaker_tripped" if cb_tripped else ("not_configured" if not (llms_path or llms_full_path) else "llmsTxtPath_not_configured"),
    }
    if llms_path and not cb_tripped:
        llms_url = urllib.parse.urljoin(config["origin"] + "/", str(llms_path).strip())
        lres = fetch_live_url(llms_url, allowed_hosts=allowed_hosts, timeout=15.0, retries=1)
        if lres.get("status") == 200 and not lres.get("error"):
            llms_check, llms_alerts = audit_llms_txt(
                llms_url,
                lres.get("body") or "",
                config,
                allowed_hosts,
                cb_tripped=cb_tripped,
            )
            drift_findings.extend(llms_alerts)
        else:
            llms_check = {
                "status": "error",
                "url": llms_url,
                "http": lres.get("status"),
                "bytes": len((lres.get("body") or "").encode("utf-8")),
                "error": lres.get("error"),
            }
            drift_findings.append(
                {
                    "severity": "WARNING",
                    "rule": "llms_txt_missing",
                    "url": llms_url,
                    "detail": f"Expected {llms_url} HTTP 200, got {lres.get('status')}",
                }
            )
    if llms_full_path and not cb_tripped:
        full_url = urllib.parse.urljoin(config["origin"] + "/", str(llms_full_path).strip())
        fres = fetch_live_url(full_url, allowed_hosts=allowed_hosts, timeout=15.0, retries=1)
        full_bytes = len((fres.get("body") or "").encode("utf-8"))
        full_ok = fres.get("status") == 200 and not fres.get("error") and full_bytes >= 100
        llms_check["llmsFullTxt"] = {
            "status": "ok" if full_ok else "error",
            "url": full_url,
            "http": fres.get("status"),
            "bytes": full_bytes,
            "error": fres.get("error"),
        }
        if not llms_path:
            llms_check["status"] = "ok" if full_ok else "error"
            llms_check.pop("reason", None)
        if not full_ok:
            drift_findings.append(
                {
                    "severity": "WARNING",
                    "rule": "llms_full_txt_missing_or_thin",
                    "url": full_url,
                    "detail": f"Expected non-empty {full_url} HTTP 200, got status={fres.get('status')} bytes={full_bytes}",
                }
            )

    # 5. Capped GSC URL Inspection.
    inspections: list[dict[str, Any]] = []
    if not args.skip_inspect:
        inspect_targets: list[str] = []
        seen_insp: set[str] = set()

        def _add_insp(u: str) -> None:
            if u and u not in seen_insp and len(inspect_targets) < quotas["maxInspectionsPerRun"]:
                seen_insp.add(u)
                inspect_targets.append(u)

        for q_item in ledger.get("indexQueue") or []:
            if q_item.get("status") in ("submitted", "ready_for_submit", "pending_edge_fresh"):
                _add_insp(q_item.get("url", ""))
        for u in config.get("fixedCohortUrls") or []:
            _add_insp(u)
        for u in sitemap_analysis["diffVsPreviousRun"]["droppedSample"][:10]:
            _add_insp(u)
        for u in sitemap_analysis["gscActiveMissingFromSitemap"]["cleanSample"][:10]:
            _add_insp(u)

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(2, quotas["maxHttpConcurrency"])) as ex:
            futs = [ex.submit(gsc_inspect_url, auth, config["gscProperty"], u) for u in inspect_targets]
            for fut in concurrent.futures.as_completed(futs):
                inspections.append(fut.result())
        inspections.sort(key=lambda x: x.get("url", ""))

    # Reconcile indexQueue against PASS inspections BEFORE building summary.
    insp_map = {i["url"]: i for i in inspections if i.get("url")}
    for q_item in ledger.get("indexQueue") or []:
        ir = insp_map.get(q_item.get("url", ""))
        if ir and ir.get("verdict") == "PASS":
            q_item["status"] = "indexed"
            q_item["indexedVerifiedAt"] = iso_utc()
            q_item["lastCrawlTime"] = ir.get("lastCrawlTime")

    # 6. Optional GA4, CrUX, Cloudflare cf sql bot logs.
    ga4_res: dict[str, Any] = {"status": "skipped", "reason": "ga4PropertyId not configured"}
    if not args.skip_ga4 and config.get("ga4PropertyId"):
        ga4_res = ga4_collect_organic(auth, config["ga4PropertyId"], *windows["recent"])
        if ga4_res.get("status") != "ok":
            degraded_sources.append(f"ga4: {ga4_res.get('error') or ga4_res.get('status')}")
        elif ga4_res.get("topPagesError"):
            degraded_sources.append(f"ga4_top_pages: {ga4_res['topPagesError']}")

    crux_res: dict[str, Any] = {"status": "skipped", "reason": "skipped by flag"}
    if not args.skip_crux:
        crux_res = crux_collect_origin(auth.read_api_key(), config["origin"])
        if crux_res.get("status") == "unavailable":
            degraded_sources.append(f"crux: {crux_res.get('error')}")

    cf_res: dict[str, Any] = {"status": "skipped", "reason": "skipped by flag"}
    if not args.skip_cf:
        cf_res = collect_cf_bot_logs(config)
        if cf_res.get("status") == "unavailable":
            degraded_sources.append(f"cf_sql: {cf_res.get('error')}")

    # 7. Mine opportunities & Outrank-style offensive growth signals respecting 28-day observation locks.
    locked_urls = get_locked_urls(ledger)
    due_experiments = get_due_experiments(ledger)
    suppressed_decisions = active_suppressed_decisions(ledger)
    opportunities = mine_opportunities(gsc_by_type, config, locked_urls, recent_start_date=windows["recent"][0])
    growth_signals = build_growth_signals(gsc_by_type, opportunities, config, locked_urls)

    # Combine all alerts sorted by severity.
    sev_rank = {"CRITICAL": 0, "WARNING": 1, "INFO": 2}
    all_alerts = sorted(
        [
            *git_alerts,
            *robots_ai_alerts,
            *sitemap_analysis.get("alerts", []),
            *drift_findings,
            *(cf_res.get("alerts") or []),
        ],
        key=lambda a: sev_rank.get(a.get("severity", "INFO"), 9),
    )

    summary = {
        "schemaVersion": 1,
        "runId": run_id,
        "runDate": run_date,
        "generatedAt": iso_utc(),
        "siteName": config.get("siteName") or config["origin"],
        "origin": config["origin"],
        "gscProperty": config["gscProperty"],
        "maturityStage": config["maturityStage"],
        "finalizedGscDate": finalized_date,
        "windows": windows,
        "repoFreshness": repo_freshness,
        "degradedSources": degraded_sources,
        "gscErrors": gsc_errors,
        "gsc": opportunities,
        "growthSignals": growth_signals,
        "gscBreakdowns": {
            st: {
                "countries": payload.get("recentCountries"),
                "devices": payload.get("recentDevices"),
                "searchAppearance": payload.get("recentSearchAppearance"),
                "truncated": payload.get("truncated"),
            }
            for st, payload in gsc_by_type.items()
        },
        "gscSitemapsApi": gsc_sitemaps.get("sitemaps") or [],
        "liveSitemaps": sitemap_analysis,
        "ga4": ga4_res,
        "crux": crux_res,
        "cloudflareBots": cf_res,
        "robotsAiAudit": robots_ai_audit,
        "llmsTxt": llms_check,
        "alerts": all_alerts,
        "alertCounts": dict(Counter(a.get("severity", "INFO") for a in all_alerts)),
        "inspections": {
            "count": len(inspections),
            "verdictCounts": dict(Counter(i.get("verdict") or "ERROR" for i in inspections)),
            "results": inspections,
        },
        "ledgerContext": {
            "activeObservationLockedUrlCount": len(locked_urls),
            "dueExperiments": due_experiments,
            "suppressedDecisions": suppressed_decisions,
            "pendingIndexQueue": [
                q for q in (ledger.get("indexQueue") or []) if q.get("status") != "indexed"
            ],
        },
        "sampledPages": [
            {
                k: p.get(k)
                for k in (
                    "url",
                    "finalUrl",
                    "status",
                    "template",
                    "locale",
                    "title",
                    "canonical",
                    "robots",
                    "isNoindex",
                    "hreflangCount",
                    "jsonLdTypes",
                    "schemaErrors",
                    "hygieneViolations",
                    "headers",
                    "error",
                )
            }
            for p in page_snapshots
        ],
    }

    if not args.dry_run:
        atomic_write_json(run_dir / "run-summary.json", summary)
        if robots_status == 200 and robots_txt:
            atomic_write_text(run_dir / "robots.txt", robots_txt)
        # Only update previous sitemap snapshot when live fetch succeeded cleanly (never erase history on outage).
        if current_sm_urls and not sm_errors:
            gz_bytes = gzip.compress(json.dumps(sorted(current_sm_urls)).encode("utf-8"))
            atomic_write_bytes(prev_sm_file, gz_bytes)

        # Initialize missing baselines, or update all when --update-baselines is explicitly passed.
        updated_baselines = dict(baselines)
        for snap in page_snapshots:
            if snap.get("status") == 200 and not snap.get("error"):
                u = snap["url"]
                if args.update_baselines or u not in updated_baselines:
                    updated_baselines[u] = {
                        "capturedAt": iso_utc(),
                        "canonical": snap.get("canonical"),
                        "isNoindex": snap.get("isNoindex"),
                        "maskedTitle": snap.get("maskedTitle"),
                        "h1": snap.get("h1"),
                        "hreflangCount": snap.get("hreflangCount"),
                        "jsonLdTypes": snap.get("jsonLdTypes"),
                        "schemaHash": snap.get("schemaHash"),
                        "redirectChain": snap.get("redirectChain"),
                    }
        atomic_write_json(state_dir / "baselines.json", updated_baselines)

        ledger["runs"].append(
            {
                "runId": run_id,
                "runDate": run_date,
                "finalizedGscDate": finalized_date,
                "webTotals": ((opportunities.get("web") or {}).get("totals") or {}).get("recent"),
                "imageTotals": ((opportunities.get("image") or {}).get("totals") or {}).get("recent"),
                "sitemapUniqueUrls": sitemap_analysis["uniqueUrlCount"],
                "alertCounts": summary["alertCounts"],
            }
        )
        ledger["runs"] = ledger["runs"][-60:]
        save_ledger(state_dir, ledger)
        prune_old_runs(runs_dir, int(quotas.get("retainRuns", 12)))

    compact = {
        "runId": run_id,
        "dryRun": bool(args.dry_run),
        "summaryFile": str(run_dir / "run-summary.json") if not args.dry_run else None,
        "finalizedGscDate": finalized_date,
        "windows": windows,
        "alertCounts": summary["alertCounts"],
        "topAlerts": all_alerts[:10],
        "gscTotals": {st: data["totals"] for st, data in opportunities.items()},
        "sitemapUniqueUrls": sitemap_analysis["uniqueUrlCount"],
        "sitemapDupes": sitemap_analysis["duplicateUrlCount"],
        "sitemapDropped": sitemap_analysis["diffVsPreviousRun"]["droppedCount"],
        "gscMissingCleanUrls": sitemap_analysis["gscActiveMissingFromSitemap"]["cleanCount"],
        "ga4Status": ga4_res.get("status"),
        "cruxStatus": crux_res.get("status"),
        "cfBotsStatus": cf_res.get("status"),
        "robotsBlockedSearchBots": robots_ai_audit.get("blockedSearchBots") or [],
        "llmsBrokenOrNoindexCount": ((llms_check.get("linkChecks") or {}).get("brokenOrNoindexCount") if isinstance(llms_check, dict) else 0) or 0,
        "refreshCandidateCount": len(growth_signals.get("topRefreshCandidates") or []),
        "highIntentNewPageSignalCount": len(growth_signals.get("highIntentNewPageSignals") or []),
        "buyerPromptCount": len(growth_signals.get("buyerPrompts") or []),
        "dueExperimentsCount": len(due_experiments),
        "gitBehindOrigin": repo_freshness.get("behindCount", 0) if repo_freshness.get("inGitRepo") else None,
        "gitLatestRef": repo_freshness.get("latestCodeRef"),
        "gitRemoteHead": repo_freshness.get("remoteHeadSha"),
        "gitRecentRemoteCommitCount": len(repo_freshness.get("recentRemoteCommits") or []),
        "degradedSources": degraded_sources,
    }
    print(json.dumps(compact, ensure_ascii=False, indent=2))
    return 0


def cmd_ledger(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).resolve()
    state_dir = resolve_state_dir(workspace, args.state_dir)
    ledger = load_ledger(state_dir)
    action = args.ledger_action

    if action == "status":
        print(
            json.dumps(
                {
                    "stateDir": str(state_dir),
                    "runsCount": len(ledger["runs"]),
                    "lastRun": ledger["runs"][-1] if ledger["runs"] else None,
                    "activeLockedUrls": sorted(get_locked_urls(ledger)),
                    "dueExperiments": get_due_experiments(ledger),
                    "suppressedDecisions": active_suppressed_decisions(ledger),
                    "pendingIndexQueue": [q for q in ledger["indexQueue"] if q.get("status") != "indexed"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if action == "log-experiment":
        obs_days = 28 if args.observation_days is None else int(args.observation_days)
        pub_date = dt.date.fromisoformat(args.published_date) if args.published_date else utc_now().date()
        due_date = pub_date + dt.timedelta(days=obs_days)
        exp_id = args.id or f"exp-{pub_date.isoformat()}-{sha256_short(args.summary + ','.join(args.url), 6)}"
        if any(e.get("id") == exp_id for e in ledger["experiments"]):
            print(json.dumps({"error": f"Duplicate experiment id '{exp_id}'"}), file=sys.stderr)
            return 1
        exp = {
            "id": exp_id,
            "urls": list(args.url),
            "summary": args.summary,
            "revision": args.revision,
            "beforeSnapshot": json.loads(args.before_json) if args.before_json else None,
            "publishedAt": pub_date.isoformat(),
            "reviewDueAt": due_date.isoformat(),
            "status": "observing",
            "evaluation": None,
        }
        ledger["experiments"].append(exp)
        save_ledger(state_dir, ledger)
        print(json.dumps(exp, ensure_ascii=False, indent=2))
        return 0

    if action == "resolve-experiment":
        found = None
        for exp in ledger["experiments"]:
            if exp.get("id") == args.id:
                exp["status"] = args.status
                exp["evaluation"] = args.note
                exp["resolvedAt"] = iso_utc()
                found = exp
                break
        if not found:
            print(json.dumps({"error": f"Experiment '{args.id}' not found"}), file=sys.stderr)
            return 1
        save_ledger(state_dir, ledger)
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return 0

    if action == "decide":
        dec = {
            "fingerprint": args.fingerprint,
            "action": args.decision_action,
            "reason": args.reason,
            "decidedAt": iso_utc(),
            "reopenAfter": args.reopen_after,
        }
        ledger["decisions"] = [d for d in ledger["decisions"] if d.get("fingerprint") != args.fingerprint]
        ledger["decisions"].append(dec)
        save_ledger(state_dir, ledger)
        print(json.dumps(dec, ensure_ascii=False, indent=2))
        return 0

    if action == "queue-index":
        item = {
            "url": args.url,
            "expectedTitleContains": args.expected_title,
            "publishedRevision": args.revision,
            "reason": args.reason,
            "status": "pending_edge_fresh" if args.expected_title else "ready_for_submit",
            "addedAt": iso_utc(),
            "submittedAt": None,
        }
        ledger["indexQueue"] = [q for q in ledger["indexQueue"] if q.get("url") != args.url]
        ledger["indexQueue"].append(item)
        save_ledger(state_dir, ledger)
        print(json.dumps(item, ensure_ascii=False, indent=2))
        return 0

    if action == "mark-submitted":
        found = None
        now_iso = iso_utc()
        for q in ledger["indexQueue"]:
            if q.get("url") == args.url:
                q["status"] = "submitted"
                q["submittedAt"] = now_iso
                if args.receipt:
                    q["receipt"] = args.receipt
                found = q
                break
        if not found:
            found = {
                "url": args.url,
                "status": "submitted",
                "addedAt": now_iso,
                "submittedAt": now_iso,
                "receipt": args.receipt,
            }
            ledger["indexQueue"].append(found)
        save_ledger(state_dir, ledger)
        print(json.dumps(found, ensure_ascii=False, indent=2))
        return 0

    if action == "check-edge-fresh":
        config_path = resolve_config_path(workspace, state_dir, args.config)
        config = load_config(config_path)
        allowed_hosts = _allowed_hosts(config)
        today_str = utc_now().strftime("%Y-%m-%d")
        submitted_today = sum(
            1
            for q in ledger["indexQueue"]
            if q.get("submittedAt") and str(q["submittedAt"]).startswith(today_str)
        )
        max_daily = int(config["quotas"].get("maxUiIndexSubmitsPerDay", 3))
        checked = []
        for q in ledger["indexQueue"]:
            if q.get("status") not in ("pending_edge_fresh", "ready_for_submit"):
                continue
            res = fetch_live_url(q["url"], allowed_hosts=allowed_hosts, timeout=15.0, retries=1)
            if res.get("error"):
                q["edgeFreshVerified"] = False
                q["lastEdgeCheckAt"] = iso_utc()
                q["lastEdgeError"] = res["error"]
                q["status"] = "pending_edge_fresh"
                checked.append({"url": q["url"], "fresh": False, "status": q["status"], "error": res["error"]})
                continue
            snap = parse_html_seo_signals(
                res.get("body") or "",
                res.get("headers") or {},
                q["url"],
                res.get("finalUrl") or q["url"],
                res.get("status"),
                res.get("redirectChain") or [],
                config,
            )
            needle = q.get("expectedTitleContains")
            fresh = (snap.get("status") == 200) and (not needle or needle in (snap.get("title") or ""))
            q["edgeFreshVerified"] = fresh
            q["lastEdgeCheckAt"] = iso_utc()
            q["lastEdgeCfCache"] = (snap.get("headers") or {}).get("cf-cache-status")
            q.pop("lastEdgeError", None)
            q["status"] = "ready_for_submit" if fresh else "pending_edge_fresh"
            checked.append(
                {
                    "url": q["url"],
                    "fresh": fresh,
                    "status": q["status"],
                    "liveTitle": snap.get("title"),
                    "cfCache": q["lastEdgeCfCache"],
                }
            )
        save_ledger(state_dir, ledger)
        print(
            json.dumps(
                {
                    "dailyUiBudget": max_daily,
                    "submittedToday": submitted_today,
                    "remainingToday": max(0, max_daily - submitted_today),
                    "checked": checked,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if action == "indexnow-submit":
        config_path = resolve_config_path(workspace, state_dir, args.config)
        config = load_config(config_path)
        target_urls: list[str] = list(args.url or [])
        remaining_queued = 0
        if args.from_ready_queue:
            queued_ready = [
                q["url"]
                for q in ledger["indexQueue"]
                if q.get("status") == "ready_for_submit" and not q.get("indexNowSubmittedAt")
            ]
            room = max(0, MAX_INDEXNOW_URLS_PER_CALL - len(target_urls))
            target_urls.extend(queued_ready[:room])
            remaining_queued = max(0, len(queued_ready) - room)
        res = submit_indexnow(
            config,
            target_urls,
            dry_run=bool(args.dry_run),
            skip_key_verify=bool(args.skip_key_verify),
        )
        if args.from_ready_queue:
            res["remainingQueued"] = remaining_queued
        if res.get("ok") and not args.dry_run:
            now_iso = res.get("submittedAt") or iso_utc()
            url_set = set(res.get("urlList") or [])
            matched: set[str] = set()
            for q in ledger["indexQueue"]:
                if q.get("url") in url_set:
                    q["indexNowSubmittedAt"] = now_iso
                    q["indexNowHttpStatus"] = res.get("httpStatus")
                    matched.add(q["url"])
            for u in res.get("urlList") or []:
                if u not in matched:
                    ledger["indexQueue"].append(
                        {
                            "url": u,
                            "status": "ready_for_submit",
                            "addedAt": now_iso,
                            "submittedAt": None,
                            "indexNowSubmittedAt": now_iso,
                            "indexNowHttpStatus": res.get("httpStatus"),
                        }
                    )
            save_ledger(state_dir, ledger)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get("ok") else 1

    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Site SEO Loop — zero-dependency API-first SEO engine.")
    sub = p.add_subparsers(dest="command", required=True)

    p_auth = sub.add_parser("auth-check", help="Check Google OAuth/API credentials and list accessible GSC sites.")
    p_auth.add_argument("--workspace", required=True)
    p_auth.add_argument("--config")
    p_auth.add_argument("--state-dir")
    p_auth.add_argument("--credentials-dir")

    p_run = sub.add_parser("run", help="Run full deterministic collection, sitemap/drift audit, and analysis.")
    p_run.add_argument("--workspace", required=True)
    p_run.add_argument("--config")
    p_run.add_argument("--state-dir")
    p_run.add_argument("--credentials-dir")
    p_run.add_argument("--skip-inspect", action="store_true")
    p_run.add_argument("--skip-cf", action="store_true")
    p_run.add_argument("--skip-ga4", action="store_true")
    p_run.add_argument("--skip-crux", action="store_true")
    p_run.add_argument("--skip-git-fetch", action="store_true")
    p_run.add_argument("--dry-run", action="store_true")
    p_run.add_argument("--update-baselines", action="store_true")
    p_run.add_argument("--allow-unignored", action="store_true")

    p_led = sub.add_parser("ledger", help="Read or mutate local workspace SEO ledger.")
    p_led.add_argument("--workspace", required=True)
    p_led.add_argument("--config")
    p_led.add_argument("--state-dir")
    lsub = p_led.add_subparsers(dest="ledger_action", required=True)

    lsub.add_parser("status", help="Show ledger summary, locks, due reviews, and index queue.")

    p_exp = lsub.add_parser("log-experiment", help="Record a published SEO change with a 28-day observation lock.")
    p_exp.add_argument("--id")
    p_exp.add_argument("--url", action="append", required=True)
    p_exp.add_argument("--summary", required=True)
    p_exp.add_argument("--revision")
    p_exp.add_argument("--before-json")
    p_exp.add_argument("--published-date")
    p_exp.add_argument("--observation-days", type=int, default=28)

    p_res = lsub.add_parser("resolve-experiment", help="Mark a due experiment evaluated or rolled_back.")
    p_res.add_argument("--id", required=True)
    p_res.add_argument("--status", choices=["evaluated", "rolled_back"], required=True)
    p_res.add_argument("--note", required=True)

    p_dec = lsub.add_parser("decide", help="Record an owner decision (rejected/deferred/accepted/resolved).")
    p_dec.add_argument("--fingerprint", required=True)
    p_dec.add_argument("--action", dest="decision_action", choices=["rejected", "deferred", "accepted", "resolved"], required=True)
    p_dec.add_argument("--reason", required=True)
    p_dec.add_argument("--reopen-after")

    p_q = lsub.add_parser("queue-index", help="Queue a URL for edge-freshness check before GSC UI indexing.")
    p_q.add_argument("--url", required=True)
    p_q.add_argument("--expected-title")
    p_q.add_argument("--revision")
    p_q.add_argument("--reason", default="")

    p_sub = lsub.add_parser("mark-submitted", help="Record a completed GSC UI indexing request against daily budget.")
    p_sub.add_argument("--url", required=True)
    p_sub.add_argument("--receipt")

    lsub.add_parser("check-edge-fresh", help="Verify live canonical HTML reflects queued edits before UI submit.")

    p_in = lsub.add_parser("indexnow-submit", help="Submit authorized same-origin URLs to IndexNow (crawl ping only).")
    p_in.add_argument("--url", action="append", help="Same-origin HTTPS URL to ping via IndexNow (repeatable).")
    p_in.add_argument("--from-ready-queue", action="store_true", help="Include edge-fresh ready_for_submit URLs not yet pinged.")
    p_in.add_argument("--dry-run", action="store_true", help="Validate config/hosts/key without posting to IndexNow.")
    p_in.add_argument("--skip-key-verify", action="store_true", help="Skip live HTTP verification of indexNow.keyLocation.")

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "auth-check":
        return cmd_auth_check(args)
    if args.command == "run":
        return cmd_run(args)
    if args.command == "ledger":
        return cmd_ledger(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
