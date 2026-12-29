"""Refund allocation across order lines, in integer cents."""

from shop.pricing import bulk_price


def allocate_refund(lines: list[tuple[int, int]], refund_cents: int) -> list[int]:
    """Split `refund_cents` across (unit_cents, quantity) lines.

    Each line is weighted by its price after the bulk discount. Every line gets
    the floor of its proportional share; leftover cents go to the lines with
    the largest fractional remainders, the lower original index winning ties.
    No line is ever refunded more than its discounted total.
    Negative prices, quantities or refunds, or a refund above the discounted
    total, raise ValueError.
    """
    for unit, quantity in lines:
        if unit < 0 or quantity < 0:
            raise ValueError("prices and quantities must not be negative")
    if refund_cents < 0:
        raise ValueError("refund must not be negative")

    totals = [bulk_price(unit, quantity) for unit, quantity in lines]
    grand = sum(totals)
    if refund_cents > grand:
        raise ValueError("refund exceeds the discounted order total")
    if refund_cents == 0:
        return [0] * len(lines)

    # grand > 0 here, since 0 < refund_cents <= grand.
    shares = [total * refund_cents // grand for total in totals]
    remainders = [total * refund_cents % grand for total in totals]
    leftover = refund_cents - sum(shares)

    # Largest remainder first; ties go to the lower original index.
    order = sorted(range(len(lines)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
