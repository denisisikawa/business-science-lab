"""Invoice-grain, period and input-contract regressions for the journal control."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from simulator import generate
from sandbox_engine import reconcile, reconcile_all, reconcile_journal, run_scenario


class JournalControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reset()

    def reset(self):
        generate(self.root, customers=2, months=2, seed=42, anomaly_rate=0)

    def edit(self, name, change):
        path = self.root / (name + '.csv')
        with path.open(newline='', encoding='utf-8') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        change(rows)
        with path.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_clean_control_and_read_only_sources(self):
        before = {p.name: p.read_bytes() for p in self.root.glob('*.csv')}
        combined = reconcile_all(self.root)
        result = combined.pop('journal')
        self.assertEqual(combined, reconcile(self.root))
        self.assertEqual(result['status'], 'RECONCILED')
        self.assertEqual(result['invoice_count'], 8)
        self.assertEqual(result['journal_count'], 8)
        self.assertEqual(result['matched_invoices'], 8)
        self.assertEqual(result['rows'], [])
        self.assertEqual(result['billed'], result['posted'])
        self.assertEqual(result['billed'], combined['actual'])
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.glob('*.csv')})

    def test_valid_split_postings_are_aggregated_once(self):
        def split(rows):
            first = rows[0]
            total = int(first['recognized_cents'])
            first['recognized_cents'] = '1'
            rows.append(dict(first, journal_id='split-posting', recognized_cents=str(total - 1)))
        self.edit('journal_entries', split)
        result = reconcile_journal(self.root)
        self.assertEqual(result['rows'], [])
        self.assertEqual(result['matched_invoices'], 8)
        self.assertEqual(result['journal_count'], 9)

    def test_missing_posting_has_invoice_evidence(self):
        self.edit('journal_entries', lambda rows: rows.pop(0))
        result = reconcile_journal(self.root)
        row = result['rows'][0]
        self.assertEqual(row['issues'], ['MISSING_POSTING'])
        self.assertEqual(row['journals'], [])
        self.assertEqual(result['unposted'], row['billed'])
        self.assertEqual(row['gap'], row['billed'])
        self.assertEqual(row['posted'], 0)

    def test_one_cent_under_and_over_are_not_netted(self):
        def corrupt(rows):
            # Same invoice month: both the consolidated and monthly totals still match.
            same_month = [row for row in rows if row['period'] == '2025-01']
            same_month[0]['recognized_cents'] = str(int(same_month[0]['recognized_cents']) - 1)
            same_month[1]['recognized_cents'] = str(int(same_month[1]['recognized_cents']) + 1)
        self.edit('journal_entries', corrupt)
        result = reconcile_journal(self.root)
        self.assertEqual(result['billed'], result['posted'])
        self.assertTrue(all(row['gap'] == 0 for row in result['monthly']))
        self.assertEqual(result['exception_invoices'], 2)
        self.assertEqual(result['unposted'], 1)
        self.assertEqual(result['excess_posted'], 1)
        self.assertEqual({issue for row in result['rows'] for issue in row['issues']}, {'UNDERPOSTING', 'OVERPOSTING'})

    def test_period_shift_detected_even_when_invoice_and_global_amounts_match(self):
        self.edit('journal_entries', lambda rows: rows[0].update(period='2025-03'))
        result = reconcile_journal(self.root)
        row = result['rows'][0]
        self.assertEqual(row['issues'], ['POSTING_PERIOD_MISMATCH'])
        self.assertEqual(row['gap'], 0)
        self.assertEqual(result['billed'], result['posted'])
        self.assertEqual(result['unposted'], 0)
        self.assertEqual(result['excess_posted'], 0)
        self.assertEqual(result['off_period'], row['billed'])
        self.assertEqual(result['off_period_entries'], 1)
        self.assertEqual(row['journals'][0]['period'], '2025-03')
        self.assertEqual(result['monthly'][-1]['period'], '2025-03')

    def test_partially_shifted_postings_and_amount_issue_overlap_without_double_counting(self):
        def corrupt(rows):
            first = rows[0]
            first['recognized_cents'] = str(int(first['recognized_cents']) - 2)
            rows.append(dict(first, journal_id='late-part', period='2025-03', recognized_cents='1'))
        self.edit('journal_entries', corrupt)
        result = reconcile_journal(self.root)
        self.assertEqual(result['exception_invoices'], 1)
        self.assertEqual(result['rows'][0]['issues'], ['UNDERPOSTING', 'POSTING_PERIOD_MISMATCH'])
        self.assertEqual(result['unposted'], 1)
        self.assertEqual(result['off_period'], 1)
        self.assertEqual(len(result['rows'][0]['journals']), 2)

    def test_different_journal_ids_do_not_hide_double_posting(self):
        self.edit('journal_entries', lambda rows: rows.append(dict(rows[0], journal_id='second-posting')))
        result = reconcile_journal(self.root)
        self.assertEqual(result['rows'][0]['issues'], ['OVERPOSTING'])
        self.assertEqual(result['excess_posted'], result['rows'][0]['billed'])

    def test_zero_invoice_requires_explicit_posting_evidence(self):
        self.edit('invoice_items', lambda rows: rows[0].update(billed_cents='0'))
        self.edit('journal_entries', lambda rows: rows[0].update(recognized_cents='0'))
        self.assertEqual(reconcile_journal(self.root)['rows'], [])
        self.edit('journal_entries', lambda rows: rows.pop(0))
        result = reconcile_journal(self.root)
        self.assertEqual(result['exception_invoices'], 1)
        self.assertEqual(result['unposted'], 0)
        self.assertEqual(result['rows'][0]['issues'], ['MISSING_POSTING'])

    def test_zero_posting_in_another_month_is_a_timing_exception(self):
        self.edit('invoice_items', lambda rows: rows[0].update(billed_cents='0'))
        self.edit('journal_entries', lambda rows: rows[0].update(recognized_cents='0', period='2025-03'))
        result = reconcile_journal(self.root)
        self.assertEqual(result['off_period'], 0)
        self.assertEqual(result['off_period_entries'], 1)
        self.assertEqual(result['rows'][0]['issues'], ['POSTING_PERIOD_MISMATCH'])

    def test_empty_journals_report_missing_invoices_not_a_false_pass(self):
        self.edit('journal_entries', lambda rows: rows.clear())
        result = reconcile_journal(self.root)
        self.assertEqual(result['exception_invoices'], 8)
        self.assertEqual(result['unposted'], result['billed'])

    def test_no_invoices_is_explicitly_not_reconciled_evidence(self):
        self.edit('journal_entries', lambda rows: rows.clear())
        self.edit('invoice_items', lambda rows: rows.clear())
        result = reconcile_all(self.root)
        self.assertEqual(result['journal']['status'], 'NO_INVOICES')
        self.assertEqual(result['journal']['invoice_count'], 0)
        self.assertGreater(result['under'], 0)

    def test_structural_corruption_fails_closed(self):
        cases = [('journal_id', ' padded ', 'noncanonical'),
                 ('invoice_item_id', ' padded ', 'noncanonical'),
                 ('invoice_item_id', 'UNKNOWN', 'unknown_invoice'),
                 ('period', '2025-13', 'invalid_period'),
                 ('recognized_cents', '-1', 'invalid_recognized'),
                 ('recognized_cents', '1.5', 'invalid_recognized'),
                 ('recognized_cents', 'NaN', 'invalid_recognized'),
                 ('recognized_cents', '1e3', 'invalid_recognized')]
        for field, value, reason in cases:
            with self.subTest(field=field, value=value):
                self.reset()
                self.edit('journal_entries', lambda rows: rows[0].update({field: value}))
                with self.assertRaisesRegex(ValueError, reason):
                    reconcile_all(self.root)

    def test_duplicate_journal_id_rejected_before_aggregation(self):
        self.edit('journal_entries', lambda rows: rows.append(rows[0].copy()))
        with self.assertRaisesRegex(ValueError, 'duplicate_key_journal_id'):
            reconcile_all(self.root)

    def test_missing_malformed_and_incomplete_journal_files(self):
        for text in ['journal_id,period\n', 'journal_id,invoice_item_id,period,recognized_cents\nj,i,2025-01\n']:
            with self.subTest(text=text):
                (self.root / 'journal_entries.csv').write_text(text, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'invalid_headers|malformed_csv_row'):
                    reconcile_all(self.root)
        (self.root / 'journal_entries.csv').unlink()
        with self.assertRaises(FileNotFoundError):
            reconcile_all(self.root)

    def test_controls_are_label_independent_and_order_deterministic(self):
        self.edit('journal_entries', lambda rows: rows.pop(0))
        expected = reconcile_journal(self.root)
        (self.root / 'evaluation/ground_truth.csv').unlink()
        self.edit('journal_entries', lambda rows: rows.reverse())
        self.edit('invoice_items', lambda rows: rows.reverse())
        self.assertEqual(reconcile_journal(self.root), expected)

    def test_journal_agreement_does_not_approve_billing(self):
        result = run_scenario(100, 12, 42, .035)
        self.assertGreater(len(result['rows']), 0)
        self.assertEqual(result['journal']['status'], 'RECONCILED')
        self.assertEqual(result['actual'], result['journal']['billed'])

    def test_opt_in_demo_is_deterministic_and_preserves_billing_evidence(self):
        clean = run_scenario(3, 2, 42, 0)
        demo = run_scenario(3, 2, 42, 0, journal_demo=True)
        self.assertEqual(demo, run_scenario(3, 2, 42, 0, journal_demo=True))
        for key in ('expected', 'actual', 'under', 'over', 'rows', 'monthly', 'benchmark', 'events'):
            self.assertEqual(clean[key], demo[key])
        self.assertEqual(demo['journal_demo_cases'], 4)
        self.assertEqual(demo['journal']['exception_invoices'], 4)
        self.assertEqual(demo['counts']['journal_entries'], demo['journal']['journal_count'])
        self.assertEqual({issue for row in demo['journal']['rows'] for issue in row['issues']},
                         {'MISSING_POSTING', 'UNDERPOSTING', 'OVERPOSTING', 'POSTING_PERIOD_MISMATCH'})
        self.assertEqual(run_scenario(1, 1, 42, 0, journal_demo=True)['journal_demo_cases'], 2)
        with self.assertRaises(ValueError):
            run_scenario(journal_demo='false')

    def test_cli_exit_codes_and_no_partial_report_on_input_failure(self):
        script = Path(__file__).resolve().parents[1] / 'controls.py'
        command = [sys.executable, str(script), '--input', str(self.root), '--fail-on-exceptions']
        def invoke():
            return subprocess.run(command, capture_output=True, text=True, timeout=30)
        clean = invoke()
        self.assertEqual(clean.returncode, 0, clean.stderr)
        self.assertEqual(json.loads(clean.stdout)['journal']['status'], 'RECONCILED')
        self.edit('journal_entries', lambda rows: rows.pop(0))
        finding = invoke()
        self.assertEqual(finding.returncode, 1, finding.stderr)
        self.assertEqual(json.loads(finding.stdout)['journal']['exception_invoices'], 1)
        self.edit('journal_entries', lambda rows: rows[0].update(invoice_item_id='PRIVATE-UNKNOWN-ID'))
        invalid = invoke()
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(invalid.stdout, '')
        self.assertIn('unknown_invoice', invalid.stderr)
        self.assertNotIn('PRIVATE-UNKNOWN-ID', invalid.stderr)
        self.reset()
        for table in ('service_usage', 'invoice_items', 'journal_entries'):
            self.edit(table, lambda rows: rows.clear())
        empty = invoke()
        self.assertEqual(empty.returncode, 1, empty.stderr)
        self.assertEqual(json.loads(empty.stdout)['journal']['status'], 'NO_INVOICES')
        self.assertEqual(json.loads(empty.stdout)['rows'], [])


if __name__ == '__main__':
    unittest.main()
