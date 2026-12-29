"""Check development policy evidence and size the untouched nominal comparison."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import NormalDist, variance

from analyze import read_groups
from audit_counterfactuals import audit as audit_command_prefix
from freeze_protocol import read_matrix
from run import digest, read_rows
from scenario import ARMS, FAMILIES, fingerprint


def joint_sample_size(contrasts, delta, margin, expected_harm):
    """Conservative equal-family allocation with a proxy variance for unseen compound faults."""
    if delta <= 0 or not 0 <= expected_harm < margin:
        raise ValueError("Use a positive practical improvement and an expected harm below the protective margin")
    variances = {family: [variance(values) for values in zip(*pairs, strict=True)]
                 for family, pairs in contrasts.items()}
    proxy = [max(v[i] for v in variances.values()) for i in range(2)]
    # Power each endpoint at 90% so joint power is at least 80% under the planning approximation.
    z = NormalDist().inv_cdf(.95) + NormalDist().inv_cdf(.90)
    n_families = len(variances) + 1
    required = [math.ceil(z*z * (sum(v[i] for v in variances.values()) + proxy[i]) / (n_families * gap)**2)
                for i, gap in enumerate((delta, margin - expected_harm))]
    sensitivity = [math.ceil(z*z * (sum(v[i] for v in variances.values()) + 2 * proxy[i]) / (n_families * gap)**2)
                   for i, gap in enumerate((delta, margin - expected_harm))]
    return {"method": "normal equal-family approximation, 90% marginal power per co-primary endpoint",
            "sample_variances": variances, "unseen_compound_variance_proxy": proxy,
            "recommended_per_family": max(30, *required),
            "per_family_with_double_compound_variance": max(30, *sensitivity)}


def applied_actions(path):
    moves = []
    for row in read_rows(path):
        execution = row["execution"]
        verb = execution["verb"]
        if verb in {"apply", "restore"} and execution["status"] in {"confirmed", "scheduled"}:
            moves.append((row["epoch"], verb, row["action" if verb == "apply" else "restore"]))
    return moves


def audit(manifest, directory, models, delta, margin, expected_harm, duplicate_report=None):
    plan = read_matrix(manifest)
    jobs = plan["jobs"]
    counts = {family: sum(j["config"]["family"] == family for j in jobs) for family in FAMILIES if family != "compound"}
    if (len(jobs) != 24 or set(counts.values()) != {4}
            or any((j["stage"], j["mode"], j["split"]) != ("validation", "evaluate", "validation") for j in jobs)):
        raise ValueError("Use the declared 24-episode development-only validation manifest")
    model_id = digest(models)
    bundle = json.loads(models.read_text(encoding="utf-8"))
    development_groups = set(bundle["folds"]) | set(bundle["calibration_groups"]) | set(bundle["validation_selection_groups"])
    roots = [directory / "validation" / j["id"] for j in jobs]
    twin_primary = all(job["arms"] == ["P", "B2"] for job in jobs)
    treatment, control = ("P", "B2") if twin_primary else ("A", "R")
    groups = read_groups(roots, (treatment, control), required_split="validation")
    if not twin_primary:
        full_jobs = [root for root, job in zip(roots, jobs, strict=True) if tuple(job["arms"]) == ARMS]
        if len(full_jobs) != 4:
            raise ValueError("Expected four complete eight-arm validation episodes")
        read_groups(full_jobs, required_split="validation")
    model_artifacts, runtimes = set(), set()
    binaries, sources = set(), set()
    contrasts, observed = defaultdict(list), []
    for job, root in zip(jobs, roots, strict=True):
        for arm in job["arms"]:
            meta = json.loads((root / arm / "manifest.json").read_text(encoding="utf-8"))
            if (meta["episode_id"] != job["episode_id"] or meta["config_sha256"] != fingerprint(job["config"])
                    or meta["seed_group"] in development_groups
                    or (arm not in {"B0", "B1"} and meta["model_sha256"] != model_id)):
                raise ValueError(f"Unexpected provenance for {job['id']}/{arm}")
            binaries.add(meta["binary_sha256"])
            sources.add(fingerprint(meta["source_sha256"]))
            if arm == "A":
                model_artifacts.add((meta["llm_model"], meta["llm_model_sha256"]))
                runtimes.add(meta["llm_runtime"])
        family, metrics = groups[job["episode_id"]]
        a, r = metrics[treatment], metrics[control]
        endpoints = [a["critical_deficit_seconds"] - r["critical_deficit_seconds"],
                     100 * (r["protected_time_mean"] - a["protected_time_mean"])]
        if family != "clean":
            contrasts[family].append(endpoints)
        observed.append({"job": job["id"], "family": family,
                         "critical_deficit_difference_seconds": endpoints[0], "protected_loss_pp": endpoints[1],
                         "llm_calls": a["llm_calls"], "llm_valid": a["llm_valid"], "llm_accepted_choices": a["llm_accepted_choices"],
                         "llm_disagreements": a["llm_disagreements"],
                         "changed_action_sequence": applied_actions(root / treatment / "decisions.jsonl")
                         != applied_actions(root / control / "decisions.jsonl")})
    calibrated = all(bundle["calibration"][k]["usable"] for k in ("twin_telemetry", "twin_forecast"))
    if twin_primary:
        if len(binaries) != 1 or len(sources) != 1:
            raise ValueError("Primary validation requires one simulator and study source identity")
        cfg = jobs[0]["config"]
        continuation = audit_command_prefix(manifest, directory, "validation")
        duplicates = json.loads(duplicate_report.read_text(encoding="utf-8")) if duplicate_report else {}
        gates = {"both_twins_calibrated": calibrated,
                 "duplicate_continuations_passed": duplicates.get("passed") is True and
                 duplicates.get("simulator_sha256") == next(iter(binaries)),
                 "all_primary_precommand_prefixes_match": continuation["pairs_diverging_before_different_commands"] == 0,
                 "primary_policies_issue_different_commands": any(row["family"] != "clean" and
                    row["changed_action_sequence"] for row in observed)}
        return {"ready_to_freeze": all(gates.values()), "gates": gates, "primary_policy_pair": [treatment, control],
                "validation_manifest_sha256": plan["sha256"], "models_sha256": model_id,
                "validation_simulator_sha256": next(iter(binaries)), "validation_source_sha256": next(iter(sources)),
                "primary": {"alias": cfg["llm_model"], "sha256": cfg["llm_model_sha256"], "runtime": cfg["llm_runtime"]},
                "margin_pp": margin, "delta_deficit_seconds": delta, "assumed_protected_harm_pp": expected_harm,
                "sizing": joint_sample_size(contrasts, delta, margin, expected_harm), "episodes": observed,
                "continuation": continuation, "duplicate_report_sha256": digest(duplicate_report) if duplicate_report else None}
    if len(model_artifacts) != 1 or len(runtimes) != 1 or len(binaries) != 1 or len(sources) != 1:
        raise ValueError("The chosen model, simulator and sources must be constant during policy validation")
    alias, artifact = next(iter(model_artifacts))
    families = {row["family"] for row in observed if row["family"] != "clean"
                and row["llm_accepted_choices"] and row["changed_action_sequence"]}
    gates = {"both_twins_calibrated": calibrated,
             "accepted_advice_with_changed_actions_in_multiple_disruption_families": len(families) >= 2}
    return {"ready_to_freeze": all(gates.values()), "gates": gates, "affected_families": sorted(families),
            "validation_manifest_sha256": plan["sha256"], "models_sha256": model_id,
            "validation_simulator_sha256": next(iter(binaries)), "validation_source_sha256": next(iter(sources)),
            "primary": {"alias": alias, "sha256": artifact, "runtime": next(iter(runtimes))},
            "margin_pp": margin, "delta_deficit_seconds": delta, "assumed_protected_harm_pp": expected_harm,
            "sizing": joint_sample_size(contrasts, delta, margin, expected_harm), "episodes": observed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--margin-pp", type=float, default=5.)
    parser.add_argument("--delta-seconds", type=float, default=1.)
    parser.add_argument("--assumed-protected-harm-pp", type=float, default=0.)
    parser.add_argument("--duplicate-report", type=Path)
    args = parser.parse_args()
    try:
        result = audit(args.manifest, args.runs, args.models, args.delta_seconds, args.margin_pp,
                       args.assumed_protected_harm_pp, args.duplicate_report)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Matched development validation checked. Ready to freeze: {result['ready_to_freeze']}.")


if __name__ == "__main__":
    main()
