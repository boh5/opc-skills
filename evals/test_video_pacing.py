"""Synthetic pacing-screen regressions; no renderer or third-party media needed."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "skills/everyday-human-explainer/scripts/check_pacing.py"


class PacingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.assets = self.root / "public"
        self.assets.mkdir()
        self.timeline_path = self.root / "timeline.json"

    def timeline(self, lengths, fps=30):
        cursor, shots = 0, []
        for index, length in enumerate(lengths):
            asset = f"image-{index}.png"
            (self.assets / asset).write_bytes(f"synthetic image {index}".encode())
            frames = round(length * fps)
            shots.append({"id": f"shot-{index}", "fromFrame": cursor, "endFrame": cursor + frames, "asset": asset})
            cursor += frames
        return {"fps": fps, "durationInFrames": cursor, "shots": shots}

    def run_checker(self, data, *extra):
        raw = json.dumps(data).encode()
        self.timeline_path.write_bytes(raw)
        result = subprocess.run(
            [sys.executable, str(CHECKER), str(self.timeline_path), "--asset-root", str(self.assets), *extra],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(self.timeline_path.read_bytes(), raw, "checker modified its input")
        self.assertTrue(result.stdout, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def test_normal_density_passes_screen_but_not_acceptance(self):
        data = self.timeline([2] * 20)
        code, report = self.run_checker(data)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "screen_pass")
        self.assertEqual(report["counts"], {"shots": 20, "uniqueAssetHashes": 20, "mergedSegments": 20})
        self.assertEqual(report["mergedDurations"]["meanSeconds"], 2)
        self.assertEqual(report["opening"]["segments"], 15)
        self.assertEqual(report["timeline"]["sha256"], hashlib.sha256(self.timeline_path.read_bytes()).hexdigest())
        self.assertEqual(report["assets"][0]["sha256"], hashlib.sha256((self.assets / "image-0.png").read_bytes()).hexdigest())
        for term in ("semantic effectiveness", "actual motion", "subjective pacing", "final-video binding", "viewing are not verified"):
            self.assertIn(term, report["scope"])
        self.assertIn("Different asset hashes do not prove visually distinct images", report["scope"])

    def test_slow_video_fails_and_reports_time_fractions(self):
        code, report = self.run_checker(self.timeline([6, 9, 6, 9]))
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "needs_revision")
        self.assertEqual(report["mergedDurations"]["over5Seconds"]["durationFraction"], 1)
        self.assertEqual(report["mergedDurations"]["over8Seconds"]["count"], 2)
        self.assertAlmostEqual(report["mergedDurations"]["over8Seconds"]["durationFraction"], 0.6)
        self.assertEqual(len(report["longHolds"]), 4)
        self.assertEqual(report["longHolds"][0]["shotIds"], ["shot-0"])

    def test_linear_p90_and_median(self):
        code, report = self.run_checker(self.timeline([1, 2, 3, 4, 5, 6]))
        self.assertEqual(code, 1)
        self.assertEqual(report["shotDurations"]["medianSeconds"], 3.5)
        self.assertEqual(report["shotDurations"]["p90Seconds"], 5.5)

    def test_same_content_aliases_titles_and_scale_cannot_fake_cuts(self):
        data = self.timeline([2] * 16)
        for index, shot in enumerate(data["shots"]):
            (self.assets / shot["asset"]).write_bytes(b"same base image")
            shot.update({"title": str(index), "motion": "new-motion", "scale": 1 + index / 10, "reason": "approved dramatic hold"})
        code, report = self.run_checker(data)
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"], {"shots": 16, "uniqueAssetHashes": 1, "mergedSegments": 1})
        self.assertEqual(report["shotDurations"]["meanSeconds"], 2)
        self.assertEqual(report["mergedDurations"]["maxSeconds"], 32)
        self.assertEqual(report["opening"]["maxHoldSeconds"], 30)
        self.assertEqual(len(report["longHolds"][0]["shotIds"]), 16)

    def test_non_adjacent_reuse_is_a_new_segment_not_a_new_image(self):
        data = self.timeline([2, 2, 2])
        (self.assets / "image-2.png").write_bytes((self.assets / "image-0.png").read_bytes())
        code, report = self.run_checker(data)
        self.assertEqual(code, 0)
        self.assertEqual(report["counts"]["uniqueAssetHashes"], 2)
        self.assertEqual(report["counts"]["mergedSegments"], 3)

    def test_slow_opening_not_hidden_by_fast_rest(self):
        data = self.timeline([5] * 6 + [1] * 100)
        code, report = self.run_checker(data)
        self.assertEqual(code, 1)
        self.assertLess(report["mergedDurations"]["meanSeconds"], 3)
        self.assertEqual(report["failures"], [{"metric": "opening.segments", "observed": 6, "minimum": 10}])

    def test_review_items_do_not_mean_viewing_or_automatic_failure(self):
        data = self.timeline([2] * 15 + [6, 0.4] + [2] * 15)
        code, report = self.run_checker(data)
        self.assertEqual(code, 0)
        kinds = [item["kind"] for item in report["reviewItems"]]
        self.assertIn("shot_over_5_seconds", kinds)
        self.assertIn("shot_under_0_5_seconds", kinds)
        self.assertIn("merged_hold_over_5_seconds", kinds)
        self.assertIn("viewing are not verified", report["scope"])

    def test_short_video_opening_is_clipped_without_ten_segment_requirement(self):
        code, report = self.run_checker(self.timeline([3, 3]))
        self.assertEqual(code, 0)
        self.assertEqual(report["opening"], {"durationSeconds": 6, "segments": 2, "uniqueAssetHashes": 2, "maxHoldSeconds": 3})

    def test_exact_limits_are_not_greater_than_limits(self):
        code, report = self.run_checker(self.timeline([3] * 10))
        self.assertEqual(code, 0)
        self.assertEqual(report["opening"]["segments"], 10)

    def test_invalid_coverage_ids_and_frame_ranges(self):
        original = self.timeline([2] * 4)
        mutations = [
            lambda d: d["shots"][0].update(fromFrame=1),
            lambda d: d["shots"][1].update(fromFrame=61),
            lambda d: d["shots"][1].update(fromFrame=59),
            lambda d: d["shots"][-1].update(endFrame=239),
            lambda d: d["shots"][-1].update(endFrame=241),
            lambda d: d["shots"][1].update(id="shot-0"),
            lambda d: d["shots"][1].update(endFrame=60),
        ]
        for mutation in mutations:
            data = copy.deepcopy(original)
            mutation(data)
            with self.subTest(data=data):
                code, report = self.run_checker(data)
                self.assertEqual(code, 2)
                self.assertEqual(report["status"], "invalid_input")
                self.assertTrue(report["errors"])

    def test_invalid_numbers_and_nested_shape_are_rejected(self):
        original = self.timeline([2, 2])
        for field, value in (("fps", True), ("fps", 0), ("fps", -1), ("fps", float("nan")), ("fps", float("inf")), ("durationInFrames", 120.5), ("durationInFrames", True), ("durationInFrames", 0)):
            data = copy.deepcopy(original)
            data[field] = value
            with self.subTest(field=field, value=value):
                self.assertEqual(self.run_checker(data)[0], 2)
        data = copy.deepcopy(original)
        data["shots"][0]["fromFrame"] = 0.5
        self.assertEqual(self.run_checker(data)[0], 2)
        self.assertEqual(self.run_checker({"fps": 30, "durationInFrames": 120, "scenes": [{"shots": original["shots"]}]})[0], 2)

    def test_missing_assets_and_escape_including_symlinks(self):
        data = self.timeline([2])
        outside = self.root / "outside.png"
        outside.write_bytes(b"outside")
        (self.assets / "escaped.png").symlink_to(outside)
        for asset in ("missing.png", "../outside.png", str(outside), "escaped.png", "."):
            with self.subTest(asset=asset):
                data["shots"][0]["asset"] = asset
                code, report = self.run_checker(data)
                self.assertEqual(code, 2)
                self.assertTrue(report["errors"])

    def test_missing_cli_arguments_returns_json_and_exit_two(self):
        completed = subprocess.run([sys.executable, str(CHECKER)], capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(json.loads(completed.stdout)["status"], "invalid_input")

    def test_missing_or_malformed_timeline_returns_json(self):
        for raw in (None, b"{not json}"):
            if raw is not None:
                self.timeline_path.write_bytes(raw)
            completed = subprocess.run(
                [sys.executable, str(CHECKER), str(self.timeline_path), "--asset-root", str(self.assets)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertTrue(json.loads(completed.stdout)["errors"])


if __name__ == "__main__":
    unittest.main()
