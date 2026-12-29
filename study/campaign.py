"""Generate the prospective matrix without running it; execute only an explicitly selected stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import json
from pathlib import Path
import subprocess
import sys

from run import ROOT, SOURCE_SHA256, digest, write_json
from freeze_protocol import read_matrix, simulator_path, verify
from scenario import ARMS, ABLATIONS, FAMILIES, MODEL_PAIR, fingerprint, generate, load_config


def select_seeds(c, families, quotas, next_seed):
    groups = []
    for family in families:
        for split, quota in quotas.items():
            if family == "compound" and split != "test":
                continue
            found = 0
            while found < quota:
                seed = next_seed[0]
                next_seed[0] += 1
                cfg = dict(c, family=family, seed=seed)
                episode = generate(cfg)
                if episode["split"] == split:
                    groups.append((cfg, episode))
                    found += 1
    return groups


def build_matrix(c, test_per_family=30):
    cursor = [91000]
    dev = select_seeds(c, FAMILIES, {"train": 40, "validation": 10}, cursor)
    nominal = select_seeds(c, FAMILIES, {"test": test_per_family}, cursor)
    diagnostics = select_seeds(c, FAMILIES, {"test": 6}, cursor)
    scale = select_seeds(dict(c, cells=7, users_per_cell=8), FAMILIES, {"test": 6}, cursor)
    jobs = []
    def add(stage, cfg, ep, mode, suffix="", **extra):
        name = f'{cfg["family"]}-{cfg["seed"]}{suffix}'
        jobs.append({"id": name, "stage": stage, "mode": mode, "split": ep["split"], "config": cfg,
                     "episode_id": ep["episode_id"], **extra})
    def points(ep):
        fault = ep["fault_epoch"]
        return [max(c["warmup_epochs"], fault - 4), fault + 1, fault + 8]
    first_batch = {}
    for cfg, ep in dev:
        key = (cfg["family"], ep["split"])
        count = first_batch.get(key, 0)
        initial = count < (8 if ep["split"] == "train" else 2)
        # Include observation disturbances in development while retaining a nominal majority.
        variant = dict(cfg, telemetry_delay_epochs=1, telemetry_drop_probability=.05) if count % 5 == 1 else cfg
        add("development", variant, generate(variant), "replay", epochs=points(ep), max_candidates=4,
            batch="initial" if initial else "remaining")
        first_batch[key] = count + 1
    selected = {}
    for cfg, ep in dev:
        key = (cfg["family"], ep["split"])
        count = selected.get(key, 0)
        if count < (8 if ep["split"] == "train" else 2):
            variant = dict(cfg, telemetry_delay_epochs=1, telemetry_drop_probability=.05) if count % 5 == 1 else cfg
            add("prefix", variant, generate(variant), "replay", "-prefix", epochs=points(ep)[1:], max_candidates=4,
                earlier_job=f'{cfg["family"]}-{cfg["seed"]}')
            selected[key] = count+1
    for cfg, ep in nominal:
        add("nominal", cfg, ep, "evaluate", arms=list(ARMS))
    for cfg, ep in diagnostics:
        add("diagnostics", cfg, ep, "replay", epochs=points(ep), max_candidates=4)
    selected = {}
    for cfg, ep in nominal:
        family = cfg["family"]
        count = selected.get(family, 0)
        if count >= 6:
            continue
        selected[family] = count+1
        profiles = [dict(telemetry_delay_epochs=2, telemetry_drop_probability=.10),
                    dict(forecast_bias=.20 if count%2 else -.20, surge_multiplier=5, backup_joules=35),
                    dict(action_delay_epochs=1, llm_delay_multiplier=2)]
        for i, profile in enumerate(profiles):
            changed = dict(cfg, **profile)
            add("robustness", changed, generate(changed), "evaluate", f"-stress{i+1}", arms=["B1", "P", "R", "A"])
        add("ablation", cfg, ep, "evaluate", "-ablation", arms=["A", *ABLATIONS])
        add("alternate", cfg, ep, "evaluate", "-alternate", arms=list(MODEL_PAIR), alternate=True)
    for index, (cfg, ep) in enumerate(scale):
        changed = dict(cfg, channel_condition="Default" if index % 2 else "LOS",
                       site_spacing_m=165 + 15 * (index % 3), speed_mps=(1, 3, 5)[index % 3])
        add("scale", changed, generate(changed), "evaluate", arms=["P", "R", "A"])
    return jobs


def build_validation_matrix(c):
    cases = select_seeds(c, FAMILIES, {"validation": 4}, [300000])
    pilot_families = {"cell_outage", "backhaul", "cascade", "clean"}
    jobs = []
    for cfg, ep in cases:
        family = cfg["family"]
        full_pilot = family in pilot_families
        pilot_families.discard(family)
        jobs.append({"id": f'{family}-{cfg["seed"]}', "stage": "validation", "mode": "evaluate",
                     "split": ep["split"], "config": cfg, "episode_id": ep["episode_id"],
                     "arms": list(ARMS) if full_pilot else ["B0", "P", "R", "A"]})
    return jobs


def build_twin_validation_matrix(c, start=310000):
    cases = select_seeds(c, FAMILIES, {"validation": 4}, [start])
    return [{"id": f'{cfg["family"]}-{cfg["seed"]}', "stage": "validation", "mode": "evaluate",
             "split": ep["split"], "config": cfg, "episode_id": ep["episode_id"], "arms": ["P", "B2"]}
            for cfg, ep in cases]


def launch(job, manifest, directory, models, alternate_model, alternate_sha256, protocol_id):
    out = directory / job["stage"] / job["id"]
    out.parent.mkdir(parents=True, exist_ok=True)
    config = manifest.parent / "configs" / f'{job["stage"]}-{job["id"]}.json'
    cfg = job["config"]
    if fingerprint(json.loads(config.read_text())) != fingerprint(cfg):
        raise ValueError(f"Config identity differs from the manifest: {config}")
    alternate = None
    if job.get("alternate"):
        if not alternate_model or not alternate_sha256:
            raise ValueError("Specify the frozen alternate model alias and artifact SHA256")
        alternate = config.with_suffix(".alternate.json")
        write_json(alternate, {"llm_model": alternate_model, "llm_model_sha256": alternate_sha256})
    command = [sys.executable, str(ROOT / "study/run.py"), job["mode"], "--config", str(config),
               "--split", job["split"], "--out", str(out), "--execute"]
    if protocol_id:
        command += ["--protocol-id", protocol_id]
    if job["mode"] == "replay":
        command += ["--epochs", *map(str, job["epochs"]), "--max-candidates", str(job["max_candidates"])]
        if "earlier_job" in job:
            previous = directory / "development" / job["earlier_job"]
            path = previous / "labels.jsonl"
            source = json.loads((previous / "replay-summary.json").read_text(encoding="utf-8"))
            if source["status"] != "complete" or source["labels_sha256"] != digest(path):
                raise ValueError(f"Incomplete or changed source prefix labels for {job['id']}")
            labels = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            first = [r for r in labels if r["action"]["kind"] != "noop" and r["epoch"] < min(job["epochs"])
                     and r.get("execution_observed", False)]
            if not first:
                return {"job": job["id"], "status": "no_eligible_prior_action"}
            prefix = config.with_suffix(".prefix.json")
            write_json(prefix, {first[0]["epoch"]: first[0]["action"]})
            command += ["--prefix", str(prefix)]
    else:
        if models is None:
            raise ValueError("The frozen numerical model bundle is required for evaluation")
        command += ["--arms", *job["arms"], "--models", str(models)]
        if alternate:
            command += ["--alternate-config", str(alternate)]
    logs = directory / "job-logs" / job["stage"]
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / f"{job['id']}.log"
    with log.open("x", encoding="utf-8") as stream:
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
    return {"job": job["id"], "status": "complete" if result.returncode == 0 else "failed",
            "exit_code": result.returncode, "log": str(log)}


def inspect_jobs(jobs, directory):
    entries = []
    for job in jobs:
        base = directory / job["stage"] / job["id"]
        paths = ([base / arm / "manifest.json" for arm in job["arms"]] if job["mode"] == "evaluate"
                 else [base / "replay-summary.json"])
        states = {}
        for path in paths:
            try:
                states[str(path.relative_to(base))] = json.loads(path.read_text()).get("status", "unknown")
            except (OSError, ValueError):
                states[str(path.relative_to(base))] = "missing_or_incomplete"
        status = "complete" if set(states.values()) == {"complete"} else "unstarted" if not base.exists() else "incomplete"
        entries.append({"job": job["id"], "stage": job["stage"], "status": status, "artifacts": states})
    return entries


def reusable(job, directory, models, protocol_id):
    root = directory / job["stage"] / job["id"]
    if inspect_jobs([job], directory)[0]["status"] != "complete":
        return False
    if job["mode"] == "replay":
        summary = json.loads((root / "replay-summary.json").read_text())
        manifests = [root / "anchor/manifest.json", *root.glob("e*-a*/manifest.json")]
        if summary.get("labels_sha256") != digest(root / "labels.jsonl"):
            raise ValueError(f"Cannot resume with changed labels: {root}")
    else:
        manifests = [root / arm / "manifest.json" for arm in job["arms"]]
    for path in manifests:
        data = json.loads(path.read_text())
        expected_config = fingerprint(job["config"])
        if data["arm"] == "A-alt":
            cfg = {**job["config"]}
            from scenario import LLM_ARTIFACT_KEYS
            expected_config = fingerprint({key:value for key,value in cfg.items() if key not in LLM_ARTIFACT_KEYS})
            actual_config = data["control_config_sha256"]
        else:
            actual_config = data["config_sha256"]
        if (data["status"] != "complete" or data["episode_id"] != job["episode_id"] or
                actual_config != expected_config or (protocol_id and data.get("protocol_id") != protocol_id) or
                (models and data["arm"] not in {"B0", "B1"} and data["model_sha256"] != digest(models))):
            raise ValueError(f"Cannot resume with changed run identity: {path}")
        if protocol_id and data["source_sha256"] != SOURCE_SHA256:
            raise ValueError(f"Cannot resume a frozen run after source changes: {path}")
        if any(digest(path.parent / name) != identity for name, identity in data["trace_sha256"].items()):
            raise ValueError(f"Cannot resume with changed traces: {path}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "status", "run"))
    parser.add_argument("--config", type=Path, default=ROOT / "study/config/llm-study.json")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--stage", choices=("development", "prefix", "validation", "nominal", "diagnostics", "robustness", "ablation", "alternate", "scale"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--protocol-lock", type=Path, help="Frozen protocol record for held-out stages")
    parser.add_argument("--alternate-model")
    parser.add_argument("--alternate-model-sha256")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--test-per-family", type=int, default=30, help="Nominal quota selected before held-out access")
    parser.add_argument("--validation", action="store_true", help="Prepare a separate development-only paired policy validation manifest")
    parser.add_argument("--twin-validation", action="store_true", help="Prepare independent development-only P/B2 validation")
    parser.add_argument("--batch", choices=("initial", "remaining"), help="Run a declared development subset")
    parser.add_argument("--resume", action="store_true", help="Reuse complete jobs and retry incomplete jobs in preserved attempt directories")
    args = parser.parse_args()
    if args.mode == "prepare":
        if args.manifest.exists():
            parser.error("Manifest already exists")
        cfg = load_config(args.config)
        if args.test_per_family < 6:
            parser.error("Use at least six nominal seeds per family to cover the fixed mechanism subsets")
        if args.validation and args.twin_validation:
            parser.error("Choose one validation design")
        jobs = (build_twin_validation_matrix(cfg) if args.twin_validation else
                build_validation_matrix(cfg) if args.validation else build_matrix(cfg, args.test_per_family))
        configs = args.manifest.parent / "configs"
        configs.mkdir(parents=True, exist_ok=False)
        for job in jobs:
            write_json(configs / f'{job["stage"]}-{job["id"]}.json', job["config"])
        write_json(args.manifest, {"status": "proposed", "sha256": fingerprint(jobs), "jobs": jobs})
        print(f"Prepared {len(jobs)} planned jobs (zero simulator launches)")
        return
    try:
        recorded = read_matrix(args.manifest)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    jobs = [j for j in recorded["jobs"] if args.stage is None or j["stage"] == args.stage]
    if args.mode == "status":
        if args.out is None:
            parser.error("Provide the results directory as --out")
        print(json.dumps(inspect_jobs(jobs, args.out), indent=2))
        return
    if not args.execute or args.stage is None or args.out is None or args.workers < 1:
        parser.error("Specify one authorized --stage, --out, --workers and --execute")
    if args.batch:
        if args.stage != "development":
            parser.error("--batch applies to the development stage")
        jobs = [j for j in jobs if j["batch"] == args.batch]
    if not jobs:
        parser.error("The selected stage is absent from this manifest")
    if any(j["mode"] == "evaluate" for j in jobs) and not args.models:
        parser.error("Evaluation requires a fitted numerical model bundle")
    protocol_id = None
    if any(j["split"] == "test" for j in jobs):
        if not args.protocol_lock or not args.models:
            parser.error("Held-out stages require the frozen protocol record and its fitted model bundle")
        try:
            lock = verify(args.protocol_lock, args.manifest, args.models, simulator_path())
        except (OSError, ValueError, KeyError) as error:
            parser.error(str(error))
        if "readiness" not in lock:
            parser.error("The held-out lock must record passing independent policy validation")
        protocol_id = fingerprint(lock)
        if (args.alternate_model not in (None, lock["alternate"]["alias"])
                or args.alternate_model_sha256 not in (None, lock["alternate"]["sha256"])):
            parser.error("Alternate model differs from the frozen protocol")
        args.alternate_model = lock["alternate"]["alias"]
        args.alternate_model_sha256 = lock["alternate"]["sha256"]
    if args.workers != 1 and all(j.get("arms") and all(a.startswith("A") for a in j["arms"]) for j in jobs):
        parser.error("An LLM-only stage uses one worker; mixed stages serialize their LLM branches")
    args.out.mkdir(parents=True, exist_ok=True)
    batch_suffix = f"-{args.batch}" if args.batch else ""
    results_file = args.out / f'{args.stage}{batch_suffix}-execution.jsonl'
    stage_lock = args.out / f"{args.stage}{batch_suffix}.lock"
    lock_handle = stage_lock.open("a")
    try:
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        parser.error("A runner already owns this stage. Wait for it to exit before resuming.")
    if args.resume:
        # Record a durable phase identity before moving any failed attempt.
        marker = args.out / f"{args.stage}{batch_suffix}-checkpoint.json"
        identity = {"matrix_sha256": recorded["sha256"], "stage": args.stage, "batch": args.batch,
                    "models_sha256": digest(args.models) if args.models else None, "protocol_id": protocol_id}
        if marker.exists() and json.loads(marker.read_text()) != identity:
            parser.error("Cannot resume the stage with different matrix, model or protocol identities")
        if not marker.exists():
            write_json(marker, identity)
        if results_file.exists():
            history = results_file.read_text(encoding="utf-8").splitlines()
        else:
            history = []
        ledger = {}
        for line in history:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            ledger[entry["job"]] = entry
        resumed = []
        for job in jobs:
            if reusable(job, args.out, args.models, protocol_id):
                continue
            if job["stage"] == "prefix" and ledger.get(job["id"], {}).get("status") == "no_eligible_prior_action":
                continue
            original = args.out / job["stage"] / job["id"]
            old_log = args.out / "job-logs" / job["stage"] / f'{job["id"]}.log'
            if original.exists() or old_log.exists():
                archive = args.out / "attempts" / job["stage"] / job["id"]
                index = 1
                while (archive / f"attempt-{index:03d}").exists():
                    index += 1
                attempt = archive / f"attempt-{index:03d}"
                attempt.mkdir(parents=True)
                if original.exists():
                    original.rename(attempt / "run")
                if old_log.exists():
                    old_log.rename(attempt / "runner.log")
                if job["id"] in ledger:
                    write_json(attempt / "execution.json", ledger[job["id"]])
            resumed.append(job)
        if results_file.exists():
            history_dir = args.out / "attempts" / "execution-history"
            history_dir.mkdir(parents=True, exist_ok=True)
            index = 1
            while (history_dir / f"{results_file.stem}-{index:03d}.jsonl").exists():
                index += 1
            results_file.rename(history_dir / f"{results_file.stem}-{index:03d}.jsonl")
        completed_jobs = [j for j in jobs if j not in resumed]
        jobs = resumed
    else:
        completed_jobs = []
        marker = args.out / f"{args.stage}{batch_suffix}-checkpoint.json"
        if marker.exists() or results_file.exists():
            parser.error("This stage already has a checkpoint or execution record. Use --resume.")
        write_json(marker, {"matrix_sha256": recorded["sha256"], "stage": args.stage, "batch": args.batch,
                            "models_sha256": digest(args.models) if args.models else None, "protocol_id": protocol_id})
    def run_job(job):
        try:
            return launch(job, args.manifest, args.out, args.models, args.alternate_model,
                          args.alternate_model_sha256, protocol_id)
        except (OSError, ValueError, KeyError) as error:
            return {"job": job["id"], "status": "failed", "error": str(error)}
    failures = 0
    with results_file.open("x", encoding="utf-8") as stream, ThreadPoolExecutor(max_workers=args.workers) as executor:
        for job in completed_jobs:
            status = "no_eligible_prior_action" if ledger.get(job["id"], {}).get("status") == "no_eligible_prior_action" else "complete"
            print(json.dumps({"job": job["id"], "status": status, "reused": True}), file=stream, flush=True)
        futures = [executor.submit(run_job, job) for job in jobs]
        for future in as_completed(futures):
            result = future.result()
            print(json.dumps(result), file=stream, flush=True)
            failures += result["status"] == "failed"
    if failures:
        parser.exit(1, f"{failures} jobs failed. See {results_file}.\n")


if __name__ == "__main__":
    main()
