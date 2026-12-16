import sys
import unittest

sys.path.insert(0, "/workspace")
from cart import shipping_cost


class FixtureTests(unittest.TestCase):
    def test_behavior(self):
        self.assertEqual(shipping_cost(50), 0)
        self.assertEqual(shipping_cost(49), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
