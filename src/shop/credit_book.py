"""Offline store-credit ledger: grants, payments against orders, and voids."""
from collections.abc import Mapping

from shop.credit_orders import check_cents, check_id, due

KINDS = ("grant", "pay", "void")


def settle(orders, events):
    """Apply `events` in a single pass over `orders` (order id -> lines).

    Returns a dict with balances, outstanding, applied and refundable.
    Any malformed, conflicting or out-of-bounds event raises ValueError.
    """
    if not isinstance(orders, Mapping):
        raise ValueError("orders must be a mapping")
    outstanding = {}
    for order_id, lines in orders.items():
        check_id(order_id, "order id")
        outstanding[order_id] = due(lines)[2]

    balances = {}
    owner = {}       # order id -> customer bound by the first payment
    pays = {}        # pay event id -> [customer, order, unreversed amount]
    seen = {}        # event id -> normalised event
    applied = []

    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 5:
            raise ValueError("an event must have five fields")
        event_id, kind, customer, target, amount = event
        check_id(event_id, "event id")
        if kind not in KINDS:
            raise ValueError("unknown event kind")
        check_id(customer, "customer id")
        check_id(target, "target")
        check_cents(amount)
        event = (event_id, kind, customer, target, amount)
        if event_id in seen:
            if seen[event_id] != event:
                raise ValueError("conflicting event id")
            continue

        if kind == "grant":
            if target != customer:
                raise ValueError("grant target must be the customer")
            balances[customer] = balances.get(customer, 0) + amount
        elif kind == "pay":
            if target not in outstanding:
                raise ValueError("unknown order")
            if owner.get(target, customer) != customer:
                raise ValueError("order belongs to another customer")
            if amount > balances.get(customer, 0):
                raise ValueError("insufficient credit")
            if amount > outstanding[target]:
                raise ValueError("payment exceeds amount due")
            owner[target] = customer
            balances[customer] -= amount
            outstanding[target] -= amount
            pays[event_id] = [customer, target, amount]
        else:
            if target not in pays:
                raise ValueError("void must target an earlier pay")
            pay = pays[target]
            if pay[0] != customer:
                raise ValueError("void customer does not match pay")
            if amount > pay[2]:
                raise ValueError("void exceeds unreversed payment")
            pay[2] -= amount
            balances[customer] += amount
            outstanding[pay[1]] += amount

        seen[event_id] = event
        applied.append(event_id)

    return {
        "balances": balances,
        "outstanding": outstanding,
        "applied": applied,
        "refundable": {pay_id: pay[2] for pay_id, pay in pays.items()},
    }
