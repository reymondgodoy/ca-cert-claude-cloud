import unittest

from shop.credit_io import read_events, read_orders, write_events, write_orders

ORDERS = "order_id,sku,price,quantity\nO1,A,100,2\nO2,B,0,1\nO1,C,5,3\n"
EVENTS = "event_id,kind,customer_id,target,amount\ne1,grant,c1,c1,50\ne2,pay,c1,O1,20\ne3,void,c1,e2,5\n"


class OrdersCodecTests(unittest.TestCase):
    def test_read_and_roundtrip(self):
        o = read_orders(ORDERS)
        self.assertEqual(o, {"O1": [("A", 100, 2), ("C", 5, 3)], "O2": [("B", 0, 1)]})
        self.assertEqual(list(o), ["O1", "O2"])
        self.assertEqual(write_orders(o), "order_id,sku,price,quantity\nO1,A,100,2\nO1,C,5,3\nO2,B,0,1\n")

    def test_crlf_accepted_lf_emitted(self):
        out = write_orders(read_orders(ORDERS.replace("\n", "\r\n")))
        self.assertNotIn("\r", out)
        self.assertEqual(read_orders(out), read_orders(ORDERS))

    def test_header_only_is_no_orders(self):
        self.assertEqual(read_orders("order_id,sku,price,quantity\n"), {})
        self.assertEqual(write_orders({}), "order_id,sku,price,quantity\n")

    def test_bad_input_fails(self):
        h = "order_id,sku,price,quantity\n"
        bad = [
            "", "order_id,sku,price\n", "Order_id,sku,price,quantity\n", " " + h,
            h + "\n", h + "O1,A,1,1\n\n", h + "O1,A,1,1\n\nO2,A,1,1\n",
            h + "O1,A,1\n", h + "O1,A,1,1,9\n", h + 'O1,"A,1,1\n', h + 'O1,A"x,1,1\n',
            h + "O1,A,01,1\n", h + "O1,A,+1,1\n", h + "O1,A,-1,1\n", h + "O1,A,1.0,1\n",
            h + "O1,A,1,0\n", h + "O1,A, 1,1\n", h + "O1,A,1,1 \n", h + "O1,A,١,1\n",
            h + "O1,,1,1\n", h + ",A,1,1\n", h + "O-1,A,1,1\n", h + "O1,A,1,1\rO2,A,1,1\n",
            h + "O1,é,1,1\n", h + "O1,A,00,1\n",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_orders(text)
        with self.assertRaises(ValueError):
            read_orders(None)
        with self.assertRaises(ValueError):
            read_orders(b"order_id,sku,price,quantity\n")

    def test_write_validates(self):
        for orders in [{"O1": []}, {"": [("A", 1, 1)]}, {"O1": [("A", -1, 1)]},
                       {"O1": [("A", 1, 0)]}, {"O1": [("A", True, 1)]}, {"O1": [("A", 1)]},
                       {"O1": [("A B", 1, 1)]}]:
            with self.subTest(orders=orders), self.assertRaises(ValueError):
                write_orders(orders)

    def test_write_accepts_one_shot_lines(self):
        self.assertEqual(write_orders({"O": iter([("A", 1, 1)])}), "order_id,sku,price,quantity\nO,A,1,1\n")


class EventsCodecTests(unittest.TestCase):
    def test_read_and_roundtrip(self):
        e = read_events(EVENTS)
        self.assertEqual(e, [("e1", "grant", "c1", "c1", 50), ("e2", "pay", "c1", "O1", 20),
                             ("e3", "void", "c1", "e2", 5)])
        self.assertEqual(write_events(e), EVENTS)
        self.assertEqual(read_events(EVENTS.replace("\n", "\r\n")), e)

    def test_no_trailing_newline_ok_and_header_only(self):
        self.assertEqual(len(read_events(EVENTS.rstrip("\n"))), 3)
        self.assertEqual(read_events("event_id,kind,customer_id,target,amount\n"), [])
        self.assertEqual(write_events([]), "event_id,kind,customer_id,target,amount\n")

    def test_bad_input_fails(self):
        h = "event_id,kind,customer_id,target,amount\n"
        bad = [
            "", "event_id,kind,customer_id,target\n", h + "\n", h + "e,grant,c,c,1\n\n",
            h + "e,bonus,c,c,1\n", h + "e,GRANT,c,c,1\n", h + "e,grant,c,c,0\n",
            h + "e,grant,c,c,007\n", h + "e,grant,c,c,-1\n", h + "e,grant,c,c,x\n",
            h + "e,grant,c,c\n", h + "e,grant,c,c,1,2\n", h + 'e,"grant,c,c,1\n',
            h + ",grant,c,c,1\n", h + "e,grant,,c,1\n", h + "e,grant,c,,1\n",
            h + "e,grant,c d,c,1\n",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_events(text)

    def test_write_validates(self):
        for events in [[("e", "bonus", "c", "c", 1)], [("e", "grant", "c", "c", 0)],
                       [("e", "grant", "c", "c", True)], [("e", "grant", "c", "c", "1")],
                       [("e", "grant", "c", "c")], [("", "grant", "c", "c", 1)],
                       [("e", "grant", "c", "c", -5)]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                write_events(events)

    def test_write_accepts_one_shot(self):
        self.assertEqual(write_events(iter([("e", "grant", "c", "c", 1)])).count("\n"), 2)


if __name__ == "__main__":
    unittest.main()
