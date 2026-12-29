"""Fit grouped, action-conditioned models from completed replay logs."""

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

from scenario import fingerprint


class Models:
    def __init__(self, path, config, telemetry_only=False):
        self.bundle = json.loads(path.read_text(encoding="utf-8"))
        self.identity = hashlib.sha256(path.read_bytes()).hexdigest()
        if any(self.bundle[key] != config[key] for key in ("history", "horizon", "target", "epoch_ms")) or (
            self.bundle.get("protocol", 1) != config.get("protocol", 1)
            or self.bundle.get("forecast_horizon", config["horizon"]) != config.get("forecast_horizon", config["horizon"])
        ):
            raise ValueError("Model history, horizon, service target or epoch length differs from the run")
        self.twin_key = "twin_telemetry" if telemetry_only else "twin_forecast"

    def forecast(self, features):
        return forecast(self.bundle, features)

    def twin(self, features):
        return [min(1.0, max(0.0, p)) for p in predict(self.bundle[self.twin_key], features)]

    def calibration_bounds(self):
        calibration = self.bundle.get("calibration", {}).get(self.twin_key)
        if calibration is None or not calibration["usable"]:
            return 1.0, 1.0  # With no sufficiently sampled calibration certificate, abstain.
        return calibration["gain_buffer"], calibration["loss_buffer"]

    def robust_weights(self):
        return self.bundle.get("robust_weights")

    def rank_utility(self, features):
        ranker = self.bundle.get("ranker")
        if self.bundle.get("robust_selector") == "learned" and ranker:
            return predict(ranker, features)[0]
        return None

    def supported(self, features):
        support = self.bundle.get("feature_support", {}).get(self.twin_key)
        if not support:
            return True
        violations = 0
        for value, lower, upper in zip(features, support["lower"], support["upper"], strict=True):
            tolerance = max(.1 * (upper - lower), 1e-6)
            violations += not lower - tolerance <= value <= upper + tolerance
        return violations <= support["max_outside_features"]


def predict(model, features):
    if model.get("kind") == "paired_effect":
        noop = model["noop_features"]
        action_features = features[-len(noop):]
        reference = predict(model["baseline"], features[:-len(noop)])
        if action_features == noop:
            return reference
        delta = predict(model["effect"], features)
        return [observed + change for observed, change in zip(reference, delta, strict=True)]
    if model.get("kind") == "tree_ensemble":
        return [base + model["learning_rate"] * sum(tree_predict(t, features) for t in trees)
                for base, trees in zip(model["base"], model["trees"], strict=True)]
    vector = [1.0] + [
        (value - center) / scale for value, center, scale in
        zip(features, model["center"], model["scale"], strict=True)
    ]
    return [sum(coef * value for coef, value in zip(column, vector, strict=True))
            for column in model["coefficients"]]


def tree_predict(tree, features):
    node = 0
    while tree["left"][node] != -1:
        node = tree["left"][node] if features[tree["feature"][node]] <= tree["threshold"][node] else tree["right"][node]
    return tree["value"][node]


def fit_trees(features, outcomes):
    """Serialize small boosted trees as numeric arrays, without arbitrary-code pickle."""
    import numpy as np
    from sklearn.ensemble import GradientBoostingRegressor

    y = np.asarray(outcomes)
    models = [GradientBoostingRegressor(n_estimators=60, max_depth=3, min_samples_leaf=8,
                                        learning_rate=0.1, random_state=18753).fit(features, y[:, i])
              for i in range(y.shape[1])]
    def encode(estimator):
        tree = estimator.tree_
        return {"left": tree.children_left.tolist(), "right": tree.children_right.tolist(),
                "feature": tree.feature.tolist(), "threshold": tree.threshold.tolist(),
                "value": tree.value[:, 0, 0].tolist()}
    return {"kind": "tree_ensemble", "learning_rate": models[0].learning_rate,
            "base": [float(m.init_.constant_[0, 0]) for m in models],
            "trees": [[encode(est[0]) for est in m.estimators_] for m in models]}


