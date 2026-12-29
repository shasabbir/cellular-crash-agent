"""Capture and check the held-out protocol identities without launching simulations."""

import argparse
import json
import platform
from pathlib import Path

from run import ROOT, SOURCE_SHA256, digest, git_revision
from scenario import FAMILIES, fingerprint


def read_matrix(path):
    matrix = json.loads(path.read_text(encoding="utf-8"))
    if fingerprint(matrix["jobs"]) != matrix["sha256"]:
        raise ValueError("Campaign manifest hash mismatch")
    return matrix


def identities(manifest, models, simulator):
    build = ROOT / ".work/simulator-build.txt"
    library = simulator.parent.parent / "lib"
    shared_libraries = {path.name: digest(path) for path in sorted(library.glob("libns3*.so"))}
    return {"campaign_sha256": read_matrix(manifest)["sha256"], "models_sha256": digest(models),
            "simulator_sha256": digest(simulator), "simulator_build_sha256": digest(build) if build.exists() else None,
            "shared_library_sha256": shared_libraries,
            "source_sha256": SOURCE_SHA256, "python": platform.python_version()}


def freeze(manifest, models, simulator, analysis, alternate, readiness=None):
    jobs = read_matrix(manifest)["jobs"]
    nominal = [job for job in jobs if job["stage"] == "nominal"]
    if not nominal or any(job["split"] != "test" for job in nominal):
        raise ValueError("Use the final matrix containing the held-out nominal jobs")
    bundle = json.loads(models.read_text(encoding="utf-8"))
    if (bundle.get("protocol") != 2 or not bundle.get("input_labels")
            or not all(bundle.get("calibration", {}).get(key, {}).get("usable")
                       for key in ("twin_telemetry", "twin_forecast"))):
        raise ValueError("Freeze a v2 fitted bundle with recorded development sources and both usable calibrations")
    for name, expected in bundle["input_labels"].items():
        if digest(Path(name)) != expected:
            raise ValueError(f"Development label identity differs from the fitted bundle: {name}")
    quotas = {family: sum(job["config"]["family"] == family for job in nominal) for family in FAMILIES}
    if any(count == 0 for count in quotas.values()):
        raise ValueError("The nominal matrix must cover all scenario families")
    if not 0 < analysis["margin_pp"] < 100 or analysis["draws"] < 1000:
        raise ValueError("Specify the frozen protection margin and at least 1,000 bootstrap draws")
    primary = {(job["config"]["llm_model"], job["config"].get("llm_model_sha256"))
               for job in jobs if job["split"] == "test"}
    if len(primary) != 1 or not alternate["alias"] or alternate["alias"] == nominal[0]["config"]["llm_model"]:
        raise ValueError("Freeze distinct primary and alternate LLMs")
    primary_alias, primary_sha256 = next(iter(primary))
    for value in (alternate["sha256"], primary_sha256):
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("Model artifacts require recorded SHA256 identities")
    if primary_sha256 == alternate["sha256"]:
        raise ValueError("The alternate checkpoint must differ from the primary")
    record = {"schema": 1, "git_head": git_revision(), "identities": identities(manifest, models, simulator),
              "nominal_quotas": quotas, "nominal_episodes": sorted(job["episode_id"] for job in nominal),
              "analysis": analysis, "alternate": alternate,
              "primary": {"alias": primary_alias, "sha256": primary_sha256}}
    if readiness is not None:
        validation = json.loads(readiness.read_text(encoding="utf-8"))
        if (not validation["ready_to_freeze"] or validation["models_sha256"] != record["identities"]["models_sha256"]
                or validation.get("validation_simulator_sha256", record["identities"]["simulator_sha256"]) != record["identities"]["simulator_sha256"]
                or validation["margin_pp"] != analysis["margin_pp"]
                or any(validation["primary"][key] != record["primary"][key] for key in ("alias", "sha256"))
                or {job["config"]["llm_runtime"] for job in nominal} != {validation["primary"]["runtime"]}
                or min(quotas.values()) < validation["sizing"]["recommended_per_family"]):
            raise ValueError("Nominal settings differ from the passing independent validation and sample-size record")
        record["readiness"] = {"sha256": digest(readiness),
                               "validation_manifest_sha256": validation["validation_manifest_sha256"],
                               "sizing": validation["sizing"]}
        if validation.get("primary_policy_pair") == ["P", "B2"]:
            record["primary_policy_pair"] = validation["primary_policy_pair"]
            record["readiness"]["duplicate_report_sha256"] = validation["duplicate_report_sha256"]
    return {**record, "freeze_sha256": fingerprint(record)}


def read_lock(path):
    record = json.loads(path.read_text(encoding="utf-8"))
    seal = record.pop("freeze_sha256")
    if record["schema"] != 1 or fingerprint(record) != seal:
        raise ValueError("Protocol freeze identity mismatch")
    return record


def verify(path, manifest, models, simulator):
    record = read_lock(path)
    current = identities(manifest, models, simulator)
    differences = [field for field in current if current[field] != record["identities"].get(field)]
    if differences:
        raise ValueError("Frozen protocol differs in " + ", ".join(differences))
    return record


def simulator_path():
    return Path((ROOT / ".work/simulator-path").read_text(encoding="utf-8").strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("create", "verify"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--readiness", type=Path, help="Passing independent policy-validation and sample-size audit")
    parser.add_argument("--margin-pp", type=float)
    parser.add_argument("--draws", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=18753)
    parser.add_argument("--alternate-model")
    parser.add_argument("--alternate-model-sha256")
    args = parser.parse_args()
    try:
        if args.mode == "verify":
            verify(args.lock, args.manifest, args.models, simulator_path())
            print("Frozen campaign, sources, build and model bundle match.")
            return
        if not args.alternate_model or not args.alternate_model_sha256 or args.margin_pp is None or args.readiness is None:
            parser.error("Provide the frozen margin, alternate model identity and passing independent readiness audit")
        analysis = {"margin_pp": args.margin_pp, "draws": args.draws, "seed": args.seed}
        record = freeze(args.manifest, args.models, simulator_path(), analysis,
                        {"alias": args.alternate_model, "sha256": args.alternate_model_sha256}, args.readiness)
        args.lock.parent.mkdir(parents=True, exist_ok=True)
        with args.lock.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Frozen protocol written to {args.lock}; zero simulations launched.")


if __name__ == "__main__":
    main()
