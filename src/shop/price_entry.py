"""Cashier price entry: parse a decimal amount in major units into integer cents."""
import re
from decimal import ROUND_HALF_UP, Context, Decimal

_PATTERN = re.compile(r"[0-9]{1,80}(?:\.[0-9]{1,80})?", re.ASCII)

# Private context: never the caller's, so results, errors and signal flags are
# independent of it. 160 digits + 2 for the cent shift fits well within 200.
_CONTEXT = Context(prec=200, rounding=ROUND_HALF_UP, traps=[])
_ONE = Decimal(1)


def parse_price(text: str) -> int:
    """Parse e.g. "12.345" into integer cents (1235), rounding half up.

    Accepts 1-80 ASCII digits, optionally "." and 1-80 more ASCII digits.
    Anything else (non-strings, whitespace, signs, exponents) raises ValueError.
    """
    if not isinstance(text, str) or _PATTERN.fullmatch(text) is None:
        raise ValueError(f"malformed price: {text!r}")
    cents = _CONTEXT.quantize(_CONTEXT.scaleb(Decimal(text), 2), _ONE)
    return int(cents)
