"""Opt-in Spark contract test; no claim of Databricks/Delta deployment."""
import importlib.util
import os
from pathlib import Path
import sys
import pytest

pytestmark = pytest.mark.skipif(os.getenv('RUN_SPARK_TESTS') != '1', reason='Requires Spark and Java 17')

def test_spark_typed_contract_matches_reference():
    from pyspark.sql import SparkSession
    here = Path(__file__).resolve().parents[1] / 'databricks-pipeline-template/notebooks'
    sys.path.insert(0, str(here))
    spec = importlib.util.spec_from_file_location('cost_pipeline', here / 'cost_pipeline_bronze_silver_gold.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    from pipeline_contract import FIELDS, transform_records
    base = dict(source_system='erp', transaction_id='1', updated_at='2025-02-01T00:00:00Z',
                month='2025-01-01', cost_center=' CC1 ', category='cloud', vendor='vendor', currency='BRL', amount='100.00')
    rows = [base, base.copy(), base | {'transaction_id': '2'},
            base | {'transaction_id': '3', 'amount': '-20.25'},
            base | {'transaction_id': '4', 'amount': 'NaN'},
            base | {'transaction_id': '5', 'currency': 'USD'},
            base | {'updated_at': '2025-01-01T00:00:00Z', 'amount': '90.00'},
            base | {'transaction_id': '6', 'amount': '-0.00'},
            base | {'transaction_id': '6', 'amount': '+0'},
            base | {'transaction_id': '7', 'category': 'invalid', 'amount': '-2.10'},
            base | {'transaction_id': '8', 'amount': '3.00'},
            base | {'transaction_id': '8', 'amount': '4.00'},
            base | {'transaction_id': '9', 'amount': None},
            base | {'source_system': 'other'},
            base | {'updated_at': '2025-01-31T21:00:00-03:00'}]
    spark = SparkSession.builder.master('local[2]').appName('financial-contract-test').getOrCreate()
    try:
        accepted, rejected, discarded, report = module.transform_spark(spark, spark.createDataFrame(rows))
        reference = transform_records(rows)
        expected = reference['report']
        for key in ('input_rows', 'accepted_rows', 'rejected_rows',
                    'unknown_amount_rows', 'known_input_cents', 'accepted_cents', 'rejected_cents'):
            assert report[key] == expected[key], key
        for field in ('rows', 'cents'):
            assert report['duplicate_or_superseded_' + field] == (
                expected['duplicates_' + field] + expected['superseded_' + field])
        assert str(accepted.schema['amount'].dataType) == 'DecimalType(18,2)'
        actual = {(r.source_system, r.transaction_id): (int(r.amount * 100), r.row_hash)
                  for r in accepted.collect()}
        wanted = {(e['row']['source_system'], e['row']['transaction_id']):
                  (e['cents'], e['row']['row_hash']) for e in reference['accepted']}
        assert actual == wanted
        assert rejected.count() == report['rejected_rows']
        assert discarded.count() == report['duplicate_or_superseded_rows']
        with pytest.raises(ValueError, match='Missing source fields'):
            module.transform_spark(spark, spark.createDataFrame(rows).drop('currency'))
        from pyspark.sql import functions as F
        with pytest.raises(ValueError, match="must be strings"):
            module.transform_spark(spark, spark.createDataFrame(rows).withColumn("amount", F.lit(1)))
        empty = spark.createDataFrame([], spark.createDataFrame(rows).schema)
        _, _, _, empty_report = module.transform_spark(spark, empty)
        assert all(value == 0 for value in empty_report.values())
    finally:
        spark.stop()
