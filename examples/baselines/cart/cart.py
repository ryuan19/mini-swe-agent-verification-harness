def subtotal(prices):
    return sum(prices)


def discounted_total(prices, percent):
    return subtotal(prices) * (1 - percent // 100)


def shipping_cost(total):
    return 0 if total > 50 else 5
