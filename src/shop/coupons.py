"""Discount code reservation replay."""


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(event):
    if not isinstance(event, tuple) or len(event) != 4:
        raise ValueError("event must be a (time, code, holder, ttl) tuple")
    time, code, holder, ttl = event
    if not _is_int(time):
        raise ValueError("time must be an integer")
    if not isinstance(code, str) or not code:
        raise ValueError("code must be a nonempty string")
    if not isinstance(holder, str) or not holder:
        raise ValueError("holder must be a nonempty string")
    if not _is_int(ttl) or ttl < 0:
        raise ValueError("ttl must be a nonnegative integer")
    return event


def active_coupons(events, now):
    """Replay (time, code, holder, ttl) events and return {code: holder} at ``now``.

    A positive ttl reserves ``code`` on [time, time + ttl). A ttl of zero
    releases the code only if ``holder`` currently holds it. Reservations by
    another holder are ignored while one is active; the current holder may
    renew, and the expiry never moves earlier. Events are processed in time
    order (input order breaks ties) through ``now`` inclusive. Every event is
    validated, including those after ``now``.
    """
    if not _is_int(now):
        raise ValueError("now must be an integer")
    validated = [_validate(event) for event in events]
    validated.sort(key=lambda event: event[0])  # stable: ties keep input order

    state = {}  # code -> (holder, expiry)
    for time, code, holder, ttl in validated:
        if time > now:
            break
        current = state.get(code)
        active = current is not None and time < current[1]
        if ttl == 0:
            if active and current[0] == holder:
                del state[code]
            continue
        expiry = time + ttl
        if active:
            if current[0] != holder:
                continue
            expiry = max(expiry, current[1])
        state[code] = (holder, expiry)

    return {code: holder for code, (holder, expiry) in state.items() if expiry > now}
