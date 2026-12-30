"""Refund distribution across payment lines."""


def _is_nonneg_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def split_refund(cents, lines):
    """Split ``cents`` across ``lines`` in proportion to the paid amounts.

    Each share is rounded down; leftover cents go to the lines with the largest
    fractional remainder, the lower original index winning ties.
    """
    if not _is_nonneg_int(cents):
        raise ValueError("refund cents must be a non-negative integer")
    if not isinstance(lines, (list, tuple)):
        raise ValueError("lines must be a list of non-negative integers")
    if not all(_is_nonneg_int(p) for p in lines):
        raise ValueError("paid amounts must be non-negative integers")
    total = sum(lines)
    if cents > total:
        raise ValueError("refund exceeds the total paid")
    if cents == 0:
        return [0] * len(lines)

    shares = [cents * p // total for p in lines]
    remainders = [cents * p % total for p in lines]
    leftover = cents - sum(shares)
    order = sorted(range(len(lines)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
