"""Shared deterministic sandbox engine. No AI or external services."""
import csv
import re
from datetime import date
import tempfile
from pathlib import Path
from simulator import generate

JOURNAL_CONTROL_CONTRACT = "revenueguard-usd-same-period-v1"

def read(root, name, required=()):
    with (root / (name + ".csv")).open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(required).issubset(fields):
            raise ValueError(name + ": invalid_headers")
        rows = list(reader)
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            raise ValueError(name + ": malformed_csv_row")
        return rows


def validated_rows(root, name, fields, keys, integer_fields=(), positive_fields=(), period=False, period_fields=()):
    """Fail closed before indexing: a duplicate must never silently overwrite a fact."""
    rows = read(root, name, fields)
    seen = [set() for _ in keys]
    for number, row in enumerate(rows, 2):
        def reject(reason):
            # Identify the source position, not private identifiers or payload values.
            raise ValueError(name + ": row " + str(number) + ": " + reason)
        for field in fields:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                reject("missing_" + field)
        # Keys and references must already be canonical; don't repair identity silently.
        for field in set(field for key in keys for field in key) | ({"product_id", "contract_id", "item_id", "customer_id", "invoice_item_id"} & set(fields)):
            if row[field] != row[field].strip():
                reject("noncanonical_" + field)
        for key, values in zip(keys, seen):
            identity = tuple(row[field] for field in key)
            if identity in values:
                reject("duplicate_key_" + "_".join(key))
            values.add(identity)
        for field in integer_fields:
            if not re.fullmatch(r"[0-9]+", row[field]):
                reject("invalid_" + field)
            if field in positive_fields and int(row[field]) == 0:
                reject("nonpositive_" + field)
        for field in (("period",) if period else ()) + tuple(period_fields):
            value = row[field]
            try:
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
                    raise ValueError()
                date.fromisoformat(value + "-01")
            except ValueError:
                reject("invalid_" + field)
    return rows


def reconciliation_inputs(root):
    """Validate billing inputs plus customer/contract references and monthly validity."""
    customers = validated_rows(root, "customers", ("customer_id", "segment"), (("customer_id",),))
    contracts = validated_rows(root, "contracts", ("contract_id", "customer_id", "start_period", "end_period"),
                               (("contract_id",),), period_fields=("start_period", "end_period"))
    customers = {row["customer_id"] for row in customers}
    contracts = {row["contract_id"]: row for row in contracts}
    if any(row["customer_id"] not in customers for row in contracts.values()):
        raise ValueError("contracts: unknown_customer")
    if any(row["start_period"] > row["end_period"] for row in contracts.values()):
        raise ValueError("contracts: invalid_period_range")
    products = validated_rows(root, "products", ("product_id", "name", "billing_model", "unit_price_cents"),
                              (("product_id",),), ("unit_price_cents",), ("unit_price_cents",))
    items = validated_rows(root, "contract_items", ("item_id", "contract_id", "product_id", "unit_price_cents", "quantity"),
                           (("item_id",),), ("unit_price_cents", "quantity"), ("unit_price_cents", "quantity"))
    usage = validated_rows(root, "service_usage", ("item_id", "period", "delivered_quantity"),
                           (("item_id", "period"),), ("delivered_quantity",), period=True)
    invoices = validated_rows(root, "invoice_items", ("invoice_item_id", "item_id", "period", "billed_cents"),
                              (("invoice_item_id",), ("item_id", "period")), ("billed_cents",), period=True)
    products = {row["product_id"]: row for row in products}
    items = {row["item_id"]: row for row in items}
    for row in products.values():
        if row["billing_model"] not in ("recurring", "metered"):
            raise ValueError("products: invalid_billing_model")
    if any(row["contract_id"] not in contracts for row in items.values()):
        raise ValueError("contract_items: unknown_contract")
    if any(row["product_id"] not in products for row in items.values()):
        raise ValueError("contract_items: unknown_product")
    if any(row["item_id"] not in items for row in usage):
        raise ValueError("service_usage: unknown_item")
    if any(row["item_id"] not in items for row in invoices):
        raise ValueError("invoice_items: unknown_item")
    for row in usage:
        contract = contracts[items[row["item_id"]]["contract_id"]]
        if not contract["start_period"] <= row["period"] <= contract["end_period"]:
            raise ValueError("service_usage: outside_contract_period")
    delivered = {(row["item_id"], row["period"]) for row in usage}
    if any((row["item_id"], row["period"]) not in delivered for row in invoices):
        raise ValueError("invoice_items: missing_usage_evidence")
    return items, products, usage, {(row["item_id"], row["period"]): row for row in invoices}


