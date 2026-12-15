"""Read-only billing and invoice-to-journal control report over the synthetic CSV contract."""
import argparse
import json
from pathlib import Path

from sandbox_engine import reconcile_all


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Directory containing the seven CSV datasets")
    parser.add_argument("--fail-on-exceptions", action="store_true", help="Exit 1 for findings or no invoice evidence; input errors exit 2")
    args = parser.parse_args()
    try:
        result = reconcile_all(args.input)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    report = {"control_contract": result["journal"]["control_contract"], "amount_unit": result["journal"]["amount_unit"], **result}
    print(json.dumps(report, sort_keys=True, indent=2))
    needs_review = bool(result["rows"] or result["journal"]["rows"]) or result["journal"]["status"] == "NO_INVOICES"
    return int(args.fail_on_exceptions and needs_review)


if __name__ == "__main__":
    raise SystemExit(main())
