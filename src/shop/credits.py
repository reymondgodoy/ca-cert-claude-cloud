"""Itemized invoices and partial-return credits, in integer cents."""

from shop.pricing import bulk_price, with_tax


def _check_int(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a nonnegative int")


def _check_lines(lines, tax_percent):
    _check_int(tax_percent, "tax_percent")
    out = []
    for line in lines:
        unit, qty = line
        _check_int(unit, "price")
        _check_int(qty, "quantity")
        out.append((unit, qty))
    return out


def _check_counts(counts, lines, name):
    counts = list(counts)
    if len(counts) != len(lines):
        raise ValueError(f"{name} must have one count per line")
    for c in counts:
        _check_int(c, name)
    return counts


def _invoice(lines, tax_percent):
    discounted = [bulk_price(unit, qty) for unit, qty in lines]
    subtotal = sum(discounted)
    if subtotal == 0:
        return discounted
    tax = with_tax(subtotal, tax_percent) - subtotal
    shares = [d * tax // subtotal for d in discounted]
    leftover = tax - sum(shares)
    # Largest remainder first; ties go to the lowest original index.
    order = sorted(range(len(lines)), key=lambda i: (-(discounted[i] * tax % subtotal), i))
    for i in order[:leftover]:
        shares[i] += 1
    return [d + s for d, s in zip(discounted, shares)]


def invoice(lines, tax_percent):
    """Final integer cents per original line (bulk discount, then tax allocated)."""
    lines = _check_lines(lines, tax_percent)
    return _invoice(lines, tax_percent)


def _prefix(total, qty, k):
    """Cents of the first k units when `total` is split over qty units."""
    base, extra = divmod(total, qty)
    return base * k + min(k, extra)


def credit(lines, tax_percent, already_returned, now_returning):
    """Cents to refund per line for this request only."""
    lines = _check_lines(lines, tax_percent)
    done = _check_counts(already_returned, lines, "already_returned")
    now = _check_counts(now_returning, lines, "now_returning")
    for (_, qty), a, n in zip(lines, done, now):
        if a + n > qty:
            raise ValueError("cumulative returns exceed purchased quantity")
    totals = _invoice(lines, tax_percent)
    result = []
    for (_, qty), total, a, n in zip(lines, totals, done, now):
        if qty == 0 or n == 0:
            result.append(0)
        else:
            result.append(_prefix(total, qty, a + n) - _prefix(total, qty, a))
    return result
