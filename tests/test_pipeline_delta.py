"""Actual OSS Delta log and MERGE integration, with synthetic local snapshots."""
import os
import json
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

pytestmark = pytest.mark.skipif(os.getenv("RUN_DELTA_TESTS") != "1",
                                reason="Requires local Delta Lake, Spark and Java")
HERE = Path(__file__).resolve().parents[1] / "databricks-pipeline-template/notebooks"


def test_delta_medallion_replay_revision_quarantine_and_gold(tmp_path):
    from delta import configure_spark_with_delta_pip
    from delta.tables import DeltaTable
    from pyspark.sql import SparkSession
    sys.path.insert(0, str(HERE))
    import cost_pipeline_bronze_silver_gold as pipeline
    from release_policy import ReleasePolicy, ReleaseBlocked

    builder = (SparkSession.builder.master("local[2]").appName("delta-reliability")
               .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
               .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
               .config("spark.sql.shuffle.partitions", "2")
               .config("spark.databricks.delta.snapshotPartitions", "2")
               .config("spark.ui.enabled", "false"))
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    bronze, silver, quarantine, gold = (str(tmp_path / name) for name in ("bronze", "silver", "quarantine", "gold"))
    base = dict(source_system="erp", transaction_id="T1", updated_at="2025-02-01T00:00:00Z",
                month="2025-01-01", cost_center="CC1", category="cloud",
                vendor="vendor", currency="BRL", amount="100.00")

    def append(rows, version):
        pipeline.append_bronze(spark.createDataFrame(rows), "synthetic", bronze,
                               batch_id=f"batch-{version}", transaction_app_id="finance-integration",
                               transaction_version=version)

    def current():
        return {r.transaction_id: r.amount for r in spark.read.format("delta").load(silver).collect()}

    def published():
        return {(r.cost_center, r.category): (r.total_amount, r.transaction_count)
                for r in spark.read.format("delta").load(gold).collect()}

    try:
        initial = [base, base | {"transaction_id": "CREDIT", "amount": "-20.25"},
                   base | {"transaction_id": "BAD", "currency": "USD"}]
        append(initial, 1)
        append(initial, 1)
        assert DeltaTable.isDeltaTable(spark, bronze)
        assert spark.read.format("delta").load(bronze).count() == 3
        _, report = pipeline.load_silver_cost(spark, bronze, silver, quarantine)
        assert report["accepted_cents"] == 7975 and report["unknown_amount_rows"] == 1
        assert spark.read.format("delta").load(quarantine).count() == 1
        pipeline.build_gold_aggregates(spark, silver, gold)
        assert published() == {("CC1", "CLOUD"): (Decimal("79.75"), 2)}

        revised = [base | {"updated_at": "2025-03-01T00:00:00Z", "amount": "120.00"},
                   base | {"updated_at": "2025-01-01T00:00:00Z", "amount": "10.00"},
                   base | {"transaction_id": "T2", "cost_center": "CC2", "amount": "50.00"}]
        append(revised, 2)
        pipeline.load_silver_cost(spark, bronze, silver, quarantine)
        assert current() == {"T1": Decimal("120.00"), "CREDIT": Decimal("-20.25"), "T2": Decimal("50.00")}
        pipeline.build_gold_aggregates(spark, silver, gold)
        expected = {("CC1", "CLOUD"): (Decimal("99.75"), 2), ("CC2", "CLOUD"): (Decimal("50.00"), 1)}
        assert published() == expected
        assert spark.read.format("delta").load(quarantine + "_superseded").count() == 2
        # Same complete Bronze snapshot -> no double-counted facts or Gold totals.
        now = datetime(2025, 3, 1, tzinfo=timezone.utc)
        policy = ReleasePolicy(3600, 1, 2000, 1)
        def versions():
            return [DeltaTable.forPath(spark, path).history(1).first().version
                    for path in (silver, quarantine, gold)]
        before = versions()
        with pytest.raises(ReleaseBlocked, match="stale_snapshot") as blocked:
            pipeline.release_delta_snapshot(spark, bronze, silver, quarantine, gold,
                policy=policy, extraction_completed_at=now-timedelta(hours=2), evaluated_at=now)
        after_block = versions()
        assert after_block == before and published() == expected
        _, release = pipeline.release_delta_snapshot(spark, bronze, silver, quarantine, gold,
            policy=policy, extraction_completed_at=now-timedelta(minutes=10), evaluated_at=now)
        assert release["release_decision"]["approved"]
        assert published() == expected

        # Gold publication must fail on a corrupted duplicate Silver key.
        corrupt = str(tmp_path / "corrupt-silver")
        facts = spark.read.format("delta").load(silver)
        facts.unionByName(facts.limit(1)).write.format("delta").save(corrupt)
        with pytest.raises(ValueError, match="duplicate transaction keys"):
            pipeline.build_gold_aggregates(spark, corrupt, gold)
        assert published() == expected

        # Conflicting historical payload for an already published key blocks new release.
        append([base | {"amount": "999.00"}], 3)
        with pytest.raises(ValueError, match="publication blocked"):
            pipeline.load_silver_cost(spark, bronze, silver, quarantine)
        assert current()["T1"] == Decimal("120.00")
        assert published() == expected
        final_gold = published()
        evidence = {
            "schema_version": "1.0.0",
            "scope": "synthetic-local-oss-delta",
            "initial_reconciliation": report,
            "approved_release": release,
            "blocked_release": blocked.value.decision,
            "unchanged_table_versions_after_block": after_block == before,
            "gold_groups": len(final_gold),
            "gold_total_cents": sum(int(total * 100) for total, count in final_gold.values()),
            "gold_transaction_count": sum(count for total, count in final_gold.values()),
        }
        # Test the serialization even when running outside CI. Export only
        # aggregate synthetic metrics, never raw rows or transaction identifiers.
        encoded = json.dumps(evidence, indent=2, sort_keys=True, allow_nan=False)
        assert json.loads(encoded) == evidence
        destination = os.getenv("DELTA_EVIDENCE_PATH")
        if destination:
            Path(destination).write_text(encoded + "\n", encoding="utf-8")
    finally:
        spark.stop()
