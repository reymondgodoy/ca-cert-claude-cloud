"""In-memory gift credit ledger with expiry-aware spends and refunds."""

import threading

_KINDS = ("issue", "spend", "refund")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_id(value, name):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string")


class _Credit:
    __slots__ = ("expires", "seq", "remaining")

    def __init__(self, expires, seq, remaining):
        self.expires = expires
        self.seq = seq
        self.remaining = remaining


class _Sale:
    __slots__ = ("total", "refunded", "parts")

    def __init__(self, total, parts):
        self.total = total
        self.refunded = 0
        # [credit, cents] in consumption order; refunds pop from the end.
        self.parts = parts


class GiftLedger:
    def __init__(self):
        self._lock = threading.Lock()
        self._credits = []
        self._sales = {}
        self._events = {}  # event_id -> (fields, result)
        self._last = 0

    def apply(self, event_id, at, kind, cents, *, expires=None, sale=None):
        """Apply one event and return the available balance after it."""
        _check_id(event_id, "event_id")
        if not isinstance(kind, str) or kind not in _KINDS:
            raise ValueError("kind must be issue, spend or refund")
        if not _is_int(cents) or cents <= 0:
            raise ValueError("cents must be a positive integer")
        if not _is_int(at) or at < 0:
            raise ValueError("at must be a nonnegative integer")
        if expires is not None and (not _is_int(expires) or expires < 0):
            raise ValueError("expires must be a nonnegative integer")
        if sale is not None:
            _check_id(sale, "sale")
        if kind == "issue":
            if expires is None or sale is not None:
                raise ValueError("issue requires expires and no sale")
            if expires <= at:
                raise ValueError("expires must be after at")
        elif kind == "spend":
            if expires is not None or sale is not None:
                raise ValueError("spend accepts neither expires nor sale")
        else:
            if sale is None or expires is not None:
                raise ValueError("refund requires sale and no expires")

        fields = (kind, at, cents, expires, sale)
        with self._lock:
            prior = self._events.get(event_id)
            if prior is not None:
                if prior[0] == fields:
                    return prior[1]
                raise ValueError("event_id reused with different fields")
            if at < self._last:
                raise ValueError("event is earlier than the last event")

            if kind == "issue":
                self._credits.append(_Credit(expires, len(self._credits), cents))
            elif kind == "spend":
                self._spend(event_id, at, cents)
            else:
                self._refund(sale, cents)

            self._last = at
            result = self._balance(at)
            self._events[event_id] = (fields, result)
            return result

    def _balance(self, at):
        return sum(c.remaining for c in self._credits if c.expires > at)

    def _spend(self, event_id, at, cents):
        live = sorted(
            (c for c in self._credits if c.expires > at and c.remaining > 0),
            key=lambda c: (c.expires, c.seq),
        )
        if sum(c.remaining for c in live) < cents:
            raise ValueError("insufficient spendable funds")
        parts = []
        need = cents
        for c in live:
            take = min(c.remaining, need)
            parts.append([c, take])
            need -= take
            if not need:
                break
        for c, take in parts:
            c.remaining -= take
        self._sales[event_id] = _Sale(cents, parts)

    def _refund(self, sale_id, cents):
        sale = self._sales.get(sale_id)
        if sale is None:
            raise ValueError("unknown sale")
        if cents > sale.total - sale.refunded:
            raise ValueError("refund exceeds remaining sale amount")
        need = cents
        while need:
            part = sale.parts[-1]
            give = min(part[1], need)
            part[0].remaining += give  # expired credit stays unspendable
            part[1] -= give
            need -= give
            if not part[1]:
                sale.parts.pop()
        sale.refunded += cents
