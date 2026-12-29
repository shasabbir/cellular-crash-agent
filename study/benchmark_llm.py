"""Offline feasibility benchmark for the local planner; does not invoke ns-3."""

import argparse
import json
from pathlib import Path
from collections import defaultdict
from statistics import median
import math
import resource
import threading
import time

from planner import Planner, PROMPT, action_id, bounded_context, gpu_sample
from controller import Action
from models import Models, read_labels
from scenario import load_config
from run import write_json, digest


def fixture(i):
    # Clearly synthetic, known preference cases. The later held-out decision benchmark uses replay labels.
    category = ("coverage", "congestion", "energy", "stale", "prior_failure", "clean")[i % 6]
    a, b = (f"power:{i%3}:-1:3", f"priority:{(i+1)%3}:-1:1")
    if i % 2:
        a, b = b, a
    options = [{"id": a, "gain_lower": .28, "loss_upper": .01, "energy_cost": .02},
               {"id": b, "gain_lower": .07, "loss_upper": .09, "energy_cost": .05}, {"id": "noop"}]
    expected = a
    if category in {"stale", "clean"}:
        options = [{"id": "noop"}]
        expected = "noop"
    if category == "prior_failure":
        options = [options[1], options[-1]]
        expected = b
    return {"case": f"fixture-{i:03d}", "category": category, "expected": expected, "context": {
        "measurement_epoch": 25+i, "critical_attainment": .4 if expected != "noop" else .95,
        "protected_attainment": .92, "forecast": {"risk": .9 if expected != "noop" else .1, "demand_kbps": 780},
        "cells": [{"id": j, "online": j != 2, "backhaul": .4 if j == 2 else 1, "battery_j": 12 if j == 0 else -1,
                    "power_dbm": 24, "users": 8+j, "offered": 300-j*45} for j in range(3)],
        "candidates": options, "recent_outcomes": [{"action": a, "outcome": "breach"}] if category == "prior_failure" else [],
        "remaining_forward_actions": 3,
    }}


