"""Continue the authorized twin study from verified checkpoints, without any held-out launch."""
from datetime import datetime, timezone
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from run import SOURCE_SHA256, digest, write_json
from freeze_protocol import read_matrix, simulator_path
from audit_validation import audit

EVIDENCE = Path("runs/pre-main-readiness")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timed(command, timing):
    with timing.with_suffix(".log").open("x", encoding="utf-8") as log:
        return subprocess.run(["/usr/bin/time", "-v", "-o", str(timing), *command],
                              stdout=log, stderr=subprocess.STDOUT).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", required=True)
    parser.add_argument("--repair-attempt", type=int, help="Start a new seven-seed check after a native repair")
    args = parser.parse_args()
    lock_file = (EVIDENCE / "twin-preparation.lock").open("a")
    fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    state = EVIDENCE / "study-checkpoint.json"
    ck = load(state)
    plan = ck["twin_preparation"]
    duplicate = plan["duplicate_command"]
    out_index = duplicate.index("--out")+1
    dup = Path(duplicate[out_index]) / "duplicate-report.json"
    cmd = plan["validation_command"]
    directory = Path(cmd[cmd.index("--out")+1])
    model = Path(ck["artifacts"]["selected_model"])
    manifest = Path(plan["manifest"])
    def save(phase, next_step):
        ck.update(phase=phase, next=next_step, updated_utc=datetime.now(timezone.utc).isoformat())
        write_json(state, ck)
    binary_id = digest(simulator_path())
    if args.repair_attempt:
        if args.repair_attempt < 2 or not dup.exists() or load(dup)["passed"] or directory.exists():
            raise ValueError("A repair requires a failed duplicate report and an unopened validation stage")
        if binary_id == plan["native_binary_sha256"]:
            raise ValueError("A repair requires a changed simulator build")
        label = f"v{args.repair_attempt}"
        new_root = Path(f"runs/twin-replay-verification-{label}")
        if new_root.exists():
            raise ValueError("Use a fresh attempt number or resume without --repair-attempt")
        ck.setdefault("duplicate_attempts", []).append({
            "command": list(duplicate), "report": str(dup), "sha256": digest(dup),
            "timer": plan.get("duplicate_time", str(EVIDENCE / "twin-duplicate-time.txt"))})
        duplicate[out_index] = str(new_root)
        duplicate[duplicate.index("--workers")+1] = "7"
        dup = new_root / "duplicate-report.json"
        plan.update(native_binary_sha256=binary_id, duplicate_time=str(EVIDENCE / f"twin-duplicate-{label}-time.txt"))
        plan.pop("duplicate_report_sha256", None)
        ck["completed"]["duplicate_checks"] = 0
        save("duplicate_verification", "Resume the recorded seven-seed check before any validation launch")
    if plan["native_binary_sha256"] != binary_id:
        raise ValueError("Simulator differs from the checkpoint")
    if not dup.exists():
        timer = Path(plan["duplicate_time"])
        if timer.exists() or timer.with_suffix(".log").exists():
            timer = EVIDENCE / f"twin-duplicate-resume-{time.time_ns()}.txt"
            plan["duplicate_time"] = str(timer)
            save("duplicate_verification", "Resume only incomplete duplicate checks")
        status = timed(duplicate, timer)
        if not dup.exists():
            raise RuntimeError(f"Duplicate run stopped before its report, status {status}")
    report = load(dup)
    ck["artifacts"]["twin_duplicate_report"] = str(dup)
    ck["completed"]["duplicate_checks"] = len(report["cases"])
    ck["completed"]["duplicate_passed"] = sum(case["passed"] for case in report["cases"])
    ck["twin_preparation"]["duplicate_report_sha256"] = digest(dup)
    expected = set(duplicate[duplicate.index("--jobs")+1:duplicate.index("--workers")])
    if ({entry["job"] for entry in report["cases"]} != expected or len(expected) != 7
            or len(report["cases"]) != 7
            or not report["passed"] or not all(entry["passed"] for entry in report["cases"])
            or report["simulator_sha256"] != digest(simulator_path())):
        ck["blocked_by"] = [case["job"] for case in report["cases"] if not case["passed"]]
        save("duplicate_verification_failed", "Inspect failed duplicate traces before any validation launch")
        return 2
    marker = dup.parent / "duplicate-checkpoint.json"
    identity = load(marker)
    libraries = simulator_path().parent.parent / "lib"
    if (digest(marker) != report["checkpoint_sha256"] or identity["study_source_sha256"] != SOURCE_SHA256
            or identity["library_sha256"] != {p.name: digest(p) for p in sorted(libraries.glob("libns3*.so"))}):
        raise ValueError("The current study sources or simulator libraries differ from the duplicate check")
    for case in report["cases"]:
        root = dup.parent / case["job"]
        if load(root / "verification.json") != case or any(
                digest(root / arm / name) != value
                for field, name in (("trace_sha256", "telemetry.jsonl"), ("decision_sha256", "decisions.jsonl"))
                for arm, value in case[field].items()):
            raise ValueError("Duplicate evidence changed before validation")
    jobs = read_matrix(manifest)
    if (jobs["sha256"] != plan["manifest_sha256"] or len(jobs["jobs"]) != 24 or
            any(job["stage"] != "validation" or job["split"] != "validation" or job["arms"] != ["P","B2"]
                for job in jobs["jobs"])):
        raise ValueError("Wrong validation scope")
    path = EVIDENCE / "twin-primary-readiness.json"
    if not path.exists():
        ck["blocked_by"] = ["Independent paired P/B2 sizing and intervention audit"]
        timing = EVIDENCE / "twin-policy-time.txt"
        if (directory / "validation-checkpoint.json").exists():
            cmd = [*cmd, "--resume"]
            timing = EVIDENCE / f"twin-policy-resume-{time.time_ns()}.txt"
        plan.setdefault("validation_times", []).append(str(timing))
        save("twin_policy_validation", "Complete independent P/B2 comparisons and audit them")
        result = timed(cmd, timing)
        if result:
            save("twin_policy_validation_incomplete", "Inspect failed validation episodes and resume only incomplete jobs")
            return result
        save("twin_policy_audit", "Audit all paired traces and estimate the required sample size")
        record = audit(manifest, directory, model, 1., 5., 0., dup)
        write_json(path, record)
    else:
        record = load(path)
        if record != audit(manifest, directory, model, 1., 5., 0., dup):
            raise ValueError("Saved readiness record differs from the current evidence")
    ck["artifacts"]["twin_primary_readiness"] = str(path)
    ck["completed"]["twin_validation"] = len(record["episodes"])
    if not record["ready_to_freeze"]:
        ck["blocked_by"] = [key for key, passed in record["gates"].items() if not passed]
        save("twin_validation_gate_failed", "Investigate failed P/B2 readiness gates")
        return 2
    chosen = load(EVIDENCE / "llm-selection.json")
    quota = record["sizing"]["recommended_per_family"]
    save("twin_protocol_freeze", "Prepare and verify the prospective manifest without simulation")
    final = Path(".work/frozen-main/manifest.json")
    if not final.exists():
        final.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "study/campaign.py", "prepare", "--config", ck["artifacts"]["selected_config"],
                        "--manifest", str(final), "--test-per-family", str(quota)], check=True)
    lock = EVIDENCE / "frozen-main-protocol.json"
    args = ["--manifest", str(final), "--models", str(model), "--lock", str(lock)]
    if not lock.exists():
        subprocess.run([sys.executable, "study/freeze_protocol.py", "create", *args, "--readiness", str(path),
                        "--margin-pp", "5", "--alternate-model", chosen["alternate_alias"],
                        "--alternate-model-sha256", chosen["alternate_sha256"]], check=True)
    subprocess.run([sys.executable, "study/freeze_protocol.py", "verify", *args], check=True)
    ck["artifacts"].update(frozen_manifest=str(final), frozen_protocol=str(lock))
    ck["blocked_by"] = []
    save("ready_for_held_out_authorization", "Wait for separate held-out authorization")
    return 0


if __name__ == "__main__":
    sys.exit(main())
