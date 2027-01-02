"""Strict CSV reading and writing for stock openings and event streams."""

import re

from shop.stock import check_event, check_ident, check_int

OPENING_HEADER = ["sku", "unit_cents", "initial_qty"]
EVENT_HEADER = ["id", "kind", "reservation", "sku", "qty"]
_NUMBER = re.compile(r"(0|[1-9][0-9]*)\Z")


def _records(text, header):
    """Split CSV text into validated rows of cells (header removed)."""
    if not isinstance(text, str):
        raise ValueError("CSV must be text")
    if '"' in text or "\r" in text.replace("\r\n", ""):
        raise ValueError("malformed CSV")
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or lines[0].split(",") != header:
        raise ValueError("bad header")
    rows = []
    for line in lines[1:]:
        if line == "":
            raise ValueError("blank record")
        cells = line.split(",")
        if len(cells) != len(header):
            raise ValueError("wrong number of cells")
        rows.append(cells)
    return rows


def _number(cell, what):
    if not _NUMBER.match(cell) or not cell.isascii():
        raise ValueError(f"{what} must be a canonical decimal number")
    return int(cell)


def read_opening(text):
    """Parse opening CSV into {sku: (unit_cents, initial_qty)}, preserving order."""
    opening = {}
    for sku, unit, qty in _records(text, OPENING_HEADER):
        check_ident(sku, "sku")
        if sku in opening:
            raise ValueError("duplicate sku")
        opening[sku] = (_number(unit, "unit_cents"), _number(qty, "initial_qty"))
    return opening


def write_opening(opening):
    """Render an opening map as canonical LF-terminated CSV."""
    if not isinstance(opening, dict):
        raise ValueError("opening must be a dict")
    lines = [",".join(OPENING_HEADER)]
    for sku, entry in opening.items():
        check_ident(sku, "sku")
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError("opening entry must be (unit_cents, initial_qty)")
        unit = check_int(entry[0], "unit_cents", 0)
        qty = check_int(entry[1], "initial_qty", 0)
        lines.append(f"{sku},{unit},{qty}")
    return "\n".join(lines) + "\n"


def read_events(text):
    """Parse event CSV into a list of (id, kind, reservation, sku, qty) tuples."""
    events = []
    for event_id, kind, reservation, sku, qty in _records(text, EVENT_HEADER):
        events.append(check_event((event_id, kind, reservation, sku, _number(qty, "qty"))))
    return events


def write_events(events):
    """Render events as canonical LF-terminated CSV."""
    lines = [",".join(EVENT_HEADER)]
    try:
        events = list(events)
    except TypeError:
        raise ValueError("events must be a sequence") from None
    for event in events:
        event_id, kind, reservation, sku, qty = check_event(event)
        lines.append(f"{event_id},{kind},{reservation},{sku},{qty}")
    return "\n".join(lines) + "\n"
