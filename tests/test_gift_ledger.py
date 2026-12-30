import threading
import unittest

from shop.gift_ledger import GiftLedger


def example_ledger():
    g = GiftLedger()
    g.apply("i1", 1, "issue", 40, expires=5)
    g.apply("i2", 1, "issue", 80, expires=10)
    return g


class GiftLedgerTests(unittest.TestCase):
    def test_issue_and_spend_balances(self):
        g = GiftLedger()
        self.assertEqual(g.apply("a", 1, "issue", 40, expires=5), 40)
        self.assertEqual(g.apply("b", 1, "issue", 80, expires=10), 120)
        self.assertEqual(g.apply("s", 2, "spend", 90), 30)

    def test_expired_refund(self):
        g = example_ledger()
        self.assertEqual(g.apply("s", 2, "spend", 90), 30)
        self.assertEqual(g.apply("r1", 3, "refund", 30, sale="s"), 60)
        self.assertEqual(g.apply("r2", 5, "refund", 60, sale="s"), 80)
        self.assertEqual(g.apply("t", 6, "spend", 80), 0)
        with self.assertRaises(ValueError):
            g.apply("t2", 6, "spend", 1)

    def test_partial_refunds_restore_in_reverse_consumption_order(self):
        g = example_ledger()
        g.apply("s", 2, "spend", 90)  # consumes 40 (exp 5) then 50 (exp 10)
        self.assertEqual(g.apply("r1", 3, "refund", 30, sale="s"), 60)
        # The 30 went back to the later-expiring credit; once the earlier
        # credit expires at 5 only that credit remains (plus the new issue).
        self.assertEqual(g.apply("n", 5, "issue", 1, expires=20), 61)
        # Next 20 still belongs to the exp-10 credit; the 40 after it expired.
        self.assertEqual(g.apply("r2", 5, "refund", 20, sale="s"), 81)
        self.assertEqual(g.apply("r3", 5, "refund", 40, sale="s"), 81)
        with self.assertRaises(ValueError):
            g.apply("r4", 5, "refund", 1, sale="s")

    def test_expired_portion_counts_toward_refund_limit(self):
        g = example_ledger()
        g.apply("s", 2, "spend", 90)
        g.apply("r", 5, "refund", 90, sale="s")
        with self.assertRaises(ValueError):
            g.apply("r2", 5, "refund", 1, sale="s")

    def test_same_expiry_precedence_after_restoration(self):
        g = GiftLedger()
        g.apply("a", 0, "issue", 10, expires=9)
        g.apply("b", 0, "issue", 10, expires=9)
        g.apply("s", 1, "spend", 15)  # a:10, b:5
        g.apply("r", 2, "refund", 10, sale="s")  # b:5 then a:5
        g.apply("s2", 3, "spend", 12)  # a first (insertion order), then b
        # a had 5, b had 10 -> a gives 5, b gives 7, leaving b=3
        self.assertEqual(g.apply("s3", 3, "spend", 3), 0)
        with self.assertRaises(ValueError):
            g.apply("s4", 3, "spend", 1)

    def test_earliest_expiry_first(self):
        g = GiftLedger()
        g.apply("late", 0, "issue", 10, expires=20)
        g.apply("early", 0, "issue", 10, expires=5)
        g.apply("s", 1, "spend", 10)
        self.assertEqual(g.apply("x", 6, "spend", 10), 0)

    def test_invalid_values(self):
        g = GiftLedger()
        bad = [
            dict(event_id="", at=0, kind="issue", cents=1, expires=1),
            dict(event_id=1, at=0, kind="issue", cents=1, expires=1),
            dict(event_id="e", at=0, kind="issue", cents=0, expires=1),
            dict(event_id="e", at=0, kind="issue", cents=True, expires=1),
            dict(event_id="e", at=True, kind="issue", cents=1, expires=5),
            dict(event_id="e", at=-1, kind="issue", cents=1, expires=5),
            dict(event_id="e", at=0, kind="issue", cents=1, expires=0),
            dict(event_id="e", at=0, kind="issue", cents=1),
            dict(event_id="e", at=0, kind="issue", cents=1, expires=2, sale="x"),
            dict(event_id="e", at=0, kind="spend", cents=1, expires=2),
            dict(event_id="e", at=0, kind="spend", cents=1, sale="x"),
            dict(event_id="e", at=0, kind="refund", cents=1),
            dict(event_id="e", at=0, kind="refund", cents=1, sale=""),
            dict(event_id="e", at=0, kind="bogus", cents=1),
            dict(event_id="e", at=0, kind="issue", cents=1.0, expires=2),
        ]
        for kw in bad:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                g.apply(kw.pop("event_id"), kw.pop("at"), kw.pop("kind"), kw.pop("cents"), **kw)
        # nothing was reserved
        self.assertEqual(g.apply("e", 0, "issue", 5, expires=2), 5)

    def test_rollback_on_failures(self):
        g = example_ledger()
        g.apply("s", 2, "spend", 90)
        for args, kw in [
            (("big", 3, "spend", 31), {}),
            (("rx", 3, "refund", 91), {"sale": "s"}),
            (("ru", 3, "refund", 1), {"sale": "nope"}),
            (("old", 1, "issue", 5), {"expires": 9}),
        ]:
            with self.assertRaises(ValueError):
                g.apply(*args, **kw)
        # time not advanced, ids not reserved, funds untouched
        self.assertEqual(g.apply("ok", 2, "spend", 30), 0)
        self.assertEqual(g.apply("big", 3, "refund", 90, sale="s"), 90)
        self.assertEqual(g.apply("r", 3, "refund", 1, sale="ok"), 91)

    def test_refund_history_not_mutated_by_failure(self):
        g = example_ledger()
        g.apply("s", 2, "spend", 90)
        with self.assertRaises(ValueError):
            g.apply("r", 3, "refund", 91, sale="s")
        self.assertEqual(g.apply("r", 3, "refund", 90, sale="s"), 120)

    def test_retry_returns_original_result_after_newer_activity(self):
        g = example_ledger()
        self.assertEqual(g.apply("s", 2, "spend", 90), 30)
        g.apply("r", 7, "refund", 90, sale="s")
        self.assertEqual(g.apply("s", 2, "spend", 90), 30)
        self.assertEqual(g.apply("i1", 1, "issue", 40, expires=5), 40)
        self.assertEqual(g.apply("r", 7, "refund", 90, sale="s"), 80)
        self.assertEqual(g.apply("probe", 7, "spend", 80), 0)  # no double charge/refund

    def test_replay_of_older_event_with_changes_rejected(self):
        g = example_ledger()
        g.apply("s", 2, "spend", 10)
        g.apply("later", 4, "issue", 1, expires=6)
        with self.assertRaises(ValueError):
            g.apply("s", 2, "spend", 11)
        with self.assertRaises(ValueError):
            g.apply("s", 3, "spend", 10)
        with self.assertRaises(ValueError):
            g.apply("s", 2, "issue", 10, expires=9)

    def test_duplicate_type_validated_before_comparison(self):
        g = example_ledger()
        with self.assertRaises(ValueError):
            g.apply("i1", 1, "issue", True, expires=5)
        with self.assertRaises(ValueError):
            g.apply("i1", 1, "issue", 40.0, expires=5)

    def test_instances_are_independent(self):
        a, b = GiftLedger(), GiftLedger()
        a.apply("x", 0, "issue", 5, expires=3)
        self.assertEqual(b.apply("x", 0, "issue", 9, expires=3), 9)
        with self.assertRaises(ValueError):
            b.apply("s", 1, "spend", 10)

    def test_refund_sale_must_be_a_spend(self):
        g = example_ledger()
        with self.assertRaises(ValueError):
            g.apply("r", 2, "refund", 1, sale="i1")

    def _run(self, jobs):
        barrier = threading.Barrier(len(jobs))
        out = [None] * len(jobs)

        def work(i, job):
            barrier.wait()
            try:
                out[i] = ("ok", job())
            except ValueError as e:
                out[i] = ("err", str(e))

        ts = [threading.Thread(target=work, args=(i, j)) for i, j in enumerate(jobs)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        return out

    def test_simultaneous_retries_charge_once(self):
        g = GiftLedger()
        g.apply("i", 0, "issue", 100, expires=10)
        out = self._run([lambda: g.apply("s", 1, "spend", 60)] * 16)
        self.assertEqual(set(out), {("ok", 40)})
        self.assertEqual(g.apply("p", 1, "spend", 40), 0)

    def test_competing_spends(self):
        g = GiftLedger()
        g.apply("i", 0, "issue", 100, expires=10)
        out = self._run([(lambda n=n: g.apply(f"s{n}", 1, "spend", 30)) for n in range(8)])
        self.assertEqual(sum(1 for r in out if r[0] == "ok"), 3)
        self.assertEqual(sum(1 for r in out if r[0] == "err"), 5)
        self.assertEqual(g.apply("p", 1, "spend", 10), 0)

    def test_conflicting_duplicates_same_timestamp(self):
        g = GiftLedger()
        g.apply("i", 0, "issue", 100, expires=10)
        out = self._run([(lambda n=n: g.apply("same", 1, "spend", 10 + n)) for n in range(6)])
        oks = [r for r in out if r[0] == "ok"]
        self.assertEqual(len(oks), 6 - sum(1 for r in out if r[0] == "err"))
        self.assertEqual(len({r[1] for r in oks}), 1)
        self.assertEqual(len(oks), 1)

    def test_concurrent_partial_refunds(self):
        g = GiftLedger()
        g.apply("i", 0, "issue", 100, expires=10)
        g.apply("s", 1, "spend", 100)
        out = self._run([(lambda n=n: g.apply(f"r{n}", 2, "refund", 30, sale="s")) for n in range(6)])
        self.assertEqual(sum(1 for r in out if r[0] == "ok"), 3)
        self.assertEqual(g.apply("p", 2, "refund", 10, sale="s"), 100)


if __name__ == "__main__":
    unittest.main()
