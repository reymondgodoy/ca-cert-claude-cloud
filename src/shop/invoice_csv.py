"""Strict, lossless CSV text for invoice lines and return events."""

from shop.invoice import clean_lines
from shop.refund_ledger import clean_events

LINES_HEADER = ("sku", "unit_cents", "qty")
EVENTS_HEADER = ("event_id", "kind", "sku", "qty")
_DIGITS = frozenset("0123456789")


def _split(text, header):
    """Rows (lists of fields) after the header; raises ValueError on anything noncanonical."""
    if not isinstance(text, str):
        raise ValueError("CSV input must be text")
    if "\r\n" in text:
        if "\n" in text.replace("\r\n", ""):
            raise ValueError("mixed line endings")
        eol = "\r\n"
    else:
        eol = "\n"
    if eol == "\r\n" and "\r" in text.replace("\r\n", ""):
        raise ValueError("stray carriage return")
    if eol == "\n" and "\r" in text:
        raise ValueError("stray carriage return")
    if text.endswith(eol):
        text = text[: -len(eol)]
    rows = text.split(eol)
    if tuple(rows[0].split(",")) != header:
        raise ValueError("bad header")
    out = []
    for row in rows[1:]:
        if row == "":
            raise ValueError("blank line")
        if '"' in row:
            raise ValueError("quoting is not supported")
        fields = row.split(",")
        if len(fields) != len(header):
            raise ValueError("malformed row")
        out.append(fields)
    return out


def _number(field):
    if not field or any(ch not in _DIGITS for ch in field) or (len(field) > 1 and field[0] == "0"):
        raise ValueError(f"noncanonical decimal {field!r}")
    return int(field)


def _newline(newline):
    if newline not in ("\n", "\r\n"):
        raise ValueError("newline must be LF or CRLF")
    return newline


def read_lines(text) -> list:
    rows = _split(text, LINES_HEADER)
    return clean_lines([(sku, _number(unit), _number(qty)) for sku, unit, qty in rows])


def write_lines(lines, newline="\n") -> str:
    newline = _newline(newline)
    rows = clean_lines(lines)
    return ",".join(LINES_HEADER) + newline + "".join(
        f"{sku},{unit},{qty}{newline}" for sku, unit, qty in rows
    )


def read_events(text) -> list:
    rows = _split(text, EVENTS_HEADER)
    return clean_events([(i, kind, sku, _number(qty)) for i, kind, sku, qty in rows])


def write_events(events, newline="\n") -> str:
    newline = _newline(newline)
    rows = clean_events(events)
    return ",".join(EVENTS_HEADER) + newline + "".join(
        f"{i},{kind},{sku},{qty}{newline}" for i, kind, sku, qty in rows
    )
