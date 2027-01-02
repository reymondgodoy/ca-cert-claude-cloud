"""Replay returns and voids against a built invoice, conserving every cent."""

from shop.invoice import check_cents, check_qty, check_sku, is_int

RETURN = "RETURN"
VOID = "VOID"


def _clean_invoice(invoice):
    if not isinstance(invoice, dict) or set(invoice) != {"units", "shipping", "total"}:
        raise ValueError("invoice must be a dict of units, shipping and total")
    raw = invoice["units"]
    if not isinstance(raw, (list, tuple)) or not raw:
        raise ValueError("invoice needs at least one unit")
    units = []
    for unit in raw:
        if not isinstance(unit, dict) or set(unit) != {"sku", "net", "tax"}:
            raise ValueError("invalid invoice unit")
        units.append(
            (check_sku(unit["sku"]), check_cents(unit["net"], "net"), check_cents(unit["tax"], "tax"))
        )
    shipping = check_cents(invoice["shipping"], "shipping")
    total = check_cents(invoice["total"], "total")
    if sum(n + t for _, n, t in units) + shipping != total:
        raise ValueError("invoice does not add up")
    return units, shipping, total


def _clean_event(event):
    if isinstance(event, (str, bytes)) or not isinstance(event, (tuple, list)) or len(event) != 4:
        raise ValueError("each event must be (event_id, kind, sku, qty)")
    event_id, kind, sku, qty = event
    check_sku(event_id, "event_id")
    if kind not in (RETURN, VOID) or not isinstance(kind, str):
        raise ValueError("kind must be RETURN or VOID")
    check_sku(sku)
    check_qty(qty)
    return (event_id, kind, sku, qty)


def clean_events(events) -> list:
    """Validate event records; returns a fresh list of tuples."""
    if isinstance(events, (str, bytes)) or not hasattr(events, "__iter__"):
        raise ValueError("events must be a sequence")
    return [_clean_event(e) for e in events]


def replay(invoice, events) -> dict:
    """Apply events in order; returns {"ledger": [(event_id, credit)], "refunded", "remaining"}."""
    units, shipping, total = _clean_invoice(invoice)
    events = clean_events(events)
    by_sku = {}
    for index, (sku, _, _) in enumerate(units):
        by_sku.setdefault(sku, []).append(index)
    owner = [None] * len(units)  # return id currently holding each unit
    seen = {}
    taken = {}  # return id -> unit indices
    voided = set()
    shipping_credited = False
    ledger = []
    refunded = 0
    for record in events:
        event_id, kind, sku, qty = record
        if event_id in seen:
            if seen[event_id] == record:
                continue  # exact replay: no-op
            raise ValueError(f"conflicting record for id {event_id}")
        if kind == RETURN:
            if sku not in by_sku:
                raise ValueError(f"unknown sku {sku}")
            free = [i for i in by_sku[sku] if owner[i] is None]
            if qty > len(free):
                raise ValueError(f"over-return of {sku}")
            chosen = free[:qty]
            for i in chosen:
                owner[i] = event_id
            taken[event_id] = chosen
            credit = sum(units[i][1] + units[i][2] for i in chosen)
            if all(o is not None for o in owner) and not shipping_credited:
                shipping_credited = True
                credit += shipping
        else:
            if sku not in taken:
                raise ValueError(f"void references unknown return {sku}")
            if sku in voided:
                raise ValueError(f"return {sku} already voided")
            chosen = taken[sku]
            if qty != len(chosen):
                raise ValueError("void quantity must equal the original return")
            for i in chosen:
                owner[i] = None
            voided.add(sku)
            credit = -sum(units[i][1] + units[i][2] for i in chosen)
            if shipping_credited:  # the order is reopened
                shipping_credited = False
                credit -= shipping
        seen[event_id] = record
        ledger.append((event_id, credit))
        refunded += credit
    return {"ledger": ledger, "refunded": refunded, "remaining": total - refunded}
