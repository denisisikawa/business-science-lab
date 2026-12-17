"""Run a local finance evidence demo, or emit SQL for an isolated Databricks lab."""

import argparse
import json
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
METRICS = ("forecast_brl", "actual_brl", "variance_brl", "timing_brl",
           "recurring_brl", "unclassified_brl")
REPORT = """
SELECT COUNT(*) AS row_count,
       SUM(forecast_brl) AS forecast_brl,
       SUM(actual_brl) AS actual_brl,
       SUM(actual_brl - forecast_brl) AS variance_brl,
       SUM(CASE WHEN driver_status = 'timing' THEN actual_brl - forecast_brl ELSE 0 END) AS timing_brl,
       SUM(CASE WHEN driver_status = 'recurring' THEN actual_brl - forecast_brl ELSE 0 END) AS recurring_brl,
       SUM(CASE WHEN driver_status = 'unclassified' THEN actual_brl - forecast_brl ELSE 0 END) AS unclassified_brl
FROM cloud_opex_facts
WHERE period = ?
"""

def local_report(period):
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", period):
        raise ValueError("Use a YYYY-MM period.")
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript((HERE / "facts.sql").read_text(encoding="utf-8"))
        row = dict(db.execute(REPORT, (period,)).fetchone())
        sources = [
            dict(source) for source in db.execute(
                "SELECT approved_evidence_id, approved_evidence_note, driver_status, actual_brl - forecast_brl AS variance_brl "
                "FROM cloud_opex_facts WHERE period = ? AND approved_evidence_id IS NOT NULL "
                "ORDER BY approved_evidence_id", (period,)
            )
        ]
    if not row.pop("row_count"):
        return {"period": period, "status": "no_data", "metrics_brl": None,
                "approved_source_records": []}
    assert row["variance_brl"] == sum(row[x] for x in METRICS[-3:])
    return {"period": period, "status": "synthetic_local",
            "metrics_brl": row, "approved_source_records": sources,
            "decision": "Review recurring drivers; do not automatically update the forecast."}

def databricks_sql(catalog, schema):
    for identifier in (catalog, schema):
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", identifier):
            raise ValueError("Use lowercase catalog/schema identifiers.")
    if not schema.startswith("lab_"):
        raise ValueError("Use a dedicated existing lab_ schema.")
    prefix = f"{catalog}.{schema}.unity_demo_"
    fact = prefix + "cloud_opex_facts"
    metrics = prefix + "cloud_opex_metrics"
    base = (HERE / "facts.sql").read_text(encoding="utf-8")
    base = base.replace("CREATE TEMP VIEW cloud_opex_facts", f"CREATE VIEW {fact}", 1)
    measures = {
        "forecast_brl": "SUM(forecast_brl)",
        "actual_brl": "SUM(actual_brl)",
        "variance_brl": "SUM(actual_brl - forecast_brl)",
    }
    for key in ("timing", "recurring", "unclassified"):
        measures[key + "_brl"] = (
            f"SUM(CASE WHEN driver_status = '{key}' THEN actual_brl - forecast_brl ELSE 0 END)"
        )
    yaml = "\n".join(f'  - name: {name}\n    expr: "{expr}"' for name, expr in measures.items())
    cols = ", ".join(f"MEASURE({name}) AS {name}" for name in measures)
    return (
        "-- Use only in an approved non-production workspace with an empty lab namespace.\n"
        + base + f"\nCREATE VIEW {metrics} WITH METRICS LANGUAGE YAML AS\n$$\n"
        + f"version: 1.1\nsource: {fact}\n"
        + "fields:\n  - name: period\n    expr: period\nmeasures:\n"
        + yaml + f"\n$$;\n\nSELECT period, {cols}\n"
        + f"FROM {metrics}\nWHERE period = '2026-11'\nGROUP BY period;\n"
        + f"\n-- Approved source record IDs for the narratives; check access separately.\n"
        + f"SELECT period, cost_bucket, approved_evidence_id, approved_evidence_note, driver_status\n"
        + f"FROM {fact} WHERE period = '2026-11' AND approved_evidence_id IS NOT NULL\n"
        + "ORDER BY approved_evidence_id;\n"
    )

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    local = sub.add_parser("local")
    local.add_argument("--period", required=True)
    sql = sub.add_parser("emit-databricks-sql")
    sql.add_argument("--catalog", required=True)
    sql.add_argument("--schema", required=True)
    args = parser.parse_args()
    try:
        if args.mode == "local":
            print(json.dumps(local_report(args.period), indent=2))
        else:
            print(databricks_sql(args.catalog, args.schema), end="")
    except ValueError as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
