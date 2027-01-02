"""Canonical, verifiable settlement reports."""
import json

from shop.credit_book import settle
from shop.credit_io import read_events, read_orders


def build(orders_csv, events_csv):
    """Settle the CSV inputs and return the canonical JSON report string."""
    orders = read_orders(orders_csv)
    events = read_events(events_csv)
    result = settle(orders, events)
    granted = paid = 0
    seen = {}
    for event_id, kind, _customer, _target, amount in events:
        if event_id in seen:
            continue
        seen[event_id] = True
        if kind == "grant":
            granted += amount
        elif kind == "pay":
            paid += amount
        else:
            paid -= amount
    result["totals"] = {
        "granted": granted,
        "paid_net": paid,
        "credit_remaining": sum(result["balances"].values()),
        "amount_due": sum(result["outstanding"].values()),
    }
    return json.dumps(result, sort_keys=True, separators=(",", ":"))


def verify(orders_csv, events_csv, report):
    """True only if `report` is byte-for-byte the recomputed canonical report."""
    try:
        return isinstance(report, str) and build(orders_csv, events_csv) == report
    except (ValueError, TypeError):
        return False
