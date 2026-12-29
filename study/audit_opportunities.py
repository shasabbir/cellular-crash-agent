"""Audit measured intervention opportunities and the fitted gate on development labels."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean

from models import Models, read_labels
from scenario import load_config


def audit_opportunities(paths, model_path, config):
    models = {name: Models(model_path, config, telemetry_only=name == "telemetry")
              for name in ("telemetry", "forecast")}
    bundle = models["forecast"].bundle
    selection = set(bundle["validation_selection_groups"])
    calibration = set(bundle["calibration_groups"])
    incident_family = {}
    for path in paths:
        manifest = json.loads((path.parent / "anchor/manifest.json").read_text(encoding="utf-8"))
        incident_family[manifest["episode_id"]] = manifest["scenario_id"]
    groups = defaultdict(list)
    for row in read_labels(paths, config):
        groups[row["pair"]].append(row)
    cells = defaultdict(Counter)
    candidates = defaultdict(Counter)
    families = defaultdict(Counter)
    for rows in groups.values():
        base, = (row for row in rows if row["action"]["kind"] == "noop")
        seed = base["seed_group"]
        subset = ("selection" if seed in selection else "calibration" if seed in calibration else "training")
        family = incident_family[base["episode_id"]]
        family_counts = families[f"{subset}/{family}"]
        family_counts["windows"] += 1
        family_counts["risk_positive"] += base["risk"]
        measured = []
        for row in rows:
            if row is base:
                continue
            gain = row["service"][0] - base["service"][0]
            loss = base["service"][1] - row["service"][1]
            safe_gain = gain >= config["min_gain"] and loss <= config["loss_limit"]
            measured.append((row, safe_gain))
            counts = candidates[f"{subset}/{family}/{row['action']['kind']}"]
            counts["labeled"] += 1
            counts["measured_safe_gain"] += safe_gain
            counts["measured_protected_breach"] += loss > config["loss_limit"]
        useful = sum(safe for _, safe in measured)
        family_counts["measured_safe_gain_windows"] += useful > 0
        family_counts["two_measured_safe_gain_choices"] += useful >= 2
        for name, model in models.items():
            features = base["features"] + (model.forecast(base["features"]) if name == "forecast" else [])
            baseline = model.twin(features + base["action_features"])
            key = "twin_telemetry" if name == "telemetry" else "twin_forecast"
            buffers = {"point_diagnostic": (0., 0.)}
            if bundle["calibration"][key]["usable"]:
                buffers["calibrated"] = model.calibration_bounds()
            predictions = []
            for row, safe in measured:
                inputs = features + row["action_features"]
                pred = model.twin(inputs)
                predictions.append((model.supported(inputs), pred[0] - baseline[0], baseline[1] - pred[1], safe))
            for mode, (gain_buffer, loss_buffer) in buffers.items():
                record = cells[f"{subset}/{name}/{mode}"]
                record["windows"] += 1
                record["measured_opportunity_windows"] += any(item[-1] for item in predictions)
                passing = [item for item in predictions if item[0] and item[1] - gain_buffer >= config["min_gain"]
                           and item[2] + loss_buffer <= config["loss_limit"]]
                record["passing_actions"] += len(passing)
                record["passing_windows"] += bool(passing)
                record["windows_with_two_passing_actions"] += len(passing) >= 2
                record["passing_actions_without_measured_safe_gain"] += sum(not item[-1] for item in passing)
                record["missed_measured_opportunity_windows"] += any(item[-1] for item in predictions) and not any(
                    item[-1] for item in passing)
    capacity = {}
    for key, report in bundle["calibration"].items():
        residuals = [max(value) for value in report["episode_max_residuals"].values()]
        capacity[key] = {"groups": report["groups"], "usable": report["usable"],
                         "mean_observed_episode_max": mean(residuals) if residuals else None,
                         "largest_observed_episode_max": max(residuals, default=None)}
    return {"definitions": {
        "measured_safe_gain": "Critical attainment gain and protected attainment loss versus paired no-op met the configured bounds.",
        "point_diagnostic": "Uncalibrated sensitivity calculation on labeled candidates, excluded from policy validation.",
        "windows_with_two_passing_actions": "Necessary labeled-menu support for an LLM choice, conditional on future live triggers.",
        "sample": "Only the saved replay candidate sample. Controller trajectories and unlabeled actions are not evaluated.",
    }, "min_gain": config["min_gain"], "loss_limit": config["loss_limit"],
        "independent_groups": {"selection": len(selection), "calibration": len(calibration)},
        "families": families, "action_types": candidates, "gate": cells, "calibration": capacity}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit_opportunities(args.labels, args.models, load_config(args.config))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Audited {sum(row['windows'] for row in result['families'].values())} measured decision windows.")


if __name__ == "__main__":
    main()
