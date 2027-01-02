import unittest

from shop.invoice_csv import read_events, read_lines, write_events, write_lines

LINES = [("A1", 0, 1), ("B", 12345, 10)]
EVENTS = [("R1", "RETURN", "A1", 1), ("V1", "VOID", "R1", 1), ("R1", "RETURN", "A1", 1)]


class CsvTests(unittest.TestCase):
    def test_round_trips(self):
        for nl in ("\n", "\r\n"):
            text = write_lines(LINES, nl)
            self.assertEqual(text, nl.join(["sku,unit_cents,qty", "A1,0,1", "B,12345,10", ""]))
            self.assertEqual(read_lines(text), LINES)
            self.assertEqual(write_lines(read_lines(text), nl), text)
            text = write_events(EVENTS, nl)
            self.assertEqual(read_events(text), EVENTS)
            self.assertEqual(write_events(read_events(text), nl), text)

    def test_empty_events_and_missing_final_newline(self):
        self.assertEqual(read_events("event_id,kind,sku,qty\n"), [])
        self.assertEqual(write_events([]), "event_id,kind,sku,qty\n")
        self.assertEqual(read_lines("sku,unit_cents,qty\nA,1,1"), [("A", 1, 1)])

    def test_malformed_lines(self):
        h = "sku,unit_cents,qty\n"
        bad = [
            "", "\n", h, "sku,qty,unit_cents\nA,1,1\n", "SKU,unit_cents,qty\nA,1,1\n",
            "\ufeff" + h + "A,1,1\n", h + "A,1\n", h + "A,1,1,1\n", h + "A,01,1\n",
            h + "A,1,0\n", h + "A,+1,1\n", h + "A,1.0,1\n", h + "A,-1,1\n", h + "A,,1\n",
            h + "A,１,1\n", h + "a,1,1\n", h + "A,1,1\n\n", h + "\nA,1,1\n", h + "A,1,1\n\nB,1,1\n",
            h + "A,1,1\nA,2,2\n", h + '"A",1,1\n', h + "A,1,1\r\nB,1,1\n", h + "A,1,1\rB,1,1\n",
            h + "A, 1,1\n", h + "A,1,1 \n", None, b"sku,unit_cents,qty\n",
        ]
        for text in bad:
            with self.assertRaises(ValueError, msg=text):
                read_lines(text)

    def test_malformed_events(self):
        h = "event_id,kind,sku,qty\n"
        bad = [
            "", h + "R1,RETURN,A\n", h + "R1,RETURN,A,1,1\n", h + "R1,return,A,1\n",
            h + "R1,RETURN,A,0\n", h + "R1,RETURN,A,01\n", h + "r1,RETURN,A,1\n",
            h + "R1,RETURN,A,1\n\n", h + "R1,RETURN,A,1\r\nR2,RETURN,A,1\n", h + "R1,RETURN,A,x\n",
            "id,kind,sku,qty\nR1,RETURN,A,1\n",
        ]
        for text in bad:
            with self.assertRaises(ValueError, msg=text):
                read_events(text)

    def test_write_validates(self):
        for lines in ([], [("a", 1, 1)], [("A", True, 1)], [("A", 1, 1), ("A", 1, 1)]):
            with self.assertRaises(ValueError):
                write_lines(lines)
        with self.assertRaises(ValueError):
            write_events([("R1", "BAD", "A", 1)])
        with self.assertRaises(ValueError):
            write_lines(LINES, "\r")

    def test_inputs_not_mutated(self):
        lines = [["A", 1, 1]]
        write_lines(lines)
        self.assertEqual(lines, [["A", 1, 1]])


if __name__ == "__main__":
    unittest.main()
