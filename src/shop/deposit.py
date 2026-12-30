"""Refundable bottle deposit, in integer cents."""

DEPOSIT_CENTS = 15


def _check_count(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def bottle_deposit(returned: int, sold: int) -> int:
    """15 cents per bottle returned, up to the number sold."""
    _check_count("returned", returned)
    _check_count("sold", sold)
    return DEPOSIT_CENTS * min(returned, sold)
