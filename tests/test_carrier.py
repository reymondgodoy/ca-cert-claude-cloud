import unittest

from shop.carrier import read_events, write_events
from shop.dispatch import dispatch

H = "event_id,stop_id,crate_index,action"


class CarrierTests(unittest.TestCase):
    def test_round_trip_and_order(self):
        ev = [("e2", "b", 1, "load"), ("e1", "a", 0, "deliver"), ("e2", "b", 1, "load")]
        text = write_events(ev)
        self.assertEqual(text, H + "\ne2,b,1,load\ne1,a,0,deliver\ne2,b,1,load\n")
        self.assertEqual(read_events(text), ev)

    def test_empty(self):
        self.assertEqual(write_events([]), H + "\n")
        self.assertEqual(read_events(H), [])
        self.assertEqual(read_events(H + "\r\n"), [])

    def test_crlf_and_optional_final_newline(self):
        self.assertEqual(read_events(H + "\r\ne1,a,0,load\r\n"), [("e1", "a", 0, "load")])
        self.assertEqual(read_events(H + "\ne1,a,10,load"), [("e1", "a", 10, "load")])

    def test_rejects_malformed(self):
        rows = ["", " ", "e1,a,0", "e1,a,0,load,x", "e1,a,00,load", "e1,a,+1,load", "e1,a,-1,load",
                "e1,a,1.0,load", "e1,a, 1,load", "e1,a,\u0661,load", "e1,a,,load", "e1,a,0,Load",
                "e1,a,0,ship", "e1,a,0, load", "=e1,a,0,load", "+e1,a,0,load", "@e1,a,0,load",
                "1e,a,0,load", "e1,a_b,0,load", 'e1,"a",0,load', "e\u00e91,a,0,load",
                "e" + "x" * 32 + ",a,0,load"]
        for row in rows:
            with self.assertRaises(ValueError, msg=repr(row)):
                read_events(H + "\n" + row + "\n")
        for text in ["", "\n", "event_id,stop_id,crate_index\n", H + "\n\n", H + "\n\ne1,a,0,load\n",
                     H + "\ne1,a,0,load\n\n", "x\ne1,a,0,load\n", "e1,a,0,load\n", H + "\ne1,a,0,load\rx\n"]:
            with self.assertRaises(ValueError, msg=repr(text)):
                read_events(text)
        with self.assertRaises(ValueError):
            read_events(None)
        self.assertEqual(len(read_events(H + "\n" + "e" + "x" * 31 + ",a,0,load\n")), 1)

    def test_write_rejects(self):
        bad = [("e1", "a", True, "load"), ("e1", "a", 1.0, "load"), ("e1", "a", -1, "load"),
               ("=e1", "a", 0, "load"), ("e1", "a", 0, "LOAD"), ("e1", "a", 0), "x", None,
               ("e1", "a,b", 0, "load"), ("e1", "a", 0, "load\n")]
        for e in bad:
            with self.assertRaises(ValueError, msg=repr(e)):
                write_events([e])
        with self.assertRaises(ValueError):
            write_events(None)

    def test_csv_to_ledger(self):
        stops = [("a", 5000, [10, 10]), ("b", 20000, [20000, 1])]
        text = (H + "\r\ne1,a,0,load\r\ne2,a,0,deliver\r\ne1,a,0,load\r\n"
                "e3,b,1,cancel\r\ne4,b,0,load\r\ne5,b,0,fail\r\n")
        r = dispatch(stops, read_events(text))
        self.assertEqual(r["states"], {"a": ["delivered"], "b": ["failed", "cancelled"]})
        self.assertEqual((r["earned"], r["refunded"], r["pending"], r["due"]), (299, 299, 299, 598))
        self.assertEqual(r["due"] + r["refunded"], 897)

    def test_parse_does_not_infer_state(self):
        events = read_events(H + "\ne1,a,0,deliver\n")
        with self.assertRaises(ValueError):
            dispatch([("a", 0, [1])], events)


if __name__ == "__main__":
    unittest.main()
