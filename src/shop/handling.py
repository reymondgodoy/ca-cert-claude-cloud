"""Handling charge: a capped per-unit fee added to an order subtotal."""

FREE_UNITS = 2
PER_UNIT_CENTS = 25
MAX_EXTRA_CENTS = 175


def handling_total(cents: int, units: int) -> int:
    """`cents` plus 25 cents per unit after the first two, capped at 175 extra cents."""
    if cents < 0 or units < 0:
        raise ValueError("cents and units must not be negative")
    extra = max(0, units - FREE_UNITS) * PER_UNIT_CENTS
    return cents + min(extra, MAX_EXTRA_CENTS)
