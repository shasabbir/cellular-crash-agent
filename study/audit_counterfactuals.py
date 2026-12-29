"""Check that matched-policy traces agree up to their first different command."""

import argparse
from itertools import combinations
from pathlib import Path

from freeze_protocol import read_matrix
from run import read_rows, write_json


def command(record):
    verb = record["execution"]["verb"]
    field = "restore" if verb == "restore" else "action"
    return verb, record.get(field) if verb in {"restore", "apply"} else None


def audit(manifest, directory, stage):
    jobs = [job for job in read_matrix(manifest)["jobs"] if job["stage"] == stage and job["mode"] == "evaluate"]
    if not jobs:
        raise ValueError(f"No evaluation jobs for {stage}")
    inspected, differences = 0, []
    for job in jobs:
        root = directory / stage / job["id"]
        traces = {arm: (read_rows(root / arm / "telemetry.jsonl"), read_rows(root / arm / "decisions.jsonl"))
                  for arm in job["arms"]}
        for left, right in combinations(traces, 2):
            inspected += 1
            a, da = traces[left]
            b, db = traces[right]
            if len(a) != len(b) or len(a) != len(da) or len(b) != len(db):
                raise ValueError(f"Incomplete matched episode {job['id']}: {left}/{right}")
            for x, y, first, second in zip(a, b, da, db, strict=True):
                if x != y:
                    differences.append({"job": job["id"], "family": job["config"]["family"],
                                        "arms": [left, right], "first_difference_epoch": x["epoch"]})
                    break
                if command(first) != command(second):
                    break
    return {"stage": stage, "episodes": len(jobs), "pairs_checked": inspected,
            "pairs_diverging_before_different_commands": len(differences),
            "affected_episodes": sorted({item["job"] for item in differences}), "differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Provide a fresh report path")
    write_json(args.out, audit(args.manifest, args.runs, args.stage))


if __name__ == "__main__":
    main()
