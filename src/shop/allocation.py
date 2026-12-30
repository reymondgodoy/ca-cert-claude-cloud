"""Coupon allocation across order lines."""


def _check(value, name):
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def allocate_coupon(lines, coupon_cents):
    """Split a coupon across line totals (integer cents), in original order.

    The coupon is capped at the subtotal and apportioned proportionally with
    the largest-remainder method; equal remainders go to earlier lines.
    """
    lines = list(lines)
    for amount in lines:
        _check(amount, "line amount")
    _check(coupon_cents, "coupon")

    total = sum(lines)
    if total == 0:
        return [0] * len(lines)
    cap = min(coupon_cents, total)

    shares = [amount * cap // total for amount in lines]
    remainders = [amount * cap % total for amount in lines]
    leftover = cap - sum(shares)
    order = sorted(range(len(lines)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
