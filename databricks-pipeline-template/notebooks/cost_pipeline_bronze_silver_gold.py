"""Financial cost contract, local acceptance backend and optional Spark/Delta adapter.

Spark/Delta execution requires a configured runtime; local mode uses SQLite.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from pipeline_contract import FIELDS, normalize, run_local_batch


def require_source_fields(columns):
    """Fail closed on missing fields or ambiguous names before any write."""
    if len(columns) != len({column.casefold() for column in columns}):
        raise ValueError("Ambiguous source field names")
    missing = set(FIELDS) - set(columns)
    if missing:
        raise ValueError("Missing source fields: " + ", ".join(sorted(missing)))

def ingest_bronze(spark, source_table, target_path, *, jdbc_options, batch_id,
                  transaction_app_id, transaction_version):
    """An immutable source batch must reuse app ID and version on retry."""
    if not batch_id or not transaction_app_id or transaction_version < 0:
        raise ValueError("Batch ID, stable app ID and nonnegative transaction version required")
    if not {"url", "driver"}.issubset(jdbc_options):
        raise ValueError("Explicit JDBC url and driver are required; inject credentials privately")
    raw = spark.read.format("jdbc").options(**jdbc_options).option("dbtable", source_table).load()
    return append_bronze(raw, source_table, target_path, batch_id=batch_id,
                         transaction_app_id=transaction_app_id, transaction_version=transaction_version)


def append_bronze(raw, source_table, target_path, *, batch_id, transaction_app_id, transaction_version):
    """Write a source snapshot using Delta's idempotent transaction options."""
    if not batch_id or not transaction_app_id or transaction_version < 0:
        raise ValueError("Batch ID, stable app ID and nonnegative transaction version required")
    from pyspark.sql import functions as F
    require_source_fields(raw.columns)
    bronze = raw.select(*(F.col(c).cast("string").alias(c) for c in FIELDS))
    bronze = (bronze.withColumn("_batch_id", F.lit(batch_id))
              .withColumn("_source_table", F.lit(source_table))
              .withColumn("_ingested_at", F.current_timestamp())
              .withColumn("load_date", F.current_date()))
    (bronze.write.format("delta").mode("append").partitionBy("load_date")
     .option("txnAppId", transaction_app_id).option("txnVersion", transaction_version)
     .save(target_path))
    return bronze

