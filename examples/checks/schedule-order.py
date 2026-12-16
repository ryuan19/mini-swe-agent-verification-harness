import sys
import unittest

sys.path.insert(0, "/workspace")
from schedule import ordered


class FixtureTests(unittest.TestCase):
    def test_behavior(self):
        self.assertEqual(ordered([(3, 4), (1, 9), (1, 2)]), [(1, 9), (1, 2), (3, 4)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
