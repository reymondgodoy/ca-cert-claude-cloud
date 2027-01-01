"""Courier receipt tax line, in integer cents."""


def courier_tax(subtotal_cents: int, rate_percent: int) -> int:
    """Tax only (not the total) at `rate_percent`, rounded half up to the cent.

    Matches the shop pricing convention without importing the pricing module.
    """
    return (subtotal_cents * rate_percent + 50) // 100
