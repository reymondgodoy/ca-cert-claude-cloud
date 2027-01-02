import unittest

from shop.returns_csv import format_events, parse_events

EVENTS = [("e1", "A", 3), ("e2", "B7", 12)]


class ReturnsCsvTests(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_events(EVENTS), "event_id,sku,quantity\ne1,A,3\ne2,B7,12\n")
        self.assertEqual(
            format_events(EVENTS, "\r\n"), "event_id,sku,quantity\r\ne1,A,3\r\ne2,B7,12\r\n"
        )
        self.assertEqual(format_events([]), "event_id,sku,quantity\n")

    def test_round_trip(self):
        for newline in ("\n", "\r\n"):
            for events in ([], EVENTS[:1], EVENTS):
                with self.subTest(newline=newline, events=events):
                    self.assertEqual(parse_events(format_events(events, newline)), events)

    def test_parse_without_trailing_newline(self):
        self.assertEqual(parse_events("event_id,sku,quantity\ne1,A,3"), [("e1", "A", 3)])
        self.assertEqual(parse_events("event_id,sku,quantity"), [])

    def test_parse_returns_tuples_of_int(self):
        (event,) = parse_events("event_id,sku,quantity\ne1,A,10\n")
        self.assertEqual(event, ("e1", "A", 10))
        self.assertIsInstance(event[2], int)

    def test_malformed_text_is_rejected(self):
        bad = [
            "", "\n", "a,b,c\ne1,A,1\n", "EVENT_ID,sku,quantity\n", " event_id,sku,quantity\n",
            "event_id,sku,quantity\n\n", "event_id,sku,quantity\ne1,A,1\n\n",
            "event_id,sku,quantity\ne1,A\n", "event_id,sku,quantity\ne1,A,1,2\n",
            "event_id,sku,quantity\n,A,1\n", "event_id,sku,quantity\ne1,,1\n",
            "event_id,sku,quantity\ne-1,A,1\n", 'event_id,sku,quantity\n"e1",A,1\n',
            "event_id,sku,quantity\ne1,A, 1\n", "event_id,sku,quantity\ne1,A,1 \n",
            "event_id,sku,quantity\ne1,A,0\n", "event_id,sku,quantity\ne1,A,01\n",
            "event_id,sku,quantity\ne1,A,+1\n", "event_id,sku,quantity\ne1,A,-1\n",
            "event_id,sku,quantity\ne1,A,1.0\n", "event_id,sku,quantity\ne1,A,1e2\n",
            "event_id,sku,quantity\ne1,A,\n", "event_id,sku,quantity\ne1,A,\u0661\n",
            "event_id,sku,quantity\r\ne1,A,1\n", "event_id,sku,quantity\ne1,A,1\r\n",
            "event_id,sku,quantity\re1,A,1\r", "event_id,sku,quantity\r\ne1,A,1\r\r\n",
            "event_id,sku,quantity\ne1,\u00e9,1\n", b"event_id,sku,quantity\n", None,
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_events(text)

    def test_format_rejects_bad_events(self):
        bad = [
            [("", "A", 1)], [("e1", "", 1)], [("e,1", "A", 1)], [("e1", "A", 0)],
            [("e1", "A", -1)], [("e1", "A", 1.0)], [("e1", "A", True)], [("e1", "A", "1")],
            [("e1", "A")], [("e\n1", "A", 1)], [(1, "A", 1)],
        ]
        for events in bad:
            with self.subTest(events=events), self.assertRaises(ValueError):
                format_events(events)
        with self.assertRaises(ValueError):
            format_events(EVENTS, "\r")


if __name__ == "__main__":
    unittest.main()
