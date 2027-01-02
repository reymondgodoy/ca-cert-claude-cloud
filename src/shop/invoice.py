"""Offline invoicing in integer cents, built on the rules in `shop.pricing`."""

from shop.pricing import (
    FREE_SHIPPING_FROM_CENTS,
    SHIPPING_CENTS,
    bulk_price,
    with_tax,
)

_SKU_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


def is_int(value) -> bool:
    """True for a real int (bools are refused)."""
    return isinstance(value, int) and not isinstance(value, bool)


def check_cents(value, name: str = "cents") -> int:
    """A nonnegative integer amount of cents."""
    if not is_int(value):
        raise ValueError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must not be negative")
    return value


def check_sku(value, name: str = "sku") -> str:
    """A nonempty upper-case ASCII alphanumeric string."""
    if not isinstance(value, str) or not value or any(ch not in _SKU_CHARS for ch in value):
        raise ValueError(f"{name} must be a nonempty upper-case ASCII alphanumeric string")
    return value


def check_qty(value, name: str = "qty") -> int:
    """A strictly positive integer quantity."""
    if not is_int(value):
        raise ValueError(f"{name} must be an integer")
    if value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


def check_tax_rate(value) -> int:
    if not is_int(value):
        raise ValueError("tax rate must be an integer percent")
    if value < 0 or value > 100:
        raise ValueError("tax rate must be between 0 and 100")
    return value


def clean_lines(lines) -> list:
    """Validate (sku, unit_cents, qty) triples; returns a fresh list of tuples."""
    if isinstance(lines, (str, bytes)) or not hasattr(lines, "__iter__"):
        raise ValueError("lines must be a sequence of triples")
    cleaned = []
    seen = set()
    for line in lines:
        if isinstance(line, (str, bytes)) or not isinstance(line, (tuple, list)) or len(line) != 3:
            raise ValueError("each line must be a (sku, unit_cents, qty) triple")
        sku, unit, qty = line
        check_sku(sku)
        check_cents(unit, "unit_cents")
        check_qty(qty)
        if sku in seen:
            raise ValueError(f"duplicate sku {sku}")
        seen.add(sku)
        cleaned.append((sku, unit, qty))
    if not cleaned:
        raise ValueError("an invoice needs at least one line")
    return cleaned


def apportion(cents, weights) -> list:
    """Split `cents` in proportion to `weights` by largest remainder.

    Remainder ties go to the earlier weight. Zero weights receive nothing; all-zero
    weights are legal only when there are zero cents to split.
    """
    check_cents(cents)
    if isinstance(weights, (str, bytes)) or not hasattr(weights, "__iter__"):
        raise ValueError("weights must be a sequence")
    weights = list(weights)
    for weight in weights:
        check_cents(weight, "weight")
    total = sum(weights)
    if total == 0:
        if cents != 0:
            raise ValueError("cannot apportion cents over zero total weight")
        return [0] * len(weights)
    shares = [cents * w // total for w in weights]
    remainders = [cents * w % total for w in weights]
    leftover = cents - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares


def build_invoice(lines, tax_rate, discount) -> dict:
    """Per-unit invoice: {"units": [{"sku", "net", "tax"}], "shipping", "total"}."""
    lines = clean_lines(lines)
    check_tax_rate(tax_rate)
    check_cents(discount, "discount")
    totals = [bulk_price(unit, qty) for _, unit, qty in lines]
    if discount > sum(totals):
        raise ValueError("discount exceeds the initial subtotal")
    discounts = apportion(discount, totals)
    nets = []  # (sku, net cents) per unit, in order
    for (sku, _, qty), total, cut in zip(lines, totals, discounts):
        for net in apportion(total - cut, [1] * qty):
            nets.append((sku, net))
    subtotal = sum(net for _, net in nets)
    taxed = with_tax(subtotal, tax_rate)
    taxes = apportion(taxed - subtotal, [net for _, net in nets])
    shipping = 0 if subtotal >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return {
        "units": [
            {"sku": sku, "net": net, "tax": tax} for (sku, net), tax in zip(nets, taxes)
        ],
        "shipping": shipping,
        "total": taxed + shipping,
    }
