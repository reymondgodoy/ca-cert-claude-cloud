"""Refund allocation for partial returns, in exact integer cents."""


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _pair(item, what):
    if not isinstance(item, (tuple, list)) or len(item) != 2:
        raise ValueError(f"each {what} must be a pair")
    a, b = item
    if not _is_int(a) or not _is_int(b):
        raise ValueError(f"{what} values must be integers")
    return a, b


def _net_totals(lines, discount_cents):
    parsed = []
    for item in lines:
        unit, quantity = _pair(item, "line")
        if unit < 0:
            raise ValueError("unit cents must not be negative")
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        parsed.append((unit, quantity))
    if not _is_int(discount_cents) or discount_cents < 0:
        raise ValueError("discount must be a nonnegative integer")
    subtotals = [u * q for u, q in parsed]
    total = sum(subtotals)
    if discount_cents > total:
        raise ValueError("discount exceeds total")
    shares = []
    remainders = []
    for sub in subtotals:
        share, rem = divmod(discount_cents * sub, total) if total else (0, 0)
        shares.append(share)
        remainders.append(rem)
    leftover = discount_cents - sum(shares)
    order = sorted(range(len(parsed)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return [(sub - share, q) for sub, share, (_, q) in zip(subtotals, shares, parsed)]


def allocate_returns(lines, discount_cents, returns):
    """Refund cents for each return event, after spreading the discount.

    `lines` is an iterable of (unit_cents, quantity); the discount is split
    across line subtotals proportionally (floor shares, leftover cents to the
    largest fractional remainders, ties to the lower line index). Within a
    line the net total is spread as evenly as possible, earliest units getting
    any extra cents. `returns` is an iterable of (line_index, quantity)
    consumed in order. Invalid input raises ValueError.
    """
    nets = _net_totals(lines, discount_cents)
    returned = [0] * len(nets)
    refunds = []
    for item in returns:
        index, quantity = _pair(item, "return")
        if index < 0 or index >= len(nets):
            raise ValueError("line index out of range")
        if quantity <= 0:
            raise ValueError("return quantity must be positive")
        net, line_qty = nets[index]
        start = returned[index]
        end = start + quantity
        if end > line_qty:
            raise ValueError("returned more than the line quantity")
        base, extra = divmod(net, line_qty)
        refunds.append(quantity * base + max(0, min(end, extra) - min(start, extra)))
        returned[index] = end
    return refunds
