"""Recompute the guide's fictional examples with the actual public control API."""
import argparse
import copy
import csv
import json
from pathlib import Path
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from sandbox_engine import reconcile_all

ARTIFACT = PROJECT.parent / 'docs/revenueguard-sandbox/guide-cases.json'
SCHEMAS = {
    'customers': 'customer_id segment',
    'contracts': 'contract_id customer_id start_period end_period',
    'products': 'product_id name billing_model unit_price_cents',
    'contract_items': 'item_id contract_id product_id unit_price_cents quantity',
    'service_usage': 'item_id period delivered_quantity',
    'invoice_items': 'invoice_item_id item_id period billed_cents',
    'journal_entries': 'journal_id invoice_item_id period recognized_cents',
}
BASE = {
    'customers': [('C-DEMO', 'Fictitious')],
    'contracts': [('CT-DEMO', 'C-DEMO', '2025-01', '2025-01')],
    'products': [('P-DEMO', 'Fictional license', 'recurring', 10000)],
    'contract_items': [('A', 'CT-DEMO', 'P-DEMO', 10000, 1), ('B', 'CT-DEMO', 'P-DEMO', 10000, 1)],
    'service_usage': [('A', '2025-01', 1), ('B', '2025-01', 1)],
    'invoice_items': [('I-A', 'A', '2025-01', 10000), ('I-B', 'B', '2025-01', 10000)],
    'journal_entries': [('J-A', 'I-A', '2025-01', 10000), ('J-B', 'I-B', '2025-01', 10000)],
}
# Expected financial outcomes are declared independently of the engine.
# billing under/over; posting short/excess; out-of-period; exception invoice lines.
EXPECTED = {
    'clean': (0, 0, 0, 0, 0, 0),
    'billing': (2000, 0, 0, 0, 0, 0),
    'missing': (0, 0, 10000, 0, 0, 1),
    'under': (0, 0, 1000, 0, 0, 1),
    'over': (0, 0, 0, 1000, 0, 1),
    'period': (0, 0, 0, 0, 10000, 1),
    'offset': (0, 0, 1000, 1000, 0, 2),
    'split': (0, 0, 0, 0, 0, 0),
}


def build_examples():
    examples = []
    for key, expected in EXPECTED.items():
        data = copy.deepcopy(BASE)
        if key == 'billing':
            data['invoice_items'][0] = ('I-A', 'A', '2025-01', 8000)
            data['journal_entries'][0] = ('J-A', 'I-A', '2025-01', 8000)
        elif key == 'missing':
            data['journal_entries'].pop(0)
        elif key in ('under', 'over', 'offset'):
            data['journal_entries'][0] = ('J-A', 'I-A', '2025-01', 11000 if key == 'over' else 9000)
            if key == 'offset':
                data['journal_entries'][1] = ('J-B', 'I-B', '2025-01', 11000)
        elif key == 'period':
            data['journal_entries'][0] = ('J-A', 'I-A', '2025-02', 10000)
        elif key == 'split':
            data['journal_entries'][0] = ('J-A1', 'I-A', '2025-01', 6000)
            data['journal_entries'].append(('J-A2', 'I-A', '2025-01', 4000))
        with tempfile.TemporaryDirectory(prefix='revenueguard-guide-') as directory:
            root = Path(directory)
            for table, rows in data.items():
                with (root / (table + '.csv')).open('w', encoding='utf-8', newline='') as stream:
                    writer = csv.writer(stream)
                    writer.writerow(SCHEMAS[table].split())
                    writer.writerows(rows)
            report = reconcile_all(root)
        journal = report['journal']
        actual = (report['under'], report['over'], journal['unposted'], journal['excess_posted'],
                  journal['off_period'], journal['exception_invoices'])
        if actual != expected:
            raise RuntimeError('Guide oracle mismatch: ' + key)
        rows = []
        for invoice_id, item_id, period, billed in data['invoice_items']:
            entries = [{'id': row[0], 'period': row[2], 'cents': row[3]}
                       for row in data['journal_entries'] if row[1] == invoice_id]
            rows.append({'item': item_id, 'invoice': invoice_id, 'period': period, 'expected': 10000,
                         'billed': billed, 'posted': sum(row['cents'] for row in entries), 'entries': entries})
        if (sum(row['expected'] for row in rows), sum(row['billed'] for row in rows), sum(row['posted'] for row in rows)) != (report['expected'], report['actual'], journal['posted']):
            raise RuntimeError('Guide table does not reconcile: ' + key)
        examples.append({'id': key, 'items': rows, 'expected': report['expected'], 'billed': report['actual'],
                         'posted': journal['posted'], 'billing_under': report['under'], 'billing_over': report['over'],
                         'unposted': journal['unposted'], 'excess_posted': journal['excess_posted'],
                         'off_period': journal['off_period'], 'exception_items': journal['exception_invoices'],
                         'billing_issues': report['rows'], 'posting_issues': journal['rows']})
    return {'schema_version': 1, 'control_contract': journal['control_contract'], 'currency': 'USD',
            'amount_unit': 'cent', 'examples': examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Regenerate the published guide fixtures')
    args = parser.parse_args()
    text = json.dumps(build_examples(), ensure_ascii=False, indent=2) + '\n'
    if args.write:
        ARTIFACT.write_text(text, encoding='utf-8')
    elif not ARTIFACT.exists() or ARTIFACT.read_text(encoding='utf-8') != text:
        raise SystemExit('Guide examples drifted. Review changes before regenerating with --write.')
    print('PASS: eight guide examples match independent financial outcomes and the real control engine')


if __name__ == '__main__':
    main()