def forecast(bundle, features):
    logit = predict(bundle["risk"], features)[0]
    risk = min(1, max(0, logit)) if bundle["risk"].get("kind") == "tree_ensemble" else 1 / (1 + math.exp(-min(35, max(-35, logit))))
    return [risk, max(0.0, predict(bundle["demand"], features)[0])]


def fit_linear(features, outcomes, penalty=1.0, binary=False):
    import numpy as np

    x = np.asarray(features, dtype=float)
    y = np.asarray(outcomes, dtype=float)
    if x.ndim != 2 or y.ndim != 2 or not len(x) or len(x) != len(y):
        raise ValueError("Expected nonempty feature and outcome matrices with the same rows")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Training data must be finite")
    center = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-9] = 1
    x = np.column_stack((np.ones(len(x)), (x - center) / scale))
    regularizer = np.eye(x.shape[1]) * penalty
    regularizer[0, 0] = 0
    if binary:
        rate = (y.sum() + 0.5) / (len(y) + 1)
        weights = np.zeros(x.shape[1])
        weights[0] = math.log(rate / (1 - rate))
        if 0 < y.sum() < len(y):
            for _ in range(50):
                probabilities = 1 / (1 + np.exp(-np.clip(x @ weights, -35, 35)))
                variance = probabilities * (1 - probabilities)
                gradient = x.T @ (probabilities - y[:, 0]) + regularizer @ weights
                hessian = x.T @ (x * np.maximum(variance, 1e-8)[:, None]) + regularizer
                step = np.linalg.solve(hessian, gradient)
                # Large steps near saturated logits can overshoot.
                step *= min(1.0, 2.0 / max(1e-12, np.linalg.norm(step)))
                weights -= step
                if np.linalg.norm(step) < 1e-6:
                    break
        weights = weights[:, None]
    else:
        weights = np.linalg.solve(x.T @ x + regularizer, x.T @ y)
    return {"center": center.tolist(), "scale": scale.tolist(), "coefficients": weights.T.tolist()}


def fit_forecast(rows, family="linear"):
    features = [row["features"] for row in rows]
    if family == "tree":
        return {"risk": fit_trees(features, [[r["risk"]] for r in rows]),
                "demand": fit_trees(features, [[r["demand_kbps"]] for r in rows])}
    return {
        "risk": fit_linear(features, [[r["risk"]] for r in rows], binary=True),
        "demand": fit_linear(features, [[r["demand_kbps"]] for r in rows]),
    }


def read_labels(paths, config):
    partitions = {}
    rows, seen = [], set()
    for path in paths:
        summary_path = path.parent / "replay-summary.json"
        if not summary_path.is_file():
            raise ValueError(f"Missing completed replay summary for {path}")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        if summary["status"] != "complete" or summary["labels_sha256"] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError(f"Incomplete replay or label identity mismatch for {path}")
        anchor = json.loads(path.parent.joinpath("anchor", "manifest.json").read_text(encoding="utf-8"))
        if anchor["status"] != "complete":
            raise ValueError(f"Incomplete anchor for {path}")
        source_config = json.loads(path.parent.joinpath("anchor", "config.json").read_text(encoding="utf-8"))
        keys = ("history", "horizon", "target", "epoch_ms", "critical_floor_kbps",
                "ordinary_floor_kbps", "delay_ceiling_ms")
        if any(source_config[key] != config[key] for key in keys) or (
            source_config.get("protocol", 1) != config.get("protocol", 1)
            or source_config.get("forecast_horizon") != config.get("forecast_horizon")
        ):
            raise ValueError(f"Replay label definitions differ from the training configuration for {path}")
        frames = None
        if config.get("protocol", 1) == 2:
            frames = [json.loads(line) for line in path.parent.joinpath("anchor", "telemetry.jsonl").read_text().splitlines()]
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            episode, split = row["episode_id"], row["split"]
            if (episode, split) != (anchor["episode_id"], anchor["split"]):
                raise ValueError("Label provenance differs from the anchor manifest")
            if split not in {"train", "validation"}:
                raise ValueError("Training accepts only train and validation episodes")
            seed_group = row["seed_group"]
            if seed_group != anchor["seed_group"]:
                raise ValueError("Label seed group differs from the anchor manifest")
            if partitions.setdefault(seed_group, split) != split:
                raise ValueError(f"Seed group appears in more than one partition: {seed_group}")
            identity = (row["pair"], fingerprint(row["action"]))
            if identity in seen:
                raise ValueError(f"Duplicate counterfactual branch: {identity}")
            if frames is not None and row.get("prefix_sha256") != fingerprint(frames[:row["epoch"]]):
                raise ValueError(f"Unverified live-decision prefix: {identity}")
            seen.add(identity)
            rows.append({**row, "scenario_id": anchor.get("scenario_id", "")})
    return rows


