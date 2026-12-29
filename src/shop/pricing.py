"""Order pricing: line totals, discounts and tax, in integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    """The price of one order line."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    return unit_cents * quantity


def subtotal(lines: list[tuple[int, int]]) -> int:
    """The sum of every (unit_cents, quantity) line, each at its best price (bulk or case)."""
    return sum(
        min(bulk_price(unit, quantity), case_price(unit, quantity))
        for unit, quantity in lines
    )


def with_tax(cents: int, rate_percent: int) -> int:
    """`cents` plus tax at `rate_percent`, rounded half up to the cent."""
    return cents + (cents * rate_percent + 50) // 100



def bulk_price(unit_cents: int, quantity: int) -> int:
    """Line total, with 10% off for 10 or more items, rounded half up to the cent."""
    total = line_total(unit_cents, quantity)
    if quantity < 10:
        return total
    return (total * 9 + 5) // 10


def case_price(unit_cents: int, quantity: int) -> int:
    """Line total, with 12% off for 12 or more items, rounded half up to the cent."""
    total = line_total(unit_cents, quantity)
    if quantity < 12:
        return total
    return (total * 88 + 50) // 100


SHIPPING_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000


def order_total(lines: list[tuple[int, int]], tax_rate_percent: int) -> int:
    """What the customer pays: taxed subtotal plus shipping (shipping is not taxed).

    Shipping is a flat $4.99 on orders under $50 and free from $50.
    """
    goods = subtotal(lines)
    shipping = 0 if goods >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return with_tax(goods, tax_rate_percent) + shipping
