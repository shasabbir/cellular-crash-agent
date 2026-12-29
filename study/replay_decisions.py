"""Reconstruct controller decisions from saved telemetry and LLM records without ns-3."""

import argparse
from collections import deque
from dataclasses import asdict
import json
from pathlib import Path

from controller import Controller
from models import Models
from run import digest, read_rows, write_json


class LoggedPlanner:
    def __init__(self, decisions):
        self.records = deque((row["epoch"], row["llm"]) for row in decisions if "llm" in row)

    def plan(self, context):
        if not self.records:
            raise ValueError("The reconstructed controller requested an extra LLM decision")
        epoch, result = self.records.popleft()
        recorded = json.loads(result["request"]["messages"][1]["content"])
        if recorded != context:
            raise ValueError(f"Reconstructed planner context differs at logged request epoch {epoch}")
        return result


def replay(bundle, config, episode, arm, observations, decisions):
    planner = LoggedPlanner(decisions)
    controller = Controller(arm, config, episode, model=bundle, planner=planner)
    matched = 0
    for frame, row in zip(observations, decisions, strict=True):
        verb, action, decision = controller.tick(frame)
        execution = row["execution"]
        decision_keys = ("reason", "llm_choice", "llm_delay_epochs", "llm_pending_until", "verification", "observed")
        if (verb != execution["verb"] or (verb != "none" and asdict(action) != row.get("restore" if verb == "restore" else "action"))
                or any(decision.get(key) != row.get(key) for key in decision_keys)):
            raise ValueError(f"Decision mismatch at epoch {frame['epoch']}")
        controller.acknowledge(frame["epoch"], verb, action, execution["status"], execution["before"], execution["after"])
        matched += 1
    if planner.records:
        raise ValueError("The reconstructed controller skipped a logged inference request")
    return matched


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    meta, c, episode = (json.loads((args.run / name).read_text(encoding="utf-8"))
                        for name in ("manifest.json", "config.json", "exogenous.json"))
    if meta["status"] != "complete" or args.out.exists():
        parser.error("Use a completed source run and a new output file")
    arm = meta["arm"]
    if meta["model_sha256"] == "synthetic-feasibility-stub" and meta["split"] == "feasibility":
        from feasibility_matrix import EngineeringModel
        model = EngineeringModel()
    elif args.models and digest(args.models) == meta["model_sha256"]:
        model = Models(args.models, c, telemetry_only=arm == "B3")
    elif arm in {"B0", "B1"}:
        model = None
    else:
        parser.error("Provide the matching numerical model bundle for the selected arm")
    observations = read_rows(args.run / "telemetry.jsonl")
    decisions = read_rows(args.run / "decisions.jsonl")
    matched = replay(model, c, episode, arm, observations, decisions)
    write_json(args.out, {"source": str(args.run), "reconstructed_decisions": matched,
                          "logged_inference_requests": sum("llm" in row for row in decisions),
                          "matched": True, "simulation_launches": 0,
                          "decision_trace_sha256": digest(args.run / "decisions.jsonl")})


if __name__ == "__main__":
    main()