def reconcile(root):
    return _billing_result(reconciliation_inputs(root))


def _billing_result(inputs):
    items, products, usage, billed = inputs
    rows, monthly = [], {}
    total_expected, total_actual, under, over = 0, 0, 0, 0
    for u in usage:
        key = (u["item_id"], u["period"])
        item = items[key[0]]
        product = products[item["product_id"]]
        quantity = int(u["delivered_quantity"]) if product["billing_model"] == "metered" else int(item["quantity"])
        expected = quantity * int(item["unit_price_cents"])
        invoice = billed.get(key)
        actual = int(invoice["billed_cents"]) if invoice else 0
        gap = expected - actual
        total_expected += expected
        total_actual += actual
        under += max(0, gap)
        over += max(0, -gap)
        month = monthly.setdefault(key[1], {"period": key[1], "expected": 0, "actual": 0})
        month["expected"] += expected
        month["actual"] += actual
        if gap:
            rows.append({"contract": item["contract_id"], "item": key[0], "period": key[1], "product": product["name"], "quantity": quantity, "unit_price": int(item["unit_price_cents"]), "invoice": invoice["invoice_item_id"] if invoice else None, "expected": expected, "actual": actual, "gap": gap, "defect": "MISSING_BILLING" if not invoice else ("UNDERBILLING" if gap > 0 else "OVERBILLING")})
    rows.sort(key=lambda r: abs(r["gap"]), reverse=True)
    # Count validated usage keys, including zero-consumption metered events without an invoice.
    # This is observed processing coverage, not proof that every expected event arrived.
    return {"expected": total_expected, "actual": total_actual, "under": under, "over": over, "events": len(usage), "rows": rows, "monthly": list(monthly.values())}


def _journal_inputs(root, billed):
    journals = validated_rows(root, "journal_entries",
                              ("journal_id", "invoice_item_id", "period", "recognized_cents"),
                              (("journal_id",),), ("recognized_cents",), period=True)
    known = {row["invoice_item_id"] for row in billed.values()}
    if any(row["invoice_item_id"] not in known for row in journals):
        raise ValueError("journal_entries: unknown_invoice")
    return journals


def _journal_result(billed, journals):
    """Invoice agreement under the demo's same-period policy, not revenue recognition."""
    invoices = {row["invoice_item_id"]: row for row in billed.values()}
    postings = {key: [] for key in invoices}
    monthly, rows = {}, []
    def month(period):
        return monthly.setdefault(period, {"period": period, "billed": 0, "posted": 0})
    for row in journals:
        entry = {"journal_id": row["journal_id"], "period": row["period"],
                 "recognized_cents": int(row["recognized_cents"])}
        postings[row["invoice_item_id"]].append(entry)
        month(row["period"])["posted"] += entry["recognized_cents"]
    unposted, excess, off_period, off_period_entries = 0, 0, 0, 0
    for key, invoice in sorted(invoices.items()):
        entries = sorted(postings[key], key=lambda row: (row["period"], row["journal_id"]))
        billed_cents = int(invoice["billed_cents"])
        posted_cents = sum(row["recognized_cents"] for row in entries)
        gap = billed_cents - posted_cents
        shifted = [row for row in entries if row["period"] != invoice["period"]]
        shifted_cents = sum(row["recognized_cents"] for row in shifted)
        month(invoice["period"])["billed"] += billed_cents
        unposted += max(gap, 0)
        excess += max(-gap, 0)
        off_period += shifted_cents
        off_period_entries += len(shifted)
        issues = []
        if not entries:
            issues.append("MISSING_POSTING")
        elif gap:
            issues.append("UNDERPOSTING" if gap > 0 else "OVERPOSTING")
        if shifted:
            issues.append("POSTING_PERIOD_MISMATCH")
        if issues:
            rows.append({"invoice": key, "item": invoice["item_id"], "period": invoice["period"],
                         "billed": billed_cents, "posted": posted_cents, "gap": gap,
                         "off_period": shifted_cents, "issues": issues, "journals": entries})
    months = [{**monthly[key], "gap": monthly[key]["billed"] - monthly[key]["posted"]}
              for key in sorted(monthly)]
    billed_total = sum(row["billed"] for row in months)
    posted_total = sum(row["posted"] for row in months)
    if billed_total - posted_total != unposted - excess:
        raise ValueError("journal_entries: reconciliation_invariant")
    return {"control_contract": JOURNAL_CONTROL_CONTRACT, "amount_unit": "USD cent",
            "status": "NO_INVOICES" if not invoices else ("EXCEPTIONS" if rows else "RECONCILED"),
            "invoice_count": len(invoices), "journal_count": len(journals),
            "matched_invoices": len(invoices) - len(rows), "exception_invoices": len(rows),
            "billed": billed_total, "posted": posted_total, "unposted": unposted,
            "excess_posted": excess, "off_period": off_period,
            "off_period_entries": off_period_entries, "rows": rows, "monthly": months}


