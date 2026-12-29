"""Engineering-only replay of captured command traces, to validate simulator repairs."""

import argparse
import json
from pathlib import Path

from checkpoint import Checkpoint
from controller import Action
from run import ROOT, simulation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--failed", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        parser.error("Explicit --execute required for engineering replay")
    c = json.loads(args.failed.joinpath("config.json").read_text())
    episode = json.loads(args.failed.joinpath("exogenous.json").read_text())
    if episode["split"] != "feasibility":
        parser.error("Only engineering runs can be reproduced by this command")
    commands = {}
    for line in args.failed.joinpath("decisions.jsonl").read_text().splitlines():
        row = json.loads(line)
        verb = row["execution"]["verb"]
        if verb in {"apply", "restore"}:
            commands[row["epoch"]] = (verb, Action(**row["restore" if verb == "restore" else "action"]))
    binary = Path((ROOT / ".work/simulator-path").read_text().strip())
    args.out.mkdir(parents=True, exist_ok=False)
    with Checkpoint(binary, c, episode, args.out) as checkpoint:
        simulation(binary, c, episode, "recorded-engineering", args.out / "replayed", checkpoint=checkpoint,
                   recorded_commands=commands)


if __name__ == "__main__":
    main()
