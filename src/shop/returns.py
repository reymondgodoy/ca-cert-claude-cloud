"""Offline returns ledger: per-unit refund quotes and settlement of partial returns."""

import re

from shop.pricing import bulk_price

_KEY = re.compile(r"[A-Za-z0-9]+")


def check_key(value, what: str) -> str:
    """Return `value` if it is a nonempty ASCII alphanumeric string, else ValueError."""
    if not isinstance(value, str) or _KEY.fullmatch(value) is None:
        raise ValueError(f"{what} must be a nonempty ASCII alphanumeric string")
    return value


def check_int(value, what: str, minimum: int) -> int:
    """Return `value` if it is a real int (not a bool) of at least `minimum`."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer")
    if value < minimum:
        raise ValueError(f"{what} must be at least {minimum}")
    return value


def _parse_lines(lines) -> list[tuple[str, int, int]]:
    parsed = []
    seen = set()
    for line in lines:
        if not isinstance(line, (tuple, list)) or len(line) != 3:
            raise ValueError("each line must be (sku, unit_cents, quantity)")
        sku, unit, quantity = line
        check_key(sku, "sku")
        check_int(unit, "unit_cents", 0)
        check_int(quantity, "quantity", 1)
        if sku in seen:
            raise ValueError(f"duplicate sku {sku!r}")
        seen.add(sku)
        parsed.append((sku, unit, quantity))
    return parsed


def _unit_refunds(unit: int, quantity: int) -> list[int]:
    """Per-unit refunds for one line: the line discount is spread evenly over
    the units, spare discount cents going to the earliest units."""
    discount = unit * quantity - bulk_price(unit, quantity)
    share, spare = divmod(discount, quantity)
    return [unit - share - (1 if i < spare else 0) for i in range(quantity)]


def quote(lines) -> list[tuple[str, list[int]]]:
    """Per-unit refund amounts for each (sku, unit_cents, quantity) line, in input order.

    Each line's refunds sum to bulk_price(unit_cents, quantity).
    """
    return [(sku, _unit_refunds(unit, qty)) for sku, unit, qty in _parse_lines(lines)]


def settle(lines, events) -> dict:
    """Apply (event_id, sku, quantity) returns against the original order.

    Each event refunds the next unreturned units of its SKU at their original
    quoted amounts. An exact replay of an event is a no-op; reusing an event id
    with different content is an error.
    """
    quoted = {sku: refunds for sku, refunds in quote(lines)}
    returned = {sku: 0 for sku in quoted}
    seen: dict[str, tuple[str, int]] = {}
    ledger: list[tuple[str, int]] = []
    refunded = 0
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 3:
            raise ValueError("each event must be (event_id, sku, quantity)")
        event_id, sku, quantity = event
        check_key(event_id, "event_id")
        check_key(sku, "sku")
        check_int(quantity, "quantity", 1)
        if event_id in seen:
            if seen[event_id] != (sku, quantity):
                raise ValueError(f"conflicting event id {event_id!r}")
            continue
        if sku not in quoted:
            raise ValueError(f"unknown sku {sku!r}")
        start = returned[sku]
        if start + quantity > len(quoted[sku]):
            raise ValueError(f"excessive return of {sku!r}")
        cents = sum(quoted[sku][start:start + quantity])
        returned[sku] = start + quantity
        seen[event_id] = (sku, quantity)
        ledger.append((event_id, cents))
        refunded += cents
    total = sum(sum(refunds) for refunds in quoted.values())
    return {"refunded_cents": refunded, "remaining_cents": total - refunded, "ledger": ledger}
