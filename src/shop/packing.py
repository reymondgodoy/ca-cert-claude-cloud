FREE_UNITS = 2
CENTS_PER_UNIT = 25
MAX_EXTRA_CENTS = 175


def packing_total(cents, units):
    """Subtotal plus 25 cents per unit after the first two, extra capped at 175."""
    if cents < 0 or units < 0:
        raise ValueError("cents and units must be non-negative")
    extra = min(max(units - FREE_UNITS, 0) * CENTS_PER_UNIT, MAX_EXTRA_CENTS)
    return cents + extra
