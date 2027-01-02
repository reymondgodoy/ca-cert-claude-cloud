import unittest

from shop.stock_csv import read_events, read_opening, write_events, write_opening

OPEN_CSV = "sku,unit_cents,initial_qty\nB2,250,3\nA1,0,0\n"
EV_CSV = "id,kind,reservation,sku,qty\ne1,RECEIVE,,A1,5\ne2,HOLD,R1,B2,2\ne1,RECEIVE,,A1,5\n"


class OpeningCsvTests(unittest.TestCase):
    def test_round_trip_preserves_order(self):
        opening = read_opening(OPEN_CSV)
        self.assertEqual(list(opening.items()), [("B2", (250, 3)), ("A1", (0, 0))])
        self.assertEqual(write_opening(opening), OPEN_CSV)

    def test_crlf_and_optional_final_newline(self):
        crlf = OPEN_CSV.replace("\n", "\r\n")
        self.assertEqual(read_opening(crlf), read_opening(OPEN_CSV))
        self.assertEqual(read_opening(OPEN_CSV.rstrip("\n")), read_opening(OPEN_CSV))

    def test_rejections(self):
        h = "sku,unit_cents,initial_qty\n"
        for text in [
            "", "\n", "sku,unit_cents\n", "sku,initial_qty,unit_cents\n", "SKU,unit_cents,initial_qty\n",
            "\ufeff" + h, h + "A,1\n", h + "A,1,2,3\n", h + "A,1,2\n\n", h + "\nA,1,2\n",
            h + "A,1,2\n\n\n", h + "A,1,2\nA,3,4\n", h + "A,01,2\n", h + "A,1,-2\n", h + "A,+1,2\n",
            h + "A,1.0,2\n", h + "A, 1,2\n", h + "A,1,\n", h + ",1,2\n", h + "A-1,1,2\n",
            h + '"A",1,2\n', h + "A,1,2\rB,1,2\n", h + "A,\u0661,2\n", h + "\u00e9,1,2\n", None, b"x",
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    read_opening(text)

    def test_write_validates(self):
        for opening in [{"": (1, 1)}, {"A": (-1, 1)}, {"A": (True, 1)}, {"A": (1,)}, {"A b": (1, 1)}, [], {"A": ("1", 1)}]:
            with self.subTest(opening=opening):
                with self.assertRaises(ValueError):
                    write_opening(opening)

    def test_write_empty_opening(self):
        self.assertEqual(write_opening({}), "sku,unit_cents,initial_qty\n")
        self.assertEqual(read_opening("sku,unit_cents,initial_qty\n"), {})


class EventsCsvTests(unittest.TestCase):
    def test_round_trip_preserves_order_and_duplicates(self):
        events = read_events(EV_CSV)
        self.assertEqual(events, [("e1", "RECEIVE", "", "A1", 5), ("e2", "HOLD", "R1", "B2", 2), ("e1", "RECEIVE", "", "A1", 5)])
        self.assertEqual(write_events(events), EV_CSV)
        self.assertEqual(read_events(EV_CSV.replace("\n", "\r\n")), events)

    def test_rejections(self):
        h = "id,kind,reservation,sku,qty\n"
        for text in [
            "", "id,kind,reservation,sku\n", "id,kind,sku,reservation,qty\n", h + "e1,HOLD,R1,A\n",
            h + "e1,HOLD,R1,A,1,2\n", h + "e1,HOLD,R1,A,1\n\n", h + "e1,HOLD,R1,A,0\n", h + "e1,HOLD,R1,A,01\n",
            h + "e1,HOLD,R1,A,-1\n", h + "e1,HOLD,R1,A,1.5\n", h + "e1,hold,R1,A,1\n", h + "e1,BORROW,R1,A,1\n",
            h + "e1,HOLD,,A,1\n", h + "e1,RECEIVE,R1,A,1\n", h + ",HOLD,R1,A,1\n", h + "e1,HOLD,R1,,1\n",
            h + 'e1,HOLD,"R1",A,1\n', h + "e1,HOLD,R1,A,1\r", h + "e 1,HOLD,R1,A,1\n", None,
        ]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    read_events(text)

    def test_write_validates(self):
        for events in [[("e1", "HOLD", "", "A", 1)], [("e1", "HOLD", "R", "A", True)], [("e1", "HOLD", "R", "A")],
                       [("e1", "RECEIVE", "R", "A", 1)], [("e1", "HOLD", "R", "A", 0)], [("e 1", "HOLD", "R", "A", 1)], 5]:
            with self.subTest(events=events):
                with self.assertRaises(ValueError):
                    write_events(events)

    def test_inputs_unmodified(self):
        events = [("e1", "RECEIVE", "", "A", 1)]
        opening = {"A": (1, 1)}
        write_events(events)
        write_opening(opening)
        self.assertEqual(events, [("e1", "RECEIVE", "", "A", 1)])
        self.assertEqual(opening, {"A": (1, 1)})


if __name__ == "__main__":
    unittest.main()
