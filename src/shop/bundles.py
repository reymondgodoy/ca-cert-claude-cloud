"""Minimum-cost checkout with interval bundles, in integer cents."""


def _check_int(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer")
    if value < 0:
        raise ValueError(f"{what} must not be negative")
    return value


def minimum_bill(prices, offers):
    """Return (total, indices) for the cheapest valid basket.

    `prices` are the item prices in checkout order; an offer (start, stop, cost)
    replaces the prices in [start, stop) by `cost`.  Chosen offers must not
    overlap.  `indices` are the zero-based input positions of the chosen offers,
    ascending.  Ties: fewest offers, then lexicographically smallest tuple.
    """
    price_list = [_check_int(p, "price") for p in prices]
    n = len(price_list)

    parsed = []
    for offer in offers:
        if not isinstance(offer, (tuple, list)) or len(offer) != 3:
            raise ValueError("offer must be a (start, stop, cost) triple")
        start = _check_int(offer[0], "offer start")
        stop = _check_int(offer[1], "offer stop")
        cost = _check_int(offer[2], "offer cost")
        if start >= stop:
            raise ValueError("offer interval must not be empty")
        if stop > n:
            raise ValueError("offer interval lies outside the basket")
        parsed.append((start, stop, cost))
    m = len(parsed)

    # For equally sized sets, the lexicographically smaller sorted index tuple
    # is exactly the one with the larger sum of 2**(m-1-index): the smallest
    # index in the symmetric difference decides and outweighs all later ones.
    ending = [[] for _ in range(n + 1)]
    for pos, (start, stop, cost) in enumerate(parsed):
        ending[stop].append((start, cost, pos))

    # best[p] = (total, offer_count, -weight) for the first p items;
    # choice[p] is None (item p-1 bought alone) or the offer ending at p.
    best = [(0, 0, 0)]
    choice = [None]
    for p in range(1, n + 1):
        total, count, neg = best[p - 1]
        cand = (total + price_list[p - 1], count, neg)
        pick = None
        for start, cost, pos in ending[p]:
            t, c, w = best[start]
            key = (t + cost, c + 1, w - (1 << (m - 1 - pos)))
            if key < cand:
                cand, pick = key, pos
        best.append(cand)
        choice.append(pick)

    chosen = []
    p = n
    while p > 0:
        pick = choice[p]
        if pick is None:
            p -= 1
        else:
            chosen.append(pick)
            p = parsed[pick][0]
    return best[n][0], tuple(sorted(chosen))
