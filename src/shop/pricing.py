"""Order pricing: line totals, discounts and tax, in integer cents."""


def line_total(unit_cents: int, quantity: int) -> int:
    """The price of one order line."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    return unit_cents * quantity


def subtotal(lines: list[tuple[int, int]]) -> int:
    """The sum of every (unit_cents, quantity) line, each at its tiered price.

    Tiers, chosen once per line and never stacked:
    - under 10 units: the plain line total;
    - 10 to 99 units: the bulk price (10% off);
    - 100 or more units: the pallet price (18% off).
    Free shipping is decided on this subtotal, i.e. after all line discounts.
    """
    return sum(pallet_price(unit, quantity) for unit, quantity in lines)


def with_tax(cents: int, rate_percent: int) -> int:
    """`cents` plus tax at `rate_percent`, rounded half up to the cent."""
    return cents + (cents * rate_percent + 50) // 100



def bulk_price(unit_cents: int, quantity: int) -> int:
    """Line total, with 10% off for 10 or more items, rounded half up to the cent."""
    total = line_total(unit_cents, quantity)
    if quantity < 10:
        return total
    return (total * 9 + 5) // 10


PALLET_MIN_QUANTITY = 100


def pallet_price(unit_cents: int, quantity: int) -> int:
    """Line total with 18% off for 100 or more items, rounded half up to the cent.

    Smaller lines keep their bulk price. The discount does not stack with bulk.
    """
    total = line_total(unit_cents, quantity)
    if quantity < PALLET_MIN_QUANTITY:
        return bulk_price(unit_cents, quantity)
    return (total * 82 + 50) // 100


SHIPPING_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000


def order_total(lines: list[tuple[int, int]], tax_rate_percent: int) -> int:
    """What the customer pays: taxed subtotal plus shipping (shipping is not taxed).

    Shipping is a flat $4.99 on orders under $50 and free from $50.
    """
    goods = subtotal(lines)
    shipping = 0 if goods >= FREE_SHIPPING_FROM_CENTS else SHIPPING_CENTS
    return with_tax(goods, tax_rate_percent) + shipping


FREE_DELIVERY_UNDER_KM = 5
MAX_DELIVERY_KM = 20
DELIVERY_CENTS = 299


def delivery_fee_cents(distance_km: float) -> int:
    """Delivery fee: free under 5 km, $2.99 from 5 km up to and including 20 km.

    Anything farther (or a negative distance) is refused with ValueError.
    """
    if distance_km < 0:
        raise ValueError("distance must not be negative")
    if distance_km > MAX_DELIVERY_KM:
        raise ValueError("we do not deliver that far")
    if distance_km < FREE_DELIVERY_UNDER_KM:
        return 0
    return DELIVERY_CENTS
