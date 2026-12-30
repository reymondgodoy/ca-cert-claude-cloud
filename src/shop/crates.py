"""Shipping crate counts, using integer arithmetic only."""


def _check_int(value, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def shipping_crates(units: int, per_crate: int) -> int:
    """The minimum number of crates needed to ship `units` at `per_crate` each."""
    _check_int(units, "units")
    _check_int(per_crate, "per_crate")
    if units < 0:
        raise ValueError("units must not be negative")
    if per_crate <= 0:
        raise ValueError("per_crate must be positive")
    return -(-units // per_crate)
