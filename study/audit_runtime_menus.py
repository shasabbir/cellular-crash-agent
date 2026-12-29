"""Count live-policy menus on saved no-new-action anchor trajectories."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from controller import Controller, candidates
from models import Models
from run import read_rows


def assess(input_paths, path, selection_only):
    result, by_episode = defaultdict(Counter), []
    bundle = json.loads(path.read_text(encoding="utf-8"))
    selected = set(bundle["validation_selection_groups"])
    for labels in input_paths:
        anchor = labels.parent / "anchor"
        meta = json.loads((anchor / "manifest.json").read_text(encoding="utf-8"))
        if selection_only and meta["seed_group"] not in selected:
            continue
        cfg = json.loads((anchor / "config.json").read_text(encoding="utf-8"))
        scenario = json.loads((anchor / "exogenous.json").read_text(encoding="utf-8"))
        model = Models(path, cfg)
        policy = Controller("R", cfg, scenario, model)
        point = Controller("A-point", cfg, scenario, model)
        counts = Counter()
        calibrated = bundle["calibration"]["twin_forecast"]["usable"]
        for frame in read_rows(anchor / "telemetry.jsonl"):
            policy.observations.update(frame)
            epoch = frame["epoch"]
            if not cfg["reasoning_start"] <= epoch <= cfg["epochs"] - 2 * (cfg["verify_epochs"] + cfg["telemetry_delay_epochs"]):
                continue
            latest = policy.observations.latest()
            if latest is None or epoch - latest["epoch"] > cfg["max_age_epochs"]:
                counts["stale_epochs"] += 1
                continue
            counts["eligible_observation_epochs"] += 1
            features = policy.observations.features(epoch)
            forecast = model.forecast(features)
            breach = latest["critical"] is not None and latest["critical"] < cfg["target"]
            if not (breach or forecast[0] >= cfg["forecast_threshold"]):
                continue
            counts["trigger_epochs"] += 1
            menu = candidates(latest, cfg, scenario)
            nominal_record = {}
            passing_point = point._screen(menu, latest, features + forecast, nominal_record)
            passing = policy._screen(menu, latest, features + forecast, {}) if calibrated else []
            counts["trigger_epochs_with_at_least_two_point_choices"] += len(passing_point) >= 2
            counts["trigger_epochs_with_passing_calibrated_action"] += bool(passing)
            counts["trigger_epochs_with_at_least_two_calibrated_choices"] += len(passing) >= 2
            for prediction in nominal_record["screen"]:
                counts["candidates"] += 1
                counts["unsupported_candidates"] += not prediction["feature_support"]
                counts["below_gain_point_candidates"] += prediction["gain"] < cfg["min_gain"]
                counts["above_loss_point_candidates"] += prediction["loss"] > cfg["loss_limit"]
        row = {"seed": meta["seed"], "family": meta["scenario_id"], "split": meta["split"], **counts}
        by_episode.append(row)
        result[meta["scenario_id"]].update(counts)
        result[meta["scenario_id"]]["episodes"] += 1
        result[meta["scenario_id"]]["episodes_with_at_least_two_calibrated_choices"] += bool(
            counts["trigger_epochs_with_at_least_two_calibrated_choices"])
    return {"description": "Open-loop menu probe on saved anchor telemetry. Counts show treatment opportunities; no actions are executed.",
            "selection_only": selection_only, "calibrated": bundle["calibration"]["twin_forecast"]["usable"],
            "families": result, "episodes": by_episode}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--selection-only", action="store_true")
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(assess(args.labels, args.models, args.selection_only), out, indent=2, allow_nan=False)
        out.write("\n")
