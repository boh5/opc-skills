"""Synthetic asset-lock tests; no generation, voice inference, or private fixtures."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).resolve().parents[1] / "skills/everyday-human-explainer/scripts/check_series.py"


class SeriesAssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.public = self.root / "public"
        self.private = self.root / "private"
        self.public.mkdir()
        self.private.mkdir()
        self.lock_path = self.public / "series-lock.json"
        self.lock = {
            "schema": "opc-everyday-human-series/v1",
            "visualReferences": [self.asset(self.public, "atai.png", b"synthetic image")],
            "voice": {
                "referenceAudio": "voices/reference.wav",
                "referenceTranscript": "voices/reference.txt",
                "approvedAudition": "voices/selected.wav",
            },
            "privateFiles": [
                self.asset(self.private, "voices/reference.wav", b"synthetic reference"),
                self.asset(self.private, "voices/reference.txt", "合成测试台词".encode()),
                self.asset(self.private, "voices/selected.wav", b"synthetic audition"),
                self.asset(self.private, "pilot/narration-zh.txt", b"synthetic old pilot"),
                self.asset(self.private, "voices/old-settings.json", b"{}"),
            ],
        }

    def asset(self, root, name, content):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return {"path": name, "sha256": hashlib.sha256(content).hexdigest()}

    def run_checker(self, *arguments):
        self.lock_path.write_text(json.dumps(self.lock), encoding="utf-8")
        completed = subprocess.run(
            [sys.executable, str(CHECKER), "--lock", str(self.lock_path), *map(str, arguments)],
            capture_output=True, text=True, check=False,
        )
        output = json.loads(completed.stdout) if completed.stdout else None
        return completed, output

    def test_complete_files_verified(self):
        completed, output = self.run_checker("--private-root", self.private)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(output["status"], "files_verified")
        self.assertEqual(output["visual"]["checkedFiles"], ["atai.png"])
        self.assertEqual(output["voice"]["status"], "files_verified")
        self.assertEqual(set(output["voice"]["checkedFiles"]), set(self.lock["voice"].values()))
        self.assertEqual(output["voice"]["errors"], [])
        self.assertEqual(output["archive"], {"status": "not_verified", "checkedFiles": [], "errors": []})
        self.assertIn("speech quality and model execution are not verified", output["scope"])

    def test_default_voice_ignores_missing_or_corrupt_archive_files(self):
        for name in ("pilot/narration-zh.txt", "voices/old-settings.json"):
            path = self.private / name
            original = path.read_bytes()
            for corruption in (None, b"changed archive"):
                with self.subTest(path=name, corruption=corruption):
                    if corruption is None:
                        path.unlink()
                    else:
                        path.write_bytes(corruption)
                    completed, output = self.run_checker("--private-root", self.private)
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    self.assertEqual(output["status"], "files_verified")
                    self.assertEqual(set(output["voice"]["checkedFiles"]), set(self.lock["voice"].values()))
                    self.assertEqual(output["archive"], {"status": "not_verified", "checkedFiles": [], "errors": []})
                    self.assertEqual(output["errors"], [])
                    path.write_bytes(original)

    def test_requested_archive_is_checked_separately(self):
        completed, output = self.run_checker("--private-root", self.private, "--include-archive")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(output["status"], "files_verified")
        self.assertEqual(set(output["voice"]["checkedFiles"]), set(self.lock["voice"].values()))
        self.assertEqual(output["archive"]["status"], "files_verified")
        self.assertEqual(set(output["archive"]["checkedFiles"]), {"pilot/narration-zh.txt", "voices/old-settings.json"})
        self.assertEqual(output["archive"]["errors"], [])

    def test_requested_archive_failure_does_not_fail_voice(self):
        path = self.private / "pilot/narration-zh.txt"
        original = path.read_bytes()
        for corruption, expected_error in ((None, "Missing file"), (b"changed archive", "SHA-256 mismatch")):
            with self.subTest(corruption=corruption):
                if corruption is None:
                    path.unlink()
                else:
                    path.write_bytes(corruption)
                completed, output = self.run_checker("--private-root", self.private, "--include-archive")
                self.assertEqual(completed.returncode, 1, completed.stderr)
                self.assertEqual(output["status"], "failed")
                self.assertEqual(output["voice"]["status"], "files_verified")
                self.assertEqual(output["voice"]["errors"], [])
                self.assertEqual(output["archive"]["status"], "failed")
                self.assertEqual(output["archive"]["checkedFiles"], ["voices/old-settings.json"])
                self.assertEqual(output["errors"], output["archive"]["errors"])
                self.assertIn(expected_error, output["archive"]["errors"][0])
                self.assertIn("pilot/narration-zh.txt", output["archive"]["errors"][0])
                path.write_bytes(original)

    def test_reference_mismatch_still_fails_voice(self):
        (self.private / "voices/reference.wav").write_bytes(b"wrong reference")
        for extra_args in ((), ("--include-archive",)):
            with self.subTest(extra_args=extra_args):
                completed, output = self.run_checker("--private-root", self.private, *extra_args)
                self.assertEqual(completed.returncode, 1, completed.stderr)
                self.assertEqual(output["status"], "failed")
                self.assertEqual(output["voice"]["status"], "failed")
                self.assertEqual(output["errors"], output["voice"]["errors"])
                self.assertIn("SHA-256 mismatch", output["voice"]["errors"][0])
                self.assertIn("voices/reference.wav", output["voice"]["errors"][0])
                self.assertNotIn("voices/reference.wav", output["voice"]["checkedFiles"])
                self.assertEqual(output["archive"]["status"], "files_verified" if extra_args else "not_verified")

    def test_visual_only_leaves_voice_unverified(self):
        for path in self.private.rglob("*"):
            if path.is_file():
                path.unlink()
        completed, output = self.run_checker("--visual-only")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(output["status"], "visual_verified")
        self.assertEqual(output["voice"], {"status": "not_verified", "checkedFiles": [], "errors": []})
        self.assertEqual(output["archive"], {"status": "not_verified", "checkedFiles": [], "errors": []})

    def test_include_archive_requires_private_root(self):
        completed, output = self.run_checker("--visual-only", "--include-archive")
        self.assertEqual(completed.returncode, 2)
        self.assertIsNone(output)
        self.assertIn("--include-archive requires --private-root", completed.stderr)

    def test_explicit_exclusive_mode_required(self):
        for arguments in ((), ("--visual-only", "--private-root", self.private)):
            with self.subTest(arguments=arguments):
                completed, output = self.run_checker(*arguments)
                self.assertNotEqual(completed.returncode, 0)
                self.assertIsNone(output)
                self.assertIn("--private-root", completed.stderr)
                self.assertIn("--visual-only", completed.stderr)

    def test_corrupt_and_missing_assets_fail_with_path(self):
        image = self.public / "atai.png"
        image.write_bytes(b"changed image")
        (self.private / "voices/reference.wav").unlink()
        completed, output = self.run_checker("--private-root", self.private)
        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual(output["status"], "failed")
        self.assertEqual(output["visual"]["status"], "failed")
        self.assertEqual(output["voice"]["status"], "failed")
        errors = " ".join(output["errors"])
        self.assertIn("SHA-256 mismatch", errors)
        self.assertIn("atai.png", errors)
        self.assertIn("Missing file", errors)
        self.assertIn("voices/reference.wav", errors)

    def test_required_voice_files_must_be_in_checked_manifest(self):
        original = self.lock["privateFiles"][:]
        for field, name in self.lock["voice"].items():
            with self.subTest(field=field):
                self.lock["privateFiles"] = [entry for entry in original if entry["path"] != name]
                completed, output = self.run_checker("--private-root", self.private)
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn(f"voice.{field}", output["errors"][0])
                self.assertIn("absent from privateFiles", output["errors"][0])

    def test_missing_and_empty_lists_fail(self):
        for field in ("visualReferences", "privateFiles"):
            original = self.lock[field]
            for absent in (False, True):
                with self.subTest(field=field, absent=absent):
                    if absent:
                        self.lock.pop(field, None)
                    else:
                        self.lock[field] = []
                    completed, output = self.run_checker("--visual-only")
                    self.assertNotEqual(completed.returncode, 0)
                    self.assertIn(field, output["errors"][0])
            self.lock[field] = original

    def test_paths_cannot_escape_root(self):
        outside = self.asset(self.root, "outside.png", b"outside image")
        for invalid in ("../outside.png", str(self.root / "outside.png")):
            with self.subTest(path=invalid):
                self.lock["visualReferences"] = [{**outside, "path": invalid}]
                completed, output = self.run_checker("--visual-only")
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn("inside its configured root", output["errors"][0])
        (self.public / "linked.png").symlink_to(self.root / "outside.png")
        self.lock["visualReferences"] = [{**outside, "path": "linked.png"}]
        completed, output = self.run_checker("--visual-only")
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("escapes its configured root", output["errors"][0])


if __name__ == "__main__":
    unittest.main()
