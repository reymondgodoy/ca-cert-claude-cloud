"""Order pricing: line totals, discounts and tax, in integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    """The price of one order line."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    return unit_cents * quantity


def subtotal(lines: list[tuple[int, int]]) -> int:
    """The sum of every (unit_cents, quantity) line, each at its bulk price."""
    return sum(bulk_price(unit, quantity) for unit, quantity in lines)


def with_tax(cents: int, rate_percent: int) -> int:
    """`cents` plus tax at `rate_percent`, rounded half up to the cent."""
    return cents + (cents * rate_percent + 50) // 100



def bulk_price(unit_cents: int, quantity: int) -> int:
    """Line total, with 10% off for 10 or more items, rounded half up to the cent."""
    total = line_total(unit_cents, quantity)
    if quantity < 10:
        return total
    return (total * 9 + 5) // 10


SHIPPING_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000


def order_total(lines: list[tuple[int, int]], tax_rate_percent: int) -> int:
    """What the customer pays: taxed subtotal plus shipping (shipping is not taxed).

    Shipping is a flat $4.99 on orders under $50 and free from $50.
    """
    goods = subtotal(lines)
    shipping = 0 if goods >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return with_tax(goods, tax_rate_percent) + shipping


def order_total_with_coupon(
    lines: list[tuple[int, int]], tax_rate_percent: int, coupon_percent: int
) -> int:
    """Like `order_total`, with `coupon_percent` off the goods (15 means 15% off).

    The coupon comes off the goods before tax and before the free-shipping check,
    so a coupon can bring an order back under the free-shipping line. The
    discounted goods are rounded half up to the cent.
    """
    if coupon_percent < 0 or coupon_percent > 100:
        raise ValueError("coupon_percent must be between 0 and 100")
    goods = (subtotal(lines) * (100 - coupon_percent) + 50) // 100
    shipping = 0 if goods >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return with_tax(goods, tax_rate_percent) + shipping