def validation_report(bundle, rows, train_noop, c):
    if not rows:
        return None
    noops = [r for r in rows if r["action"]["kind"] == "noop"]
    groups = defaultdict(list)
    prior = mean(r["risk"] for r in train_noop)
    brier, brier_prior, demand, demand_persistence = [], [], [], []
    for row in noops:
        risk, prediction = forecast(bundle, row["features"])
        brier.append((risk - row["risk"])**2)
        brier_prior.append((prior - row["risk"])**2)
        demand.append(abs(prediction - row["demand_kbps"]))
        demand_feature = (c["history"] - 1) * 24 + 4
        if row["features"][demand_feature + 1]:
            demand_persistence.append(abs(row["features"][demand_feature] - row["demand_kbps"]))
    errors, baseline_errors = [[], []], [[], []]
    for row in rows:
        features = row["features"]
        estimates = predict(bundle["twin_forecast"], features + forecast(bundle, features) + row["action_features"])
        clipped = [min(1.0, max(0.0, v)) for v in estimates]
        for i in range(2):
            errors[i].append(abs(clipped[i] - row["service"][i]))
            latest = next((features[t + 2 * i] for t in range(len(features) - 24, -1, -24)
                           if features[t + 2 * i + 1]), None)
            if latest is not None:
                baseline_errors[i].append(abs(latest - row["service"][i]))
        groups[row["pair"]].append((row, clipped))
    rankings, gain_error, loss_error = [], [], []
    predicted_ties = 0
    for group in groups.values():
        base = next(pair for pair in group if pair[0]["action"]["kind"] == "noop")
        actions = [pair for pair in group if pair is not base]
        if not actions:
            continue
        best = max(pred[0] for _, pred in group)
        leaders = [item for item in group if abs(item[1][0] - best) <= 1e-9]
        predicted_ties += len(leaders) > 1
        if len(leaders) == 1:
            rankings.append(max(row["service"][0] for row, _ in group) - leaders[0][0]["service"][0])
        for row, pred in actions:
            gain_error.append((pred[0] - base[1][0]) - (row["service"][0] - base[0]["service"][0]))
            loss_error.append((base[0]["service"][1] - row["service"][1]) - (base[1][1] - pred[1]))
    return {
        "forecast_brier": mean(brier) if brier else None,
        "constant_risk_brier": mean(brier_prior) if brier_prior else None,
        "demand_mae_kbps": mean(demand) if demand else None,
        "demand_persistence_mae_kbps": mean(demand_persistence) if demand_persistence else None,
        "twin_service_mae": [mean(e) for e in errors],
        "service_persistence_mae": [mean(e) if e else None for e in baseline_errors],
        "untied_critical_ranking_regret": mean(rankings) if rankings else None,
        "matched_groups_with_predicted_ties": predicted_ties,
        "candidate_optimistic_gain_residuals": gain_error,
        "candidate_underestimated_loss_residuals": loss_error,
    }