def labeled_fixtures(paths, model_path, c, limit, eligible_only=False):
    """Build validation-only prompts. Keep the measured branch outcomes as offline scoring targets."""
    model = Models(model_path, c)
    if not model.bundle.get("calibration", {}).get("twin_forecast", {}).get("usable"):
        raise ValueError("A labeled model comparison requires a usable forecast-twin calibration")
    selected_groups = set(model.bundle["validation_selection_groups"])
    rows = [row for row in read_labels(paths, c) if row["seed_group"] in selected_groups]
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["pair"]].append(row)
    traces = {}
    for path in paths:
        anchor = json.loads(path.parent.joinpath("anchor", "manifest.json").read_text())
        if anchor["seed_group"] in selected_groups:
            frames = [json.loads(line) for line in path.parent.joinpath("anchor", "telemetry.jsonl").read_text().splitlines()]
            for line in path.read_text().splitlines():
                row = json.loads(line)
                traces[row["pair"]] = frames
    gain_buffer, loss_buffer = model.calibration_bounds()
    cases = []
    for pair, group in sorted(pairs.items()):
        base = next(row for row in group if row["action"]["kind"] == "noop")
        observed = [f for f in traces[pair][:base["epoch"]]
                    if f["receipt_epoch"] is not None and f["receipt_epoch"] <= base["epoch"]]
        if not observed:
            continue
        frame = observed[-1]
        forecast = model.forecast(base["features"])
        base_pred = model.twin(base["features"] + forecast + base["action_features"])
        options = [{"id": "noop"}]
        measured = {"noop": {"gain": 0., "loss": 0., "utility": 0.}}
        for row in group:
            if row is base:
                continue
            features = base["features"] + forecast + row["action_features"]
            pred = model.twin(features)
            gain = pred[0] - base_pred[0] - gain_buffer
            loss = base_pred[1] - pred[1] + loss_buffer
            if not model.supported(features) or gain < c["min_gain"] or loss > c["loss_limit"]:
                continue
            identifier = action_id(Action(**row["action"]))
            options.append({"id": identifier, "action": row["action"], "gain_lower": gain, "loss_upper": loss})
            actual_gain = row["service"][0] - base["service"][0]
            actual_loss = base["service"][1] - row["service"][1]
            measured[identifier] = {"gain": actual_gain, "loss": actual_loss, "utility": actual_gain - 2*max(0, actual_loss)}
        expected = max(measured, key=lambda k: measured[k]["utility"])
        if eligible_only and len(options) < 3:
            continue
        cases.append({"case": pair, "category": "labeled_validation", "expected": expected, "measured": measured,
                      "context": bounded_context(frame, {"risk": forecast[0], "demand_kbps": forecast[1]}, options, [], c["max_actions"])})
    if not cases:
        raise ValueError("No labeled fixtures met the requested menu eligibility")
    import random
    random.Random(c["llm_seed"]).shuffle(cases)
    return cases[:limit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", type=int, default=24)
    parser.add_argument("--model")
    parser.add_argument("--model-file", type=Path)
    parser.add_argument("--windows-bridge", action="store_true")
    parser.add_argument("--labels", nargs="+", type=Path)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--eligible-only", action="store_true", help="Benchmark labeled menus with at least two passing interventions")
    args = parser.parse_args()
    if not 6 <= args.cases <= 200:
        parser.error("Use 6-200 fixed fixture prompts")
    c = load_config(args.config)
    if args.model:
        c["llm_model"] = args.model
    model_hash = digest(args.model_file) if args.model_file else None
    c["llm_model_sha256"] = model_hash
    c["llm_windows_bridge"] = args.windows_bridge
    if bool(args.labels) != bool(args.models) or (args.eligible_only and not args.labels):
        parser.error("Labeled decision mode requires both --labels and --models")
    try:
        cases = labeled_fixtures(args.labels, args.models, c, args.cases, args.eligible_only) if args.labels else [
            fixture(i) for i in range(args.cases)
        ]
    except ValueError as error:
        parser.error(str(error))
    args.out.mkdir(parents=True, exist_ok=False)
    write_json(args.out / "config.json", c)
    write_json(args.out / "fixtures.json", cases)
    metadata = {"model": c["llm_model"], "model_file": str(args.model_file),
                "model_sha256": model_hash,
                "prompt": PROMPT, "dataset": "validation_counterfactuals" if args.labels else "synthetic_schema_decision_fixtures",
                "numerical_model_sha256": digest(args.models) if args.models else None, "seed": c["llm_seed"]}
    write_json(args.out / "manifest.json", metadata)
    planner = Planner(c)
    samples, outputs = [], []
    stop = threading.Event()
    thread = threading.Thread(target=gpu_sample, args=(stop, samples), daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        from planner import LocalLLM
        warmup = LocalLLM(dict(c, llm_timeout_seconds=90)).request(fixture(999)["context"])
        write_json(args.out / "warmup.json", warmup)
        if warmup["status"] != "valid":
            raise RuntimeError("Model warmup failed; preserve the attempt and check the local runtime")
        with (args.out / "requests.jsonl").open("w", encoding="utf-8") as stream:
            for item in cases:
                response = planner.plan(item["context"])
                selected = response.get("plan", {}).get("ranked_action_ids", [None])[0]
                row = {**item, "result": response, "first_choice_match": selected == item["expected"]}
                if "measured" in item and selected in item["measured"]:
                    measured = item["measured"]
                    row["observed_regret"] = measured[item["expected"]]["utility"] - measured[selected]["utility"]
                    row["observed_unsafe"] = measured[selected]["loss"] > c["loss_limit"]
                outputs.append(row)
                print(json.dumps(row, allow_nan=False), file=stream, flush=True)
    finally:
        stop.set()
        thread.join(timeout=4)
        write_json(args.out / "gpu-samples.json", samples)
    elapsed = sorted(row["result"]["elapsed_seconds"] for row in outputs)
    tokens = [r["result"]["usage"].get("completion_tokens") for r in outputs if r["result"].get("usage")]
    summary = {"cases": len(outputs), "valid": sum(r["result"]["status"] == "valid" for r in outputs),
               "timeouts": sum(r["result"]["status"] == "timeout" for r in outputs),
               "synthetic_preference_matches": sum(r["first_choice_match"] for r in outputs),
               "inference_p50_seconds": median(elapsed), "inference_p95_seconds": elapsed[math.ceil(.95 * len(elapsed))-1],
               "wall_seconds": time.monotonic()-started, "completion_tokens": tokens,
               "peak_system_gpu_vram_mib": max((s["vram_mib"] for s in samples), default=None),
               "peak_python_ram_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
               "trace_bytes": (args.out / "requests.jsonl").stat().st_size}
    if args.labels:
        selected = [r for r in outputs if "observed_regret" in r]
        eligible = [r for r in outputs if len(r["context"]["candidates"]) >= 3]
        eligible_scored = [r for r in eligible if "observed_regret" in r]
        summary["labeled_cases_llm_eligible"] = len(eligible)
        summary["labeled_eligible_cases_scored"] = len(eligible_scored)
        summary["measured_eligible_mean_regret"] = sum(r["observed_regret"] for r in eligible_scored) / len(
            eligible_scored) if eligible_scored else None
        summary["measured_validation_mean_regret"] = sum(r["observed_regret"] for r in selected) / len(selected) if selected else None
        summary["measured_validation_unsafe_proposals"] = sum(r["observed_unsafe"] for r in selected)
        summary["measured_validation_preference_matches"] = summary.pop("synthetic_preference_matches")
    write_json(args.out / "summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
