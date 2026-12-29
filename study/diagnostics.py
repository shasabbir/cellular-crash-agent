"""Score frozen forecasts/twins against completed held-out counterfactual labels."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

from freeze_protocol import read_lock
from models import Models
from run import digest, read_rows, write_json
from scenario import fingerprint, load_config
from telemetry import Observation


def test_rows(paths, protocol=None):
    seen = set()
    protocol_id = fingerprint(protocol) if protocol else None
    for path in paths:
        summary = json.loads(path.parent.joinpath("replay-summary.json").read_text())
        anchor = json.loads(path.parent.joinpath("anchor", "manifest.json").read_text())
        if (summary["status"] != "complete" or summary["labels_sha256"] != digest(path)
                or anchor["status"] != "complete" or anchor["split"] != "test"):
            raise ValueError(f"Expected complete independent test labels: {path}")
        if protocol and (summary.get("protocol_id") != protocol_id or anchor.get("protocol_id") != protocol_id
                         or anchor["binary_sha256"] != protocol["identities"]["simulator_sha256"]
                         or anchor["source_sha256"] != protocol["identities"]["source_sha256"]):
            raise ValueError(f"Diagnostic replay differs from the frozen protocol: {path}")
        frames = [json.loads(line) for line in path.parent.joinpath("anchor", "telemetry.jsonl").read_text().splitlines()]
        for line in path.read_text().splitlines():
            row = json.loads(line)
            key = (row["pair"], fingerprint(row["action"]))
            if (key in seen or row["split"] != "test" or row["episode_id"] != anchor["episode_id"]
                    or row["prefix_sha256"] != fingerprint(frames[:row["epoch"]])):
                raise ValueError(f"Duplicate or invalid held-out branch: {key}")
            seen.add(key)
            yield {**row, "scenario_id": anchor["scenario_id"]}


def summarize(rows, model, c):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["pair"]].append(row)
    errors = defaultdict(list)
    forecasts = []
    gain_buffer, loss_buffer = model.calibration_bounds()
    episode_coverage = defaultdict(list)
    decision_safety = defaultdict(list)
    family_coverage = defaultdict(list)
    rank_regret = []
    for group in grouped.values():
        base = next(row for row in group if row["action"]["kind"] == "noop")
        prediction = model.forecast(base["features"])
        forecasts.append((prediction[0], base["risk"], prediction[1], base["demand_kbps"]))
        def estimate(r):
            return model.twin(r["features"] + model.forecast(r["features"]) + r["action_features"])
        base_pred = estimate(base)
        ranked = []
        for row in group:
            pred = estimate(row)
            observed_gain = row["service"][0] - base["service"][0]
            observed_loss = base["service"][1] - row["service"][1]
            gain = pred[0] - base_pred[0]
            loss = base_pred[1] - pred[1]
            ranked.append((gain, observed_gain))
            if row is base:
                continue
            # Only the original error-maximum calibration defines prediction intervals.
            covered = gain - gain_buffer <= observed_gain and loss + loss_buffer >= observed_loss
            predicted_pass = gain - gain_buffer >= c["min_gain"] and loss + loss_buffer <= c["loss_limit"]
            observed_pass = observed_gain >= c["min_gain"] and observed_loss <= c["loss_limit"]
            decision_safety[row["seed_group"]].append(not predicted_pass or observed_pass)
            episode_coverage[row["seed_group"]].append(covered)
            if row.get("scenario_id"):
                family_coverage[row["scenario_id"]].append(covered)
            errors[row["action"]["kind"]].append({"gain_error": abs(gain-observed_gain), "loss_error": abs(loss-observed_loss),
                "covered": covered, "predicted_pass": predicted_pass, "observed_pass": observed_pass,
                "false_safe": predicted_pass and not observed_pass, "missed_benefit": not predicted_pass and observed_pass})
        rank_regret.append(max(v[1] for v in ranked) - max(ranked, key=lambda v: v[0])[1])
    bins = []
    for i in range(10):
        values = [(p, y) for p, y, _, _ in forecasts if min(9, int(p*10)) == i]
        if values:
            bins.append({"bin": i, "count": len(values), "predicted": mean(x[0] for x in values),
                         "observed": mean(x[1] for x in values)})
    hits = sum(p >= c["forecast_threshold"] and y for p, y, _, _ in forecasts)
    positives = sum(y for _, y, _, _ in forecasts)
    flagged = sum(p >= c["forecast_threshold"] for p, _, _, _ in forecasts)
    from sklearn.metrics import precision_recall_curve

    precision, recall, thresholds = precision_recall_curve(
        [y for _, y, _, _ in forecasts], [p for p, _, _, _ in forecasts]
    ) if positives else ([], [], [])
    return {"episodes_with_actions": len(episode_coverage), "paired_decisions": len(grouped),
            "forecast_brier": mean((p-y)**2 for p,y,_,_ in forecasts),
            "forecast_precision": hits/flagged if flagged else None, "forecast_recall": hits/positives if positives else None,
            "forecast_precision_recall_curve": [
                {"threshold": float(t), "precision": float(p), "recall": float(r)}
                for t, p, r in zip(thresholds, precision, recall)
            ],
            "forecast_calibration": bins, "demand_mae_kbps_per_critical_ue": mean(abs(p-y) for _,_,p,y in forecasts),
            "calibration_strategy": model.bundle.get("calibration_strategy", "joint_effect_errors"),
            "joint_episode_coverage": mean(all(values) for values in episode_coverage.values()) if (
                episode_coverage and model.bundle.get("calibration_strategy", "joint_effect_errors") == "joint_effect_errors"
            ) else None,
            "sampled_episode_without_false_acceptance": mean(all(values) for values in decision_safety.values()) if decision_safety else None,
            "coverage_by_family": {family: {"pairs": len(values), "joint_action_coverage": mean(values)}
                                   for family, values in family_coverage.items()},
            "ranking_regret": mean(rank_regret), "gain_buffer": gain_buffer, "loss_buffer": loss_buffer,
            "by_action": {key: {"count": len(values), **{field: mean(v[field] for v in values) for field in values[0]},
                "false_safe_among_passed": (sum(v["false_safe"] for v in values) / sum(v["predicted_pass"] for v in values)
                                            if any(v["predicted_pass"] for v in values) else None),
                "missed_benefit_among_blocked": (sum(v["missed_benefit"] for v in values) / sum(not v["predicted_pass"] for v in values)
                                                 if any(not v["predicted_pass"] for v in values) else None)}
                          for key, values in errors.items()}}


def event_warnings(paths, model):
    families = defaultdict(lambda: {"warning_lead_seconds": [], "entries_into_breach": 0,
                                    "healthy_decisions": 0, "false_alarm_decisions": 0})
    for path in paths:
        anchor = path.parent / "anchor"
        c = load_config(anchor / "config.json")
        horizon = c["forecast_horizon"]
        frames = read_rows(anchor / "telemetry.jsonl")
        entries = [
            current["epoch"] for previous, current in zip(frames, frames[1:])
            if current["epoch"] > c["reasoning_start"] and previous["critical"] is not None
            and current["critical"] is not None and current["critical"] < c["target"] <= previous["critical"]
        ]
        summary = families[c["family"]]
        earliest = {}
        eligible = set()
        observer = Observation(c)
        for frame in frames[:max(0, len(frames) - horizon)]:
            observer.update(frame)
            epoch = frame["epoch"]
            if epoch < c["reasoning_start"] or frame["critical"] is None or frame["critical"] < c["target"]:
                continue
            if any(future["critical"] is None for future in frames[epoch:epoch + horizon]):
                continue
            next_entry = next((t for t in entries if epoch < t <= epoch + horizon), None)
            if next_entry is not None:
                eligible.add(next_entry)
            summary["healthy_decisions"] += 1
            latest = observer.latest()
            if latest is None or epoch - latest["epoch"] > c["max_age_epochs"]:
                continue
            if model.forecast(observer.features(epoch))[0] < c["forecast_threshold"]:
                continue
            if next_entry is not None:
                earliest.setdefault(next_entry, epoch)
            else:
                summary["false_alarm_decisions"] += 1
        summary["entries_into_breach"] += len(eligible)
        summary["warning_lead_seconds"].extend((t - first) * c["epoch_ms"] / 1000 for t, first in earliest.items())
    for summary in families.values():
        events = summary["entries_into_breach"]
        decisions = summary["healthy_decisions"]
        summary["event_recall"] = len(summary["warning_lead_seconds"]) / events if events else None
        summary["false_alarm_rate_per_healthy_decision"] = summary["false_alarm_decisions"] / decisions if decisions else None
    return families


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--labels", nargs="+", type=Path, required=True)
    parser.add_argument("--protocol-lock", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    c = load_config(args.config)
    model = Models(args.models, c)
    protocol = read_lock(args.protocol_lock)
    if model.identity != protocol["identities"]["models_sha256"]:
        parser.error("The diagnostic bundle differs from the frozen model")
    if args.out.exists():
        parser.error("Output already exists")
    rows = list(test_rows(args.labels, protocol))
    if not rows:
        parser.error("No complete diagnostic labels are available")
    result = summarize(rows, model, c)
    result["event_warnings_by_family"] = event_warnings(args.labels, model)
    write_json(args.out, {**result, "protocol_id": fingerprint(protocol)})


if __name__ == "__main__":
    main()