def calibration_report(bundle, rows, c):
    """Episode-wise maxima over candidate-pair residuals, split from model selection."""
    paired = defaultdict(list)
    for row in rows:
        paired[row["pair"]].append(row)
    result = {}
    coverage = c["calibration_coverage"]
    for key in ("twin_telemetry", "twin_forecast"):
        maxima = defaultdict(lambda: [0.0, 0.0])
        for group in paired.values():
            base = next(row for row in group if row["action"]["kind"] == "noop")
            def estimate(row):
                context = forecast(bundle, row["features"]) if key == "twin_forecast" else []
                return [min(1, max(0, p)) for p in predict(bundle[key], row["features"] + context + row["action_features"])]
            base_prediction = estimate(base)
            for row in group:
                if row is base:
                    continue
                prediction = estimate(row)
                residuals = [prediction[0] - base_prediction[0] - (row["service"][0] - base["service"][0]),
                             base["service"][1] - row["service"][1] - (base_prediction[1] - prediction[1])]
                maximum = maxima[row["seed_group"]]
                for i in range(2):
                    maximum[i] = max(maximum[i], residuals[i])
        # Calibrate the maximum of both errors to jointly cover both endpoints.
        values = sorted(max(errors) for errors in maxima.values())
        rank = math.ceil((len(values) + 1) * coverage)
        usable = len(values) >= 10 and rank <= len(values)
        bound = values[rank - 1] if usable else 1.0
        result[key] = {"usable": usable, "groups": len(values), "target_coverage": coverage,
                       "gain_buffer": bound, "loss_buffer": bound,
                       "episode_max_residuals": dict(maxima)}
    return result


def tune_robust_weights(bundle, rows, c):
    """Tune a modest grid using only the validation-selection groups."""
    pairs = defaultdict(list)
    for row in rows:
        pairs[row["pair"]].append(row)
    samples = []
    for group in pairs.values():
        base = next(r for r in group if r["action"]["kind"] == "noop")
        def estimate(row):
            return [min(1.0, max(0.0, p)) for p in predict(bundle["twin_forecast"],
                    row["features"] + forecast(bundle, row["features"]) + row["action_features"])]
        base_pred = estimate(base)
        options = [(0., 0., 0., 0., 0., 0.)]
        for row in group:
            if row is base:
                continue
            pred = estimate(row)
            gain, loss = pred[0] - base_pred[0], base_pred[1] - pred[1]
            if gain < c["min_gain"] or loss > c["loss_limit"]:
                continue
            a = row["action_features"]
            cost = a[4] / c["power_step_db"] if row["action"]["kind"] == "power" else 0
            load = a[8] / c["max_users_per_target"]
            options.append((gain, max(0, loss), cost, load, row["service"][0] - base["service"][0],
                            max(0, base["service"][1] - row["service"][1])))
        samples.append(options)
    if not samples:
        return c["robust_weights"]
    def quality(weights):
        selected = [max(group, key=lambda r: r[0] - weights[0]*r[1] - weights[1]*r[2] - weights[2]*r[3]) for group in samples]
        return mean(r[4] - 2*r[5] for r in selected)
    combinations = [(loss, energy, load) for loss in (.25, .8, 1.5) for energy in (0., .02, .05) for load in (0., .05, .1)]
    best = max(combinations, key=quality)
    return dict(zip(("loss", "energy", "load", "failure"), (*best, c["robust_weights"]["failure"])))


