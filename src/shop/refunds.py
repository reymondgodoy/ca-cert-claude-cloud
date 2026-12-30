"""Refund allocation across payment methods."""


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def split_refund(cents, payments):
    """Split a refund of ``cents`` among payments, proportionally to amounts paid.

    ``payments`` is a nonempty iterable of ``(key, paid_cents)`` pairs with unique
    nonempty string keys and positive integer amounts. Shares are rounded down and
    the leftover cents go to the largest exact fractional remainders, ties broken
    by input order. Returns a dict mapping every key to its share.
    Raises ValueError for negative or excessive refunds and malformed input.
    """
    if not _is_int(cents):
        raise ValueError("refund must be an integer number of cents")
    try:
        entries = list(payments)
    except TypeError:
        raise ValueError("payments must be an iterable") from None
    if not entries:
        raise ValueError("payments must not be empty")

    keys = []
    paid = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError("each payment must be a (key, amount) pair")
        key, amount = entry
        if not isinstance(key, str) or not key:
            raise ValueError("payment keys must be nonempty strings")
        if key in seen:
            raise ValueError("duplicate payment key: %r" % (key,))
        if not _is_int(amount) or amount <= 0:
            raise ValueError("payment amounts must be positive integers")
        seen.add(key)
        keys.append(key)
        paid.append(amount)

    total = sum(paid)
    if cents < 0:
        raise ValueError("refund must not be negative")
    if cents > total:
        raise ValueError("refund exceeds total paid")

    shares = []
    remainders = []
    for amount in paid:
        q, r = divmod(cents * amount, total)
        shares.append(q)
        remainders.append(r)

    leftover = cents - sum(shares)
    order = sorted(range(len(keys)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return dict(zip(keys, shares))
