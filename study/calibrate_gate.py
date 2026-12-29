"""Fit a protected-service gate on the existing, separate calibration episodes."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from models import Models, read_labels
from scenario import load_config


def fit(paths, model_path, config, strategy="protected_service_slack"):
    models = {name: Models(model_path, config, telemetry_only=name == "twin_telemetry")
              for name in ("twin_telemetry", "twin_forecast")}
    bundle = models["twin_forecast"].bundle
    reserved = set(bundle["calibration_groups"])
    grouped = defaultdict(list)
    for row in read_labels(paths, config):
        if row["seed_group"] in reserved:
            grouped[row["pair"]].append(row)
    maximum_loss = config["loss_limit"]
    minimum_gain = config["min_gain"]
    joint = strategy == "joint_action_slack"
    provisional = {}
    for key, model in models.items():
        maxima = defaultdict(float)
        for rows in grouped.values():
            base, = (row for row in rows if row["action"]["kind"] == "noop")
            features = base["features"] + (model.forecast(base["features"]) if key == "twin_forecast" else [])
            reference = model.twin(features + base["action_features"])
            for row in rows:
                if row is base:
                    continue
                inputs = features + row["action_features"]
                if not model.supported(inputs):
                    continue
                seed = row["seed_group"]
                maxima.setdefault(seed, 0.)
                pred = model.twin(inputs)
                gain = pred[0] - reference[0]
                measured_loss = base["service"][1] - row["service"][1]
                measured_gain = row["service"][0] - base["service"][0]
                loss_slack = maximum_loss - (reference[1] - pred[1])
                if joint and (measured_gain < minimum_gain or measured_loss > maximum_loss):
                    maxima[seed] = max(maxima[seed], min(gain - minimum_gain, loss_slack))
                elif not joint and gain >= minimum_gain and measured_loss > maximum_loss:
                    maxima[seed] = max(maxima[seed], loss_slack)
        scores = sorted(maxima.values())
        coverage = config["calibration_coverage"]
        rank = math.ceil((len(maxima) + 1) * coverage)
        usable = len(maxima) >= 10 and rank <= len(maxima)
        # Exclude numerical ties at the calibration order statistic.
        guard = scores[rank - 1] + 1e-12 if usable else 1.0
        provisional[key] = {"strategy": strategy, "usable": usable, "groups": len(maxima),
                            "target_coverage": coverage, "gain_buffer": guard if joint else 0., "loss_buffer": guard,
                            "episode_max_unsafe_slack": dict(maxima)}
    return {**bundle, "joint_effect_calibration_reference": bundle["calibration"],
            "calibration": provisional, "calibration_strategy": strategy}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--strategy", choices=("joint_action_slack", "protected_service_slack"),
                        default="protected_service_slack")
    args = parser.parse_args()
    model = fit(args.labels, args.models, load_config(args.config), args.strategy)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(model, stream, indent=2, allow_nan=False)
        stream.write("\n")
