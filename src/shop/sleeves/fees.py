"""Packing fees for paper sleeve orders, in integer cents."""

PACKING_FEE_PER_ITEM_CENTS = 31


def packing_fee(quantity: int) -> int:
    """The packing fee for `quantity` paper sleeves: 31 cents per item."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    return PACKING_FEE_PER_ITEM_CENTS * quantity
