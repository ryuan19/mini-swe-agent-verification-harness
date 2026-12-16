import tempfile
import unittest
from pathlib import Path

from harness.edit import replace, snapshot


class GuardedEditTests(unittest.TestCase):
    def test_stale_edit_preserves_bytes_and_can_be_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "code.py"
            path.write_bytes(b"x = 1\r\ny = 2")
            version, _ = snapshot(path)
            shifted = b"# new line\r\nx = 1\r\ny = 2"
            path.write_bytes(shifted)
            with self.assertRaisesRegex(ValueError, "stale snapshot"):
                replace(path, version, 1, 1, "x = 3")
            self.assertEqual(path.read_bytes(), shifted)
            current, _ = snapshot(path)
            replace(path, current, 2, 2, "x = 3")
            self.assertEqual(path.read_bytes(), b"# new line\r\nx = 3\r\ny = 2")
