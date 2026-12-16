import sys
import unittest

sys.path.insert(0, "/workspace")
from cart import discounted_total, shipping_cost, subtotal


class CartDiscountTests(unittest.TestCase):
    def test_discount(self):
        self.assertAlmostEqual(discounted_total([50, 30], 25), 60)

    def test_subtotal(self):
        self.assertEqual(subtotal([50, 30]), 80)

    def test_shipping(self):
        self.assertEqual(shipping_cost(51), 0)
        self.assertEqual(shipping_cost(50), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
