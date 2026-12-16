import sys
import unittest

sys.path.insert(0, "/workspace")
from schedule import duration


class FixtureTests(unittest.TestCase):
    def test_behavior(self):
        self.assertEqual(duration((2, 5)), 3)
        self.assertEqual(duration((2, 2)), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