def transform_spark(spark, raw):
    """Use the exact same row contract as local acceptance tests, then Spark windows."""
    from pyspark.sql import functions as F, types as T, Window
    require_source_fields(raw.columns)
    invalid_types = [field.name for field in raw.schema.fields
                     if field.name in FIELDS and not isinstance(field.dataType, T.StringType)]
    if invalid_types:
        raise ValueError("Contract input fields must be strings: " + ", ".join(sorted(invalid_types)))
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    # Decimal overflow must fail instead of silently becoming NULL.
    spark.conf.set("spark.sql.ansi.enabled", "true")
    # Make the pure row contract available to Python workers.
    spark.sparkContext.addPyFile(str(HERE / "pipeline_contract.py"))
    schema = T.StructType([T.StructField("record", T.MapType(T.StringType(), T.StringType())),
                           T.StructField("reasons", T.ArrayType(T.StringType())),
                           T.StructField("known_amount", T.DecimalType(18, 2))])
    @F.udf(schema)
    def parse_row(value):
        record, reasons, amount = normalize(value.asDict())
        return record, reasons, amount
    staged = raw.withColumn("_parsed", parse_row(F.struct(*(F.col(c).cast("string").alias(c) for c in FIELDS))))
    for c in (*FIELDS, "row_hash"):
        staged = staged.withColumn("_" + c, F.col("_parsed.record").getItem(c))
    staged = staged.withColumn("_reasons", F.col("_parsed.reasons"))
    valid = staged.where(F.size("_reasons") == 0)
    keys = ["_source_system", "_transaction_id"]
    conflicts = (valid.groupBy(*keys, "_updated_at").agg(F.countDistinct("_row_hash").alias("_versions"))
                 .where("_versions > 1").select(*keys).distinct().withColumn("_conflict", F.lit(True)))
    staged = staged.join(conflicts, keys, "left")
    staged = staged.withColumn("_reasons", F.when(F.col("_conflict"),
                              F.array(F.lit("conflicting_version"))).otherwise(F.col("_reasons")))
    rejected = staged.where(F.size("_reasons") > 0)
    valid = staged.where(F.size("_reasons") == 0)
    window = Window.partitionBy(*keys).orderBy(F.col("_updated_at").desc(), F.col("_row_hash"))
    ranked = valid.withColumn("_rank", F.row_number().over(window))
    winners = ranked.where("_rank = 1")
    accepted = winners.select(
        F.col("_source_system").alias("source_system"), F.col("_transaction_id").alias("transaction_id"),
        F.to_timestamp("_updated_at").alias("updated_at"), F.to_date("_month").alias("month"),
        *(F.col("_" + c).alias(c) for c in ("cost_center", "category", "vendor", "currency")),
        F.col("_parsed.known_amount").alias("amount"), F.col("_row_hash").alias("row_hash"),
        F.to_json(F.struct(*(F.col(c) for c in raw.columns))).alias("source_record"))
    discarded = ranked.where("_rank > 1")
    # One aggregate per disposition: exact BRL cents, and explicit unknown amounts.
    def metrics(frame):
        amount = F.col("_parsed.known_amount")
        result = frame.agg(F.count("*").alias("rows"),
                           F.count(amount).alias("known_rows"),
                           F.sum(amount).alias("amount")).first()
        if result.known_rows and result.amount is None:
            raise RuntimeError("Known amount sum unexpectedly NULL")
        return result.rows, result.rows - result.known_rows, int((result.amount or 0) * 100)

    input_rows, unknown, input_cents = metrics(staged)
    accepted_rows, accepted_unknown, accepted_cents = metrics(winners)
    rejected_rows, rejected_unknown, rejected_cents = metrics(rejected)
    discarded_rows, discarded_unknown, discarded_cents = metrics(discarded)
    if raw.count() != input_rows or input_rows != accepted_rows + rejected_rows + discarded_rows:
        raise RuntimeError("Input row reconciliation failed")
    if input_cents != accepted_cents + rejected_cents + discarded_cents:
        raise RuntimeError("Known input amount reconciliation failed")
    if unknown != rejected_unknown or accepted_unknown or discarded_unknown:
        raise RuntimeError("Unknown amount reconciliation failed")
    report = dict(input_rows=input_rows, accepted_rows=accepted_rows,
                  rejected_rows=rejected_rows, duplicate_or_superseded_rows=discarded_rows,
                  unknown_amount_rows=unknown, known_input_cents=input_cents,
                  accepted_cents=accepted_cents, rejected_cents=rejected_cents,
                  duplicate_or_superseded_cents=discarded_cents)
    return accepted, rejected, discarded, report

