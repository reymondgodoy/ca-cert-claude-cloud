"""Allocate a taxed multi-group order to its lines and refund partial returns, in integer cents."""

from shop.pricing import bulk_price, with_tax


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _seq(value, what):
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{what} must be a list")
    return value


def _check_groups(groups):
    for group in _seq(groups, "groups"):
        for line in _seq(group, "group"):
            if not isinstance(line, (list, tuple)) or len(line) != 2:
                raise ValueError("a line must be (unit_cents, quantity)")
            unit, quantity = line
            if not _is_int(unit) or not _is_int(quantity) or unit < 0 or quantity < 0:
                raise ValueError("unit_cents and quantity must be non-negative integers")


def _check_rate(rate):
    if not _is_int(rate) or rate < 0:
        raise ValueError("rate must be a non-negative integer")


def _check_counts(groups, counts, what):
    counts = _seq(counts, what)
    if len(counts) != len(groups):
        raise ValueError(f"{what} does not match groups")
    for group, row in zip(groups, counts):
        row = _seq(row, what)
        if len(row) != len(group):
            raise ValueError(f"{what} does not match groups")
        for count in row:
            if not _is_int(count) or count < 0:
                raise ValueError(f"{what} must hold non-negative integers")


def _split(total, weights):
    """Split `total` in proportion to `weights`: largest remainder, then lower index."""
    weight_sum = sum(weights)
    if weight_sum == 0:
        if total:
            raise ValueError("nothing to allocate to")
        return [0] * len(weights)
    shares = [total * w // weight_sum for w in weights]
    remainders = [total * w % weight_sum for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[: total - sum(shares)]:
        shares[i] += 1
    return shares


def allocate(groups, rate):
    """Discounted amounts including tax, as nested cents with the shape of `groups`."""
    _check_rate(rate)
    _check_groups(groups)
    lines = [[bulk_price(u, q) for u, q in group] for group in groups]
    group_amounts = [sum(group) for group in lines]
    subtotal = sum(group_amounts)
    tax = with_tax(subtotal, rate) - subtotal if subtotal else 0
    group_taxes = _split(tax, group_amounts)
    return [
        [amount + t for amount, t in zip(group, _split(group_tax, group))]
        for group, group_tax in zip(lines, group_taxes)
    ]


def _returned(amount, quantity, units):
    """Cents for the first `units` units of a line: equal shares, extra cents to earliest units."""
    base, extra = divmod(amount, quantity)
    return units * base + min(units, extra)


def refund(groups, rate, before, now):
    """Cents refunded for the `now` units, given the `before` units already returned."""
    _check_rate(rate)
    _check_groups(groups)
    _check_counts(groups, before, "before")
    _check_counts(groups, now, "now")
    allocated = allocate(groups, rate)
    result = []
    for group, amounts, past_row, new_row in zip(groups, allocated, before, now):
        row = []
        for (_, quantity), amount, past, new in zip(group, amounts, past_row, new_row):
            if past + new > quantity:
                raise ValueError("returned more than purchased")
            if new == 0:
                row.append(0)
            else:
                row.append(_returned(amount, quantity, past + new) - _returned(amount, quantity, past))
        result.append(row)
    return result
