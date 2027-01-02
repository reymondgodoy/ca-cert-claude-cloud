import unittest

from shop.settlement import settle
from shop.settlement_csv import read_events, write_events

H = "event_id,kind,tender,cents"


class CsvTests(unittest.TestCase):
    def test_round_trip_preserves_order_and_duplicates(self):
        events = [("b", "pay", "VISA", 100), ("a", "refund", "VISA", 5), ("b", "pay", "VISA", 100)]
        text = write_events(events)
        self.assertEqual(text, f"{H}\nb,pay,VISA,100\na,refund,VISA,5\nb,pay,VISA,100\n")
        self.assertEqual(read_events(text), events)
        self.assertEqual(write_events(read_events(text)), text)

    def test_duplicate_idempotency_through_csv(self):
        events = [("a", "pay", "X", 7), ("a", "pay", "X", 7), ("b", "pay", "Y", 3)]
        direct = settle([(1000, 2)], 0, events)
        via = settle([(1000, 2)], 0, read_events(write_events(events)))
        self.assertEqual(direct, via)
        self.assertEqual(via["paid"], 10)

    def test_empty(self):
        self.assertEqual(write_events([]), H + "\n")
        self.assertEqual(read_events(H + "\n"), [])
        self.assertEqual(read_events(H), [])

    def test_crlf_and_lf(self):
        self.assertEqual(read_events(f"{H}\r\na,pay,X,1\r\n"), [("a", "pay", "X", 1)])
        self.assertEqual(read_events(f"{H}\r\na,pay,X,1"), [("a", "pay", "X", 1)])
        self.assertEqual(read_events(f"{H}\na,pay,X,1"), [("a", "pay", "X", 1)])

    def test_huge_cents_round_trip(self):
        for digits in (1, 999, 1000, 1001, 5000):
            cents = 10 ** (digits - 1) + 7 if digits > 1 else 7
            events = [("a", "pay", "X", cents)]
            text = write_events(events)
            self.assertEqual(text, f"{H}\na,pay,X,{cents_str(cents)}\n")
            self.assertEqual(read_events(text), events)

    def test_reject_invalid_reads(self):
        bad = [
            "", "\n", "a,b,c,d\na,pay,X,1\n", H.upper() + "\n", " " + H + "\n", H + " \n",
            f"{H}\n\n", f"{H}\na,pay,X,1\n\n", f"{H}\n\na,pay,X,1\n",
            f"{H}\r\n\r\n", f"{H}\r\na,pay,X,1\na,pay,X,2\r\n", f"{H}\ra,pay,X,1\r",
            f"{H}\na,pay,X\n", f"{H}\na,pay,X,1,2\n", f"{H}\na,pay,X,\n",
            f"{H}\na,pay,X,0\n", f"{H}\na,pay,X,01\n", f"{H}\na,pay,X,+1\n",
            f"{H}\na,pay,X,-1\n", f"{H}\na,pay,X,1.0\n", f"{H}\na,pay,X,1e3\n",
            f"{H}\na,pay,X, 1\n", f"{H}\na,pay,X,1 \n", f"{H}\na,pay,X,\u0661\n",
            f'{H}\na,pay,X,"1"\n', f'{H}\n"a,pay,X,1\n', f"{H}\na, pay,X,1\n",
            f"{H}\na,Pay,X,1\n", f"{H}\na,sell,X,1\n", f"{H}\n=a,pay,X,1\n",
            f"{H}\n@a,pay,X,1\n", f"{H}\n+a,pay,X,1\n", f"{H}\n-a,pay,X,1\n",
            f"{H}\na,pay,-X,1\n", f"{H}\na,pay,=X,1\n", f"{H}\n\ta,pay,X,1\n",
            f"{H}\n{'a' * 33},pay,X,1\n", f"{H}\na,pay,{'X' * 33},1\n",
            f"{H}\na,pay,X_,1\n", f"{H}\n,pay,X,1\n", f"{H}\na;pay;X;1\n",
            f"{H}\na,pay,X,1\r\r\n", f"{H}\na,pay,X,1\nb,pay,X,1\r\n",
        ]
        for text in bad:
            with self.assertRaises(ValueError, msg=repr(text)):
                read_events(text)
        for value in (None, b"x", 5):
            with self.assertRaises(ValueError):
                read_events(value)

    def test_reject_invalid_writes(self):
        bad = [
            [("a", "pay", "X", 0)], [("a", "pay", "X", True)], [("a", "pay", "X", 1.0)],
            [("a,b", "pay", "X", 1)], [("a", "pay", "X y", 1)], [("a", "bad", "X", 1)],
            [("-a", "pay", "X", 1)], [("a", "pay", "-X", 1)], [("a", "pay", "X")],
            [["a", "pay", "X", 1]], None, "x",
        ]
        for events in bad:
            with self.assertRaises(ValueError, msg=repr(events)):
                write_events(events)

    def test_write_does_not_mutate(self):
        events = [("a", "pay", "X", 1)]
        write_events(events)
        self.assertEqual(events, [("a", "pay", "X", 1)])


def cents_str(value):
    # independent formatting of huge ints without relying on module helpers
    import sys
    old = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        return str(value)
    finally:
        sys.set_int_max_str_digits(old)


if __name__ == "__main__":
    unittest.main()
