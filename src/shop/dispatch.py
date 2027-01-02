"""Price what the stock ledger actually dispatched, one summary per reservation."""

from shop import pricing
from shop.stock import check_int, check_opening, replay


def dispatch(opening, events, rate):
    """Return [{id, subtotal, tax, shipping, total}] for each filled reservation.

    Fills are consolidated by reservation and SKU before the bulk discount,
    then priced exactly as `pricing.order_total` would. Reservations are
    ordered by their first fill; reservations with no fill are not charged.
    """
    check_int(rate, "rate", 0)
    if rate > 100:
        raise ValueError("rate must be at most 100")
    opening = check_opening(opening)
    ledger = replay(opening, events)

    consolidated = {}  # reservation -> {sku: qty}, in first-fill order
    for reservation, sku, qty in ledger["fills"]:
        lines = consolidated.setdefault(reservation, {})
        lines[sku] = lines.get(sku, 0) + qty

    summaries = []
    for reservation, lines in consolidated.items():
        subtotal = pricing.subtotal([(opening[sku][0], qty) for sku, qty in lines.items()])
        taxed = pricing.with_tax(subtotal, rate)
        shipping = 0 if subtotal >= pricing.FREE_SHIPPING_FROM_CENTS else pricing.SHIPPING_CENTS
        summaries.append({
            "id": reservation,
            "subtotal": subtotal,
            "tax": taxed - subtotal,
            "shipping": shipping,
            "total": taxed + shipping,
        })
    return summaries
