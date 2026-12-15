"""Exercise raw identifier validation and the real dbt build gate in isolation."""
import csv
import json
from pathlib import Path
import shutil
import tempfile

import duckdb

from check_model_contract_mutations import invoke

PROJECT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((PROJECT / 'target/manifest.json').read_text(encoding='utf-8'))
    seed = manifest['nodes']['seed.finance_dbt_lab.finance_costs']
    compiled = PROJECT / 'target/compiled/finance_dbt_lab'
    paths = ('tests/assert_finance_record_id_input.sql', 'models/staging/stg_finance_costs.sql')
    control, staging = [
        (compiled / path).read_text(encoding='utf-8').replace(seed['relation_name'], 'raw_costs')
        for path in paths
    ]
    with duckdb.connect(':memory:') as con:
        con.execute('attach ? as source (read_only)', [str(PROJECT / 'finance_lab.duckdb')])
        schema = seed['schema'].replace('"', '""')
        con.execute('create table raw_costs as select * from source."' + schema + '".finance_costs')
        types = {row[0]: row[1] for row in con.execute('describe raw_costs').fetchall()}
        if types['record_id'] != 'VARCHAR':
            raise RuntimeError('Raw identifiers must remain VARCHAR')
        if con.execute(control).fetchall():
            raise RuntimeError('Invalid baseline')
        baseline = sorted(con.execute(staging).fetchall())
        print('Observed unguarded cast: 1.4 -> ' + str(con.execute("select cast('1.4' as integer)").fetchone()[0]))
        invalid = ['1.4', '1.6', '1.0', '1e0', '01', '+1', ' 1 ', '0', '-1', '2147483648', 'NaN', '', None]
        for value in invalid:
            con.execute('begin transaction')
            try:
                con.execute("update raw_costs set record_id=? where record_id='1'", [value])
                failures = con.execute(control).fetchall()
                if failures != [(value,)]:
                    raise RuntimeError('Raw control must report exactly the invalid identifier: ' + repr(value))
                try:
                    con.execute(staging).fetchall()
                except duckdb.Error as exc:
                    if 'invalid record_id format or INTEGER range' not in str(exc):
                        raise
                else:
                    raise RuntimeError('Staging silently converted an invalid identifier: ' + repr(value))
            finally:
                con.execute('rollback')
        valid = ['1', '19', '2147483647']
        for value in valid:
            con.execute('begin transaction')
            try:
                con.execute("update raw_costs set record_id=? where record_id='1'", [value])
                if con.execute(control).fetchall():
                    raise RuntimeError('Valid identifier rejected: ' + value)
                actual = con.execute(staging).fetchall()
                expected = sorted([(int(value), *baseline[0][1:]), *baseline[1:]])
                if sorted(actual) != expected:
                    raise RuntimeError('Staging changed identifiers or financial evidence')
            finally:
                con.execute('rollback')
        if sorted(con.execute(staging).fetchall()) != baseline:
            raise RuntimeError('Baseline changed')
        print(f'PASS: {len(invalid)} invalid identifiers rejected by raw control AND staging guard')
        print(f'PASS: {len(valid)} exact identifiers accepted including INTEGER maximum; source DB read-only')

    # Verify dependency gating with an actual malformed CSV in a disposable project.
    with tempfile.TemporaryDirectory(prefix='finance-record-id-') as directory:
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
        rows[0]['record_id'] = '1.4'
        with seed_file.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        invoke(root, ['build'], False)
        results = json.loads((root / 'target/run_results.json').read_text(encoding='utf-8'))['results']
        statuses = {result['unique_id']: result['status'] for result in results}
        if statuses.get('test.finance_dbt_lab.assert_finance_record_id_input') != 'fail':
            raise RuntimeError('dbt must fail the raw identifier test')
        for model in ('stg_finance_costs', 'fct_monthly_costs'):
            if statuses.get('model.finance_dbt_lab.' + model) != 'skipped':
                raise RuntimeError('Invalid identifier must block descendant: ' + model)
        print('PASS: real isolated dbt build rejects fractional CSV identifier and skips staging/mart')


if __name__ == '__main__':
    main()
