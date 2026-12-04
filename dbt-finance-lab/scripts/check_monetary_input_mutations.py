"""Test compiled raw-money control and staging guard without changing source files."""
import csv
from decimal import Decimal
import shutil
import tempfile
from check_model_contract_mutations import invoke
import json
from pathlib import Path
import duckdb

PROJECT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((PROJECT / 'target/manifest.json').read_text(encoding='utf-8'))
    seed = manifest['nodes']['seed.finance_dbt_lab.finance_costs']
    compiled = PROJECT / 'target/compiled/finance_dbt_lab'
    control = (compiled / 'tests/assert_finance_amount_input.sql').read_text(encoding='utf-8')
    staging = (compiled / 'models/staging/stg_finance_costs.sql').read_text(encoding='utf-8')
    queries = [q.replace(seed['relation_name'], 'raw_costs') for q in (control, staging)]
    with duckdb.connect(':memory:') as con:
        con.execute('attach ? as source (read_only)', [str(PROJECT / 'finance_lab.duckdb')])
        schema = seed['schema'].replace('"', '""')
        con.execute('create table raw_costs as select * from source."' + schema + '".finance_costs')
        if con.execute('describe raw_costs').fetchall()[4][1] != 'VARCHAR':
            raise RuntimeError('Raw monetary input must remain VARCHAR')
        if con.execute(queries[0]).fetchall():
            raise RuntimeError('Invalid baseline')
        baseline = con.execute(queries[1]).fetchall()
        print('Observed unguarded cast: 1.005 -> ' + str(con.execute("select cast('1.005' as decimal(18,2))").fetchone()[0]))
        invalid = ['1.005', '-1.005', '', 'NaN', '1e3', '1,00', '10000000000000000.00', None, ' 1.00 ']
        for value in invalid:
            con.execute('begin transaction')
            try:
                con.execute('update raw_costs set amount_brl=? where record_id=1', [value])
                if len(con.execute(queries[0]).fetchall()) != 1:
                    raise RuntimeError('Raw control did not detect invalid amount')
                try:
                    con.execute(queries[1]).fetchall()
                except duckdb.Error as exc:
                    if 'invalid amount_brl format or precision' not in str(exc):
                        raise
                else:
                    raise RuntimeError('Staging must reject invalid amount before casting')
            finally:
                con.execute('rollback')
        valid = ['0', '0.01', '-0.01', '9999999999999999.99']
        for value in valid:
            con.execute('begin transaction')
            try:
                con.execute('update raw_costs set amount_brl=? where record_id=1', [value])
                if con.execute(queries[0]).fetchall():
                    raise RuntimeError('Valid input rejected')
                actual = next(r[4] for r in con.execute(queries[1]).fetchall() if r[0] == 1)
                if actual != Decimal(value):
                    raise RuntimeError('Monetary value changed')
            finally:
                con.execute('rollback')
        if con.execute(queries[1]).fetchall() != baseline:
            raise RuntimeError('Baseline changed')
        print('PASS: nine invalid inputs rejected by raw control AND staging guard')
        print('PASS: four exact values accepted, including negative cent and DECIMAL boundary; source DB read-only')

    # Confirm the real dbt build gates descendants, beyond executing compiled SQL.
    with tempfile.TemporaryDirectory(prefix='finance-money-input-') as directory:
        root = Path(directory)
        shutil.copyfile(PROJECT / 'dbt_project.yml', root / 'dbt_project.yml')
        for folder in ('models', 'seeds', 'tests', 'macros'):
            shutil.copytree(PROJECT / folder, root / folder)
        profile = 'finance_dbt_lab:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n      threads: 1\n      path: ' + json.dumps(str(root / 'invalid.duckdb')) + '\n'
        (root / 'profiles.yml').write_text(profile, encoding='utf-8')
        seed_file = root / 'seeds/finance_costs.csv'
        with seed_file.open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        rows[0]['amount_brl'] = '1.005'
        with seed_file.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        invoke(root, ['build'], False)
        results = json.loads((root / 'target/run_results.json').read_text(encoding='utf-8'))['results']
        statuses = {r['unique_id']: r['status'] for r in results}
        if statuses.get('test.finance_dbt_lab.assert_finance_amount_input') != 'fail':
            raise RuntimeError('dbt must fail the raw-money test')
        for model in ('stg_finance_costs', 'fct_monthly_costs'):
            if statuses.get('model.finance_dbt_lab.' + model) != 'skipped':
                raise RuntimeError('Invalid seed must block descendant model: ' + model)
        print('PASS: real isolated dbt build rejects sub-cent seed and skips staging/mart')


if __name__ == '__main__':
    main()
