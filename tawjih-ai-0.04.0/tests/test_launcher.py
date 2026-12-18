"""The launcher at the root (tawjih-ai.py): --tawjih VERSION before the
command picks a kept Tawjih; --tawjih after the command is the command's
own (judge run --tawjih), never taken for a version.

Part of Tawjih. Copyright (c) 2026 Mohammed Khalid Almodiny
SPDX-License-Identifier: CC-BY-NC-SA-4.0"""

import os
import subprocess
import sys
import unittest
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parents[2] / "tawjih-ai.py"


def run(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(LAUNCHER), *args],
                          capture_output=True, text=True, encoding="utf-8",
                          env=env, timeout=120)


@unittest.skipUnless(LAUNCHER.is_file(), "the launcher is not beside this "
                     "Tawjih")
class TestLauncher(unittest.TestCase):
    def test_tawjih_after_the_command_reaches_the_command(self):
        r = run("judge", "run", "--help", "--tawjih", "--backend", "x")
        self.assertNotIn("no Tawjih --backend here", r.stdout + r.stderr)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--tawjih", r.stdout)

    def test_tawjih_before_the_command_picks_a_version(self):
        r = run("--tawjih", "9.9.9", "tree")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no Tawjih 9.9.9 here", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
