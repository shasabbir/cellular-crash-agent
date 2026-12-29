"""Engineering-only v2 scenario and policy checks, separate from the dataset/campaign."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time

from checkpoint import Checkpoint
from controller import LLM_ARMS
from planner import Planner
from run import ROOT, simulation, write_json
from scenario import ARMS, FAMILIES, generate, load_config
from feasibility import first_difference


class EngineeringModel:
    """Synthetic numerical outputs exercise code paths; never used in scientific evaluation."""
    identity = "synthetic-feasibility-stub"

    def forecast(self, features):
        return [.92, 600.]

    def twin(self, features):
        return [.35, .97] if features[-13] else [.85, .95]

    def calibration_bounds(self):
        return .02, .02


def exercise(binary, cfg, directory, arms, live_model=None, telemetry_gap=None):
    ep = generate(cfg)
    ep["split"] = "feasibility"
    if telemetry_gap:
        first_missing, last_missing = telemetry_gap
        for epoch in range(first_missing, last_missing + 1):
            ep["delivery"][epoch - 1] = None
    directory.mkdir(parents=True, exist_ok=False)
    stub = EngineeringModel()
    planner = Planner(cfg) if live_model else None
    recorded = {}
    with Checkpoint(binary, cfg, ep, directory) as checkpoint:
        def branch(process, frames, decisions):
            if frames[-1]["epoch"] != cfg["reasoning_start"]:
                return
            for arm in arms[1:]:
                recorded[arm] = simulation(binary, cfg, ep, arm, directory / arm,
                    model=stub if arm not in {"B0", "B1"} else None, planner=planner if arm in LLM_ARMS else None,
                    checkpoint=checkpoint, source_process=process, prefix_frames=frames, prefix_decisions=decisions)
        recorded[arms[0]] = simulation(binary, cfg, ep, arms[0], directory / arms[0],
            model=stub if arms[0] not in {"B0", "B1"} else None,
            planner=planner if arms[0] in LLM_ARMS else None, checkpoint=checkpoint, at_epoch=branch)
    first = recorded[arms[0]][0]
    index = cfg["reasoning_start"]
    report = {"scenario": cfg["family"], "cells": cfg["cells"], "stub_model": any(a not in {"B0", "B1"} for a in arms),
              "events": ep["events"], "warmup_attainment": [f["critical"] for f in first[:cfg["warmup_epochs"]]],
              "shared_prefix": {a: first_difference(first[:index], recorded[a][0][:index]) is None for a in arms}}
    if telemetry_gap:
        stale = [row for row in recorded["P"][1] if row["reason"] == "stale_or_missing_telemetry"]
        decisions = recorded["P"][1]
        applies = [row["epoch"] for row in decisions if row["execution"]["verb"] == "apply"]
        report["observation_guard"] = {
            "dropped_measurement_epochs": list(range(first_missing, last_missing + 1)),
            "stale_epochs": [row["epoch"] for row in stale],
            "stale_noop": bool(stale) and all(row["execution"]["status"] == "noop" for row in stale),
            "apply_epochs": applies,
            "forward_budget_respected": len(applies) == cfg["max_actions"] and any(
                row["reason"] == "action_budget_or_cooldown" and row["epoch"] > applies[-1] for row in decisions),
        }
    write_json(directory / "engineering-checks.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--policies", action="store_true", help="Exercise all eight policies using an explicitly synthetic twin")
    parser.add_argument("--policy-arms", nargs="+", choices=ARMS, default=ARMS)
    parser.add_argument("--short", action="store_true", help="Use a 20-second integration-only policy scenario")
    parser.add_argument("--observation-guard", action="store_true", help="Short engineering check for missing telemetry and forward budget")
    parser.add_argument("--live-model", help="Use local planner on engineering A arm only")
    parser.add_argument("--windows-bridge", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        parser.error("Explicitly authorize launches via --execute")
    args.out.mkdir(parents=True, exist_ok=False)
    cfg = load_config(ROOT / "study/config/llm-study.json")
    binary = Path((ROOT / ".work/simulator-path").read_text().strip())
    if args.observation_guard:
        settings = dict(cfg, seed=850106, family="backhaul", epochs=36, fault_min_epoch=12,
                        fault_max_epoch=14, fault_epoch=13, recovery_cap_epochs=17,
                        telemetry_delay_epochs=1, max_actions=1)
        start = settings["reasoning_start"]
        report = exercise(binary, settings, args.out / "observation-guard", ("B0", "P"),
                          telemetry_gap=(start - settings["max_age_epochs"], start + 3))
        write_json(args.out / "summary.json", report)
        checks = report["observation_guard"]
        if not (all(report["shared_prefix"].values()) and checks["stale_noop"] and checks["forward_budget_respected"]):
            raise RuntimeError("Observation or action-budget feasibility check failed")
        return
    if args.policies:
        settings = dict(cfg, seed=850105, family="backhaul", llm_windows_bridge=args.windows_bridge)
        if args.short:
            settings.update(epochs=40, fault_min_epoch=12, fault_max_epoch=16, fault_epoch=14, recovery_cap_epochs=20)
        if args.live_model:
            settings["llm_model"] = args.live_model
            if args.live_model != cfg["llm_model"]:
                settings["llm_model_sha256"] = None
        report = exercise(binary, settings, args.out / "policies", args.policy_arms, args.live_model)
        write_json(args.out / "summary.json", [report])
        return
    jobs = [(dict(cfg, family=family, seed=850001+i), args.out / family) for i, family in enumerate(FAMILIES)]
    jobs.append((dict(cfg, family="cell_outage", seed=850020, cells=7, users_per_cell=8), args.out / "scale-7-cells"))
    start = time.monotonic()
    def run_job(job):
        settings, directory = job
        try:
            return exercise(binary, settings, directory, ("B0", "B1"))
        except Exception as error:
            return {"scenario": settings["family"], "cells": settings["cells"], "error": str(error)}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(run_job, jobs))
    write_json(args.out / "summary.json", {"workers": args.workers, "elapsed_seconds": time.monotonic()-start, "checks": results})
    print(results)


if __name__ == "__main__":
    main()
