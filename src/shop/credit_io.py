"""Strict CSV codecs for orders and store-credit events (strings in memory)."""
import csv
import io
import re

from shop.credit_book import KINDS
from shop.credit_orders import check_cents, check_id

ORDER_HEADER = ["order_id", "sku", "price", "quantity"]
EVENT_HEADER = ["event_id", "kind", "customer_id", "target", "amount"]
_CANON = re.compile(r"0|[1-9][0-9]*")


def _rows(text, header):
    if not isinstance(text, str):
        raise ValueError("CSV input must be text")
    if "\r" in text.replace("\r\n", ""):
        raise ValueError("bare carriage return")
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as exc:
        raise ValueError(f"malformed CSV: {exc}") from None
    if not rows or rows[0] != header:
        raise ValueError("wrong header")
    body = rows[1:]
    for row in body:
        if len(row) != len(header):
            raise ValueError("blank record or wrong field count")
    return body


def _number(text, what, allow_zero=False):
    if not _CANON.fullmatch(text):
        raise ValueError(f"{what} must be canonical integer text")
    return check_cents(int(text), what, allow_zero)


def _emit(header, records):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(records)
    return out.getvalue()


def read_orders(text):
    """Parse orders CSV into {order_id: [(sku, price, quantity), ...]} in input order."""
    orders = {}
    for order_id, sku, price, quantity in _rows(text, ORDER_HEADER):
        check_id(order_id, "order id")
        check_id(sku, "sku")
        line = (sku, _number(price, "price", True), _number(quantity, "quantity"))
        orders.setdefault(order_id, []).append(line)
    return orders


def write_orders(orders):
    """Serialise {order_id: lines} to LF-terminated CSV; every order needs lines."""
    records = []
    for order_id, lines in orders.items():
        check_id(order_id, "order id")
        lines = list(lines)
        if not lines:
            raise ValueError("an order needs at least one line")
        for line in lines:
            if not isinstance(line, (tuple, list)) or len(line) != 3:
                raise ValueError("a line must be (sku, price, quantity)")
            sku, price, quantity = line
            check_id(sku, "sku")
            check_cents(price, "price", True)
            check_cents(quantity, "quantity")
            records.append((order_id, sku, price, quantity))
    return _emit(ORDER_HEADER, records)


def _event(event_id, kind, customer, target, amount):
    check_id(event_id, "event id")
    if kind not in KINDS:
        raise ValueError("bad kind")
    check_id(customer, "customer id")
    check_id(target, "target")
    return (event_id, kind, customer, target, amount)


def read_events(text):
    """Parse events CSV into a list of (event_id, kind, customer_id, target, amount)."""
    return [
        _event(e, k, c, t, _number(a, "amount"))
        for e, k, c, t, a in _rows(text, EVENT_HEADER)
    ]


def write_events(events):
    """Serialise events to LF-terminated CSV."""
    records = []
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 5:
            raise ValueError("an event must have five fields")
        record = _event(*event)
        check_cents(record[4], "amount")
        records.append(record)
    return _emit(EVENT_HEADER, records)
