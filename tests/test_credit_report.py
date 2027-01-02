import json
import unittest

from shop.credit_report import build, verify

ORDERS = "order_id,sku,price,quantity\nO1,A,1000,1\nO1,A,1000,1\nO2,B,300,2\n"
EVENTS = (
    "event_id,kind,customer_id,target,amount\n"
    "e1,grant,c1,c1,3000\n"
    "e2,grant,c2,c2,500\n"
    "e3,pay,c1,O1,2000\n"
    "e4,pay,c2,O2,400\n"
    "e3,pay,c1,O1,2000\n"
    "e5,void,c1,e3,500\n"
)


class ReportTests(unittest.TestCase):
    def test_end_to_end_is_canonical_json(self):
        report = build(ORDERS, EVENTS)
        self.assertEqual(report, json.dumps(json.loads(report), sort_keys=True, separators=(",", ":")))

    def test_values(self):
        events = EVENTS
        data = json.loads(build(ORDERS, events))
        self.assertEqual(data["applied"], ["e1", "e2", "e3", "e4", "e5"])
        self.assertEqual(data["balances"], {"c1": 1500, "c2": 100})
        self.assertEqual(data["outstanding"], {"O1": 2499 - 2000 + 500, "O2": 1099 - 400})
        self.assertEqual(data["refundable"], {"e3": 1500, "e4": 400})
        self.assertEqual(data["totals"], {"granted": 3500, "paid_net": 1900,
                                          "credit_remaining": 1600, "amount_due": 999 + 699})
        self.assertEqual(data["totals"]["granted"],
                         data["totals"]["paid_net"] + data["totals"]["credit_remaining"])

    def test_replay_counted_once_and_deterministic(self):
        a = build(ORDERS, EVENTS)
        self.assertEqual(a, build(ORDERS, EVENTS))
        self.assertNotIn(" ", a)
        self.assertNotIn("\n", a)

    def test_verify(self):
        events = EVENTS
        report = build(ORDERS, events)
        self.assertIs(verify(ORDERS, events, report), True)
        self.assertIs(verify(ORDERS.replace("\n", "\r\n"), events, report), True)

    def test_verify_detects_tampering(self):
        events = EVENTS
        report = build(ORDERS, events)
        data = json.loads(report)
        data["totals"]["amount_due"] += 1
        variants = [
            json.dumps(data, sort_keys=True, separators=(",", ":")),
            report + "\n", report + " ", " " + report, report.replace(":", ": ", 1),
            json.dumps(json.loads(report), indent=1), json.dumps(json.loads(report)),
            json.dumps(json.loads(report), sort_keys=True), report[:-1], "", "null", "{}",
            report.replace("1500", "1501", 1), report.encode(), None, 5,
        ]
        for v in variants:
            with self.subTest(v=v):
                self.assertIs(verify(ORDERS, events, v), False)
        self.assertIs(verify(ORDERS, events.replace("2000", "2001"), report), False)

    def test_verify_false_on_malformed_input(self):
        report = build(ORDERS, EVENTS)
        self.assertIs(verify("bad", EVENTS, report), False)
        self.assertIs(verify(ORDERS, "bad", report), False)
        self.assertIs(verify(None, None, report), False)
        self.assertIs(verify(ORDERS, EVENTS + "e9,pay,c1,O1,999999\n", report), False)

    def test_build_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            build("nope", EVENTS)
        with self.assertRaises(ValueError):
            build(ORDERS, EVENTS.replace("O2", "O9"))

    def test_empty_inputs(self):
        report = build("order_id,sku,price,quantity\n", "event_id,kind,customer_id,target,amount\n")
        self.assertEqual(json.loads(report)["totals"],
                         {"amount_due": 0, "credit_remaining": 0, "granted": 0, "paid_net": 0})


if __name__ == "__main__":
    unittest.main()
