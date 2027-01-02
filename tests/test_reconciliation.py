import json
import unittest

from shop.dispatch import dispatch
from shop.reconciliation import audit, verify
from shop.stock import replay
from shop.stock_csv import read_events, read_opening

OPEN = "sku,unit_cents,initial_qty\nS,100,5\nT,2500,0\n"
EVENTS = (
    "id,kind,reservation,sku,qty\n"
    "e1,RECEIVE,,T,4\ne2,HOLD,A,S,5\ne3,HOLD,B,T,2\ne4,FILL,B,T,1\n"
    "e5,FILL,A,S,3\ne4,FILL,B,T,1\ne6,RELEASE,A,S,1\ne7,FILL,B,T,1\n"
)


class AuditTests(unittest.TestCase):
    def test_audit_matches_library_and_is_sorted_canonical_json(self):
        report = audit(OPEN, EVENTS, 10)
        data = json.loads(report)
        opening, events = read_opening(OPEN), read_events(EVENTS)
        self.assertEqual(data["ledger"], json.loads(json.dumps(replay(opening, events))))
        self.assertEqual(data["dispatch"], dispatch(opening, events, 10))
        self.assertEqual(data["rate"], 10)
        self.assertEqual(report, json.dumps(data, sort_keys=True, separators=(",", ":")))
        self.assertEqual(report, audit(OPEN, EVENTS, 10))

    def test_crlf_inputs_give_same_report(self):
        self.assertEqual(audit(OPEN.replace("\n", "\r\n"), EVENTS.replace("\n", "\r\n"), 10), audit(OPEN, EVENTS, 10))

    def test_audit_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            audit(OPEN, EVENTS + "e9,FILL,B,T,1\n", 10)
        with self.assertRaises(ValueError):
            audit(OPEN, EVENTS, 101)
        with self.assertRaises(ValueError):
            audit("junk", EVENTS, 10)
        with self.assertRaises(ValueError):
            audit(OPEN, "junk", 10)


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.report = audit(OPEN, EVENTS, 10)

    def test_valid_round_trip(self):
        self.assertIs(verify(self.report, OPEN, EVENTS, 10), True)
        self.assertIs(verify(self.report, OPEN.replace("\n", "\r\n"), EVENTS, 10), True)
        pretty = json.dumps(json.loads(self.report), indent=2, sort_keys=True)
        self.assertIs(verify(pretty, OPEN, EVENTS, 10), True)

    def test_wrong_inputs_or_rate(self):
        self.assertIs(verify(self.report, OPEN, EVENTS, 11), False)
        self.assertIs(verify(self.report, OPEN.replace("S,100,5", "S,101,5"), EVENTS, 10), False)
        self.assertIs(verify(self.report, OPEN, EVENTS.replace("e7,FILL,B,T,1\n", ""), 10), False)
        self.assertIs(verify(self.report, "junk", EVENTS, 10), False)
        self.assertIs(verify(self.report, OPEN, EVENTS, 101), False)
        self.assertIs(verify(self.report, OPEN, EVENTS, True), False)

    def test_tampered_values(self):
        data = json.loads(self.report)
        data["dispatch"][0]["total"] += 1
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)
        data = json.loads(self.report)
        data["ledger"]["on_hand"]["S"] += 1
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)
        data = json.loads(self.report)
        data["dispatch"].reverse()
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)

    def test_missing_and_extra_fields(self):
        for mutate in (
            lambda d: d.pop("rate"),
            lambda d: d.pop("ledger"),
            lambda d: d["ledger"].pop("fills"),
            lambda d: d["dispatch"][0].pop("tax"),
            lambda d: d.update(extra=1),
            lambda d: d["ledger"].update(extra=[]),
            lambda d: d["dispatch"][0].update(extra=0),
            lambda d: d["dispatch"].append({}),
        ):
            data = json.loads(self.report)
            mutate(data)
            with self.subTest(mutated=data):
                self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)

    def test_wrong_types(self):
        data = json.loads(self.report)
        data["rate"] = True if data["rate"] == 1 else float(data["rate"])
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)
        data = json.loads(self.report)
        data["dispatch"][0]["total"] = str(data["dispatch"][0]["total"])
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)
        data = json.loads(self.report)
        data["dispatch"][0]["shipping"] = float(data["dispatch"][0]["shipping"])
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)
        data = json.loads(self.report)
        data["ledger"]["open_holds"] = {}
        self.assertIs(verify(json.dumps(data), OPEN, EVENTS, 10), False)

    def test_malformed_json_and_non_strings(self):
        for bad in ["", "{", self.report[:-1], self.report + "x", "null", "[]", "NaN", "{\"rate\":NaN}", None, 5, b"{}", {}]:
            with self.subTest(bad=bad):
                self.assertIs(verify(bad, OPEN, EVENTS, 10), False)

    def test_duplicate_keys(self):
        dup = self.report[:-1] + ',"rate":10}'
        self.assertIs(verify(dup, OPEN, EVENTS, 10), False)
        dup = self.report.replace('"rate":10', '"rate":10,"rate":10')
        self.assertIs(verify(dup, OPEN, EVENTS, 10), False)
        nested = self.report.replace('"on_hand":{', '"on_hand":{"S":0,', 1)
        self.assertIs(verify(nested, OPEN, EVENTS, 10), False)

    def test_inputs_unmodified(self):
        o, e, r = OPEN, EVENTS, self.report
        verify(r, o, e, 10)
        audit(o, e, 10)
        self.assertEqual((o, e, r), (OPEN, EVENTS, self.report))


if __name__ == "__main__":
    unittest.main()
