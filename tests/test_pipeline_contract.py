import importlib.util
import sqlite3
import sys
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parents[1] / 'databricks-pipeline-template/notebooks'
spec = importlib.util.spec_from_file_location('pipeline_contract', HERE / 'pipeline_contract.py')
contract = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = contract
spec.loader.exec_module(contract)

def row(**changes):
    return dict(source_system='erp', transaction_id='T1', updated_at='2025-02-01T10:00:00Z',
                month='2025-01-01', cost_center=' CC01 ', category='cloud', vendor='Vendor',
                currency='brl', amount='100.00', **{}) | changes

def test_grain_deduplication_and_cent_reconciliation():
    data = [row(), row(), row(transaction_id='T2'), row(transaction_id='CREDIT', amount='-10.25'),
            row(transaction_id='BAD', currency='USD'), row(transaction_id='MALFORMED', amount='NaN'),
            row(updated_at='2025-01-01T00:00:00Z', amount='80.00')]
    result = contract.transform_records(data)
    assert len(result['accepted']) == 3  # two legitimate same-month/vendor expenses + credit
    assert result['report']['accepted_cents'] == 18975
    assert result['report']['duplicates_rows'] == 1
    assert result['report']['superseded_rows'] == 1
    assert result['report']['unknown_amount_rows'] == 2
    assert result['report']['rejected_cents'] == 0
    assert result['report']['known_input_cents'] == 36975
    assert result['report']['input_rows'] == 7
    assert {e['source_row'] for e in result['rejected']} == {5, 6}
    assert result['accepted'][0]['row']['cost_center'] == 'CC01'

def test_conflicting_versions_quarantine_entire_transaction():
    data = [row(), row(amount='999.00'), row(updated_at='2025-03-01T00:00:00Z')]
    result = contract.transform_records(data)
    assert not result['accepted']
    assert len(result['rejected']) == 3
    assert all(e['reasons'] == ['conflicting_version'] for e in result['rejected'])

@pytest.mark.parametrize('changes', [dict(month='2025-02-30'), dict(month='2025-01-02'),
    dict(updated_at='2025-01-01'), dict(amount='1.001'), dict(amount='Infinity'),
    dict(amount='10000000000000000'), dict(transaction_id=' '), dict(category='other')])
def test_malformed_rows_are_inspectable(changes):
    result = contract.transform_records([row(**changes)])
    assert len(result['rejected']) == 1
    assert result['rejected'][0]['raw'] == row(**changes)
    assert result['rejected'][0]['reasons']

def test_source_identity_and_utc_normalization():
    result = contract.transform_records([row(), row(source_system='other'),
        row(updated_at='2025-02-01T07:00:00-03:00')])
    assert len(result['accepted']) == 2
    assert len(result['duplicates']) == 1

def test_retry_late_arrival_and_new_version(tmp_path):
    db = tmp_path / 'costs.db'
    records = [row(), row(transaction_id='T2')]
    contract.run_local_batch(db, records, 'batch1')
    assert contract.run_local_batch(db, records, 'batch1')['replayed']
    contract.run_local_batch(db, records, 'batch2')
    contract.run_local_batch(db, [row(updated_at='2025-01-01T00:00:00Z', amount='10')], 'late')
    contract.run_local_batch(db, [row(updated_at='2025-03-01T00:00:00Z', amount='120')], 'revision')
    with sqlite3.connect(db) as c:
        assert c.execute('SELECT count(*),sum(amount_cents) FROM silver').fetchone() == (2, 22000)
        assert c.execute("SELECT batch_id FROM silver WHERE transaction_id='T1'").fetchone()[0] == 'revision'
    with pytest.raises(ValueError, match='different input'):
        contract.run_local_batch(db, [row(amount='200')], 'batch1')

def test_cross_batch_conflict_rolls_back_all_records(tmp_path):
    db = tmp_path / 'costs.db'
    contract.run_local_batch(db, [row()], 'first')
    with pytest.raises(ValueError, match='Conflicting'):
        contract.run_local_batch(db, [row(transaction_id='T2'), row(amount='999')], 'bad')
    with sqlite3.connect(db) as c:
        assert c.execute('SELECT count(*) FROM silver').fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM bronze WHERE batch_id='bad'").fetchone()[0] == 0

def test_signed_zero_is_same_financial_version():
    result = contract.transform_records([row(amount='-0.00'), row(amount='+0')])
    assert result['report']['accepted_rows'] == 1
    assert result['report']['duplicates_rows'] == 1
    assert result['accepted'][0]['row']['amount'] == '0.00'


def test_microsecond_order_is_exact_even_far_from_epoch():
    records = [row(updated_at='2400-01-01T00:00:00.000001Z', amount='5'),
               row(updated_at='2400-01-01T00:00:00.000002Z', amount='7')]
    for ordered in (records, records[::-1]):
        result = contract.transform_records(ordered)
        assert result['report']['accepted_cents'] == 700
        assert result['report']['superseded_cents'] == 500


@pytest.mark.parametrize('stamp', ['0001-01-01T00:00:00+01:00', '9999-12-31T23:59:59-01:00'])
def test_out_of_range_utc_timestamp_is_quarantined(stamp):
    result = contract.transform_records([row(updated_at=stamp)])
    assert result['rejected'][0]['reasons'] == ['invalid_updated_at']
    assert result['report']['rejected_cents'] == 10000


def test_every_input_row_has_exactly_one_disposition():
    records = [row(), row(), row(updated_at='2025-01-01T00:00:00Z', amount='20'),
               row(transaction_id='bad', category='invalid', amount='-2'),
               row(transaction_id='unknown', currency='USD'),
               row(transaction_id='missing', amount=None),
               row(transaction_id='conflict'), row(transaction_id='conflict', amount='3')]
    result = contract.transform_records(records)
    dispositions = [entry for key in ('accepted', 'rejected', 'duplicates', 'superseded')
                    for entry in result[key]]
    assert sorted(e['source_row'] for e in dispositions) == list(range(1, len(records) + 1))
    for e in dispositions:
        assert e['raw'] == records[e['source_row'] - 1]
    report = result['report']
    assert report['unknown_amount_rows'] == 2
    assert report['known_input_cents'] == 32100
    assert report['rejected_cents'] == 10100


def test_empty_batch_has_zero_amount_and_replays(tmp_path):
    db = tmp_path / 'empty.db'
    first = contract.run_local_batch(db, [], 'empty')
    assert first['input_rows'] == first['known_input_cents'] == 0
    assert first['unknown_amount_rows'] == 0
    assert contract.run_local_batch(db, [], 'empty') == {**first, 'replayed': True}
