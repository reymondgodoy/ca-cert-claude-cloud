"""Cart promotion matching: maximise savings when offers share limited stock."""

MAX_OFFERS = 18


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(cart, offers):
    if not isinstance(cart, dict):
        raise ValueError("cart must be a dict")
    for item, qty in cart.items():
        if not isinstance(item, str):
            raise ValueError("cart items must be strings")
        if not _is_int(qty) or qty < 0:
            raise ValueError("cart quantities must be nonnegative integers")
    if not isinstance(offers, (list, tuple)):
        raise ValueError("offers must be a list")
    if len(offers) > MAX_OFFERS:
        raise ValueError("at most %d offers are supported" % MAX_OFFERS)
    seen = set()
    parsed = []
    for offer in offers:
        if not isinstance(offer, (list, tuple)) or len(offer) != 3:
            raise ValueError("each offer must be an (id, required, discount) triple")
        offer_id, required, discount = offer
        if not isinstance(offer_id, str):
            raise ValueError("offer id must be a string")
        if offer_id in seen:
            raise ValueError("duplicate offer id: %r" % offer_id)
        seen.add(offer_id)
        if not isinstance(required, dict) or not required:
            raise ValueError("required items must be a nonempty dict")
        for item, count in required.items():
            if not isinstance(item, str):
                raise ValueError("required item names must be strings")
            if not _is_int(count) or count <= 0:
                raise ValueError("required counts must be positive integers")
        if not _is_int(discount) or discount < 0:
            raise ValueError("discount must be a nonnegative integer")
        parsed.append((offer_id, dict(required), discount))
    return parsed


def best_promotions(cart, offers):
    """Return (total discount cents, sorted list of chosen offer IDs).

    Each offer is used at most once and consumes its required quantities from
    the cart. Ties on total are broken by the lexicographically smallest
    sorted ID list. Inputs are not modified.
    """
    parsed = sorted(_validate(cart, offers), key=lambda o: o[0])
    stock = dict(cart)
    n = len(parsed)
    # suffix[i] = sum of discounts of offers i.. (upper bound for pruning)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + parsed[i][2]

    best_total = 0
    best_ids = []
    chosen = []

    def search(i, total):
        nonlocal best_total, best_ids
        if total > best_total or (total == best_total and chosen < best_ids):
            best_total = total
            best_ids = list(chosen)
        if i == n or total + suffix[i] < best_total:
            return
        offer_id, required, discount = parsed[i]
        if all(stock.get(item, 0) >= count for item, count in required.items()):
            for item, count in required.items():
                stock[item] -= count
            chosen.append(offer_id)
            search(i + 1, total + discount)
            chosen.pop()
            for item, count in required.items():
                stock[item] += count
        search(i + 1, total)

    search(0, 0)
    return best_total, best_ids
