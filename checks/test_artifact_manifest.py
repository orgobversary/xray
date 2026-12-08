"""Regression tests for the artifact transfer inventory."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "artifact_manifest.py"


class ArtifactManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wheel = self.root / "obversary_xray-0.2.0-py3-none-any.whl"
        self.source = self.root / "obversary_xray-0.2.0.tar.gz"
        self.wheel.write_bytes(b"wheel")
        self.source.write_bytes(b"source")
        result = self.run_manifest("create")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.manifest = result.stdout.strip()

    def run_manifest(self, operation, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), operation, str(self.root), *args],
            text=True,
            capture_output=True,
            check=False,
        )

    def verify(self):
        return self.run_manifest("verify", "--manifest", self.manifest)

    def test_unchanged_transfer_passes(self):
        self.assertEqual(self.verify().returncode, 0)
        self.assertEqual(len(json.loads(self.manifest)), 2)

    def test_unexpected_file_fails(self):
        (self.root / "unexpected.txt").write_text("extra")
        self.assertNotEqual(self.verify().returncode, 0)

    def test_missing_file_fails(self):
        self.source.unlink()
        self.assertNotEqual(self.verify().returncode, 0)

    def test_same_size_corruption_fails(self):
        self.wheel.write_bytes(b"WHEEL")
        self.assertNotEqual(self.verify().returncode, 0)

    def test_size_change_fails(self):
        self.source.write_bytes(b"different size")
        self.assertNotEqual(self.verify().returncode, 0)

    def test_renamed_file_fails(self):
        self.wheel.rename(self.root / "obversary_xray-0.3.0-py3-none-any.whl")
        self.assertNotEqual(self.verify().returncode, 0)


if __name__ == "__main__":
    unittest.main()
