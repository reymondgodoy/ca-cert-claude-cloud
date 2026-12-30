"""Exact conversion of unit-price labels to extended line totals in cents."""

import re

_PRICE = re.compile(r"[0-9]+(?:\.[0-9]+)?", re.ASCII)


def quote_cents(unit_text, quantity):
    """Return quantity * unit price, in whole cents (half cents round up).

    Uses integer arithmetic only, so the caller's decimal context is neither
    consulted nor modified. Invalid input raises ValueError.
    """
    if not isinstance(unit_text, str) or not _PRICE.fullmatch(unit_text):
        raise ValueError("invalid unit price: %r" % (unit_text,))
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
        raise ValueError("invalid quantity: %r" % (quantity,))

    whole, _, frac = unit_text.partition(".")
    scaled = int(whole + frac)  # price * 10**len(frac)
    denominator = 10 ** len(frac)
    # cents = quantity * scaled * 100 / denominator, rounded half up
    numerator = quantity * scaled * 100
    return (2 * numerator + denominator) // (2 * denominator)
