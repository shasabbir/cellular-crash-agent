"""Analyze complete matched-episode sets using paired stratified bootstrap draws."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
import random
from statistics import NormalDist, mean, variance

from scenario import ARMS, ORIGINAL_ARMS, ABLATIONS
from scenario import fingerprint


def read_groups(roots, arms=ARMS, required_split="test", protocol=None):
    groups = {}
    seeds = set()
    protocol_id = fingerprint(protocol) if protocol else None
    for root in roots:
        runs = {}
        for arm in arms:
            directory = root / arm
            meta = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            if meta["status"] != "complete" or meta["arm"] != arm:
                raise ValueError(f"Incomplete or misidentified arm {directory}")
            if protocol and (meta.get("protocol_id") != protocol_id
                             or meta["binary_sha256"] != protocol["identities"]["simulator_sha256"]
                             or meta["source_sha256"] != protocol["identities"]["source_sha256"]
                             or (arm not in {"B0", "B1"} and
                                 meta["model_sha256"] != protocol["identities"]["models_sha256"])):
                raise ValueError(f"Run provenance differs from the frozen protocol: {directory}")
            data = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
            for key in ("wall_seconds", "simulator_peak_ram_kib", "trace_total_bytes", "peak_total_gpu_vram_mib"):
                data[key] = meta.get(key)
            runs[arm] = (meta, data)
        reference = runs.get("P", runs.get("A", next(iter(runs.values()))))[0]
        config_key = "control_config_sha256" if "A-alt" in arms else "config_sha256"
        keys = ("episode_id", config_key, "generator_input_sha256", "split", "binary_sha256")
        if any(any(meta[key] != reference[key] for key in keys) for meta, _ in runs.values()):
            raise ValueError(f"Runs are not matched in {root}")
        paired_checkpoint = len(arms) > 1 and ("A" in arms or {"P", "B2"} <= set(arms))
        if paired_checkpoint and (not reference.get("checkpoint_session") or any(
                meta.get("checkpoint_session") != reference["checkpoint_session"] for meta, _ in runs.values())):
            raise ValueError(f"The enhanced arms must originate from a shared simulator checkpoint: {root}")
        if paired_checkpoint:
            checkpoints = {meta.get("decision_checkpoint_epoch") for meta, _ in runs.values()
                           if meta.get("decision_checkpoint_epoch") is not None}
            if not checkpoints:
                raise ValueError(f"Missing live decision barrier: {root}")
            epoch = min(checkpoints)
            hashes = set()
            for arm, (meta, _) in runs.items():
                with (root / arm / "telemetry.jsonl").open(encoding="utf-8") as stream:
                    prefix = [json.loads(stream.readline()) for _ in range(meta.get("decision_checkpoint_epoch", epoch))]
                if meta.get("prefix_sha256") and meta["prefix_sha256"] != fingerprint(prefix):
                    raise ValueError(f"Inherited prefix hash mismatch in {root / arm}")
                hashes.add(fingerprint(prefix[:epoch]))
            if len(hashes) != 1:
                raise ValueError(f"Enhanced arms do not share their pre-intervention telemetry: {root}")
        if any(runs[arm][0]["model_sha256"] != reference["model_sha256"] for arm in arms if arm not in {"B0", "B1"}):
            raise ValueError(f"Model bundles differ within {root}")
        if reference["split"] != required_split:
            raise ValueError(f"Expected {required_split} episodes: {root}")
        episode = reference["episode_id"]
        if episode in groups or reference["seed_group"] in seeds:
            raise ValueError(f"Repeated episode or seed in {root}; use independent episode seeds")
        seeds.add(reference["seed_group"])
        groups[episode] = (reference["scenario_id"], {arm: data for arm, (_, data) in runs.items()})
    return groups


def paired(groups, margin, draws, seed, weights=None, primary_pair=None):
    families = defaultdict(list)
    clean = []
    for family, metrics in groups.values():
        if family == "clean":
            clean.append(metrics)
        else:
            families[family].append(metrics)
    if not families or any(len(pairs) < 2 for pairs in families.values()):
        raise ValueError("Need at least two complete disruption episodes per included family")
    if weights is None:
        weights = {family: 1 / len(families) for family in families}
    if set(weights) != set(families) or any(w <= 0 for w in weights.values()) or abs(sum(weights.values()) - 1) > 1e-8:
        raise ValueError("Family weights must be positive, cover the observed families, and sum to one")

    arms = tuple(next(iter(groups.values()))[1])
    enhanced = "A" in arms and "critical_deficit_seconds" in next(iter(groups.values()))[1]["A"]
    if primary_pair and not set(primary_pair) <= set(arms):
        raise ValueError("Both frozen primary arms must be present")
    selected = primary_pair or (("A", "R") if enhanced and "R" in arms else None)
    primary_keys = (f"{selected[0]}_minus_{selected[1]}_deficit_seconds",
                    f"{selected[1]}_minus_{selected[0]}_protected_pp") if selected else (
                    "P_minus_B1_recovery_seconds", "B1_minus_P_unaffected_pp")

    def contrasts(by_family):
        values = defaultdict(float)
        for family, pairs in by_family.items():
            w = weights[family]
            for arm in (a for a in ("B1", "B2", "B3", "B4") if a in arms and "P" in arms):
                values[f"P_minus_{arm}_recovery_seconds"] += w * mean(
                    pair["P"]["recovery_seconds"] - pair[arm]["recovery_seconds"] for pair in pairs
                )
                values[f"{arm}_minus_P_unaffected_pp"] += w * mean(
                    100 * (pair[arm]["unaffected_attainment"] - pair["P"]["unaffected_attainment"])
                    for pair in pairs
                )
            if "P" in arms and "B2" in arms:
                values["P_minus_B2_breaches_per_episode"] += w * mean(
                    p["P"]["verification_breaches"] - p["B2"]["verification_breaches"] for p in pairs)
            if "P" in arms and "B4" in arms:
                values["P_minus_B4_critical_availability_pp"] += w * mean(
                    100 * (p["P"]["critical_availability"] - p["B4"]["critical_availability"]) for p in pairs)
            if enhanced:
                for arm in (a for a in arms if a != "A"):
                    values[f"A_minus_{arm}_deficit_seconds"] += w * mean(
                        p["A"]["critical_deficit_seconds"] - p[arm]["critical_deficit_seconds"] for p in pairs)
                    values[f"{arm}_minus_A_protected_pp"] += w * mean(
                        100 * (p[arm].get("protected_time_mean", p[arm]["unaffected_attainment"])
                               - p["A"].get("protected_time_mean", p["A"]["unaffected_attainment"])) for p in pairs)
            if primary_pair:
                treatment, control = primary_pair
                values[primary_keys[0]] += w * mean(
                    p[treatment]["critical_deficit_seconds"] - p[control]["critical_deficit_seconds"] for p in pairs)
                values[primary_keys[1]] += w * mean(
                    100 * (p[control]["protected_time_mean"] - p[treatment]["protected_time_mean"]) for p in pairs)
        return dict(values)

    point = contrasts(families)
    bootstrap = {key: [] for key in point}
    rng = random.Random(seed)
    for _ in range(draws):
        estimate = contrasts({family: rng.choices(pairs, k=len(pairs)) for family, pairs in families.items()})
        for key, value in estimate.items():
            bootstrap[key].append(value)
    for series in bootstrap.values():
        series.sort()

    def quantile(series, p):
        index = p * (len(series) - 1)
        lo = int(index)
        hi = min(lo + 1, len(series) - 1)
        return series[lo] + (index - lo) * (series[hi] - series[lo])

    bounds = {key: {
        "estimate": point[key],
        "two_sided_95": [quantile(series, 0.025), quantile(series, 0.975)],
        "one_sided_upper_95": quantile(series, 0.95),
    } for key, series in bootstrap.items()}
    # Center bootstrap errors at the sample estimate to test the predeclared
    # zero-effect secondary contrasts. Report Holm-adjusted two-sided p values.
    secondary_keys = [key for key in bounds if key not in primary_keys]
    raw_p = {key: (1 + sum(abs(value - point[key]) >= abs(point[key]) for value in bootstrap[key])) / (draws + 1)
             for key in secondary_keys}
    adjusted = 0.0
    for i, key in enumerate(sorted(raw_p, key=raw_p.get)):
        adjusted = max(adjusted, min(1., (len(raw_p) - i) * raw_p[key]))
        bounds[key].update(secondary_p_value=raw_p[key], secondary_holm_p_value=adjusted)
    tracked = ("last_shock_recovery_seconds", "last_shock_recovered", "protected_time_mean", "p05_goodput_kbps",
               "p95_epoch_user_mean_delay_ms", "jain_user_goodput_fairness", "undelivered_at_stop_fraction",
               "rollback_requests", "rollback_confirmations", "rollback_failures", "simulated_radio_site_energy_j",
               "llm_calls", "llm_valid", "llm_timeouts", "llm_generated_tokens", "llm_disagreements", "llm_stale_plans",
               "llm_inference_wall_seconds", "wall_seconds", "simulator_peak_ram_kib", "trace_total_bytes", "peak_total_gpu_vram_mib")
    summaries = {}
    for arm in arms:
        summaries[arm] = {}
        for key in tracked:
            data = [pairs[arm][key] for _, pairs in groups.values() if pairs[arm].get(key) is not None]
            if data:
                ordered = sorted(data)
                summaries[arm][key] = {"count": len(data), "mean": mean(data), "p95": quantile(ordered, .95), "max": ordered[-1]}
    return {
        "paired_episodes": {family: len(pairs) for family, pairs in families.items()},
        "family_weights": weights, "bootstrap_draws": draws, "bootstrap_seed": seed,
        "episodes_by_id": sorted(groups),
        "by_family": {family: {
            arm: {
                key: mean(pair[arm][key] for pair in pairs)
                for key in ("recovery_seconds", "recovered", "critical_availability",
                            "unaffected_attainment", "verification_breaches", *(["critical_deficit_seconds"] if enhanced else []))
            } for arm in arms
        } for family, pairs in families.items()},
        "contrasts": bounds,
        "arm_operational_summary": summaries,
        "unaffected_margin_pp": margin,
        "primary_contrast": f"{selected[0]} vs {selected[1]} critical deficit and protected attainment" if selected else
                            "P vs B1 recovery and unaffected attainment" if "P" in arms and "B1" in arms else None,
        "primary_joint_criterion_met": (
            bounds[primary_keys[0]]["one_sided_upper_95"] < 0
            and bounds[primary_keys[1]]["one_sided_upper_95"] < margin
            if all(key in bounds for key in primary_keys) else None),
        "clean_episodes": len(clean),
        "clean_episodes_with_any_apply_request": {
            arm: sum(pair[arm]["apply_requests"] > 0 for pair in clean) for arm in arms
        },
    }


def size_from_development(groups, delta, margin, expected_harm=0.):
    """Approximate equal-family paired sizing using independent development runs."""
    values = defaultdict(list)
    for family, arms in groups.values():
        if family != "clean":
            a, r = arms["A"], arms["R"]
            values[family].append((a["critical_deficit_seconds"] - r["critical_deficit_seconds"],
                                   100 * (r["protected_time_mean"] - a["protected_time_mean"])))
    if not values or any(len(v) < 2 for v in values.values()) or not delta > 0 or not margin > expected_harm:
        raise ValueError("Need at least two matched development disruptions per included family and positive effect margins")
    z = NormalDist().inv_cdf(.95) + NormalDist().inv_cdf(.8)
    strata = len(values)
    required = [math.ceil(z*z * sum(variance(v[i] for v in rows) for rows in values.values()) / (strata * gap)**2)
                for i, gap in enumerate((delta, margin - expected_harm))]
    return {"method": "normal approximation with equal nominal family weights", "family_counts": {k:len(v) for k,v in values.items()},
            "delta_deficit_seconds": delta, "margin_pp": margin, "assumed_harm_pp": expected_harm,
            "minimum_per_family_by_endpoint": dict(zip(("deficit", "protected"), required)),
            "recommended_per_family": max(6, *required)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episodes", nargs="+", type=Path, required=True)
    parser.add_argument("--margin-pp", type=float)
    parser.add_argument("--weights", type=Path, help="predeclared family-to-weight JSON; default equal weights")
    parser.add_argument("--draws", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--protocol-lock", type=Path, help="Use the frozen analysis settings and check run provenance")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original", action="store_true", help="Analyze the original six-arm protocol")
    parser.add_argument("--arms", nargs="+", choices=(*ARMS, *ABLATIONS, "A-alt"), help="Analyze one matched robustness, scale, ablation or alternate-model set")
    parser.add_argument("--size-for-deficit-seconds", type=float, help="Size from matched validation A/R episodes instead of opening test outputs")
    parser.add_argument("--assumed-protected-harm-pp", type=float, default=0.)
    args = parser.parse_args()
    protocol = None
    defaults = {"margin_pp": None, "draws": 10000, "seed": 18753}
    if args.protocol_lock:
        from freeze_protocol import read_lock

        if args.original or args.weights or args.size_for_deficit_seconds is not None:
            parser.error("Frozen analysis uses the enhanced protocol and its declared equal family weights")
        try:
            protocol = read_lock(args.protocol_lock)
        except (OSError, ValueError, KeyError) as error:
            parser.error(str(error))
        defaults = protocol["analysis"]
    for field, default in defaults.items():
        value = getattr(args, field)
        if protocol and value is not None and value != default:
            parser.error(f"{field} differs from the frozen protocol")
        if value is None:
            setattr(args, field, default)
    if args.margin_pp is None or not 0 < args.margin_pp < 100 or args.draws < 1000:
        parser.error("Specify a valid service-loss margin and at least 1000 bootstrap draws")
    weights = json.loads(args.weights.read_text(encoding="utf-8")) if args.weights else None
    arms = args.arms or (ORIGINAL_ARMS if args.original else ARMS)
    if args.size_for_deficit_seconds is not None:
        groups = read_groups(args.episodes, ("R", "A"), required_split="validation")
        result = size_from_development(groups, args.size_for_deficit_seconds, args.margin_pp, args.assumed_protected_harm_pp)
    else:
        groups = read_groups(args.episodes, arms, protocol=protocol)
        if protocol and set(arms) == set(ARMS) and sorted(groups) != protocol["nominal_episodes"]:
            parser.error("Primary analysis requires precisely the frozen nominal episodes")
        pair = protocol.get("primary_policy_pair") if protocol and set(arms) == set(ARMS) else None
        result = paired(groups, args.margin_pp, args.draws, args.seed, weights, primary_pair=pair)
        if protocol:
            result["protocol_id"] = fingerprint(protocol)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()

