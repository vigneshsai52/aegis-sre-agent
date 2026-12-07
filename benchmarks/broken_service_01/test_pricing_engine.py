from pricing_engine import calculate_cart_total


def test_standard_cart_with_percentage_coupon():
    cart = [{"price": 100.0, "qty": 2}, {"price": 50.0, "qty": 1}]
    assert calculate_cart_total(cart, coupon_discount_pct=20.0) == 236.0


def test_none_coupon_defaults_to_zero_discount():
    cart = [{"price": 100.0, "qty": 1}]
    assert calculate_cart_total(cart, coupon_discount_pct=None) == 118.0


def test_empty_cart_returns_zero():
    assert calculate_cart_total([], coupon_discount_pct=10.0) == 0.0