from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "databricks-pipeline-template/notebooks"))
from release_policy import ReleasePolicy, evaluate_release

NOW = datetime(2025, 3, 1, tzinfo=timezone.utc)
POLICY = ReleasePolicy(3600, 1, 500, 0)
REPORT = dict(input_rows=100, accepted_rows=93, rejected_rows=5, duplicate_or_superseded_rows=2,
              unknown_amount_rows=0, known_input_cents=10000, accepted_cents=9000,
              rejected_cents=500, duplicate_or_superseded_cents=500)


def decision(report=REPORT, age=3600, policy=POLICY):
    return evaluate_release(report, policy, extraction_completed_at=NOW-timedelta(seconds=age), evaluated_at=NOW)


def test_exact_thresholds_pass():
    result = decision()
    assert result["approved"] and result["rejection_rate_basis_points"] == 500


@pytest.mark.parametrize("age,reason", [(3600.000001, "stale_snapshot"), (-1, "future_extraction_timestamp")])
def test_freshness_boundaries(age, reason):
    assert decision(age=age)["reasons"] == [reason]


def test_rejected_and_unknown_thresholds_block():
    report = REPORT | dict(accepted_rows=92, rejected_rows=6, unknown_amount_rows=1)
    assert set(decision(report)["reasons"]) == {"rejection_rate_exceeded", "unknown_amount_limit_exceeded"}


def test_empty_snapshot_blocks():
    empty = {k: 0 for k in REPORT}
    result = decision(empty)
    assert result["reasons"] == ["insufficient_accepted_rows"]
    assert result["rejection_rate_basis_points"] is None


@pytest.mark.parametrize("change", [dict(input_rows=99), dict(known_input_cents=9999),
                                    dict(unknown_amount_rows=6), dict(accepted_rows=True),
                                    dict(rejected_rows=-1), dict(accepted_cents=None)])
def test_bad_report_fails_closed(change):
    with pytest.raises(ValueError):
        decision(REPORT | change)


def test_naive_timestamp_not_accepted():
    with pytest.raises(ValueError, match="timezone"):
        evaluate_release(REPORT, POLICY, extraction_completed_at=NOW.replace(tzinfo=None), evaluated_at=NOW)


@pytest.mark.parametrize("values", [(0, -1, 0, 0), (0, 1, 10001, 0), (0, 1, 0, True)])
def test_invalid_policy_rejected(values):
    with pytest.raises(ValueError):
        ReleasePolicy(*values)
