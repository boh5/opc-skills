#!/usr/bin/env python3
"""Read-only base-image pacing screen using only the Python standard library.

Usage: check_pacing.py TIMELINE.json --asset-root PUBLIC_DIRECTORY
Input: {fps, durationInFrames, shots: [{id, fromFrame, endFrame, asset, ...}]}.
Frames are global integer boundaries in [fromFrame, endFrame), with complete
coverage. Assets are relative paths contained in asset-root. No nested or local
timeline conversion is performed. Adjacent byte-identical assets merge by SHA256;
titles, motion and scale do not create a new base image. P90 uses linear
interpolation at index (n - 1) * 0.9. Fractions report both count and screen time.

Exit 2: invalid input. Exit 1: merged mean >3s, p90 >5s, max >8s, or fewer than
10 merged image segments in the first 30s of a video at least 30s long.
Exit 0: numerical screen only; never semantic, motion or viewing acceptance.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys


SCOPE = (
    "Base-asset byte identity and timeline statistics only; semantic effectiveness, "
    "actual motion, subjective pacing, final-video binding and viewing are not verified. "
    "Different asset hashes do not prove visually distinct images; re-encoded or "
    "near-duplicate images still require visual review."
)
THRESHOLDS = {
    "mergedMeanMaxSeconds": 3.0,
    "mergedP90MaxSeconds": 5.0,
    "mergedMaxSeconds": 8.0,
    "openingWindowSeconds": 30.0,
    "openingMinSegments": 10,
}


def base_report():
    return {
        "status": "invalid_input", "scope": SCOPE, "thresholds": THRESHOLDS.copy(),
        "errors": [], "failures": [], "reviewItems": [],
    }


def frame(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label}: expected an integer frame >= {minimum}")
    return value


def reject_constant(value):
    raise ValueError(f"Non-finite JSON number: {value}")


def asset_digest(root, value):
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise ValueError("asset: expected a non-empty relative POSIX file path")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"asset: path must stay inside asset-root: {value}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"asset: symlink escapes asset-root: {value}")
    if not resolved.is_file():
        raise ValueError(f"asset: missing file or not a regular file: {value}")
    digest = hashlib.sha256()
    with resolved.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return path.as_posix(), digest.hexdigest()


def statistics_for(durations, total):
    ordered = sorted(durations)
    index = (len(ordered) - 1) * 0.9
    lower = math.floor(index)
    upper = math.ceil(index)
    p90 = ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)
    result = {
        "meanSeconds": statistics.fmean(durations),
        "medianSeconds": statistics.median(durations),
        "p90Seconds": p90, "maxSeconds": max(durations),
    }
    for limit in (5, 8):
        selected = [value for value in durations if value > limit]
        seconds = math.fsum(selected)
        result[f"over{limit}Seconds"] = {
            "count": len(selected), "countFraction": len(selected) / len(durations),
            "totalSeconds": seconds, "durationFraction": seconds / total,
        }
    return result


def interval(item, fps):
    return {
        "fromFrame": item["fromFrame"], "endFrame": item["endFrame"],
        "fromSeconds": item["fromFrame"] / fps, "endSeconds": item["endFrame"] / fps,
        "durationSeconds": (item["endFrame"] - item["fromFrame"]) / fps,
        "shotIds": item["shotIds"], "assets": item["assets"], "sha256": item["sha256"],
    }


def check(timeline_path, asset_root):
    report = base_report()
    try:
        timeline_path = Path(timeline_path).resolve()
        raw = timeline_path.read_bytes()
        report["timeline"] = {
            "path": str(timeline_path), "sha256": hashlib.sha256(raw).hexdigest(),
        }
        data = json.loads(raw.decode("utf-8"), parse_constant=reject_constant)
        if not isinstance(data, dict):
            raise ValueError("timeline: expected a flat object")
        fps = data.get("fps")
        if type(fps) not in (int, float) or not math.isfinite(fps) or fps <= 0:
            raise ValueError("fps: expected a finite positive number")
        duration = frame(data.get("durationInFrames"), "durationInFrames", 1)
        seconds = duration / fps
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError("duration: seconds must be finite and positive")
        shots = data.get("shots")
        if not isinstance(shots, list) or not shots:
            raise ValueError("shots: expected a non-empty global flat list")
        root = Path(asset_root).resolve()
        report["assetRoot"] = str(root)
        if not root.is_dir():
            raise ValueError("asset-root: missing directory")
        identities, checked, normalized = set(), {}, []
        for index, shot in enumerate(shots):
            label = f"shots[{index}]"
            if not isinstance(shot, dict):
                raise ValueError(f"{label}: expected an object")
            identity = shot.get("id")
            if not isinstance(identity, str) or not identity.strip() or identity in identities:
                raise ValueError(f"{label}.id: expected a unique non-empty string")
            identities.add(identity)
            start = frame(shot.get("fromFrame"), f"{label}.fromFrame")
            end = frame(shot.get("endFrame"), f"{label}.endFrame", 1)
            if end <= start or end > duration:
                raise ValueError(f"{label}: require 0 <= fromFrame < endFrame <= durationInFrames")
            asset = shot.get("asset")
            if not isinstance(asset, str) or asset not in checked:
                name, digest = asset_digest(root, asset)
                checked[asset] = {"path": name, "sha256": digest}
            entry = checked[asset]
            normalized.append({
                "fromFrame": start, "endFrame": end, "shotIds": [identity],
                "assets": [entry["path"]], "sha256": entry["sha256"],
            })
        normalized.sort(key=lambda item: item["fromFrame"])
        cursor = 0
        for shot in normalized:
            if shot["fromFrame"] != cursor:
                kind = "gap" if shot["fromFrame"] > cursor else "overlap"
                raise ValueError(f"coverage: {kind} at frame {cursor} near {shot['shotIds'][0]}")
            cursor = shot["endFrame"]
        if cursor != duration:
            raise ValueError(f"coverage: gap from frame {cursor} to {duration}")
        merged = []
        for shot in normalized:
            if merged and merged[-1]["sha256"] == shot["sha256"]:
                merged[-1]["endFrame"] = shot["endFrame"]
                merged[-1]["shotIds"].extend(shot["shotIds"])
                for asset in shot["assets"]:
                    if asset not in merged[-1]["assets"]:
                        merged[-1]["assets"].append(asset)
            else:
                merged.append({**shot, "shotIds": shot["shotIds"][:], "assets": shot["assets"][:]})
        original_intervals = [interval(item, fps) for item in normalized]
        merged_intervals = [interval(item, fps) for item in merged]
        opening_end = min(30.0, seconds)
        opening = [item for item in merged_intervals if item["fromSeconds"] < opening_end]
        shot_stats = statistics_for([item["durationSeconds"] for item in original_intervals], seconds)
        merged_stats = statistics_for([item["durationSeconds"] for item in merged_intervals], seconds)
        report.update({
            "fps": fps, "durationInFrames": duration, "durationSeconds": seconds,
            "assets": sorted(checked.values(), key=lambda item: item["path"]),
            "counts": {
                "shots": len(normalized), "uniqueAssetHashes": len({item["sha256"] for item in merged}),
                "mergedSegments": len(merged),
            },
            "shotDurations": shot_stats, "mergedDurations": merged_stats,
            "opening": {
                "durationSeconds": opening_end, "segments": len(opening),
                "uniqueAssetHashes": len({item["sha256"] for item in opening}),
                "maxHoldSeconds": max(min(item["endSeconds"], opening_end) - item["fromSeconds"] for item in opening),
            },
            "longHolds": [item for item in merged_intervals if item["durationSeconds"] > 5],
        })
        for item in original_intervals:
            length = item["durationSeconds"]
            if length > 5 or length < 0.5:
                report["reviewItems"].append({
                    "kind": "shot_over_5_seconds" if length > 5 else "shot_under_0_5_seconds", **item,
                })
        for item in report["longHolds"]:
            report["reviewItems"].append({"kind": "merged_hold_over_5_seconds", **item})
        for metric, limit in (("meanSeconds", 3.0), ("p90Seconds", 5.0), ("maxSeconds", 8.0)):
            if merged_stats[metric] > limit:
                report["failures"].append({"metric": f"mergedDurations.{metric}", "observed": merged_stats[metric], "maximum": limit})
        if seconds >= 30 and len(opening) < 10:
            report["failures"].append({"metric": "opening.segments", "observed": len(opening), "minimum": 10})
        report["status"] = "needs_revision" if report["failures"] else "screen_pass"
    except (OSError, UnicodeError, ValueError, RuntimeError, OverflowError) as error:
        report["errors"].append(str(error))
    return report


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main():
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("--asset-root", required=True, type=Path)
    try:
        args = parser.parse_args()
        result = check(args.timeline, args.asset_root)
    except ValueError as error:
        result = base_report()
        result["errors"].append(str(error))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
    return {"screen_pass": 0, "needs_revision": 1, "invalid_input": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
