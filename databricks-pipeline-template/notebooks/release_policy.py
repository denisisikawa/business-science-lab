"""Pure, fail-closed operational release policy for synthetic finance pipelines.

The caller supplies trusted extraction completion and evaluation timestamps.
This module performs no wall-clock reads or cloud-side actions.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class ReleasePolicy:
    max_snapshot_age_seconds: int
    min_accepted_rows: int
    max_rejected_basis_points: int
    max_unknown_amount_rows: int

    def __post_init__(self):
        for field in ("max_snapshot_age_seconds", "min_accepted_rows",
                      "max_rejected_basis_points", "max_unknown_amount_rows"):
            value = getattr(self, field)
            if type(value) is not int or value < 0:
                raise ValueError(f"{field} must be a nonnegative integer")
        if self.max_rejected_basis_points > 10000:
            raise ValueError("Rejected basis points cannot exceed 10000")


class ReleaseBlocked(ValueError):
    def __init__(self, decision):
        self.decision = decision
        super().__init__('Release blocked: ' + ', '.join(decision['reasons']))


def evaluate_release(report, policy, *, extraction_completed_at, evaluated_at):
    """Return reasons and metrics; no implicit SLA or unverified data freshness."""
    if not isinstance(policy, ReleasePolicy):
        raise ValueError("Explicit release policy required")
    for stamp in (extraction_completed_at, evaluated_at):
        if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
            raise ValueError("Explicit timezone-aware timestamps required")
    counts = ("input_rows", "accepted_rows", "rejected_rows",
              "duplicate_or_superseded_rows", "unknown_amount_rows")
    money = ("known_input_cents", "accepted_cents", "rejected_cents",
             "duplicate_or_superseded_cents")
    for key in counts + money:
        if type(report.get(key)) is not int or (key in counts and report[key] < 0):
            raise ValueError(f"Missing or invalid report metric: {key}")
    if report["input_rows"] != sum(report[key] for key in counts[1:4]):
        raise ValueError("Report row reconciliation failed")
    if report["known_input_cents"] != sum(report[key] for key in money[1:]):
        raise ValueError("Report monetary reconciliation failed")
    if report["unknown_amount_rows"] > report["rejected_rows"]:
        raise ValueError("Unknown amount rows exceed rejected rows")
    age = evaluated_at.astimezone(timezone.utc) - extraction_completed_at.astimezone(timezone.utc)
    reasons = []
    if age < timedelta(0):
        reasons.append("future_extraction_timestamp")
    elif age > timedelta(seconds=policy.max_snapshot_age_seconds):
        reasons.append("stale_snapshot")
    if report["accepted_rows"] < policy.min_accepted_rows:
        reasons.append("insufficient_accepted_rows")
    if report["rejected_rows"] * 10000 > report["input_rows"] * policy.max_rejected_basis_points:
        reasons.append("rejection_rate_exceeded")
    if report["unknown_amount_rows"] > policy.max_unknown_amount_rows:
        reasons.append("unknown_amount_limit_exceeded")
    return {"approved": not reasons, "reasons": reasons,
            "snapshot_age_seconds": age.total_seconds(),
            "input_rows": report["input_rows"], "accepted_rows": report["accepted_rows"],
            "rejected_rows": report["rejected_rows"], "unknown_amount_rows": report["unknown_amount_rows"],
            "rejection_rate_basis_points": (report["rejected_rows"] * 10000 / report["input_rows"]
                                            if report["input_rows"] else None)}
