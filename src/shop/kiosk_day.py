"""End-of-day cash reconciliation for the offline kiosk.

Events are ordered tuples ``(event_id, kind, sale_id, amount)`` where kind is
``sale`` (declares an invoice total), ``cash`` or ``card`` (a payment),
``return`` (a refund) or ``void`` (cancels an unpaid sale; amount 0).
"""

import re

_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,31}")
KINDS = ("sale", "cash", "card", "return", "void")


def _valid_id(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None and value.isascii()


def _check_event(event):
    if not isinstance(event, (tuple, list)) or len(event) != 4:
        raise ValueError("an event must be (event_id, kind, sale_id, amount)")
    event_id, kind, sale_id, amount = event
    if not _valid_id(event_id):
        raise ValueError("invalid event id")
    if kind not in KINDS or not isinstance(kind, str):
        raise ValueError("invalid event kind")
    if not _valid_id(sale_id):
        raise ValueError("invalid sale id")
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("amount must be an integer")
    if kind == "void":
        if amount != 0:
            raise ValueError("a void must have amount zero")
    elif amount <= 0:
        raise ValueError("amount must be positive")
    return (event_id, kind, sale_id, amount)


def reconcile(events):
    """Replay ``events`` once each and return the day's position.

    Returns ``{"cash", "card", "due", "sales"}``: net cash and card taken
    (payments minus refunds) and the total still owed on open sales, plus
    ``sales`` mapping every sale ID to ``{"cash", "card", "due", "returned",
    "voided"}``. A sale's ``cash``/``card`` are net of refunds, ``due`` is the
    unpaid balance (zero once voided) and ``returned`` the amount refunded.

    An event identical to an earlier one is ignored (replayed exactly once).
    Reusing an event ID with different content, duplicate sale IDs, references
    to sales not yet declared, payments above the amount owed, returns of
    unsettled sales or beyond the unreturned balance, voids of paid sales and
    any activity after a void raise ``ValueError``. Returns are refunded from
    cash first, then card. Inputs are never modified.
    """
    try:
        items = list(events)
    except TypeError:
        raise ValueError("events must be iterable") from None
    seen = {}
    sales = {}
    for raw in items:
        event = _check_event(raw)
        event_id, kind, sale_id, amount = event
        if event_id in seen:
            if seen[event_id] != event:
                raise ValueError(f"conflicting event id {event_id}")
            continue
        seen[event_id] = event
        if kind == "sale":
            if sale_id in sales:
                raise ValueError(f"duplicate sale id {sale_id}")
            sales[sale_id] = {
                "total": amount, "cash": 0, "card": 0,
                "returned": 0, "voided": False,
            }
            continue
        sale = sales.get(sale_id)
        if sale is None:
            raise ValueError(f"event {event_id} references unknown sale {sale_id}")
        if sale["voided"]:
            raise ValueError(f"sale {sale_id} is void")
        paid = sale["cash"] + sale["card"] + sale["returned"]  # gross payments
        if kind in ("cash", "card"):
            if amount > sale["total"] - paid:
                raise ValueError("payment exceeds the amount owed")
            sale[kind] += amount
        elif kind == "return":
            if paid != sale["total"]:
                raise ValueError("only a settled sale can be returned")
            if amount > sale["total"] - sale["returned"]:
                raise ValueError("return exceeds the unreturned balance")
            from_cash = min(amount, sale["cash"])
            sale["cash"] -= from_cash
            sale["card"] -= amount - from_cash
            sale["returned"] += amount
        else:  # void
            if paid != 0:
                raise ValueError("only an unpaid sale can be voided")
            sale["voided"] = True
    result_sales = {}
    cash = card = due = 0
    for sale_id, s in sales.items():
        owed = 0 if s["voided"] else s["total"] - (s["cash"] + s["card"] + s["returned"])
        result_sales[sale_id] = {
            "cash": s["cash"], "card": s["card"], "due": owed,
            "returned": s["returned"], "voided": s["voided"],
        }
        cash += s["cash"]
        card += s["card"]
        due += owed
    return {"cash": cash, "card": card, "due": due, "sales": result_sales}
