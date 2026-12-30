"""Order discount allocation, in integer cents."""


def _money(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer number of cents")
    if value < 0:
        raise ValueError(f"{name} must not be negative")
    return value


def allocate_discount(lines, discount):
    """Split `discount` across `lines` proportionally to price, to the cent.

    Each share is rounded down, then the leftover cents go to the lines with
    the largest fractional remainders (ties: earlier line first). The discount
    is capped at the order value. Zero-price lines never receive a cent.
    """
    prices = [_money(line, "line total") for line in lines]
    discount = _money(discount, "discount")
    total = sum(prices)
    discount = min(discount, total)
    if discount == 0:
        return [0] * len(prices)
    shares = []
    remainders = []
    for price in prices:
        share, rem = divmod(discount * price, total)
        shares.append(share)
        remainders.append(rem)
    leftover = discount - sum(shares)
    order = sorted(range(len(prices)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