def fit_ranker(bundle, training, validation, contexts, c):
    def baselines(rows):
        return {r["pair"]: r["service"] for r in rows if r["action"]["kind"] == "noop"}
    base = baselines(training)
    x, y = [], []
    for row, f in zip(training, contexts, strict=True):
        if row["action"]["kind"] == "noop":
            continue
        x.append(row["features"] + f + row["action_features"])
        observed = base[row["pair"]]
        y.append([row["service"][0] - observed[0] - 2*max(0, observed[1] - row["service"][1])])
    ranker = fit_trees(x, y)
    groups = defaultdict(list)
    for row in validation:
        groups[row["pair"]].append(row)
    weighted_scores, learned_scores = [], []
    weights = bundle["robust_weights"]
    for group in groups.values():
        base_row = next(r for r in group if r["action"]["kind"] == "noop")
        f = forecast(bundle, base_row["features"])
        base_pred = predict(bundle["twin_forecast"], base_row["features"] + f + base_row["action_features"])
        base_pred = [min(1, max(0, p)) for p in base_pred]
        candidates = [(0., 0., 0.)]
        for row in group:
            if row is base_row:
                continue
            features = row["features"] + f + row["action_features"]
            pred = [min(1, max(0, p)) for p in predict(bundle["twin_forecast"], features)]
            gain, loss = pred[0] - base_pred[0], base_pred[1] - pred[1]
            if gain < c["min_gain"] or loss > c["loss_limit"]:
                continue
            a = row["action_features"]
            cost = a[4] / c["power_step_db"] if row["action"]["kind"] == "power" else 0
            load = a[8] / c["max_users_per_target"]
            score = gain - weights["loss"]*max(0,loss) - weights["energy"]*cost - weights["load"]*load
            observed = row["service"][0] - base_row["service"][0] - 2*max(0, base_row["service"][1]-row["service"][1])
            candidates.append((score, predict(ranker, features)[0], observed))
        weighted_scores.append(max(candidates, key=lambda r:r[0])[2])
        learned_scores.append(max(candidates, key=lambda r:r[1])[2])
    metrics = {"weighted_utility": mean(weighted_scores) if weighted_scores else None,
               "learned_utility": mean(learned_scores) if learned_scores else None}
    mode = "learned" if weighted_scores and metrics["learned_utility"] > metrics["weighted_utility"] else "weighted"
    return ranker, mode, metrics


def fit_effect_twin(rows, inputs, estimator):
    """Use common-prefix pairs to learn action effects directly."""
    reference = {r["pair"]: (r, x) for r, x in zip(rows, inputs, strict=True) if r["action"]["kind"] == "noop"}
    noop = next(iter(reference.values()))[0]["action_features"]
    width = len(noop)
    baseline = fit_linear([x[:-width] for _, x in reference.values()], [r["service"] for r, _ in reference.values()])
    features, effects = [], []
    for row, x in zip(rows, inputs, strict=True):
        if row["action"]["kind"] == "noop":
            continue
        base = reference[row["pair"]][0]["service"]
        features.append(x)
        effects.append([y - y0 for y, y0 in zip(row["service"], base, strict=True)])
    return {"kind": "paired_effect", "noop_features": noop, "baseline": baseline,
            "effect": estimator(features, effects)}


def pair_effect_scores(choices, validation, inputs):
    noops = {r["pair"]: (r, x) for r, x in zip(validation, inputs, strict=True) if r["action"]["kind"] == "noop"}
    def clipped(model, features):
        return [min(1., max(0., p)) for p in predict(model, features)]

    results = {}
    for key, model in choices.items():
        reference = {pair: clipped(model, x) for pair, (_, x) in noops.items()}
        absolute, effects = [], defaultdict(list)
        for row, x in zip(validation, inputs, strict=True):
            pred = clipped(model, x)
            absolute.extend(abs(y - value) for y, value in zip(row["service"], pred, strict=True))
            if row["action"]["kind"] != "noop":
                base = noops[row["pair"]][0]["service"]
                effects[row["seed_group"]].extend(abs((y - y0) - (value - ref)) for y, y0, value, ref in
                    zip(row["service"], base, pred, reference[row["pair"]], strict=True))
        results[key] = {"absolute_mae": mean(absolute),
                        "mean_group_effect_mae": mean(map(mean, effects.values())) if effects else None}
    return results


