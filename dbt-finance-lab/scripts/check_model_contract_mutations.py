"""Prove dbt itself rejects incompatible output changes in an isolated temp project."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import duckdb

PROJECT=Path(__file__).resolve().parents[1]

def invoke(root, arguments, success):
    runner='from dbt.cli.main import dbtRunner; import sys; r=dbtRunner().invoke(sys.argv[1:]); sys.exit(0 if r.success else 1)'
    env=dict(os.environ, DBT_SEND_ANONYMOUS_USAGE_STATS='false')
    result=subprocess.run([sys.executable,'-c',runner,*arguments,'--profiles-dir',str(root)],cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    if (result.returncode==0)!=success:
        raise RuntimeError('Unexpected dbt outcome: '+result.stdout[-2500:]+result.stderr[-1000:])
    return result

def main():
    with tempfile.TemporaryDirectory(prefix='finance-dbt-contract-') as directory:
        root=Path(directory)
        shutil.copyfile(PROJECT/'dbt_project.yml',root/'dbt_project.yml')
        for folder in ('models','seeds','tests','macros'):
            shutil.copytree(PROJECT/folder,root/folder)
        database=root/'contracts.duckdb'
        profile='finance_dbt_lab:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n      threads: 1\n      path: '+json.dumps(str(database))+'\n'
        (root/'profiles.yml').write_text(profile,encoding='utf-8')
        invoke(root,['seed'],True)
        invoke(root,['run','--select','+fct_monthly_costs'],True)
        def snapshot():
            with duckdb.connect(str(database),read_only=True) as connection:
                return connection.execute('select * from main.fct_monthly_costs order by cost_key').fetchall()
        baseline=snapshot()
        if len(baseline)!=18:
            raise RuntimeError('Expected the 18-group synthetic baseline')
        model=root/'models/marts/fct_monthly_costs.sql'
        original=model.read_text(encoding='utf-8')
        mutations={
            'renamed monetary column':original.replace('as total_amount_brl','as unexpected_amount_brl'),
            'decimal changed to double':original.replace('cast(sum(amount_brl) as decimal(18, 2))','cast(sum(amount_brl) as double)'),
            'unexpected output column':original.replace('count(*) as transaction_count','count(*) as transaction_count, 1 as unexpected_column'),
        }
        for label,sql in mutations.items():
            if sql==original:
                raise RuntimeError('Mutation did not change SQL: '+label)
            model.write_text(sql,encoding='utf-8')
            invoke(root,['run','--select','fct_monthly_costs'],False)
            artifact=json.loads((root/'target/run_results.json').read_text(encoding='utf-8'))
            errors=[r for r in artifact['results'] if r['unique_id']=='model.finance_dbt_lab.fct_monthly_costs' and r['status']=='error']
            if len(errors)!=1 or 'contract' not in errors[0].get('message','').lower():
                raise RuntimeError('Failure was not an enforced model-contract rejection: '+label)
            if snapshot()!=baseline:
                raise RuntimeError('Rejected model changed the previously built mart')
            print('PASS: dbt rejected '+label+'; prior mart unchanged')
        model.write_text(original,encoding='utf-8')
        invoke(root,['run','--select','fct_monthly_costs'],True)
        if snapshot()!=baseline:
            raise RuntimeError('Restored model differs from baseline')
        print('PASS: restored model builds; all writes were confined to the temporary project')

if __name__=='__main__':
    main()
