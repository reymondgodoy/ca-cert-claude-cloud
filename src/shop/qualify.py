"""Free-delivery qualification: the order amount that counts toward the threshold."""
from shop.pricing import subtotal


def qualifying_total(lines: list[tuple[int, int]]) -> int:
    """Pre-tax amount in cents that counts toward free delivery.

    This is the subtotal after bulk discounts, before tax or shipping.
    An empty order is 0; a negative quantity raises ValueError.
    """
    return subtotal(lines)
