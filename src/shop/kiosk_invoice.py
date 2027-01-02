"""Offline kiosk invoices in integer cents, self-contained.

This module deliberately does not import ``shop.pricing``; it reproduces the
checkout rules so the kiosk agrees with it to the cent:

* A line of 10 or more items gets 10% off, rounded half up to the cent.
* Tax is computed once on the discounted goods subtotal and rounded half up:
  ``(goods * rate + 50) // 100``.
* Shipping is untaxed: 499 cents, free once the discounted *pre-tax* goods
  subtotal is at least 5000 cents. An empty basket pays shipping, as at checkout.

Only integer arithmetic is used, so arbitrarily large values are exact.
"""

SHIPPING_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000
BULK_MIN_QUANTITY = 10


def _check_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _bulk_net(unit, quantity):
    total = unit * quantity
    if quantity < BULK_MIN_QUANTITY:
        return total
    return (total * 9 + 5) // 10


def _apportion(nets, tax):
    """Split ``tax`` across ``nets`` by exact largest remainders.

    Each row's quota is ``net * tax / sum(nets)``. Rows get the floor of their
    quota; the leftover cents go to the largest fractional remainders, ties to
    the earlier index. Zero-net rows always get zero.
    """
    goods = sum(nets)
    if goods == 0 or tax == 0:
        return [0] * len(nets)
    shares = []
    remainders = []
    for net in nets:
        q, r = divmod(net * tax, goods)
        shares.append(q)
        remainders.append(r)
    leftover = tax - sum(shares)
    order = sorted(
        (i for i, net in enumerate(nets) if net > 0),
        key=lambda i: (-remainders[i], i),
    )
    for i in order[:leftover]:
        shares[i] += 1
    return shares


def invoice(lines, rate):
    """Build an invoice from ``(unit_cents, quantity)`` pairs and a tax ``rate``.

    ``rate`` is an integer percentage from 0 to 100. Units and quantities must
    be non-negative integers (booleans are rejected); anything invalid raises
    ``ValueError``.

    Returns a dict with integer ``subtotal`` (discounted goods), ``tax``,
    ``shipping`` and ``total`` (subtotal + tax + shipping), and ``rows``: one
    dict per input line with ``net`` (discounted line price), ``tax`` (that
    line's share of the actual tax) and ``total`` (net + tax). Shipping is not
    allocated to rows, so the row totals sum to ``subtotal + tax``.
    """
    _check_int(rate, "rate")
    if not 0 <= rate <= 100:
        raise ValueError("rate must be between 0 and 100")
    try:
        pairs = list(lines)
    except TypeError:
        raise ValueError("lines must be iterable") from None
    nets = []
    for line in pairs:
        if not isinstance(line, (tuple, list)) or len(line) != 2:
            raise ValueError("each line must be a (unit_cents, quantity) pair")
        unit = _check_int(line[0], "unit cents")
        quantity = _check_int(line[1], "quantity")
        if unit < 0 or quantity < 0:
            raise ValueError("unit cents and quantity must not be negative")
        nets.append(_bulk_net(unit, quantity))
    goods = sum(nets)
    tax = (goods * rate + 50) // 100
    shipping = 0 if goods >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    shares = _apportion(nets, tax)
    return {
        "subtotal": goods,
        "tax": tax,
        "shipping": shipping,
        "total": goods + tax + shipping,
        "rows": [
            {"net": n, "tax": t, "total": n + t} for n, t in zip(nets, shares)
        ],
    }
