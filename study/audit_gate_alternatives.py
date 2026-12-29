"""Compare exploratory gate calibration alternatives within development selection groups."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from models import Models, read_labels
from scenario import load_config


def action_outcomes(paths, model_path, cfg):
    model = Models(model_path, cfg)
    groups = set(model.bundle["validation_selection_groups"])
    pairs = defaultdict(list)
    for row in read_labels(paths, cfg):
        if row["seed_group"] in groups:
            pairs[row["pair"]].append(row)
    episodes = defaultdict(list)
    for pair, rows in pairs.items():
        base, = (row for row in rows if row["action"]["kind"] == "noop")
        features = base["features"] + model.forecast(base["features"])
        predicted_base = model.twin(features + base["action_features"])
        options = []
        for row in rows:
            if row is base:
                continue
            inputs = features + row["action_features"]
            if not model.supported(inputs):
                continue
            pred = model.twin(inputs)
            options.append({
                "gain": pred[0] - predicted_base[0], "loss": predicted_base[1] - pred[1],
                "observed_gain": row["service"][0] - base["service"][0],
                "observed_loss": base["service"][1] - row["service"][1],
            })
        if options:
            episodes[base["seed_group"]].append((base["scenario_id"], pair, options))
    return episodes


def audit(episodes, cfg):
    thresholds = ("effect_maximum", "scaled_effect_maximum", "false_acceptance_slack", "protected_only_slack")
    alpha = cfg["calibration_coverage"]
    minimum_gain, maximum_loss = cfg["min_gain"], cfg["loss_limit"]
    def qualifies(row):
        return row["observed_gain"] >= minimum_gain and row["observed_loss"] <= maximum_loss

    def training_limits(groups):
        all_options = [row for windows in groups for _, _, options in windows for row in options]
        # Determine scales from the training folds of these diagnostic groups.
        gains = [abs(r["gain"] - r["observed_gain"]) for r in all_options]
        losses = [abs(r["loss"] - r["observed_loss"]) for r in all_options]
        return tuple(max(.01, sum(values) / len(values)) for values in (gains, losses))

    def scores(windows, scales):
        rows = [row for _, _, choices in windows for row in choices]
        gain = [r["gain"] - r["observed_gain"] for r in rows]
        loss = [r["observed_loss"] - r["loss"] for r in rows]
        unsafe = (min(r["gain"] - minimum_gain, maximum_loss - r["loss"]) for r in rows if not qualifies(r))
        protected = (maximum_loss - r["loss"] for r in rows
                     if r["gain"] >= minimum_gain and r["observed_loss"] > maximum_loss)
        return {"effect_maximum": max(0., *gain, *loss),
                "scaled_effect_maximum": max(0., max(gain) / scales[0], max(loss) / scales[1]),
                "false_acceptance_slack": max(0., max(unsafe, default=0.)),
                "protected_only_slack": max(0., max(protected, default=0.))}

    metrics = defaultdict(Counter)
    records = []
    for group in sorted(episodes):
        train = [windows for seed, windows in episodes.items() if seed != group]
        rank = math.ceil((len(train) + 1) * alpha)
        if len(train) < 10 or rank > len(train):
            continue
        scales = training_limits(train)
        residuals = [scores(windows, scales) for windows in train]
        for method in thresholds:
            value = sorted(record[method] for record in residuals)[rank - 1]
            gain_margin, loss_margin = value, value
            if method == "scaled_effect_maximum":
                gain_margin, loss_margin = (scale * value for scale in scales)
            if method == "protected_only_slack":
                gain_margin, loss_margin = 0., math.nextafter(value, math.inf)
            record = metrics[method]
            unsafe_count, protected_count = 0, 0
            for family, pair, options in episodes[group]:
                passing = [r for r in options if r["gain"] - minimum_gain >= gain_margin
                           and maximum_loss - r["loss"] >= loss_margin]
                if method == "false_acceptance_slack":
                    passing = [r for r in passing if min(r["gain"] - minimum_gain, maximum_loss - r["loss"]) > value]
                missed = bool(any(map(qualifies, options)) and not any(map(qualifies, passing)))
                unsafe = sum(not qualifies(r) for r in passing)
                protected = sum(r["observed_loss"] > maximum_loss for r in passing)
                unsafe_count += unsafe
                protected_count += protected
                record.update({"windows": 1, "passing_windows": bool(passing), "two_actions": len(passing) >= 2,
                               "false_accepts": unsafe, "protected_breaches": protected, "missed_opportunity": missed})
                records.append({"group": group, "family": family, "pair": pair, "method": method,
                                "gain_margin": gain_margin, "loss_margin": loss_margin, "passed": len(passing)})
            record.update({"independent_groups": 1, "groups_with_false_accept": bool(unsafe_count),
                           "groups_with_protection_breach": bool(protected_count)})
    return {"method": "Exploratory leave-one-selection-group-out comparison. The fitted model used these groups for selection.",
            "independent_calibration_partition_used": False, "available_selection_groups": len(episodes),
            "summaries": metrics, "windows": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    config = load_config(args.config)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(audit(action_outcomes(args.labels, args.models, config), config), stream, indent=2, allow_nan=False)
        stream.write("\n")
