"""Handling fees for carton orders."""

HANDLING_FEE_PER_ITEM_CENTS = 29


def handling_fee(quantity):
    """Return the handling fee in whole cents for `quantity` items."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    return HANDLING_FEE_PER_ITEM_CENTS * quantity
