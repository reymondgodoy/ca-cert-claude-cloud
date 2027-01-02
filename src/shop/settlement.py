"""Installment settlement and proportional refunds, in exact integer cents.

Interfaces
----------
settle(lines, rate, events) -> dict
    ``lines``  list/tuple of ``(unit_cents, quantity)``; unit cents are positive
               ints, quantity is a non-negative int (as ``order_total`` allows).
    ``rate``   tax percentage, an int in 0..100.
    ``events`` list/tuple of ``(event_id, kind, tender, cents)`` tuples.
               ``kind`` is ``"pay"`` (credits the tender) or ``"refund"``
               (debits it, never below zero).  ``event_id`` and ``tender`` are
               1..32 ASCII letters, digits or hyphens; ``cents`` is a strictly
               positive int.  Booleans and floats are rejected everywhere.
    An identical replay of an event id is ignored; reusing an id with different
    content raises ValueError.  Net paid may never exceed the total.
    Returns ``{"total", "paid", "due", "balances", "history"}``: ``paid`` is net
    of refunds, ``balances`` maps every tender seen to its net paid cents and
    ``history`` lists ``(event_id, paid, due)`` once per new event.

plan_refund(balances, amount) -> dict
    Splits ``amount`` over the tenders proportionally to ``balances`` using the
    largest-remainder method (ties by ascending tender key).

Pricing rule (verified against ``shop.pricing.order_total``): the free-shipping
threshold (>= 5000 cents) is tested on the bulk-discounted, pre-tax goods;
tax applies to the goods only, and the flat 499 cent shipping is untaxed.
The total is computed by ``order_total`` itself so checkout parity is exact.
"""
import re

from shop.pricing import order_total

KINDS = ("pay", "refund")
_NAME = re.compile(r"[A-Za-z0-9-]{1,32}")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _name(value, what):
    if not isinstance(value, str) or _NAME.fullmatch(value) is None:
        raise ValueError(f"invalid {what}")
    return value


def validate_event(event):
    """Return ``event`` if it is a well-formed event tuple, else raise ValueError."""
    if not isinstance(event, tuple) or len(event) != 4:
        raise ValueError("event must be a 4-tuple")
    event_id, kind, tender, cents = event
    _name(event_id, "event id")
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("invalid event kind")
    _name(tender, "tender")
    if not _is_int(cents) or cents <= 0:
        raise ValueError("cents must be a positive int")
    return event


def _sequence(value, what):
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{what} must be a list or tuple")
    return value


def _checked_lines(lines):
    checked = []
    for line in _sequence(lines, "lines"):
        if not isinstance(line, (list, tuple)) or len(line) != 2:
            raise ValueError("each line must be (unit_cents, quantity)")
        unit, quantity = line
        if not _is_int(unit) or unit <= 0:
            raise ValueError("unit cents must be a positive int")
        if not _is_int(quantity) or quantity < 0:
            raise ValueError("quantity must be a non-negative int")
        checked.append((unit, quantity))
    return checked


def settle(lines, rate, events):
    checked = _checked_lines(lines)
    if not _is_int(rate) or not 0 <= rate <= 100:
        raise ValueError("rate must be an int from 0 to 100")
    events = _sequence(events, "events")
    total = order_total(checked, rate)

    seen = {}
    balances = {}
    paid = 0
    history = []
    for event in events:
        event_id, kind, tender, cents = validate_event(event)
        if event_id in seen:
            if seen[event_id] != event:
                raise ValueError("event id reused with different content")
            continue
        seen[event_id] = event
        balance = balances.get(tender, 0)
        if kind == "pay":
            if paid + cents > total:
                raise ValueError("payment would overpay the order")
            balance += cents
            paid += cents
        else:
            if cents > balance:
                raise ValueError("refund exceeds the tender's net paid")
            balance -= cents
            paid -= cents
        balances[tender] = balance
        history.append((event_id, paid, total - paid))
    return {
        "total": total,
        "paid": paid,
        "due": total - paid,
        "balances": balances,
        "history": history,
    }


def plan_refund(balances, amount):
    if not isinstance(balances, dict):
        raise ValueError("balances must be a dict")
    if not _is_int(amount) or amount < 0:
        raise ValueError("amount must be a non-negative int")
    for tender, balance in balances.items():
        _name(tender, "tender")
        if not _is_int(balance) or balance < 0:
            raise ValueError("balances must be non-negative ints")
    total = sum(balances.values())
    if amount > total:
        raise ValueError("refund exceeds the total paid")
    if amount == 0 or total == 0:
        return {tender: 0 for tender in balances}
    shares = {}
    remainders = {}
    for tender, balance in balances.items():
        shares[tender], remainders[tender] = divmod(amount * balance, total)
    extra = amount - sum(shares.values())
    order = sorted(balances, key=lambda tender: (-remainders[tender], tender))
    for tender in order[:extra]:
        shares[tender] += 1
    return {tender: shares[tender] for tender in balances}
