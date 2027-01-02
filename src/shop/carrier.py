"""Carrier event stream CSV: event_id,stop_id,crate_index,action."""
import re

HEADER = "event_id,stop_id,crate_index,action"
ACTIONS = {"load", "deliver", "fail", "retry", "cancel"}
_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,31}")
_INDEX = re.compile(r"0|[1-9][0-9]*")


def _check(event_id, stop_id, index, action):
    for value in (event_id, stop_id):
        if not isinstance(value, str) or _ID.fullmatch(value) is None:
            raise ValueError("invalid id")
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError("invalid crate index")
    if not isinstance(action, str) or action not in ACTIONS:
        raise ValueError("invalid action")


def read_events(text):
    """Parse CSV text into an ordered list of (event_id, stop_id, crate_index, action).

    Accepts LF or CRLF, keeps duplicate rows, and raises ValueError for a wrong
    header, blank records, wrong field counts, bad IDs, non-canonical indexes or
    unknown/uppercase actions. No crate state is inferred.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    lines = re.split(r"\r?\n", text)
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or lines[0] != HEADER:
        raise ValueError("missing or invalid header")
    events = []
    for line in lines[1:]:
        fields = line.split(",")
        if len(fields) != 4:
            raise ValueError("record must have four fields")
        event_id, stop_id, raw_index, action = fields
        if _INDEX.fullmatch(raw_index) is None:
            raise ValueError("invalid crate index")
        event = (event_id, stop_id, int(raw_index), action)
        _check(*event)
        events.append(event)
    return events


def write_events(events):
    """Serialize (event_id, stop_id, crate_index, action) tuples to canonical LF CSV.

    Output ends with a final newline; invalid events raise ValueError.
    """
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    out = [HEADER]
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 4:
            raise ValueError("event must have four fields")
        _check(*event)
        out.append(f"{event[0]},{event[1]},{event[2]},{event[3]}")
    return "\n".join(out) + "\n"
