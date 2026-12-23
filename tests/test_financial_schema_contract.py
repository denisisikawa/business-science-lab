"""Versioned source schema and fail-closed header checks."""
import importlib.util
import json
from pathlib import Path
import sys

import pytest

BASE = Path(__file__).resolve().parents[1] / "databricks-pipeline-template"
sys.path.insert(0, str(BASE / "notebooks"))
from pipeline_contract import FIELDS, CATEGORIES, CONTRACT_VERSION
from cost_pipeline_bronze_silver_gold import require_source_fields


def test_versioned_manifest_matches_executable_source_contract():
    manifest = json.loads((BASE / "standards/financial-cost-contract.v1.json").read_text())
    assert manifest["version"] == CONTRACT_VERSION == "1.0.0"
    assert tuple(manifest["input"]["required_fields"]) == FIELDS
    assert set(manifest["silver"]["categories"]) == CATEGORIES
    assert manifest["silver"]["amount_type"] == "decimal(18,2)"
    assert manifest["silver"]["key"] == ["source_system", "transaction_id"]
    assert manifest["gold"]["grain"] == ["month", "cost_center", "category"]


@pytest.mark.parametrize("field", FIELDS)
def test_missing_required_field_is_breaking(field):
    with pytest.raises(ValueError, match="Missing source fields"):
        require_source_fields([f for f in FIELDS if f != field])


@pytest.mark.parametrize("extra", ["amount", "AMOUNT", "source_SYSTEM"])
def test_ambiguous_header_is_rejected(extra):
    with pytest.raises(ValueError, match="Ambiguous source field"):
        require_source_fields([*FIELDS, extra])


def test_additive_metadata_and_column_order_allowed():
    require_source_fields(["source_hint", *reversed(FIELDS)])
