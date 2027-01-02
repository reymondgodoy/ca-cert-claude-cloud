"""Consolidated order pricing for store-credit settlement, in integer cents."""
import re

from shop.pricing import FREE_SHIPPING_FROM_CENTS, SHIPPING_CENTS, bulk_price

_IDENT = re.compile(r"[A-Za-z0-9]+")


def check_id(value, what="identifier"):
    """Return `value` if it is a non-empty ASCII alphanumeric string, else ValueError."""
    if not isinstance(value, str) or not _IDENT.fullmatch(value) or not value.isascii():
        raise ValueError(f"{what} must be non-empty ASCII alphanumeric text")
    return value


def check_cents(value, what="amount", allow_zero=False):
    """Return `value` if it is a real int (not bool) that is positive (or zero if allowed)."""
    if type(value) is not int:
        raise ValueError(f"{what} must be an integer")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{what} must be {'non-negative' if allow_zero else 'positive'}")
    return value


def due(lines):
    """Price (sku, price, quantity) lines: returns (subtotal, shipping, total).

    Repeated SKUs are merged (first appearance order) before the bulk discount.
    """
    merged = {}
    for line in lines:
        if not isinstance(line, (tuple, list)) or len(line) != 3:
            raise ValueError("a line must be (sku, price, quantity)")
        sku, price, quantity = line
        check_id(sku, "sku")
        check_cents(price, "price", allow_zero=True)
        check_cents(quantity, "quantity")
        if sku in merged:
            if merged[sku][0] != price:
                raise ValueError("conflicting prices for one sku")
            merged[sku][1] += quantity
        else:
            merged[sku] = [price, quantity]
    if not merged:
        return (0, 0, 0)
    subtotal = sum(bulk_price(price, quantity) for price, quantity in merged.values())
    shipping = 0 if subtotal >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return (subtotal, shipping, subtotal + shipping)
