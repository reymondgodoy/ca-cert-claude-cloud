import json
import unittest

from shop.audit import audit, verify
from shop.invoice import build_invoice
from shop.invoice_csv import read_lines
from shop.refund_ledger import replay

LINES = "sku,unit_cents,qty\r\nA,333,3\r\nB,556,10\r\n"
EVENTS = "event_id,kind,sku,qty\nR1,RETURN,A,2\nV1,VOID,R1,2\nR2,RETURN,B,10\nR2,RETURN,B,10\n"
ARGS = (LINES, EVENTS, 8, 50)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.report = audit(*ARGS)
        self.data = json.loads(self.report)

    def test_report_content_and_stability(self):
        self.assertEqual(self.report, audit(*ARGS))
        self.assertEqual(list(self.data), ["invoice", "ledger", "totals"])
        inv = build_invoice(read_lines(LINES), 8, 50)
        self.assertEqual(self.data["invoice"], inv)
        result = replay(inv, [("R1", "RETURN", "A", 2), ("V1", "VOID", "R1", 2), ("R2", "RETURN", "B", 10)])
        self.assertEqual(self.data["ledger"], [list(x) for x in result["ledger"]])
        t = self.data["totals"]
        self.assertEqual(t["refunded"] + t["remaining"], t["invoice"])
        self.assertEqual(t["invoice"], inv["total"])

    def test_verify_accepts_genuine_and_reformatted(self):
        self.assertTrue(verify(self.report, *ARGS))
        self.assertFalse(verify(json.dumps(self.data, indent=2), *ARGS))  # not the canonical text

    def test_verify_rejects_changed_inputs(self):
        self.assertFalse(verify(self.report, LINES, EVENTS, 9, 50))
        self.assertFalse(verify(self.report, LINES, EVENTS, 8, 51))
        self.assertFalse(verify(self.report, LINES.replace("333", "334"), EVENTS, 8, 50))
        self.assertFalse(verify(self.report, LINES, EVENTS.replace("R2,RETURN,B,10\nR2", "R2,RETURN,B,9\nR2"), 8, 50))
        self.assertFalse(verify(self.report, LINES, "bad", 8, 50))

    def test_tampered_reports(self):
        def dump(d):
            return json.dumps(d, sort_keys=True, separators=(",", ":"))

        def tampered(edit):
            d = json.loads(self.report)
            edit(d)
            return dump(d)

        cases = {
            "total": lambda d: d["totals"].__setitem__("refunded", d["totals"]["refunded"] + 1),
            "ledger credit": lambda d: d["ledger"][0].__setitem__(1, d["ledger"][0][1] + 1),
            "ledger dropped": lambda d: d["ledger"].pop(),
            "unit net": lambda d: d["invoice"]["units"][0].__setitem__("net", 0),
            "shipping": lambda d: d["invoice"].__setitem__("shipping", 1),
            "extra key": lambda d: d.__setitem__("extra", 1),
            "missing key": lambda d: d.pop("totals"),
            "bool money": lambda d: d["totals"].__setitem__("remaining", True),
            "float money": lambda d: d["invoice"].__setitem__("total", float(d["invoice"]["total"])),
            "string money": lambda d: d["invoice"].__setitem__("total", str(d["invoice"]["total"])),
            "reordered ledger": lambda d: d["ledger"].reverse(),
        }
        for name, edit in cases.items():
            self.assertFalse(verify(tampered(edit), *ARGS), name)
        # a bool in place of 1 where the genuine value is 1
        one = audit("sku,unit_cents,qty\nA,1,1\n", "event_id,kind,sku,qty\n", 0, 0)
        self.assertTrue(verify(one, "sku,unit_cents,qty\nA,1,1\n", "event_id,kind,sku,qty\n", 0, 0))
        self.assertFalse(verify(one.replace('"net":1', '"net":true'), "sku,unit_cents,qty\nA,1,1\n", "event_id,kind,sku,qty\n", 0, 0))

    def test_malformed_reports(self):
        dup = self.report.replace('"totals":', '"totals":{},"totals":', 1)
        bad = [
            dup, "", "{", "null", "[]", "1", "NaN", '{"invoice":NaN}', self.report + " ", self.report[:-1],
            None, 5, b"{}", {}, self.data, self.report + self.report,
        ]
        for report in bad:
            self.assertFalse(verify(report, *ARGS), report)

    def test_invalid_inputs_raise_in_audit(self):
        with self.assertRaises(ValueError):
            audit("sku,unit_cents,qty\n", EVENTS, 8, 0)
        with self.assertRaises(ValueError):
            audit(LINES, EVENTS, 8, 10 ** 9)
        with self.assertRaises(ValueError):
            audit(LINES, "event_id,kind,sku,qty\nR1,RETURN,A,4\n", 8, 0)

    def test_inputs_are_strings_and_unchanged(self):
        lines, events = LINES, EVENTS
        audit(lines, events, 8, 50)
        self.assertEqual((lines, events), (LINES, EVENTS))


if __name__ == "__main__":
    unittest.main()
