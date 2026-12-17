"""Exercise temporal reference policy using compiled SQL and real isolated dbt builds."""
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
    query = (PROJECT / 'target/compiled/finance_dbt_lab/tests/assert_cost_center_validity.sql').read_text(encoding='utf-8')
    with duckdb.connect(':memory:') as con:
        con.execute('attach ? as source (read_only)', [str(PROJECT / 'finance_lab.duckdb')])
        for name, kind in [('finance_cost_centers', 'seed'), ('finance_cost_center_validity', 'seed'),
                           ('finance_reporting_scope', 'seed'), ('stg_finance_costs', 'model')]:
            node = manifest['nodes'][kind + '.finance_dbt_lab.' + name]
            schema = node['schema'].replace('"', '""')
            con.execute('create table ' + name + ' as select * from source."' + schema + '"."' + name + '"')
            query = query.replace(node['relation_name'], name)
        baseline = con.execute('select * from stg_finance_costs order by record_id').fetchall()
        if con.execute(query).fetchall():
            raise RuntimeError('Invalid temporal baseline')

        def check(label, statements, expected, month=None, count=None):
            con.execute('begin transaction')
            try:
                for statement in statements:
                    con.execute(statement)
                rows = con.execute(query).fetchall()
                if {row[0] for row in rows} != expected:
                    raise RuntimeError('Unexpected temporal diagnostics: ' + label)
                if month is not None and {str(row[2]) for row in rows} != {month}:
                    raise RuntimeError('Wrong boundary period: ' + label)
                if count is not None and len(rows) != count:
                    raise RuntimeError('Wrong failing group count: ' + label)
                print('PASS: ' + label)
            finally:
                con.execute('rollback')

        missing = {'missing_or_ambiguous_transaction_validity', 'missing_or_ambiguous_scope_validity'}
        invalid = {'invalid_validity_definition'} | missing
        for value in ('2026-01-02', '2026-13-01', '2026-01-01 12:00:00', ' 2026-01-01 ', '', None):
            literal = 'NULL' if value is None else "'" + value + "'"
            check('reject invalid raw start ' + repr(value),
                  ["update finance_cost_center_validity set valid_from=" + literal + " where cost_center='CC-100'"], invalid)
        for value in ('2026-01-01', '2025-12-01', '2026-04-02', '2026-04-01T00:00:00', ' '):
            check('reject invalid raw end ' + repr(value),
                  ["update finance_cost_center_validity set valid_to='" + value + "' where cost_center='CC-100'"], invalid)
        check('known key with unknown validity reference',
              ["update finance_cost_center_validity set cost_center='CC-UNKNOWN' where cost_center='CC-100'"],
              missing | {'unknown_validity_center'})
        check('duplicate interval start',
              ["insert into finance_cost_center_validity select * from finance_cost_center_validity where cost_center='CC-100'"],
              missing | {'duplicate_validity_start'})
        check('overlapping intervals double-match February and March',
              ["insert into finance_cost_center_validity values ('CC-100','2026-02-01','2026-05-01')"],
              missing | {'overlapping_validity'})
        check('exclusive end rejects March when closing on March 1',
              ["update finance_cost_center_validity set valid_to='2026-03-01' where cost_center='CC-100'"],
              missing, month='2026-03-01', count=6)
        check('start rejects January before activation',
              ["update finance_cost_center_validity set valid_from='2026-02-01' where cost_center='CC-100'"],
              missing, month='2026-01-01', count=6)
        check('gap rejects February in facts AND expected scope',
              ["update finance_cost_center_validity set valid_to='2026-02-01' where cost_center='CC-100'",
               "insert into finance_cost_center_validity values ('CC-100','2026-03-01',NULL)"],
              missing, month='2026-02-01', count=6)
        check('empty validity does not approve existing evidence', ['delete from finance_cost_center_validity'], missing, count=36)
        check('future scope alone is checked independently',
              ["insert into finance_reporting_scope values ('2026-04-01','CC-100','Cloud')"],
              {'missing_or_ambiguous_scope_validity'}, month='2026-04-01', count=1)
        check('late transaction alone outside validity is rejected',
              ["insert into stg_finance_costs values (999,'2026-04-01','CC-100','Cloud',1.00,'Synthetic')"],
              {'missing_or_ambiguous_transaction_validity'}, month='2026-04-01', count=1)
        # Adjacent boundaries, open ends and historical labels do not invent a new amount.
        check('adjacent intervals meet at March 1 without overlap',
              ["update finance_cost_center_validity set valid_to='2026-03-01' where cost_center='CC-100'",
               "insert into finance_cost_center_validity values ('CC-100','2026-03-01','2026-04-01')"], set())
        check('an open-ended center accepts a later declared scope',
              ["insert into finance_reporting_scope values ('2030-01-01','CC-200','Cloud')"], set())
        check('current labels do not rewrite temporal identity',
              ["update finance_cost_centers set cost_center_name='Renamed synthetic unit' where cost_center='CC-100'"], set())
        check('unused future center is allowed with a declared reference',
              ["insert into finance_cost_centers values ('CC-300','Unused future unit')",
               "insert into finance_cost_center_validity values ('CC-300','2027-01-01',NULL)"], set())
        if con.execute(query).fetchall() or con.execute('select * from stg_finance_costs order by record_id').fetchall() != baseline:
            raise RuntimeError('Temporal mutations changed the baseline')
        print('PASS: 20 invalid scenarios detected; 4 valid scenarios accepted; original source attached read-only')

    with tempfile.TemporaryDirectory(prefix='finance-validity-') as directory:
        root = Path(directory)
        shutil.copyfile(PROJECT / 'dbt_project.yml', root / 'dbt_project.yml')
        for folder in ('models', 'seeds', 'tests', 'macros'):
            shutil.copytree(PROJECT / folder, root / folder)
        database = root / 'validity.duckdb'
        profile = 'finance_dbt_lab:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n      threads: 1\n      path: ' + json.dumps(str(database)) + '\n'
        (root / 'profiles.yml').write_text(profile, encoding='utf-8')
        def snapshot():
            with duckdb.connect(str(database), read_only=True) as con:
                return con.execute('select * from main.fct_monthly_costs order by cost_key').fetchall()
        invoke(root, ['build'], True)
        initial = snapshot()
        if len(initial) != 18:
            raise RuntimeError('Expected the 18-group report')
        invoke(root, ['build'], True)
        if snapshot() != initial:
            raise RuntimeError('Same-input rebuild changed financial results')
        path = root / 'seeds/finance_cost_center_validity.csv'
        with path.open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        rows[0]['valid_to'] = '2026-03-01'
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        invoke(root, ['build'], False)
        results = json.loads((root / 'target/run_results.json').read_text(encoding='utf-8'))['results']
        result = next(row for row in results if row['unique_id'] == 'test.finance_dbt_lab.assert_cost_center_validity')
        if result['status'] != 'fail' or result['failures'] != 6:
            raise RuntimeError('Real build must reject exactly six March reference failures')
        print('PASS: repeated real build preserves 18 groups; retroactive closure fails 6 groups in an isolated build')


if __name__ == '__main__':
    main()
