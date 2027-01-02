import unittest

from shop.kiosk_export import read_events, write_events

H = "event_id,kind,sale_id,amount"


class ExportTests(unittest.TestCase):
    def test_write_canonical(self):
        ev = [("e1", "sale", "s1", 1379), ("e2", "void", "s2", 0)]
        self.assertEqual(write_events(ev), H + "\ne1,sale,s1,1379\ne2,void,s2,0\n")
        self.assertEqual(write_events([]), H + "\n")

    def test_read_lf_crlf_and_optional_final_newline(self):
        want = [("e1", "sale", "s1", 10), ("e2", "cash", "s1", 10)]
        body = "e1,sale,s1,10", "e2,cash,s1,10"
        for sep in ("\n", "\r\n"):
            for tail in ("", sep):
                self.assertEqual(read_events(sep.join((H,) + body) + tail), want)
        self.assertEqual(read_events(H + "\r\ne1,sale,s1,10\ne2,cash,s1,10\r\n"), want)
        self.assertEqual(read_events(H), [])
        self.assertEqual(read_events(H + "\n"), [])

    def test_round_trip_preserves_order_and_duplicates(self):
        ev = [("b", "sale", "s", 5), ("a", "cash", "s", 5), ("b", "sale", "s", 5), ("a", "cash", "s", 5)]
        self.assertEqual(read_events(write_events(ev)), ev)
        text = H + "\r\nb,sale,s,5\r\na,cash,s,5\r\nb,sale,s,5\r\n"
        self.assertEqual(write_events(read_events(text)), text.replace("\r\n", "\n"))

    def test_accepts_lists_and_generators_returns_tuples(self):
        out = read_events(write_events(iter([["e1", "card", "s1", 7]])))
        self.assertEqual(out, [("e1", "card", "s1", 7)])
        self.assertIsInstance(out[0], tuple)

    def test_huge_amounts_round_trip(self):
        for amount in (10 ** 5000 + 1, 10 ** 1000, 10 ** 2000 - 1, 12345):
            text = write_events([("e1", "sale", "s1", amount)])
            self.assertEqual(read_events(text), [("e1", "sale", "s1", amount)])

    def test_malformed_csv_rejected(self):
        bad = [
            "", "\n", "event_id,kind,sale_id\n", H.upper() + "\n", " " + H + "\n",
            H + "\n\n", H + "\n\ne1,sale,s1,1\n", H + "\ne1,sale,s1,1\n\n",
            H + "\ne1,sale,s1\n", H + "\ne1,sale,s1,1,2\n", H + "\n\"e1\",sale,s1,1\n",
            H + "\ne1,sale,s1,01\n", H + "\ne1,sale,s1,+1\n", H + "\ne1,sale,s1,-1\n",
            H + "\ne1,sale,s1,1.0\n", H + "\ne1,sale,s1,\n", H + "\ne1,sale,s1,1e3\n",
            H + "\ne1,sale,s1,\u0661\n", H + "\ne1,sale,s1,1 \n", H + "\ne1,sale,s1,0\n",
            H + "\ne1,void,s1,1\n", H + "\ne1,refund,s1,1\n", H + "\ne1,SALE,s1,1\n",
            H + "\n1e,sale,s1,1\n", H + "\ne1,sale,_s,1\n", H + "\n" + "e" * 33 + ",sale,s1,1\n",
            H + "\ne1,sale,s\u00e91,1\n", H + "\re1,sale,s1,1\n", H + "\ne1,sale,s1,1\r\r\n",
            H + "\ne1,sale,s1,1\re2,sale,s2,1\n", None, b"x", 5,
        ]
        for text in bad:
            with self.assertRaises(ValueError, msg=repr(text)):
                read_events(text)

    def test_id_length_boundaries(self):
        ok = "a" + "9" * 31
        self.assertEqual(read_events(H + f"\n{ok},sale,{ok},1\n"), [(ok, "sale", ok, 1)])

    def test_write_rejects_invalid(self):
        bad = [
            ("e1", "sale", "s1", True), ("e1", "sale", "s1", 1.0), ("e1", "sale", "s1", -1),
            ("e1", "sale", "s1", 0), ("e1", "void", "s1", 1), ("e1", "nope", "s1", 1),
            ("1", "sale", "s1", 1), ("e1", "sale", "s,1", 1), ("e1", "sale", "s1\n", 1),
            ("e1", "sale", "s1"), ("e1", "sale", "s1", "5"), ("e1", "sale", "s1", None),
            (None, "sale", "s1", 1), "abcd",
        ]
        for ev in bad:
            with self.assertRaises(ValueError, msg=repr(ev)):
                write_events([("ok", "sale", "s1", 1), ev])
        with self.assertRaises(ValueError):
            write_events(None)


if __name__ == "__main__":
    unittest.main()
