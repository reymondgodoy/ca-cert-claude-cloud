import copy
import itertools
import unittest

from shop.stock import replay

OPEN = {"S": (100, 2), "T": (50, 0)}


def ev(i, kind, res, sku, qty):
    return (f"e{i}", kind, res, sku, qty)


def reference(opening, events):
    """Independent model: rebuild state from the accepted log; None means invalid."""
    accepted = []  # distinct accepted events
    by_id = {}
    for e in events:
        if e[0] in by_id:
            if by_id[e[0]] != e:
                return None
            continue
        _, kind, res, sku, qty = e
        if sku not in opening:
            return None
        hold_qty = {}
        held_sku = {}
        filled_by = {}
        released_by = {}
        for _, k, r, s, q in accepted:
            if k == "HOLD":
                hold_qty[r] = q
                held_sku[r] = s
            elif k == "FILL":
                filled_by[r] = filled_by.get(r, 0) + q
            elif k == "RELEASE":
                released_by[r] = released_by.get(r, 0) + q
        on_hand = opening[sku][1]
        for _, k, r, s, q in accepted:
            if s == sku and k == "RECEIVE":
                on_hand += q
            if s == sku and k == "FILL":
                on_hand -= q
        remaining = {r: hold_qty[r] - filled_by.get(r, 0) - released_by.get(r, 0) for r in hold_qty}
        held_now = sum(rem for r, rem in remaining.items() if held_sku[r] == sku)
        if kind == "RECEIVE":
            if res != "":
                return None
        elif kind == "HOLD":
            if res in hold_qty or qty > on_hand - held_now:
                return None
        else:
            if res not in hold_qty or held_sku[res] != sku or qty > remaining[res]:
                return None
        by_id[e[0]] = e
        accepted.append(e)
    on_hand = {s: n for s, (_, n) in opening.items()}
    holds = {}
    fills = []
    for _, k, r, s, q in accepted:
        if k == "RECEIVE":
            on_hand[s] += q
        elif k == "HOLD":
            holds[r] = [s, q]
        else:
            holds[r][1] -= q
            if k == "FILL":
                on_hand[s] -= q
                fills.append([r, s, q])
    open_holds = [[r, s, q] for r, (s, q) in holds.items() if q > 0]
    avail = dict(on_hand)
    for _, s, q in open_holds:
        avail[s] -= q
    return {"on_hand": on_hand, "available": avail, "open_holds": open_holds, "fills": fills}


