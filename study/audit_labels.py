"""Report coverage and validate the provenance of saved development replay labels."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from freeze_protocol import read_matrix
from models import read_labels
from scenario import fingerprint


def audit(matrix, directory, stage, batch):
    jobs = [job for job in matrix["jobs"] if job["stage"] == stage
            and (batch is None or job.get("batch") == batch)]
    if not jobs:
        raise ValueError("No development replay jobs match the selection")
    entries = []
    complete = {}
    branch_counts = Counter()
    for job in jobs:
        root = directory / stage / job["id"]
        entry = {"job": job["id"], "family": job["config"]["family"], "split": job["split"],
                 "planned_epochs": job["epochs"], "missing_noop_epochs": job["epochs"],
                 "status": "unstarted" if not root.exists() else "incomplete"}
        entries.append(entry)
        if not (root / "replay-summary.json").is_file():
            continue
        anchor = json.loads((root / "anchor/manifest.json").read_text(encoding="utf-8"))
        if (anchor["episode_id"], anchor["split"], anchor["config_sha256"]) != (
            job["episode_id"], job["split"], fingerprint(job["config"])
        ):
            raise ValueError(f"Replay anchor differs from the planned job {job['id']}")
        if job["episode_id"] in complete:
            raise ValueError(f"Repeated replay episode in {stage}: {job['episode_id']}")
        complete[job["episode_id"]] = entry, root
        entry["status"] = "complete"
        entry["branch_status"] = dict(Counter(
            branch["label_status"] for branch in json.loads((root / "branch-status.json").read_text(encoding="utf-8"))
        ))
        branch_counts.update(entry["branch_status"])

    rows = read_labels([root / "labels.jsonl" for _, root in complete.values()], jobs[0]["config"])
    coverage = defaultdict(Counter)
    risk = defaultdict(Counter)
    seed_groups = defaultdict(set)
    for row in rows:
        entry, _ = complete[row["episode_id"]]
        if row["epoch"] not in entry["planned_epochs"]:
            raise ValueError(f"Unexpected label epoch for {entry['job']}")
        split = row["split"]
        kind = row["action"]["kind"]
        coverage[f"{split}/{entry['family']}"][kind] += 1
        seed_groups[split].add(row["seed_group"])
        if kind == "noop":
            entry["missing_noop_epochs"] = sorted(set(entry["missing_noop_epochs"]) - {row["epoch"]})
            risk[split]["positive" if row["risk"] else "negative"] += 1
    return {
        "campaign_sha256": matrix["sha256"], "stage": stage, "batch": batch,
        "jobs": dict(Counter(entry["status"] for entry in entries)), "total_labels": len(rows),
        "labels_by_split_family_and_action": coverage, "no_action_risk_by_split": risk,
        "independent_seed_groups_by_split": {split: len(groups) for split, groups in seed_groups.items()},
        "branch_status": dict(branch_counts),
        "details": entries,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--stage", choices=("development", "prefix"), default="development")
    parser.add_argument("--batch", choices=("initial", "remaining"))
    args = parser.parse_args()
    if args.stage == "prefix" and args.batch:
        parser.error("Prefix jobs do not have development batches")
    try:
        result = audit(read_matrix(args.manifest), args.runs, args.stage, args.batch)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Audited {len(result['details'])} jobs and {result['total_labels']} verified labels.")


if __name__ == "__main__":
    main()
