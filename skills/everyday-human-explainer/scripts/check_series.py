#!/usr/bin/env python3
"""Read-only presence and SHA-256 checks for the fixed series asset lock."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


DEFAULT_LOCK = Path(__file__).resolve().parents[1] / "assets/everyday-human/series-lock.json"
REQUIRED_VOICE_FIELDS = ("referenceAudio", "referenceTranscript", "approvedAudition")
SCOPE = "File presence and SHA-256 only; speech quality and model execution are not verified."


def relative_path(value, label):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError(f"{label}: expected a non-empty relative POSIX path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"{label}: path must stay inside its configured root: {value}")
    return path


def entries(lock, field):
    values = lock.get(field)
    if not isinstance(values, list) or not values:
        raise ValueError(f"{field}: expected a non-empty list")
    result = []
    seen = set()
    for index, value in enumerate(values):
        label = f"{field}[{index}]"
        if not isinstance(value, dict):
            raise ValueError(f"{label}: expected an object with path and sha256")
        path = relative_path(value.get("path"), label)
        digest = value.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError(f"{label}: invalid sha256 for {path.as_posix()}")
        if path in seen:
            raise ValueError(f"{field}: duplicate path: {path.as_posix()}")
        seen.add(path)
        result.append((path, digest.lower()))
    return result


def check_files(root, locked_files):
    checked = []
    errors = []
    try:
        root = root.resolve()
        if not root.is_dir():
            return checked, [f"Asset root is missing or is not a directory: {root}"]
    except (OSError, RuntimeError) as error:
        return checked, [f"Cannot resolve asset root {root}: {error}"]
    for path, expected in locked_files:
        candidate = root / path
        try:
            resolved = candidate.resolve()
            if not resolved.is_relative_to(root):
                errors.append(f"Path escapes its configured root: {candidate}")
                continue
            if not resolved.is_file():
                errors.append(f"Missing file or not a regular file: {candidate}")
                continue
            digest = hashlib.sha256()
            with resolved.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected:
                errors.append(f"SHA-256 mismatch: {candidate}")
                continue
            checked.append(path.as_posix())
        except (OSError, RuntimeError) as error:
            errors.append(f"Cannot check {candidate}: {error}")
    return checked, errors


def verify(lock_path, private_root=None, include_archive=False):
    result = {
        "status": "failed",
        "mode": "full" if private_root is not None else "visual-only",
        "visual": {"status": "not_verified", "checkedFiles": [], "errors": []},
        "voice": {"status": "not_verified", "checkedFiles": [], "errors": []},
        "archive": {"status": "not_verified", "checkedFiles": [], "errors": []},
        "errors": [],
        "scope": SCOPE,
    }
    if include_archive and private_root is None:
        result["errors"].append("Archive verification requires --private-root")
        return result
    try:
        lock_path = lock_path.resolve()
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        if not isinstance(lock, dict) or lock.get("schema") != "opc-everyday-human-series/v1":
            raise ValueError("Expected schema opc-everyday-human-series/v1")
        visuals = entries(lock, "visualReferences")
        private_files = entries(lock, "privateFiles")
        voice = lock.get("voice")
        if not isinstance(voice, dict):
            raise ValueError("voice: expected an object with required reference files")
        private_paths = {path for path, _ in private_files}
        voice_paths = set()
        for field in REQUIRED_VOICE_FIELDS:
            path = relative_path(voice.get(field), f"voice.{field}")
            if path not in private_paths:
                raise ValueError(f"voice.{field}: {path.as_posix()} is absent from privateFiles")
            voice_paths.add(path)
        voice_files = [entry for entry in private_files if entry[0] in voice_paths]
        archive_files = [entry for entry in private_files if entry[0] not in voice_paths]
    except (OSError, ValueError, RuntimeError) as error:
        result["errors"].append(f"Invalid asset lock {lock_path}: {error}")
        return result

    checked, errors = check_files(lock_path.parent, visuals)
    result["visual"] = {"status": "failed" if errors else "files_verified", "checkedFiles": checked, "errors": errors}
    result["errors"].extend(errors)
    if private_root is not None:
        checked, errors = check_files(private_root, voice_files)
        result["voice"] = {"status": "failed" if errors else "files_verified", "checkedFiles": checked, "errors": errors}
        result["errors"].extend(errors)
    if include_archive:
        checked, errors = check_files(private_root, archive_files)
        result["archive"] = {"status": "failed" if errors else "files_verified", "checkedFiles": checked, "errors": errors}
        result["errors"].extend(errors)
    if not result["errors"]:
        result["status"] = "files_verified" if private_root is not None else "visual_verified"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK, help="Asset lock JSON (defaults to this Skill's lock)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--private-root", type=Path, help="Explicit root of the three required F2 reference files")
    mode.add_argument("--visual-only", action="store_true", help="Verify artwork only; voice remains unverified")
    parser.add_argument("--include-archive", action="store_true", help="Also verify remaining privateFiles as archive; requires --private-root")
    args = parser.parse_args()
    if args.include_archive and args.private_root is None:
        parser.error("--include-archive requires --private-root")
    result = verify(args.lock, args.private_root, args.include_archive)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if not result["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
