"""CSV codec for return events: header `event_id,sku,quantity`."""

import re

from shop.returns import check_int, check_key

HEADER = "event_id,sku,quantity"
_QUANTITY = re.compile(r"[1-9][0-9]*")


def parse_events(text: str) -> list[tuple[str, str, int]]:
    """Parse CSV text (LF or CRLF, not mixed) into (event_id, sku, quantity) tuples."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    if "\r\n" in text:
        if text.replace("\r\n", "").count("\r") or text.replace("\r\n", "").count("\n"):
            raise ValueError("mixed or bare line endings")
        rows = text.split("\r\n")
    else:
        if "\r" in text:
            raise ValueError("bare carriage return")
        rows = text.split("\n")
    if rows and rows[-1] == "":
        rows.pop()
    if not rows or rows[0] != HEADER:
        raise ValueError(f"header must be {HEADER}")
    events = []
    for row in rows[1:]:
        fields = row.split(",")
        if len(fields) != 3:
            raise ValueError(f"bad row {row!r}")
        event_id, sku, quantity = fields
        check_key(event_id, "event_id")
        check_key(sku, "sku")
        if _QUANTITY.fullmatch(quantity) is None:
            raise ValueError(f"quantity must be a canonical positive decimal: {quantity!r}")
        events.append((event_id, sku, int(quantity)))
    return events


def format_events(events, newline: str = "\n") -> str:
    """Render event tuples as CSV, every line ending in `newline` (LF or CRLF)."""
    if newline not in ("\n", "\r\n"):
        raise ValueError("newline must be LF or CRLF")
    out = [HEADER]
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 3:
            raise ValueError("each event must be (event_id, sku, quantity)")
        event_id, sku, quantity = event
        check_key(event_id, "event_id")
        check_key(sku, "sku")
        check_int(quantity, "quantity", 1)
        out.append(f"{event_id},{sku},{quantity}")
    return newline.join(out) + newline
