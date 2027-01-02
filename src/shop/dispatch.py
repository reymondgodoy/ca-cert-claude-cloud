"""Crate dispatch state machine and fee reconciliation."""
from shop.parcel import _ID, _is_int, quotes

READY, LOADED, DELIVERED, FAILED, CANCELLED = "ready", "loaded", "delivered", "failed", "cancelled"
TRANSITIONS = {
    "load": ({READY}, LOADED),
    "deliver": ({LOADED}, DELIVERED),
    "fail": ({LOADED}, FAILED),
    "retry": ({FAILED}, READY),
    "cancel": ({READY, FAILED}, CANCELLED),
}


def dispatch(stops, events):
    """Apply ordered (event_id, stop_id, crate_index, action) events to quoted crates.

    Crates start ready. An exact repeat of an earlier event ID is a no-op; reusing
    an ID with different content, unknown stops or crates, unknown actions and
    invalid transitions raise ValueError. Returns a dict with states (stop ID to
    list of state strings), due (fees of non-cancelled crates), earned (delivered),
    refunded (cancelled) and pending (ready, failed and loaded). Inputs are not mutated.
    """
    quoted = quotes(stops)
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    states = {q["id"]: [READY] * len(q["crates"]) for q in quoted}
    fees = {}
    for q in quoted:
        per = q["fee"] // len(q["crates"])
        fees[q["id"]] = [per] * len(q["crates"])
    seen = {}
    for event in events:
        if not isinstance(event, (tuple, list)) or len(event) != 4:
            raise ValueError("event must be (event_id, stop_id, crate_index, action)")
        event = tuple(event)
        event_id, stop_id, index, action = event
        for value in (event_id, stop_id):
            if not isinstance(value, str) or _ID.fullmatch(value) is None:
                raise ValueError("invalid id")
        if not _is_int(index) or index < 0:
            raise ValueError("invalid crate index")
        if not isinstance(action, str) or action not in TRANSITIONS:
            raise ValueError("invalid action")
        if event_id in seen:
            if seen[event_id] != event:
                raise ValueError("conflicting event id reuse")
            continue
        if stop_id not in states or index >= len(states[stop_id]):
            raise ValueError("unknown stop or crate")
        allowed, target = TRANSITIONS[action]
        if states[stop_id][index] not in allowed:
            raise ValueError("invalid transition")
        states[stop_id][index] = target
        seen[event_id] = event
    totals = {READY: 0, LOADED: 0, DELIVERED: 0, FAILED: 0, CANCELLED: 0}
    for stop_id, crate_states in states.items():
        for state, fee in zip(crate_states, fees[stop_id]):
            totals[state] += fee
    return {
        "states": states,
        "due": sum(totals.values()) - totals[CANCELLED],
        "earned": totals[DELIVERED],
        "refunded": totals[CANCELLED],
        "pending": totals[READY] + totals[FAILED] + totals[LOADED],
    }
