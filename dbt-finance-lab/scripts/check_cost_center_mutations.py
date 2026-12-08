"""Exercise independent cost-center references using compiled SQL in memory."""
import json
from pathlib import Path
import duckdb

PROJECT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((PROJECT / 'target/manifest.json').read_text(encoding='utf-8'))
    query = (PROJECT / 'target/compiled/finance_dbt_lab/tests/assert_cost_center_references.sql').read_text(encoding='utf-8')
    with duckdb.connect(':memory:') as con:
        con.execute('attach ? as source (read_only)', [str(PROJECT / 'finance_lab.duckdb')])
        for name, kind in [('finance_cost_centers', 'seed'), ('finance_reporting_scope', 'seed'), ('stg_finance_costs', 'model')]:
            node = manifest['nodes'][kind + '.finance_dbt_lab.' + name]
            schema = node['schema'].replace('"', '""')
            con.execute('create table ' + name + ' as select * from source."' + schema + '"."' + name + '"')
            query = query.replace(node['relation_name'], name)
        if con.execute(query).fetchall():
            raise RuntimeError('Baseline has reference failures')
        cases = [
            ('unknown transaction center', ["update stg_finance_costs set cost_center='CC-UNKNOWN' where record_id=1"], {'unknown_transaction_center'}),
            ('unknown reporting center', ["update finance_reporting_scope set cost_center='CC-UNKNOWN' where cost_center='CC-100'"], {'unknown_reporting_center'}),
            ('same unknown center in facts and scope', ["update stg_finance_costs set cost_center='CC-UNKNOWN' where cost_center='CC-100'", "update finance_reporting_scope set cost_center='CC-UNKNOWN' where cost_center='CC-100'"], {'unknown_transaction_center', 'unknown_reporting_center'}),
            ('duplicate catalog key', ['insert into finance_cost_centers select * from finance_cost_centers limit 1'], {'invalid_catalog'}),
            ('blank label', ["update finance_cost_centers set cost_center_name=' ' where cost_center='CC-100'"], {'invalid_catalog'}),
            ('padded key', ["update finance_cost_centers set cost_center=' CC-100 ' where cost_center='CC-100'"], {'invalid_catalog', 'unknown_transaction_center', 'unknown_reporting_center'}),
            ('empty catalog', ['delete from finance_cost_centers'], {'unknown_transaction_center', 'unknown_reporting_center'}),
        ]
        for label, statements, expected in cases:
            con.execute('begin transaction')
            try:
                for statement in statements:
                    con.execute(statement)
                actual = {r[0] for r in con.execute(query).fetchall()}
                if actual != expected:
                    raise RuntimeError('Unexpected diagnostic categories: ' + label)
                print('PASS: detected ' + label)
            finally:
                con.execute('rollback')
        con.execute('begin transaction')
        try:
            con.execute("update finance_cost_centers set cost_center_name='Renamed synthetic unit' where cost_center='CC-100'")
            con.execute("insert into finance_cost_centers values ('CC-300', 'Approved unused synthetic unit')")
            if con.execute(query).fetchall():
                raise RuntimeError('Valid labels and an unused approved center must be permitted')
        finally:
            con.execute('rollback')
        if con.execute(query).fetchall():
            raise RuntimeError('Baseline not restored')
        print('PASS: seven corruptions detected; valid catalog changes accepted; source database read-only')


if __name__ == '__main__':
    main()
