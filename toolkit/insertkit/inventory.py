"""Count reconciliation for one storage configuration. Standard library only."""

from collections import Counter
import csv
from pathlib import Path


def _rows(path, columns):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        missing = set(columns) - set(rows.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing {sorted(missing)}")
        for n, row in enumerate(rows, 2):
            if not all((row.get(col) or "").strip() for col in columns):
                raise ValueError(f"{path}:{n}: missing required field")
            if int(row["qty"]) < 1:
                raise ValueError(f"{path}:{n}: need positive qty")
            yield {k: (v or "").strip() for k, v in row.items() if k is not None}


def reconcile(components, placements):
    """Report per-component mismatches and unresolved measurements without claiming fit.

    required = item count to store now; excluded records retain their reason.
    A row under 'placements' describes ONE assigned count in ONE physical bin.
    """
    items = {}
    unresolved = []
    for row in _rows(components, ("id", "qty", "status", "source")):
        k = row["id"]
        if k in items:
            raise ValueError(f"duplicate component {k}")
        if row["status"] not in ("store", "exclude"):
            raise ValueError(f"{k}: invalid status")
        if row["status"] == "exclude" and not row.get("reason"):
            raise ValueError(f"{k}: excluded without reason")
        items[k] = row
        if row["status"] == "store" and (
            row.get("evidence") not in ("measured", "specified")
            or any(not row.get(c) for c in ("width_mm", "length_mm", "height_mm"))
        ):
            unresolved.append(k)
    actual = Counter()
    for row in _rows(placements, ("id", "bin", "qty")):
        k = row["id"]
        if k not in items:
            raise ValueError(f"unknown component {k}")
        actual[k] += int(row["qty"])
    need = {k: int(row["qty"]) if row["status"] == "store" else 0 for k, row in items.items()}
    if not need:
        raise ValueError("empty inventory")
    return {
        "required": sum(need.values()),
        "assigned": sum(actual.values()),
        "missing": {k: n - actual[k] for k, n in need.items() if n > actual[k]},
        "excess": {k: actual[k] - n for k, n in need.items() if n < actual[k]},
        "size_to_check": unresolved,
    }


if __name__ == "__main__":
    import argparse, json

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("components")
    cli.add_argument("placements")
    args = cli.parse_args()
    result = reconcile(args.components, args.placements)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["missing"] or result["excess"]:
        raise SystemExit(1)