def load_silver_cost(spark, bronze_path, silver_path, quarantine_path, *, policy=None,
                     extraction_completed_at=None, evaluated_at=None):
    from delta.tables import DeltaTable
    from pyspark.sql import functions as F
    accepted, rejected, discarded, report = transform_spark(
        spark, spark.read.format("delta").load(bronze_path))
    if policy is not None:
        from release_policy import evaluate_release, ReleaseBlocked
        decision = evaluate_release(report, policy, extraction_completed_at=extraction_completed_at,
                                    evaluated_at=evaluated_at)
        if not decision["approved"]:
            raise ReleaseBlocked(decision)
        report = {**report, "release_decision": decision}
    table = None
    join = "t.source_system = s.source_system AND t.transaction_id = s.transaction_id"
    if DeltaTable.isDeltaTable(spark, silver_path):
        table = DeltaTable.forPath(spark, silver_path)
        current = table.toDF()
        # Full Bronze history can quarantine a previously accepted key; do not
        # silently carry the old Silver fact into a new Gold publication.
        conflicts = (rejected.where(F.array_contains("_reasons", "conflicting_version"))
                     .select(F.col("_source_system").alias("source_system"),
                             F.col("_transaction_id").alias("transaction_id")).distinct())
        if current.join(conflicts, ["source_system", "transaction_id"], "inner").limit(1).count():
            raise ValueError("Conflicting Bronze history against persisted Silver; publication blocked")
        collisions = current.alias("t").join(accepted.alias("s"), F.expr(join)).where(
            "t.updated_at = s.updated_at AND t.row_hash <> s.row_hash")
        if collisions.limit(1).count():
            raise ValueError("Conflicting version against persisted Silver")
    # Full snapshots, written only after checking persisted fact conflicts.
    rejected.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(quarantine_path)
    discarded.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(quarantine_path + "_superseded")
    if table is not None:
        (table.alias("t").merge(accepted.alias("s"), join)
         .whenMatchedUpdateAll(condition="s.updated_at > t.updated_at")
         .whenNotMatchedInsertAll().execute())
    else:
        accepted.write.format("delta").mode("errorifexists").save(silver_path)
    return spark.read.format("delta").load(silver_path), report

def build_gold_aggregates(spark, silver_path, gold_path):
    from pyspark.sql import functions as F
    spark.conf.set("spark.sql.ansi.enabled", "true")
    silver = spark.read.format("delta").load(silver_path)
    required = ("source_system", "transaction_id", "month", "cost_center", "category", "currency", "amount")
    from pyspark.sql import types as T
    if not set(required).issubset(silver.columns):
        raise ValueError("Silver schema missing required Gold fields")
    if silver.schema["amount"].dataType != T.DecimalType(18, 2):
        raise ValueError("Silver amount must be Decimal(18,2)")
    if silver.where(F.col("currency") != "BRL").limit(1).count() or silver.dropna(subset=list(required)).count() != silver.count():
        raise ValueError("Silver contains null required fields or unsupported currency")
    if silver.groupBy("source_system", "transaction_id").count().where("count > 1").limit(1).count():
        raise ValueError("Silver contains duplicate transaction keys")
    monthly = silver.groupBy("month", "cost_center", "category").agg(
        F.sum("amount").alias("total_amount"), F.count("*").alias("transaction_count"))
    source = silver.agg(F.sum("amount").alias("total"), F.count("*").alias("rows")).first()
    target = monthly.agg(F.sum("total_amount").alias("total"), F.sum("transaction_count").alias("rows")).first()
    if source.total != target.total or source.rows != (target.rows or 0):
        raise RuntimeError("Silver/Gold monetary or row reconciliation failed")
    monthly.write.format("delta").mode("overwrite").save(gold_path)
    return monthly

def release_delta_snapshot(spark, bronze_path, silver_path, quarantine_path, gold_path, *,
                           policy, extraction_completed_at, evaluated_at):
    """Supported controlled release entry point; low-level functions remain reusable.

    Caller must supply the trusted completion timestamp for the immutable Bronze
    snapshot and serialize writers. Cross-table Delta commits are not atomic.
    """
    from release_policy import ReleasePolicy
    if not isinstance(policy, ReleasePolicy):
        raise ValueError("Explicit release policy required")
    _, report = load_silver_cost(spark, bronze_path, silver_path, quarantine_path,
                                 policy=policy, extraction_completed_at=extraction_completed_at,
                                 evaluated_at=evaluated_at)
    monthly = build_gold_aggregates(spark, silver_path, gold_path)
    return monthly, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--batch-id", required=True)
    args = parser.parse_args(argv)
    with args.csv.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        require_source_fields(reader.fieldnames or [])
        records = list(reader)
    print(json.dumps(run_local_batch(args.database, records, args.batch_id), indent=2))

if __name__ == "__main__":
    main()
