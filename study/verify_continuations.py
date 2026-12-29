"""Verify duplicate command streams on development-only validation seeds."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
from pathlib import Path

from checkpoint import Checkpoint
from controller import Action
from freeze_protocol import simulator_path
from run import SOURCE_SHA256, digest, read_rows, simulation, write_json
from scenario import fingerprint, generate, load_config


def check(job, source, out, binary):
    reference = source / job / "R"
    config = load_config(reference / "config.json")
    episode = generate(config)
    if episode["split"] != "validation" or config["family"] == "compound":
        raise ValueError(f"Expected a development-only validation seed: {job}")
    commands = {}
    for row in read_rows(reference / "decisions.jsonl"):
        verb = row["execution"]["verb"]
        if verb != "none":
            commands[row["epoch"]] = (verb, Action(**row["restore" if verb == "restore" else "action"]))
    result_file = out / job / "verification.json"
    identity = {"config_sha256": fingerprint(config), "commands_sha256": digest(reference / "decisions.jsonl"),
                "simulator_sha256": digest(binary)}
    if result_file.is_file():
        saved = json.loads(result_file.read_text(encoding="utf-8"))
        if saved["identity"] != identity or any(
            digest(result_file.parent / arm / filename) != value
            for field, filename in (("trace_sha256", "telemetry.jsonl"), ("decision_sha256", "decisions.jsonl"))
            for arm, value in saved[field].items()
        ):
            raise ValueError(f"Existing duplicate evidence changed: {job}")
        return saved
    root = out / job
    if root.exists():
        index = 1
        while (out / f"{job}-attempt-{index:03d}").exists():
            index += 1
        root.rename(out / f"{job}-attempt-{index:03d}")
    continuations = {}
    with Checkpoint(binary, config, episode, root) as checkpoint:
        def fork(process, frames, decisions):
            if frames[-1]["epoch"] != config["reasoning_start"]:
                return
            for name in ("duplicate-b", "duplicate-c"):
                continuations[name], _ = simulation(binary, config, episode, "recorded-engineering",
                    root / name, checkpoint=checkpoint, source_process=process, prefix_frames=frames,
                    prefix_decisions=decisions, recorded_commands=commands)
        continuations["duplicate-a"], _ = simulation(binary, config, episode, "recorded-engineering",
            root / "duplicate-a", checkpoint=checkpoint, at_epoch=fork, recorded_commands=commands)
    traces = {name: digest(root / name / "telemetry.jsonl") for name in continuations}
    flags = {name: values == continuations["duplicate-a"] and traces[name] == traces["duplicate-a"]
             for name, values in continuations.items()}
    def acknowledgements(name):
        return [row["execution"] for row in read_rows(root / name / "decisions.jsonl")]
    original = acknowledgements("duplicate-a")
    verdicts = {name: acknowledgements(name) == original for name in continuations}
    checked = {}
    for name in continuations:
        output = (root / name / "simulator-stdout.log").read_text(encoding="utf-8")
        counts = [int(line.split(",")[1]) for line in output.splitlines() if line.startswith("TRANSPORT_CHECKED,")]
        if len(counts) != 1 or counts[0] <= 0:
            raise ValueError(f"Missing transport integrity evidence for {job}/{name}")
        checked[name] = counts[0]
    first_differences = {name: next((i for i, (x, y) in enumerate(zip(continuations["duplicate-a"], values), 1)
                                     if x != y), None) for name, values in continuations.items()}
    result = {"job": job, "identity": identity, "passed": len(flags) == 3 and all(flags.values()),
              "exact_trace_matches": flags, "exact_acknowledgement_matches": verdicts,
              "first_difference_epoch": first_differences, "trace_sha256": traces,
              "decision_sha256": {name: digest(root / name / "decisions.jsonl") for name in continuations}}
    result["checked_transport_frames"] = checked
    result["passed"] &= all(verdicts.values()) and len(set(checked.values())) == 1
    write_json(result_file, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Directory of saved validation episode IDs")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", nargs="+", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute or args.workers < 1 or len(args.jobs) != len(set(args.jobs)):
        parser.error("Provide distinct development jobs, a positive worker count and --execute")
    binary = args.binary or simulator_path()
    args.out.mkdir(parents=True, exist_ok=True)
    lock = (args.out / "duplicate.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        parser.error("A duplicate check already owns this output directory")
    marker = args.out / "duplicate-checkpoint.json"
    libraries = binary.resolve().parent.parent / "lib"
    identity = {"jobs": args.jobs, "source": str(args.source.resolve()), "simulator_sha256": digest(binary),
                "study_source_sha256": SOURCE_SHA256,
                "library_sha256": {p.name: digest(p) for p in sorted(libraries.glob("libns3*.so"))}}
    if marker.exists() and json.loads(marker.read_text(encoding="utf-8")) != identity:
        parser.error("Resume requires the same jobs, source and binary")
    write_json(marker, identity)
    def run_case(job):
        try:
            return check(job, args.source, args.out, binary)
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            result = {"job": job, "passed": False, "error": str(error)}
            root = args.out / job
            if root.exists():
                write_json(root / "failure.json", result)
            return result
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        cases = list(pool.map(run_case, args.jobs))
    report = {"passed": all(case["passed"] for case in cases), "simulator_sha256": digest(binary),
              "checkpoint_sha256": digest(marker), "cases": cases}
    write_json(args.out / "duplicate-report.json", report)
    if not report["passed"]:
        parser.exit(1, "At least one duplicate-command continuation differed. See duplicate-report.json.\n")


if __name__ == "__main__":
    main()
