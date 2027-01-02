"""Itemised receipts and partial-return quotes, in integer cents.

Line amounts, tax and shipping come from :mod:`shop.pricing`, so a receipt
always agrees with ``order_total``.
"""

from shop import pricing


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_lines(lines) -> list[tuple[int, int]]:
    if not isinstance(lines, (list, tuple)):
        raise ValueError("lines must be a list of (unit cents, quantity) pairs")
    checked = []
    for line in lines:
        if not isinstance(line, (list, tuple)) or len(line) != 2:
            raise ValueError("each line must be a (unit cents, quantity) pair")
        unit, quantity = line
        if not (_is_int(unit) and _is_int(quantity)):
            raise ValueError("unit cents and quantity must be integers")
        if unit < 0 or quantity < 0:
            raise ValueError("unit cents and quantity must not be negative")
        checked.append((unit, quantity))
    return checked


def _check_rate(rate) -> int:
    if not _is_int(rate):
        raise ValueError("rate must be an integer percentage")
    if not 0 <= rate <= 100:
        raise ValueError("rate must be between 0 and 100 inclusive")
    return rate


def receipt(lines, rate) -> dict:
    """Explain every cent of an order.

    ``lines`` is a sequence of ``(unit_cents, quantity)`` pairs and ``rate`` an
    integer tax percentage from 0 to 100. Returns a dict of integer cents:

    * ``net``: sum of discounted line amounts (``pricing.subtotal``)
    * ``tax``: basket tax, ``pricing.with_tax(net, rate) - net``
    * ``shipping``: flat shipping, never taxed and never allocated to rows
    * ``total``: ``net + tax + shipping``, always equal to ``pricing.order_total``
    * ``rows``: one ``{"net", "tax", "total"}`` dict per input line, in order

    The basket tax is split across rows proportionally to their discounted
    amounts using integer largest remainders; equal remainders go to the
    earlier row. Zero-net rows receive no tax, so row totals sum to
    ``net + tax``. Raises ValueError on malformed lines, a bad rate, booleans,
    non-integers or negative values.
    """
    lines = _check_lines(lines)
    rate = _check_rate(rate)
    nets = [pricing.bulk_price(unit, quantity) for unit, quantity in lines]
    net = pricing.subtotal(lines)
    tax = pricing.with_tax(net, rate) - net
    total = pricing.order_total(lines, rate)
    shipping = total - net - tax

    taxes = [0] * len(nets)
    if tax and net:
        remainders = []
        for index, amount in enumerate(nets):
            share, rest = divmod(tax * amount, net)
            taxes[index] = share
            if amount:
                remainders.append((-rest, index))
        leftover = tax - sum(taxes)
        for _, index in sorted(remainders)[:leftover]:
            taxes[index] += 1

    rows = [{"net": n, "tax": t, "total": n + t} for n, t in zip(nets, taxes)]
    return {"net": net, "tax": tax, "shipping": shipping, "total": total, "rows": rows}


def refund(lines, rate, returned) -> int:
    """Quote the refund for a partial return, as one integer amount of cents.

    ``returned`` holds a quantity per original line (same length and order).
    The receipt is computed once for the original basket (discounts and tax
    are never repriced). Each line's original row total is divided evenly
    among its original units, earlier units taking the extra cents, and the
    first ``returned[i]`` units of the line are refunded. Shipping is never
    refunded. Raises ValueError for mismatched lengths, booleans,
    non-integers, negatives, returns above the purchased quantity, or any
    invalid input ``receipt`` rejects.
    """
    lines = _check_lines(lines)
    if not isinstance(returned, (list, tuple)):
        raise ValueError("returned must be a list of quantities")
    if len(returned) != len(lines):
        raise ValueError("returned must have one quantity per line")
    for count, (_, quantity) in zip(returned, lines):
        if not _is_int(count):
            raise ValueError("returned quantities must be integers")
        if count < 0:
            raise ValueError("returned quantities must not be negative")
        if count > quantity:
            raise ValueError("cannot return more units than were bought")
    rows = receipt(lines, rate)["rows"]
    amount = 0
    for count, (_, quantity), row in zip(returned, lines, rows):
        if count:
            base, extra = divmod(row["total"], quantity)
            amount += count * base + min(count, extra)
    return amount
