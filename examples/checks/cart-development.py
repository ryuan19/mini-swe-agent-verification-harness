import sys
import unittest

sys.path.insert(0, "/workspace")
from cart import shipping_cost


class DevelopmentChecks(unittest.TestCase):
    def test_shipping_above_threshold(self):
        self.assertEqual(shipping_cost(60), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
