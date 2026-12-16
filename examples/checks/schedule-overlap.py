import sys
import unittest

sys.path.insert(0, "/workspace")
from schedule import overlaps


class FixtureTests(unittest.TestCase):
    def test_behavior(self):
        self.assertFalse(overlaps((1, 3), (3, 5)))
        self.assertTrue(overlaps((1, 4), (3, 5)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
