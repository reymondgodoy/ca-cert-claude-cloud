"""Handling fee tax, in integer cents."""


def handling_tax_charge(cents: int, rate_percent: int) -> int:
    """`cents` plus tax at `rate_percent`, rounded half up to the cent.

    Same convention as pricing.with_tax: integer arithmetic, no floats.
    """
    return cents + (cents * rate_percent + 50) // 100
