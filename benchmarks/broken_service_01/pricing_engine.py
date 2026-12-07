from typing import Dict, List


def calculate_cart_total(items: List[Dict], coupon_discount_pct: float = 0.0) -> float:
    if not items:
        return 0.0

    subtotal = 0.0
    for item in items:
        price = item["price"]
        qty = item.get("qty", 1)
        subtotal += price * qty

    discounted = subtotal - (subtotal * coupon_discount_pct)
    tax = discounted * 0.18
    return round(discounted + tax, 2)