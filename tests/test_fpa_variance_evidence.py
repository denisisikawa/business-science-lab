"""Negative cases for published financial evidence, not for generated AI prose."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fpa_evidence', ROOT / 'scripts/check_fpa_variance_evidence.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class FpaEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.reference = check.strict_json(check.REFERENCE.read_text(encoding='utf-8'))

    def document(self, data, link=check.SOURCE_URL):
        return '<a href="' + link + '">Source</a><script id="source" type="application/json">' + json.dumps(data) + '</script>'

    def test_published_document(self):
        check.validate_document(check.PAGE.read_text(encoding='utf-8'), self.reference)

    def test_reordered_evidence_preserves_financial_meaning(self):
        data = copy.deepcopy(self.reference)
        data['cases']['original']['evidence'].reverse()
        check.validate_document(self.document(data), self.reference)

    def test_one_time_cost_cannot_silently_become_recurring(self):
        data = copy.deepcopy(self.reference)
        data['cases']['original']['evidence'][2]['classification'] = 'recorrente'
        with self.assertRaisesRegex(ValueError, 'pinned reference'):
            check.validate_document(self.document(data), self.reference)

    def test_exact_money_types(self):
        for value in (True, 10540000.0, '10540000', None, -1, 2**53):
            with self.subTest(value=value):
                data = copy.deepcopy(self.reference)
                data['cases']['original']['actual_cents'] = value
                with self.assertRaisesRegex(ValueError, 'integer cents'):
                    check.validate_document(self.document(data), self.reference)

    def test_wrong_variance(self):
        data = copy.deepcopy(self.reference)
        data['cases']['original']['variance_cents'] += 1
        with self.assertRaisesRegex(ValueError, 'Actual minus budget'):
            check.validate_document(self.document(data), self.reference)

    def test_offsetting_subtotals_cannot_hide_a_cent(self):
        data = copy.deepcopy(self.reference)
        case = data['cases']['sem_evidencia']
        case['explained_cents'] += 1
        case['unexplained_cents'] -= 1
        with self.assertRaisesRegex(ValueError, 'Evidence lines'):
            check.validate_document(self.document(data), self.reference)

    def test_missing_note_is_not_zero(self):
        data = copy.deepcopy(self.reference)
        data['cases']['sem_evidencia']['unexplained_cents'] = 0
        data['cases']['sem_evidencia']['unexplained_items'] = []
        with self.assertRaisesRegex(ValueError, 'Subtotals'):
            check.validate_document(self.document(data), self.reference)

    def test_duplicate_evidence_identifier(self):
        data = copy.deepcopy(self.reference)
        rows = data['cases']['original']['evidence']
        rows[1]['id'] = rows[0]['id']
        with self.assertRaisesRegex(ValueError, 'Duplicate evidence identifier'):
            check.validate_document(self.document(data), self.reference)

    def test_balanced_drift_in_both_page_and_reference(self):
        data = copy.deepcopy(self.reference)
        for case in data['cases'].values():
            case['actual_cents'] += 1
            case['budget_cents'] += 1
        with self.assertRaisesRegex(ValueError, 'financial baseline'):
            check.validate_document(self.document(data), data)

    def test_misleading_execution_metadata(self):
        data = copy.deepcopy(self.reference)
        data['execution'] = 'live Databricks model endpoint'
        with self.assertRaisesRegex(ValueError, 'execution claim'):
            check.validate_document(self.document(data), self.reference)

    def test_duplicate_or_nonfinite_json(self):
        for text in ('{"value": 1, "value": 2}', '{"value": NaN}', '{"value": Infinity}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                check.strict_json(text)

    def test_missing_or_duplicate_data_block(self):
        html = self.document(self.reference)
        for changed in ('<p>No source</p>', html + html):
            with self.subTest(html=changed), self.assertRaisesRegex(ValueError, 'exactly one'):
                check.validate_document(changed, self.reference)

    def test_mutable_source_link_is_not_lineage(self):
        with self.assertRaisesRegex(ValueError, 'immutable source'):
            check.validate_document(self.document(self.reference, check.SOURCE_URL.replace('bec5160083af0833b732df63859c71534833d73b', 'main')), self.reference)


if __name__ == '__main__':
    unittest.main()
