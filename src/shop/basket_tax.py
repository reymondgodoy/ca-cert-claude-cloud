"""Basket tax allocation: split the total tax of a basket across its lines."""

from shop.pricing import with_tax


def _check(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def allocate_tax(lines: list[int], rate_percent: int) -> list[int]:
    """Tax cents per line, in input order.

    The total tax is ``with_tax(subtotal, rate) - subtotal``. It is shared in
    proportion to each line's price: integer floors first, then the leftover
    cents go to the largest remainders, ties to the lower input index.
    """
    for price in lines:
        _check(price, "line price")
    _check(rate_percent, "rate_percent")

    subtotal = sum(lines)
    if subtotal == 0:
        return [0] * len(lines)

    total_tax = with_tax(subtotal, rate_percent) - subtotal
    shares = [total_tax * price // subtotal for price in lines]
    remainders = [total_tax * price % subtotal for price in lines]

    leftover = total_tax - sum(shares)
    order = sorted(range(len(lines)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
