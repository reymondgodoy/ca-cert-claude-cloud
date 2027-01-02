"""Offline kiosk delivery quote from a whole-metre distance (integer arithmetic only)."""

FREE_DELIVERY_UNDER_METERS = 5000
MAX_DELIVERY_METERS = 20000
DELIVERY_CENTS = 299


def delivery_quote(distance_meters: int) -> int:
    """Delivery fee in cents for a distance in whole metres.

    Free below 5000 m; 299 cents from 5000 m up to and including 20000 m.
    A negative distance or one over 20000 m is refused with ValueError.
    """
    if isinstance(distance_meters, bool) or not isinstance(distance_meters, int):
        raise TypeError("distance must be a whole number of metres")
    if distance_meters < 0:
        raise ValueError("distance must not be negative")
    if distance_meters > MAX_DELIVERY_METERS:
        raise ValueError("we do not deliver that far")
    if distance_meters < FREE_DELIVERY_UNDER_METERS:
        return 0
    return DELIVERY_CENTS
