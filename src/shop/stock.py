"""Deterministic stock ledger: replay an ordered event stream over an opening balance."""

import re

RECEIVE = "RECEIVE"
HOLD = "HOLD"
FILL = "FILL"
RELEASE = "RELEASE"
KINDS = (RECEIVE, HOLD, FILL, RELEASE)

_IDENT = re.compile(r"[A-Za-z0-9]+\Z")


def check_ident(value, what):
    """Return `value` if it is a nonempty ASCII alphanumeric string, else raise ValueError."""
    if not isinstance(value, str) or not value.isascii() or not _IDENT.match(value):
        raise ValueError(f"{what} must be a nonempty ASCII alphanumeric string")
    return value


def check_int(value, what, minimum):
    """Return `value` if it is a real int (not bool) >= minimum, else raise ValueError."""
    if type(value) is not int:
        raise ValueError(f"{what} must be an integer")
    if value < minimum:
        raise ValueError(f"{what} must be at least {minimum}")
    return value


def check_opening(opening):
    """Validate an opening map; return a fresh {sku: (unit_cents, qty)} copy."""
    if not isinstance(opening, dict):
        raise ValueError("opening must be a dict")
    clean = {}
    for sku, entry in opening.items():
        check_ident(sku, "sku")
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError("opening entry must be (unit_cents, initial_qty)")
        clean[sku] = (check_int(entry[0], "unit_cents", 0), check_int(entry[1], "initial_qty", 0))
    return clean


def check_event(event):
    """Validate one event's shape; return it as a tuple (id, kind, reservation, sku, qty)."""
    if not isinstance(event, (tuple, list)) or len(event) != 5:
        raise ValueError("event must be (id, kind, reservation, sku, qty)")
    event_id, kind, reservation, sku, qty = event
    check_ident(event_id, "event id")
    if kind not in KINDS or type(kind) is not str:
        raise ValueError("unknown event kind")
    if kind == RECEIVE:
        if reservation != "" or type(reservation) is not str:
            raise ValueError("RECEIVE must have an empty reservation")
    else:
        check_ident(reservation, "reservation")
    check_ident(sku, "sku")
    check_int(qty, "qty", 1)
    return (event_id, kind, reservation, sku, qty)


def _conserved(opening, on_hand, received, filled, holds):
    """Conservation invariants for the current prefix."""
    held = {}
    for sku, remaining in holds.values():
        held[sku] = held.get(sku, 0) + remaining
    for sku, (_, initial) in opening.items():
        if on_hand[sku] != initial + received[sku] - filled[sku]:
            return False
        if on_hand[sku] < held.get(sku, 0) or on_hand[sku] < 0:
            return False
    return True


def replay(opening, events):
    """Replay `events` over `opening`; return on_hand, available, open_holds and fills.

    `opening` maps SKU -> (unit_cents, initial_qty). Events are
    (id, kind, reservation, sku, qty). An exact repeat of an earlier event id is
    ignored; reusing an id for a different event, or any invalid transition,
    raises ValueError. Inputs are never modified.
    """
    opening = check_opening(opening)
    if isinstance(events, (str, bytes)):
        raise ValueError("events must be a sequence of events")
    try:
        events = [check_event(e) for e in events]
    except TypeError:
        raise ValueError("events must be a sequence of events") from None

    on_hand = {sku: qty for sku, (_, qty) in opening.items()}
    received = {sku: 0 for sku in opening}
    filled = {sku: 0 for sku in opening}
    holds = {}  # reservation -> [sku, remaining]; insertion order = HOLD order
    seen_holds = set()
    seen_ids = {}
    fills = []

    def available(sku):
        return on_hand[sku] - sum(r for s, r in holds.values() if s == sku)

    for event in events:
        event_id, kind, reservation, sku, qty = event
        if event_id in seen_ids:
            if seen_ids[event_id] != event:
                raise ValueError("event id reused with different content")
            continue
        if sku not in opening:
            raise ValueError("unknown sku")
        if kind == RECEIVE:
            on_hand[sku] += qty
            received[sku] += qty
        elif kind == HOLD:
            if reservation in seen_holds:
                raise ValueError("reservation already held")
            if qty > available(sku):
                raise ValueError("insufficient availability")
            seen_holds.add(reservation)
            holds[reservation] = [sku, qty]
        else:
            hold = holds.get(reservation)
            if hold is None or hold[0] != sku:
                raise ValueError("no matching reservation")
            if qty > hold[1]:
                raise ValueError("quantity exceeds remaining hold")
            hold[1] -= qty
            if kind == FILL:
                on_hand[sku] -= qty
                filled[sku] += qty
                fills.append([reservation, sku, qty])
            if hold[1] == 0:
                del holds[reservation]
        seen_ids[event_id] = event
        if not _conserved(opening, on_hand, received, filled, holds):
            raise AssertionError("conservation violated")

    return {
        "on_hand": dict(on_hand),
        "available": {sku: available(sku) for sku in opening},
        "open_holds": [[r, s, q] for r, (s, q) in holds.items()],
        "fills": fills,
    }
