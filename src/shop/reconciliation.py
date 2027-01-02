"""Auditable reconciliation reports: canonical JSON, and independent verification."""

import json

from shop.dispatch import dispatch
from shop.stock import replay
from shop.stock_csv import read_events, read_opening


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def audit(opening_csv, events_csv, rate):
    """Return stable sorted-key JSON holding the ledger and dispatch summaries."""
    opening = read_opening(opening_csv)
    events = read_events(events_csv)
    report = {
        "rate": rate,
        "ledger": replay(opening, events),
        "dispatch": dispatch(opening, events, rate),
    }
    return _canonical(report)


def _no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    return dict(pairs)


def _reject_constant(name):
    raise ValueError("non-finite number")


def verify(report, opening_csv, events_csv, rate):
    """True only if `report` is exactly the audit recomputed from the inputs."""
    if not isinstance(report, str):
        return False
    try:
        parsed = json.loads(report, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
        return _canonical(parsed) == audit(opening_csv, events_csv, rate)
    except (ValueError, RecursionError):
        return False