def train(rows, c, folds):
    training = [row for row in rows if row["split"] == "train"]
    validation = [row for row in rows if row["split"] == "validation"]
    extended = c.get("protocol", 1) == 2
    calibration = []
    if extended:
        families = defaultdict(set)
        for row in validation:
            families[row.get("scenario_id", "")].add(row["seed_group"])
        # Preserve representation in calibration and model selection when a family has at least two groups.
        calibration_groups = {group for groups in families.values() for group in sorted(groups)[::2]}
        calibration = [r for r in validation if r["seed_group"] in calibration_groups]
        validation = [r for r in validation if r["seed_group"] not in calibration_groups]
    training_noop = [row for row in training if row["action"]["kind"] == "noop"]
    seed_groups = sorted({r["seed_group"] for r in training_noop})
    if not 2 <= folds <= len(seed_groups):
        raise ValueError("Use at least two nonempty training folds formed by distinct seed groups")
    if not any(r["action"]["kind"] != "noop" for r in training):
        raise ValueError("No training records contain an applied action")
    partition = {seed: index % folds for index, seed in enumerate(seed_groups)}
    forecast_family = "linear"
    forecast_selection = {}
    validation_noop = [r for r in validation if r["action"]["kind"] == "noop"]
    if extended and validation_noop:
        for family in ("linear", "tree"):
            fitted = fit_forecast(training_noop, family)
            forecast_selection[family] = mean((forecast(fitted, r["features"])[0] - r["risk"])**2
                + (abs(forecast(fitted, r["features"])[1] - r["demand_kbps"]) / max(1, c["critical_kbps"]))**2
                for r in validation_noop)
        forecast_family = min(forecast_selection, key=forecast_selection.get)
    fold_models = [
        fit_forecast([r for r in training_noop if partition[r["seed_group"]] != fold], forecast_family)
        for fold in range(folds)
    ]
    outcomes = [r["service"] for r in training]
    context = [forecast(fold_models[partition[r["seed_group"]]], r["features"]) for r in training]
    bundle = {
        "schema": 2 if extended else 1, "protocol": c.get("protocol", 1),
        "forecast_horizon": c.get("forecast_horizon", c["horizon"]), "folds": partition,
        **fit_forecast(training_noop, forecast_family), "forecast_selection": forecast_selection,
        "forecast_family": forecast_family,
        "history": c["history"], "horizon": c["horizon"], "target": c["target"], "epoch_ms": c["epoch_ms"],
        "twin_telemetry": fit_linear([r["features"] + r["action_features"] for r in training], outcomes),
        "twin_forecast": fit_linear(
            [r["features"] + f + r["action_features"] for r, f in zip(training, context, strict=True)],
            outcomes,
        ),
    }
    if extended and validation:
        selection = {}
        for key in ("twin_telemetry", "twin_forecast"):
            def features(row, context_value):
                return row["features"] + (context_value if key == "twin_forecast" else []) + row["action_features"]
            training_inputs = [features(r, f) for r, f in zip(training, context, strict=True)]
            validation_inputs = [features(r, forecast(bundle, r["features"])) for r in validation]
            choices = {"ridge": bundle[key], "tree": fit_trees(training_inputs, outcomes),
                       "paired_ridge": fit_effect_twin(training, training_inputs, fit_linear),
                       "paired_tree": fit_effect_twin(training, training_inputs, fit_trees)}
            scores = pair_effect_scores(choices, validation, validation_inputs)
            name = min(scores, key=lambda k: (
                scores[k]["mean_group_effect_mae"] if scores[k]["mean_group_effect_mae"] is not None else math.inf,
                scores[k]["absolute_mae"],
            ))
            bundle[key] = choices[name]
            selection[key] = {"scores": scores, "selected": name}
        bundle["selection"] = selection
    if extended:
        bundle["robust_weights"] = tune_robust_weights(bundle, validation, c)
        bundle["ranker"], bundle["robust_selector"], bundle["ranker_validation"] = fit_ranker(bundle, training, validation, context, c)
        bundle["calibration"] = calibration_report(bundle, calibration, c)
        bundle["calibration_groups"] = sorted({r["seed_group"] for r in calibration})
        bundle["validation_selection_groups"] = sorted({r["seed_group"] for r in validation})
        matrices = {"twin_telemetry": [r["features"] + r["action_features"] for r in training],
                    "twin_forecast": [r["features"] + f + r["action_features"] for r, f in zip(training, context, strict=True)]}
        bundle["feature_support"] = {
            key: {"lower": list(map(min, zip(*matrix))), "upper": list(map(max, zip(*matrix))),
                  "max_outside_features": max(1, int(.20 * len(matrix[0])))}
            for key, matrix in matrices.items()}
    bundle["validation"] = validation_report(bundle, validation, training_noop, c)
    return bundle


def main():
    from scenario import load_config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args()
    config = load_config(args.config)
    bundle = train(read_labels(args.labels, config), config, args.folds)
    bundle["input_labels"] = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in args.labels}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(bundle, stream, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
