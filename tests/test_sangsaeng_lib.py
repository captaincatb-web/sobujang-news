import shutil
import subprocess
import unittest
from pathlib import Path


class SangsaengLibTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node 없음")
    def test_metrics(self):
        root = Path(__file__).resolve().parents[1]
        r = subprocess.run(["node", str(root / "tests" / "sangsaeng_lib_check.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
