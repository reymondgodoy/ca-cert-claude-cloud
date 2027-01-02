"""Parcel quotes: pack packages into crates and price each crate by distance band.

Zone fees were verified independently against src/shop/pricing.py (not imported):
distance under 5000 m is free, 5000 m up to and including 20000 m costs 299 cents
per crate, and anything farther is refused.
"""
import re

FREE_UNDER_METRES = 5000
MAX_METRES = 20000
ZONE_FEE_CENTS = 299
MAX_CRATE_GRAMS = 20000
MAX_CRATE_PACKAGES = 8
_ID = re.compile(r"[A-Za-z][A-Za-z0-9]{0,31}")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_id(value, what="id"):
    if not isinstance(value, str) or _ID.fullmatch(value) is None:
        raise ValueError(f"invalid {what}")


def zone_fee(distance_metres):
    """Return the per-crate fee in cents for a whole, nonnegative distance in metres.

    Raises ValueError for non-integers, negatives and distances beyond 20000 m.
    """
    if not _is_int(distance_metres) or distance_metres < 0:
        raise ValueError("distance must be a nonnegative integer")
    if distance_metres > MAX_METRES:
        raise ValueError("distance beyond delivery range")
    return 0 if distance_metres < FREE_UNDER_METRES else ZONE_FEE_CENTS


def pack(weights):
    """Split a validated list of gram weights into crates, preserving order.

    A new crate starts when the next package would exceed 20000 g or 8 packages.
    """
    if not isinstance(weights, list) or not weights:
        raise ValueError("weights must be a nonempty list")
    crates = []
    current, grams = [], 0
    for w in weights:
        if not _is_int(w) or w <= 0:
            raise ValueError("weights must be positive integers")
        if w > MAX_CRATE_GRAMS:
            raise ValueError("package is oversize")
        if current and (grams + w > MAX_CRATE_GRAMS or len(current) >= MAX_CRATE_PACKAGES):
            crates.append(current)
            current, grams = [], 0
        current.append(w)
        grams += w
    crates.append(current)
    return crates


def apportion(fee, crate):
    """Split `fee` cents across a crate's weights proportionally (largest remainder).

    Ties go to earlier packages; shares always sum to exactly `fee`.
    """
    total = sum(crate)
    shares = [fee * w // total for w in crate]
    left = fee - sum(shares)
    order = sorted(range(len(crate)), key=lambda i: (-(fee * crate[i] % total), i))
    for i in order[:left]:
        shares[i] += 1
    return shares


def quotes(stops):
    """Quote an ordered list of (stop_id, distance_metres, weights) stops.

    Returns one dict per stop with keys id, crates, fee (total cents) and shares
    (per-package cents in original order). Inputs are not mutated. Raises
    ValueError on malformed stops, duplicate IDs, bad distances or oversize packages.
    """
    if not isinstance(stops, list):
        raise ValueError("stops must be a list")
    seen = set()
    result = []
    for stop in stops:
        if not isinstance(stop, (tuple, list)) or len(stop) != 3:
            raise ValueError("stop must be (id, distance, weights)")
        stop_id, distance, weights = stop
        _check_id(stop_id, "stop id")
        if stop_id in seen:
            raise ValueError("duplicate stop id")
        seen.add(stop_id)
        per_crate = zone_fee(distance)
        crates = pack(weights)
        shares = []
        for crate in crates:
            shares.extend(apportion(per_crate, crate))
        result.append({"id": stop_id, "crates": crates,
                       "fee": per_crate * len(crates), "shares": shares})
    return result