def reconcile_journal(root):
    """Validate all seven sources; compare invoices and split journal postings."""
    billed = reconciliation_inputs(root)[3]
    return _journal_result(billed, _journal_inputs(root, billed))


def reconcile_all(root):
    """Shared validated billing evidence for both independent controls; no labels."""
    inputs = reconciliation_inputs(root)
    journals = _journal_inputs(root, inputs[3])
    return {**_billing_result(inputs), "journal": _journal_result(inputs[3], journals)}


def _inject_journal_demo(root):
    """Only mutate generated temporary demo data, never detector inputs on behalf of a user."""
    journals = read(root, "journal_entries")
    demo_count = min(4, len(journals))
    for index, row in enumerate(journals[:demo_count]):
        cents = int(row["recognized_cents"])
        if index == 1:
            row["recognized_cents"] = str(cents - 1)
        elif index == 2:
            row["recognized_cents"] = str(cents + 1)
        elif index == 3:
            year, month = map(int, row["period"].split("-"))
            row["period"] = f"{year + (month == 12):04d}-{month % 12 + 1:02d}"
    if demo_count:
        journals.pop(0)
    with (root / "journal_entries.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=("journal_id", "invoice_item_id", "period", "recognized_cents"))
        writer.writeheader()
        writer.writerows(journals)
    return demo_count, len(journals)

def evaluate(root, rows):
    # Isolated from detection; compare only after controls finish.
    truth = {(r["item_id"], r["period"], r["defect"]): int(r["exposure_cents"]) for r in read(root, "evaluation/ground_truth")}
    predictions = {(r["item"], r["period"], r["defect"]): r["gap"] for r in rows}
    matched = truth.keys() & predictions.keys()
    tp, fp, fn = len(matched), len(predictions)-len(matched), len(truth)-len(matched)
    return {"tp": tp, "fp": fp, "fn": fn, "precision": tp/(tp+fp) if tp+fp else None, "recall": tp/(tp+fn) if tp+fn else None, "amount_errors": sum(truth[k] != predictions[k] for k in matched)}

def run_scenario(customers=1000, months=12, seed=42, anomaly_rate=.035, journal_demo=False):
    if not 1 <= customers <= 10000 or not 1 <= months <= 12 or not 0 <= anomaly_rate <= .15:
        raise ValueError("Sandbox limits: 1–10,000 customers; 1–12 months; 0–15% anomalies")
    if not isinstance(journal_demo, bool):
        raise ValueError("journal_demo must be boolean")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        manifest = generate(root, customers, months, seed, anomaly_rate)
        demo_count = 0
        if journal_demo:
            demo_count, journal_count = _inject_journal_demo(root)
            manifest["row_counts"]["journal_entries"] = journal_count
        result = reconcile_all(root)
        result["journal_demo_cases"] = demo_count
        result["benchmark"] = evaluate(root, result["rows"])
        result["counts"] = manifest["row_counts"]
        return result
