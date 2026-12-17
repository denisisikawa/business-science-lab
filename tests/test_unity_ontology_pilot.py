import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "ai-agent-fpa-query/ontology-pilot/pilot.py"
spec = importlib.util.spec_from_file_location("unity_ontology_pilot", SCRIPT)
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


class UnityOntologyPilotTest(unittest.TestCase):
    def test_cli_reconciles_november_and_separates_pending_evidence(self):
        proc = subprocess.run([sys.executable, str(SCRIPT), "local", "--period", "2026-11"],
                              check=True, text=True, capture_output=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out["metrics_brl"], {
            "forecast_brl": 42000, "actual_brl": 49200, "variance_brl": 7200,
            "timing_brl": 2400, "recurring_brl": 3600, "unclassified_brl": 1200,
        })
        self.assertEqual([x["approved_evidence_id"] for x in out["approved_source_records"]],
                         ["EV-01", "EV-02"])

    def test_timing_reversal_is_not_recurring_savings(self):
        out = pilot.local_report("2026-12")
        self.assertEqual(out["metrics_brl"]["variance_brl"], -2400)
        self.assertEqual(out["metrics_brl"]["timing_brl"], -2400)
        self.assertEqual(out["metrics_brl"]["recurring_brl"], 0)

    def test_absence_is_not_zero(self):
        self.assertEqual(pilot.local_report("2027-01")["status"], "no_data")
        self.assertIsNone(pilot.local_report("2027-01")["metrics_brl"])

    def test_rejects_ambiguous_periods(self):
        for value in ("Nov", "2026-13", "2026-1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                pilot.local_report(value)

    def test_sql_is_non_overwriting_and_uses_one_fixture(self):
        sql = pilot.databricks_sql("demo", "lab_ontology")
        self.assertIn("CREATE VIEW demo.lab_ontology.unity_demo_cloud_opex_facts", sql)
        self.assertIn("WITH METRICS LANGUAGE YAML", sql)
        self.assertIn("MEASURE(unclassified_brl)", sql)
        self.assertNotIn("OR REPLACE", sql)
        self.assertNotIn("DROP ", sql)
        for catalog, schema in (("demo", "prod"), ("demo; invalid", "lab_test")):
            with self.subTest(catalog=catalog, schema=schema), self.assertRaises(ValueError):
                pilot.databricks_sql(catalog, schema)
