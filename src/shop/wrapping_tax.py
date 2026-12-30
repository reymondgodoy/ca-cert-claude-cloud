"""Tax on gift-wrapping fees, in integer cents."""


def wrapping_tax_charge(cents: int, rate_percent: int) -> int:
    """`cents` plus tax at `rate_percent`, rounded half up to the cent.

    Follows the shop convention in pricing.with_tax (half up).
    """
    return cents + (cents * rate_percent + 50) // 100
