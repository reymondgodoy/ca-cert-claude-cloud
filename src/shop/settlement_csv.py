"""Strict CSV reading and writing of settlement events.

read_events(text) -> list of ``(event_id, kind, tender, cents)`` tuples
    The first line must be the canonical header ``event_id,kind,tender,cents``.
    Lines end in LF or CRLF (not mixed); one final terminator is optional.
    Blank lines, quotes, spaces, extra or missing fields, non-canonical cents
    (leading zeros, signs, non-ASCII digits, zero) and fields beginning with a
    formula-like character (``= + - @``) raise ValueError.  Order and
    duplicates are preserved; no settlement semantics are applied.

write_events(events) -> str
    Header plus one row per event, LF line endings and a final newline.
    Events are validated with the same rules as ``read_events``.
"""
import re

from shop.settlement import validate_event

HEADER = "event_id,kind,tender,cents"
_CENTS = re.compile(r"[1-9][0-9]*")
_CHUNK = 1000  # digits per step; avoids the interpreter's int<->str digit limit
_FORMULA_PREFIXES = "=+-@\t\r"


def _parse_cents(field):
    if _CENTS.fullmatch(field) is None:
        raise ValueError("cents must be canonical positive decimal")
    value = 0
    for start in range(0, len(field), _CHUNK):
        chunk = field[start:start + _CHUNK]
        value = value * 10 ** len(chunk) + int(chunk)
    return value


def _format_cents(value):
    parts = []
    base = 10 ** _CHUNK
    while value >= base:
        value, low = divmod(value, base)
        parts.append(f"{low:0{_CHUNK}d}")
    parts.append(str(value))
    return "".join(reversed(parts))


def _split_lines(text):
    if "\r\n" in text:
        if "\n" in text.replace("\r\n", ""):
            raise ValueError("mixed line endings")
        sep = "\r\n"
    else:
        sep = "\n"
    if "\r" in text.replace("\r\n", ""):
        raise ValueError("bare carriage return")
    lines = text.split(sep)
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def read_events(text):
    if not isinstance(text, str):
        raise ValueError("text must be a str")
    lines = _split_lines(text)
    if not lines or lines[0] != HEADER:
        raise ValueError("missing or non-canonical header")
    events = []
    for line in lines[1:]:
        fields = line.split(",")
        if len(fields) != 4:
            raise ValueError("each row needs exactly 4 fields")
        if any(field == "" or field[0] in _FORMULA_PREFIXES for field in fields):
            raise ValueError("empty or formula-like field")
        event_id, kind, tender, cents = fields
        events.append(validate_event((event_id, kind, tender, _parse_cents(cents))))
    return events


def write_events(events):
    if not isinstance(events, (list, tuple)):
        raise ValueError("events must be a list or tuple")
    rows = [HEADER]
    for event in events:
        event_id, kind, tender, cents = validate_event(event)
        if event_id[0] in _FORMULA_PREFIXES or tender[0] in _FORMULA_PREFIXES:
            raise ValueError("formula-like field")
        rows.append(f"{event_id},{kind},{tender},{_format_cents(cents)}")
    return "\n".join(rows) + "\n"
