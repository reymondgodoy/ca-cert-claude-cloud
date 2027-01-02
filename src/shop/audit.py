"""Audit report over CSV inputs, and an independent verifier for it."""

import json

from shop.invoice import build_invoice
from shop.invoice_csv import read_events, read_lines
from shop.refund_ledger import replay


def _report(lines_csv, events_csv, tax_rate, discount) -> dict:
    invoice = build_invoice(read_lines(lines_csv), tax_rate, discount)
    result = replay(invoice, read_events(events_csv))
    return {
        "invoice": invoice,
        "ledger": [[event_id, credit] for event_id, credit in result["ledger"]],
        "totals": {
            "invoice": invoice["total"],
            "refunded": result["refunded"],
            "remaining": result["remaining"],
        },
    }


def _dump(report) -> str:
    return json.dumps(report, sort_keys=True, separators=(",", ":"))


def audit(lines_csv, events_csv, tax_rate, discount) -> str:
    """Canonical JSON (sorted keys, no whitespace) with invoice, ledger and totals."""
    return _dump(_report(lines_csv, events_csv, tax_rate, discount))


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate JSON key")
    return dict(pairs)


def _no_constant(name):
    raise ValueError(f"bad JSON constant {name}")


def verify(report, lines_csv, events_csv, tax_rate, discount) -> bool:
    """True only if `report` is exactly what `audit` produces for these inputs."""
    try:
        if not isinstance(report, str):
            return False
        parsed = json.loads(report, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
        expected = audit(lines_csv, events_csv, tax_rate, discount)
        # Re-serialising makes bool-vs-int and float-vs-int differences visible.
        if _dump(parsed) != expected or report != expected:
            return False
        # Independent arithmetic checks on the parsed report.
        units = parsed["invoice"]["units"]
        paid = sum(u["net"] + u["tax"] for u in units) + parsed["invoice"]["shipping"]
        totals = parsed["totals"]
        credits = sum(c for _, c in parsed["ledger"])
        return (
            paid == parsed["invoice"]["total"] == totals["invoice"]
            and credits == totals["refunded"]
            and totals["refunded"] + totals["remaining"] == totals["invoice"]
        )
    except Exception:
        return False
