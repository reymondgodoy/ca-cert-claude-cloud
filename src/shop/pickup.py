"""Pickup fee: the subtotal plus a per-unit surcharge, in integer cents."""

FREE_UNITS = 2
EXTRA_UNIT_CENTS = 25
MAX_EXTRA_CENTS = 175


def pickup_total(cents: int, units: int) -> int:
    """`cents` plus 25 cents per unit after the first two, capped at 175 extra cents.

    Negative inputs are refused with ValueError.
    """
    if cents < 0:
        raise ValueError("cents must not be negative")
    if units < 0:
        raise ValueError("units must not be negative")
    extra = min(max(units - FREE_UNITS, 0) * EXTRA_UNIT_CENTS, MAX_EXTRA_CENTS)
    return cents + extra