class ReplayTests(unittest.TestCase):
    def test_empty_stream(self):
        self.assertEqual(
            replay(OPEN, []),
            {"on_hand": {"S": 2, "T": 0}, "available": {"S": 2, "T": 0}, "open_holds": [], "fills": []},
        )

    def test_interleaved_reservations_and_partial_release(self):
        events = [
            ev(1, "RECEIVE", "", "S", 8),
            ev(2, "HOLD", "A", "S", 6),
            ev(3, "HOLD", "B", "S", 3),
            ev(4, "FILL", "B", "S", 1),
            ev(5, "FILL", "A", "S", 2),
            ev(6, "RELEASE", "A", "S", 1),
            ev(7, "FILL", "B", "S", 2),
            ev(8, "FILL", "A", "S", 3),
        ]
        out = replay(OPEN, events)
        self.assertEqual(out["on_hand"], {"S": 10 - 8, "T": 0})
        self.assertEqual(out["available"], {"S": 2, "T": 0})
        self.assertEqual(out["open_holds"], [])
        self.assertEqual(out["fills"], [["B", "S", 1], ["A", "S", 2], ["B", "S", 2], ["A", "S", 3]])

    def test_open_holds_show_remaining_only(self):
        events = [ev(1, "HOLD", "A", "S", 2), ev(2, "FILL", "A", "S", 1)]
        out = replay(OPEN, events)
        self.assertEqual(out["open_holds"], [["A", "S", 1]])
        self.assertEqual(out["on_hand"]["S"], 1)
        self.assertEqual(out["available"]["S"], 0)

    def test_release_restores_availability(self):
        out = replay(OPEN, [ev(1, "HOLD", "A", "S", 2), ev(2, "RELEASE", "A", "S", 2)])
        self.assertEqual(out["available"]["S"], 2)
        self.assertEqual(out["on_hand"]["S"], 2)

    def test_exact_replay_is_ignored(self):
        events = [ev(1, "HOLD", "A", "S", 1), ev(1, "HOLD", "A", "S", 1), ev(2, "FILL", "A", "S", 1), ev(2, "FILL", "A", "S", 1)]
        out = replay(OPEN, events)
        self.assertEqual(out["fills"], [["A", "S", 1]])
        self.assertEqual(out["on_hand"]["S"], 1)

    def test_conflicting_id_reuse_rejected(self):
        with self.assertRaises(ValueError):
            replay(OPEN, [ev(1, "HOLD", "A", "S", 1), ev(1, "HOLD", "A", "S", 2)])

    def test_failed_retry_rejects_whole_stream(self):
        good = [ev(1, "HOLD", "A", "S", 2)]
        bad = good + [ev(2, "HOLD", "B", "S", 1)]
        with self.assertRaises(ValueError):
            replay(OPEN, bad)
        with self.assertRaises(ValueError):
            replay(OPEN, bad + bad)
        self.assertEqual(replay(OPEN, good)["available"]["S"], 0)

    def test_invalid_transitions(self):
        cases = [
            [ev(1, "RECEIVE", "A", "S", 1)],
            [ev(1, "HOLD", "A", "Z", 1)],
            [ev(1, "HOLD", "A", "S", 3)],
            [ev(1, "HOLD", "A", "S", 1), ev(2, "HOLD", "A", "S", 1)],
            [ev(1, "HOLD", "A", "S", 1), ev(2, "FILL", "A", "S", 1), ev(3, "HOLD", "A", "S", 1)],
            [ev(1, "FILL", "A", "S", 1)],
            [ev(1, "RELEASE", "A", "S", 1)],
            [ev(1, "HOLD", "A", "S", 1), ev(2, "FILL", "A", "T", 1)],
            [ev(1, "HOLD", "A", "S", 1), ev(2, "FILL", "A", "S", 2)],
            [ev(1, "HOLD", "A", "S", 2), ev(2, "RELEASE", "A", "S", 1), ev(3, "FILL", "A", "S", 2)],
            [ev(1, "HOLD", "A", "S", 0)],
            [ev(1, "HOLD", "A", "S", -1)],
            [ev(1, "HOLD", "A", "S", True)],
            [ev(1, "HOLD", "A", "S", 1.0)],
            [ev(1, "BORROW", "A", "S", 1)],
            [("", "HOLD", "A", "S", 1)],
            [("e-1", "HOLD", "A", "S", 1)],
            [("e\u00e9", "HOLD", "A", "S", 1)],
            [("e1", "HOLD", "", "S", 1)],
            [("e1", "HOLD", "A", "", 1)],
            [("e1", "HOLD", "A", "S")],
            ["nonsense"],
            "abc",
            None,
        ]
        for events in cases:
            with self.subTest(events=events):
                with self.assertRaises(ValueError):
                    replay(OPEN, events)

    def test_invalid_opening(self):
        for opening in [
            None, [], {"": (1, 1)}, {"S-1": (1, 1)}, {"S": (-1, 1)}, {"S": (1, -1)},
            {"S": (True, 1)}, {"S": (1, False)}, {"S": (1.5, 1)}, {"S": (1,)}, {"S": "ab"}, {1: (1, 1)},
        ]:
            with self.subTest(opening=opening):
                with self.assertRaises(ValueError):
                    replay(opening, [])

    def test_inputs_unmodified(self):
        opening = {"S": [100, 2]}
        events = [ev(1, "HOLD", "A", "S", 1), ev(2, "FILL", "A", "S", 1)]
        o2, e2 = copy.deepcopy(opening), copy.deepcopy(events)
        replay(opening, events)
        self.assertEqual((opening, events), (o2, e2))
        with self.assertRaises(ValueError):
            replay(opening, events + [ev(3, "FILL", "A", "S", 1)])
        self.assertEqual((opening, events), (o2, e2))

    def test_output_does_not_alias_inputs(self):
        out = replay(OPEN, [])
        out["on_hand"]["S"] = 99
        self.assertEqual(OPEN["S"], (100, 2))

    def test_conservation_after_every_prefix(self):
        events = [
            ev(1, "RECEIVE", "", "S", 5), ev(2, "HOLD", "A", "S", 4), ev(3, "HOLD", "B", "T", 0 + 1),
        ]
        opening = {"S": (1, 1), "T": (1, 1)}
        events += [ev(4, "FILL", "A", "S", 3), ev(5, "RELEASE", "A", "S", 1), ev(6, "FILL", "B", "T", 1),
                   ev(7, "RECEIVE", "", "T", 2)]
        received = {"S": 0, "T": 0}
        filled = {"S": 0, "T": 0}
        for n in range(len(events) + 1):
            out = replay(opening, events[:n])
            received = {s: sum(e[4] for e in events[:n] if e[1] == "RECEIVE" and e[3] == s) for s in opening}
            filled = {s: sum(e[4] for e in events[:n] if e[1] == "FILL" and e[3] == s) for s in opening}
            for s, (_, init) in opening.items():
                self.assertEqual(out["on_hand"][s], init + received[s] - filled[s])
                held = sum(q for _, hs, q in out["open_holds"] if hs == s)
                self.assertEqual(out["available"][s], out["on_hand"][s] - held)
                self.assertGreaterEqual(out["available"][s], 0)

    def test_exhaustive_short_streams_match_reference(self):
        shapes = []
        for sku in "ST":
            for q in (1, 2):
                shapes.append(("RECEIVE", "", sku, q))
        for res in ("A", "B"):
            for sku in "ST":
                for q in (1, 2):
                    for kind in ("HOLD", "FILL", "RELEASE"):
                        shapes.append((kind, res, sku, q))
        shapes.append(("RECEIVE", "A", "S", 1))  # invalid receive
        shapes.append(("HOLD", "A", "Z", 1))  # unknown sku
        valid = invalid = 0
        for length in (1, 2, 3):
            for combo in itertools.product(shapes, repeat=length):
                events = [(f"e{i}",) + s for i, s in enumerate(combo)]
                self._compare(events)
        # id-reuse patterns (exact replays and conflicts) over a reduced alphabet
        small = [("RECEIVE", "", "S", 1), ("HOLD", "A", "S", 1), ("HOLD", "A", "S", 2),
                 ("FILL", "A", "S", 1), ("RELEASE", "A", "S", 1), ("HOLD", "B", "T", 1)]
        for length in (2, 3, 4):
            for ids in itertools.product(range(length), repeat=length):
                if any(ids[i] > i for i in range(length)):
                    continue  # ids first appear in order
                for combo in itertools.product(small, repeat=length):
                    events = [(f"e{ids[i]}",) + combo[i] for i in range(length)]
                    self._compare(events)

    def _compare(self, events):
        expected = reference(OPEN, events)
        if expected is None:
            with self.assertRaises(ValueError, msg=str(events)):
                replay(OPEN, events)
        else:
            self.assertEqual(replay(OPEN, events), expected, msg=str(events))


if __name__ == "__main__":
    unittest.main()
