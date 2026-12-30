"""Packing charge calculation (integer cents)."""

PAIR_CENTS = 75
SINGLE_CENTS = 45


def _check(name, value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def packing_fee(boxes, cap_cents):
    """75 cents per pair of boxes, plus 45 cents for a leftover single box,
    capped at cap_cents."""
    _check("boxes", boxes)
    _check("cap_cents", cap_cents)
    pairs, single = divmod(boxes, 2)
    return min(pairs * PAIR_CENTS + single * SINGLE_CENTS, cap_cents)
