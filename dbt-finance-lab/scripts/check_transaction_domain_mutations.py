"""Exercise the compiled monthly transaction domain control in memory only."""
import json
from pathlib import Path
import duckdb

PROJECT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((PROJECT / 'target/manifest.json').read_text(encoding='utf-8'))
    node = manifest['nodes']['model.finance_dbt_lab.stg_finance_costs']
    query = (PROJECT / 'target/compiled/finance_dbt_lab/tests/assert_finance_transaction_domains.sql').read_text(encoding='utf-8')
    schema = node['schema'].replace('"', '""')
    with duckdb.connect(':memory:') as con:
        con.execute('attach ? as source (read_only)', [str(PROJECT / 'finance_lab.duckdb')])
        con.execute('create table transactions as select * from source."' + schema + '".stg_finance_costs')
        query = query.replace(node['relation_name'], 'transactions')
        baseline = con.execute('select * from transactions order by record_id').fetchall()
        if not baseline or con.execute(query).fetchall():
            raise RuntimeError('Expected nonempty valid baseline')
        cases = [
            ('empty cost center', "cost_center=''"),
            ('whitespace source', "source_system='   '"),
            ('empty category', "category=''"),
            ('non-month-start period', "month=date '2026-01-15'"),
            ('zero transaction identifier', 'record_id=0'),
            ('negative transaction identifier', 'record_id=-1'),
            ('null source', 'source_system=null'),
        ]
        for label, assignment in cases:
            con.execute('begin transaction')
            try:
                con.execute('update transactions set ' + assignment + ' where record_id=1')
                if len(con.execute(query).fetchall()) != 1:
                    raise RuntimeError('Expected exactly one domain failure: ' + label)
                print('PASS: detected ' + label)
            finally:
                con.execute('rollback')
        # This scenario accepts arbitrary nonblank source labels, not a closed vendor list.
        con.execute("update transactions set source_system='Synthetic New Source' where record_id=1")
        if con.execute(query).fetchall():
            raise RuntimeError('A nonblank source label should remain valid')
        con.execute('delete from transactions')
        con.executemany('insert into transactions values (?, ?, ?, ?, ?, ?)', baseline)
        if con.execute(query).fetchall() or con.execute('select * from transactions order by record_id').fetchall() != baseline:
            raise RuntimeError('Baseline not restored')
        print('PASS: nonblank new source accepted; seven mutations detected; source database read-only')


if __name__ == '__main__':
    main()
