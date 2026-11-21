#!/usr/bin/env python3
"""Maintain the local Reddit inbox ledger. Browser actions happen outside this helper."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys


SOURCES = ("notifications", "chat", "requests")
ACTIVE_STATUSES = ("new", "drafted", "needs-user")
FINAL_STATUSES = ("already-replied", "sent")
STATUSES = (*ACTIVE_STATUSES, "ignored", "send-pending", *FINAL_STATUSES)
SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    account TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (
    source TEXT PRIMARY KEY,
    marker TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    url TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    evidence TEXT,
    observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a nonempty string")
    return value.strip()


def runtime_dir(workspace, profile):
    workspace = Path(workspace)
    if not workspace.is_absolute() or not workspace.is_dir():
        raise ValueError("--workspace must be an existing absolute directory")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", profile):
        raise ValueError("--profile must be a lowercase slug")
    base = workspace.resolve() / ".reddit-inbox"
    directory = base / profile
    if any(path.is_symlink() for path in (base, directory, directory / "state.sqlite")):
        raise ValueError("inbox state paths must not be symbolic links")
    return directory


def initialize(directory, username):
    account = re.sub(r"^/?u/", "", nonempty(username, "account"), flags=re.I).lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,32}", account):
        raise ValueError("--account must be a Reddit username")

    directory.parent.mkdir(mode=0o700, exist_ok=True)
    directory.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(directory / "state.sqlite")) as connection, connection:
        connection.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        connection.execute("INSERT OR IGNORE INTO profile VALUES (1, ?)", (account,))
        existing = connection.execute("SELECT account FROM profile WHERE id = 1").fetchone()[0]
        if existing != account:
            raise ValueError("profile already belongs to another Reddit account")

    assets = Path(__file__).resolve().parents[1] / "assets"
    for name in ("learn.MD", "cases.md"):
        template = (assets / name).read_text(encoding="utf-8")
        try:
            with (directory / name).open("x", encoding="utf-8") as target:
                target.write(template)
        except FileExistsError:
            pass
    return {"account": account, "directory": str(directory)}


def get_item(connection, item_id):
    row = connection.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def list_items(connection, args):
    if args.limit < 0:
        raise ValueError("--limit must be zero or greater")
    checkpoints = dict.fromkeys(SOURCES)
    checkpoints.update(connection.execute("SELECT source, marker FROM checkpoints"))
    terms = []
    params = []
    for field, value in (("source", args.source), ("status", args.status)):
        if value:
            terms.append(f"{field} = ?")
            params.append(value)
    where = " WHERE " + " AND ".join(terms) if terms else ""
    rows = connection.execute(
        f"SELECT * FROM items{where} ORDER BY updated_at DESC, rowid DESC LIMIT ?",
        (*params, args.limit + 1),
    ).fetchall()
    return {
        "checkpoints": checkpoints,
        "items": [dict(row) for row in rows[: args.limit]],
        "truncated": len(rows) > args.limit,
    }


def observe(connection, source):
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("observe requires a JSON object with an items list on stdin")
    if set(payload) - {"items", "checkpoint", "previous_checkpoint"}:
        raise ValueError("unknown observe field")
    if ("checkpoint" in payload) != ("previous_checkpoint" in payload):
        raise ValueError("set checkpoint and previous_checkpoint together after a completed scan")
    items = []
    for entry in payload["items"]:
        if not isinstance(entry, dict) or set(entry) - {"id", "url"}:
            raise ValueError("each observation needs an id and may include a url")
        url = nonempty(entry["url"], "url") if "url" in entry else None
        items.append((nonempty(entry.get("id"), "id"), source, url))

    connection.execute("BEGIN IMMEDIATE")
    row = connection.execute("SELECT marker FROM checkpoints WHERE source = ?", (source,)).fetchone()
    marker = row["marker"] if row else None
    if "checkpoint" in payload:
        if payload["previous_checkpoint"] != marker:
            raise ValueError("checkpoint changed since this scan started; read current state before retrying")
        marker = nonempty(payload["checkpoint"], "checkpoint")
        connection.execute(
            "INSERT INTO checkpoints VALUES (?, ?) ON CONFLICT(source) DO UPDATE SET marker = excluded.marker",
            (source, marker),
        )
    connection.executemany(
        """INSERT INTO items (id, source, url) VALUES (?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET url = excluded.url
        WHERE items.url IS NULL AND excluded.url IS NOT NULL""",
        items,
    )
    ids = dict.fromkeys(item[0] for item in items)
    return {"source": source, "checkpoint": marker, "items": [get_item(connection, item_id) for item_id in ids]}


def mark(connection, item_id, status, evidence, resolve=False):
    connection.execute("BEGIN IMMEDIATE")
    item = get_item(connection, item_id)
    if item is None:
        raise ValueError("observe this item first")
    current = item["status"]
    if evidence is not None:
        evidence = nonempty(evidence, "evidence")
    if status in FINAL_STATUSES and evidence is None:
        raise ValueError("a verified reply link or other visible evidence is required")
    if resolve:
        if current != "send-pending" or evidence is None:
            raise ValueError("resolve requires a pending send and evidence it did not send")
    elif current == status and status != "send-pending":
        return item
    elif current in FINAL_STATUSES or status == "new":
        raise ValueError("cannot reset an item or change a verified reply")
    elif current == "send-pending" and status not in FINAL_STATUSES:
        raise ValueError("a pending send must be verified or explicitly resolved before any retry")
    elif status == "sent":
        if current != "send-pending":
            raise ValueError("mark send-pending before sending")
    elif status == "send-pending" and current not in ACTIVE_STATUSES:
        raise ValueError("only an active item can be reserved for sending")

    connection.execute(
        "UPDATE items SET status = ?, evidence = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, evidence, item_id),
    )
    return get_item(connection, item_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--profile", default="default")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init").add_argument("--account", required=True)
    listing = commands.add_parser("list")
    listing.add_argument("--source", choices=SOURCES)
    listing.add_argument("--status", choices=STATUSES)
    listing.add_argument("--limit", type=int, default=20)
    commands.add_parser("get").add_argument("item_id")
    commands.add_parser("observe").add_argument("source", choices=SOURCES)
    marking = commands.add_parser("mark")
    marking.add_argument("item_id")
    marking.add_argument("status", choices=STATUSES)
    marking.add_argument("--evidence")
    resolution = commands.add_parser("resolve")
    resolution.add_argument("item_id")
    resolution.add_argument("--evidence", required=True)
    args = parser.parse_args()

    try:
        directory = runtime_dir(args.workspace, args.profile)
        if args.command == "init":
            result = initialize(directory, args.account)
        else:
            database = directory / "state.sqlite"
            if not database.is_file():
                raise ValueError("ledger unavailable; run init with the verified Reddit account")
            with closing(sqlite3.connect(database.as_uri() + "?mode=rw", uri=True)) as connection, connection:
                connection.row_factory = sqlite3.Row
                if args.command == "list":
                    result = list_items(connection, args)
                    result["account"] = connection.execute("SELECT account FROM profile WHERE id = 1").fetchone()[0]
                elif args.command == "get":
                    result = {"item": get_item(connection, args.item_id)}
                elif args.command == "observe":
                    result = observe(connection, args.source)
                elif args.command == "mark":
                    result = mark(connection, args.item_id, args.status, args.evidence)
                else:
                    result = mark(connection, args.item_id, "drafted", args.evidence, resolve=True)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"reddit-inbox: {error}\n")


if __name__ == "__main__":
    main()
