"""CSV import/export of kiosk events: ``event_id,kind,sale_id,amount``.

Input may use LF or CRLF line ends; output always uses LF. Amounts are plain
decimal integers (no sign, no leading zeroes). Duplicates and order are
preserved; cross-event state is not checked here (see ``kiosk_day``).
"""

import re

HEADER = "event_id,kind,sale_id,amount"
KINDS = ("sale", "cash", "card", "return", "void")
_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,31}")
_AMOUNT = re.compile(r"0|[1-9][0-9]*")
_CHUNK = 1000  # digits per step; avoids Python's int/str digit limit


def _valid_id(value):
    return isinstance(value, str) and value.isascii() and _ID.fullmatch(value) is not None


def _parse_amount(text):
    value = 0
    for i in range(0, len(text), _CHUNK):
        part = text[i:i + _CHUNK]
        value = value * 10 ** len(part) + int(part)
    return value


def _format_amount(value):
    base = 10 ** _CHUNK
    parts = []
    while value >= base:
        value, rem = divmod(value, base)
        parts.append(str(rem).zfill(_CHUNK))
    parts.append(str(value))
    return "".join(reversed(parts))


def _check(event_id, kind, sale_id, amount):
    if not _valid_id(event_id):
        raise ValueError("invalid event id")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("invalid kind")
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


def read_events(text):
    """Parse CSV ``text`` into a list of ``(event_id, kind, sale_id, amount)``.

    The first line must be exactly the header. Every record is validated;
    blank lines, quoting, extra or missing fields, bad IDs or kinds, signed or
    zero-padded amounts, a non-void zero amount and a non-zero void amount all
    raise ``ValueError``. A final line terminator is optional.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    lines = [ln[:-1] if ln.endswith("\r") else ln for ln in lines]
    if not lines or lines[0] != HEADER:
        raise ValueError("missing or invalid header")
    events = []
    for line in lines[1:]:
        fields = line.split(",")
        if len(fields) != 4 or "\r" in line:
            raise ValueError(f"malformed record: {line!r}")
        event_id, kind, sale_id, amount_text = fields
        if not _AMOUNT.fullmatch(amount_text) or not amount_text.isascii():
            raise ValueError("invalid amount")
        events.append(_check(event_id, kind, sale_id, _parse_amount(amount_text)))
    return events


def write_events(events):
    """Serialize ``events`` to canonical LF CSV text, header included.

    Each event is validated first; any invalid one raises ``ValueError`` and
    nothing is returned.
    """
    try:
        items = list(events)
    except TypeError:
        raise ValueError("events must be iterable") from None
    rows = []
    for event in items:
        if not isinstance(event, (tuple, list)) or len(event) != 4:
            raise ValueError("an event must be (event_id, kind, sale_id, amount)")
        eid, kind, sid, amount = _check(*event)
        rows.append(f"{eid},{kind},{sid},{_format_amount(amount)}\n")
    return HEADER + "\n" + "".join(rows)
