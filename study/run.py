"""Explicit launch points for the pilot, labeled replays and policy evaluation."""

import argparse
from contextlib import contextmanager, nullcontext
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import fcntl
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import threading
import time

from controller import Action, Controller, LLM_ARMS, candidates, ranking
from scenario import ABLATIONS, ARMS, FAMILIES, LLM_ARTIFACT_KEYS, MODEL_PAIR, ORIGINAL_ARMS, fingerprint, generate, load_config, write_input
from telemetry import CELL_FIELDS, UE_FIELDS, Observation, decode, number, recovery, snapshot
from checkpoint import Checkpoint
from planner import PROMPT, gpu_sample

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, data):
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def git_revision():
    return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


SOURCE_SHA256 = {code.name: digest(code) for code in sorted((ROOT / "study").iterdir())
                 if code.suffix in {".py", ".cc", ".sh", ".txt"}}


def json_line(stream, data):
    print(json.dumps(data, allow_nan=False, separators=(",", ":")), file=stream, flush=True)


def shared_policy_trace(source, destination, arm, decisions, checkpoint_epoch):
    """Record a policy that issued the same commands on the whole physical trajectory."""
    staging = destination.with_name(f".{destination.name}.shared-pending")
    shutil.copytree(source, staging)
    trace = staging / "decisions.jsonl"
    with trace.open("w", encoding="utf-8") as stream:
        for decision in decisions:
            json_line(stream, decision)
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    frames = read_rows(staging / "telemetry.jsonl")
    manifest.update(run_id=str(destination.resolve()), arm=arm, shared_physical_trajectory=source.name,
                    decision_checkpoint_epoch=checkpoint_epoch, prefix_sha256=fingerprint(frames[:checkpoint_epoch]),
                    wall_seconds=None, wall_seconds_including_branch_wait=None,
                    simulator_peak_ram_kib=None, controller_process_peak_ram_kib=None)
    manifest["trace_bytes"][trace.name] = trace.stat().st_size
    manifest["trace_total_bytes"] = sum(manifest["trace_bytes"].values())
    manifest["trace_sha256"][trace.name] = digest(trace)
    write_json(staging / "manifest.json", manifest)
    staging.rename(destination)


def read_rows(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


@contextmanager
def exclusive_llm():
    """Only one live LLM treatment branch uses the shared local GPU at a time."""
    ROOT.joinpath(".work").mkdir(exist_ok=True)
    with ROOT.joinpath(".work", "llm-inference.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def parse_peak(path):
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "Maximum resident set size (kbytes):" in line:
                return int(line.rsplit(":", 1)[1])
    return None


class RecordedController:
    """Engineering-only replay of the exact recorded command sequence after a crash."""
    def __init__(self, commands):
        self.commands = commands

    def tick(self, frame):
        verb, action = self.commands.get(frame["epoch"], ("none", Action()))
        return verb, action, {"epoch": frame["epoch"], "reason": "recorded_command",
                              "action" if verb != "restore" else "restore": asdict(action)}

    def acknowledge(self, *args):
        pass


def simulation(binary, c, episode, arm, out, model=None, script=None, planner=None, checkpoint=None,
               source_process=None, prefix_frames=None, prefix_decisions=None, at_epoch=None, recorded_commands=None,
               finish_epoch=None, protocol_id=None, before_command=None):
    out.mkdir(parents=True, exist_ok=False)
    controller = RecordedController(recorded_commands) if recorded_commands is not None else Controller(arm, c, episode, model, script, planner)
    metadata = {
        "run_id": str(out.resolve()), "arm": arm, "episode_id": episode["episode_id"],
        "scenario_id": episode["scenario_id"], "split": episode["split"], "seed": c["seed"],
        "seed_group": episode["seed_group"],
        "ns_seed": c["ns_seed"], "ns_run": episode["ns_run"], "config_sha256": fingerprint(c),
        "control_config_sha256": fingerprint({key: value for key, value in c.items() if key not in LLM_ARTIFACT_KEYS}),
        "generator_input_sha256": fingerprint(episode), "git_head": git_revision(),
        "source_sha256": SOURCE_SHA256,
        "binary": str(binary), "binary_sha256": digest(binary),
        "model_sha256": model.identity if model is not None else None,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0], "platform": platform.platform(), "status": "running",
        "script": {epoch: asdict(action) for epoch, action in (script or {}).items()},
    }
    if protocol_id is not None:
        metadata["protocol_id"] = protocol_id
    if arm in LLM_ARMS:
        metadata.update(llm_model=c.get("llm_model"), llm_model_sha256=c.get("llm_model_sha256"),
                        llm_runtime=c.get("llm_runtime"), llm_prompt_sha256=hashlib.sha256(PROMPT.encode()).hexdigest())
    if recorded_commands is not None:
        metadata["recorded_commands"] = {t: {"verb": verb, "action": asdict(action)} for t, (verb, action) in recorded_commands.items()}
    if finish_epoch is not None:
        if not 1 <= finish_epoch <= c["epochs"] or arm not in {"replay", "recorded-engineering"}:
            raise ValueError("Only a scripted counterfactual may stop at its complete observation horizon")
        metadata["finish_epoch"] = finish_epoch
    write_json(out / "config.json", c)
    write_json(out / "exogenous.json", episode)
    write_input(out / "scenario.input", c, episode)
    build = ROOT / ".work/simulator-build.txt"
    if binary.with_suffix(".build.txt").is_file():
        build = binary.with_suffix(".build.txt")
    if build.exists():
        (out / "simulator-build.txt").write_bytes(build.read_bytes())
    write_json(out / "manifest.json", metadata)
    start = time.monotonic()
    branch_wait_seconds = 0.0
    frames, decisions = list(prefix_frames or []), list(prefix_decisions or [])
    if frames:
        if len(frames) != len(decisions) + 1 or source_process is None:
            raise ValueError("Decision checkpoint must contain one unacted observation and its complete prefix")
        metadata.update(decision_checkpoint_epoch=frames[-1]["epoch"], prefix_sha256=fingerprint(frames))
        for previous, decision in zip(frames[:-1], decisions, strict=True):
            verb, action, _ = controller.tick(previous)
            execution = decision["execution"]
            if verb != execution["verb"] or (verb != "none" and asdict(action) not in (
                    decision.get("action"), decision.get("restore"))):
                raise RuntimeError("Child controller disagrees with the inherited action prefix")
            controller.acknowledge(previous["epoch"], verb, action, execution["status"], execution["before"], execution["after"])
    stats = out / "simulator-time.txt"
    argv = ["/usr/bin/time", "-v", "-o", str(stats.resolve()), str(binary.resolve()),
            str((out / "scenario.input").resolve())]
    metadata["argv"] = argv
    peak_branch_ram = None
    if checkpoint:
        metadata.update(checkpoint_sha256=checkpoint.identity, checkpoint_initialization_seconds=checkpoint.initialization_seconds,
                        checkpoint_session=checkpoint.session, checkpoint_parent_pid=checkpoint.parent.pid,
                        checkpoint_input_sha256=digest(checkpoint.input), argv=[str(binary), str(checkpoint.input), "--checkpoint"])
    monitor = None
    samples = []
    stop_monitor = threading.Event()
    if planner is not None and arm in LLM_ARMS:
        monitor = threading.Thread(target=gpu_sample, args=(stop_monitor, samples), daemon=True)
        monitor.start()
    try:
        with (
            (out / "simulator-stderr.log").open("w", encoding="utf-8") as stderr,
            (out / "simulator-stdout.log").open("w", encoding="utf-8") as stdout,
            (out / "telemetry.jsonl").open("w", encoding="utf-8") as trace,
            (out / "decisions.jsonl").open("w", encoding="utf-8") as audit,
            (out / "events.jsonl").open("w", encoding="utf-8") as events,
        ):
            process = checkpoint.branch(out / "simulator-stderr.log", source_process) if checkpoint else subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=stderr, text=True, encoding="utf-8", errors="replace",
                                       env={**os.environ, "LC_ALL": "C"})
            try:
                users, cells = [], []
                command = None
                finished = False
                def issue(frame):
                    nonlocal branch_wait_seconds
                    begin = time.perf_counter_ns()
                    verb, action, decision = controller.tick(frame)
                    decision["decision_ns"] = time.perf_counter_ns() - begin
                    if before_command:
                        hook_started = time.monotonic()
                        before_command(process, frames, decisions, verb, action)
                        branch_wait_seconds += time.monotonic() - hook_started
                    if frame["epoch"] == finish_epoch:
                        if verb != "none":
                            raise RuntimeError("Counterfactual ends with an outstanding intervention")
                        process.stdin.write(action.command("finish"))
                    else:
                        process.stdin.write(action.command(verb))
                    process.stdin.flush()
                    return frame["epoch"], verb, action, decision
                if frames:
                    for inherited in frames:
                        json_line(trace, inherited)
                    for inherited in decisions:
                        json_line(audit, inherited)
                    command = issue(frames[-1])
                for line in process.stdout:
                    stdout.write(line)
                    fields = line.strip().split(",")
                    tag, values = fields[0], fields[1:]
                    if tag == "UE":
                        users.append(decode(UE_FIELDS, values))
                    elif tag == "CELL":
                        cells.append(decode(CELL_FIELDS, values))
                    elif tag == "EVENT":
                        json_line(events, dict(zip(
                            ("time_ms", "kind", "cell", "value"),
                            (int(values[0]), values[1], int(values[2]), number(values[3])), strict=True,
                        )))
                    elif tag == "READY":
                        epoch = int(values[0])
                        if command is not None or epoch != len(frames) + 1 or any(
                            row["epoch"] != epoch for row in users + cells
                        ):
                            raise RuntimeError("Simulator epoch or acknowledgement out of sequence")
                        frame = snapshot(epoch, users, cells, c, episode)
                        frames.append(frame)
                        json_line(trace, frame)
                        users, cells = [], []
                        if at_epoch:
                            callback_start = time.monotonic()
                            at_epoch(process, frames, decisions)
                            branch_wait_seconds += time.monotonic() - callback_start
                        command = issue(frame)
                    elif tag == "ACK":
                        if command is None or int(values[0]) != command[0]:
                            raise RuntimeError("Simulator acknowledged an unknown decision")
                        epoch, verb, action, decision = command
                        status, before, after = values[1], number(values[2]), number(values[3])
                        controller.acknowledge(epoch, verb, action, status, before, after)
                        decision["execution"] = {"verb": verb, "status": status,
                                                 "before": before, "after": after}
                        decisions.append(decision)
                        json_line(audit, decision)
                        command = None
                    elif tag == "DONE":
                        finished = True
                    elif tag == "RESOURCE":
                        peak_branch_ram = int(values[0])
                exit_code = process.wait()
                metadata["exit_code"] = exit_code
                if exit_code or not finished or command is not None or len(frames) != (finish_epoch or c["epochs"]):
                    raise RuntimeError(f"Incomplete simulation (exit={exit_code}, epochs={len(frames)})")
            finally:
                # Closing stdin also releases a simulator blocked at its next decision.
                process.stdin.close()
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                process.stdout.close()
                if checkpoint:
                    process.close()
        metrics = recovery(frames, c, episode) if finish_epoch is None else {"counterfactual_end_epoch": finish_epoch}
        applied = sum(d["execution"]["verb"] == "apply" and
                      d["execution"]["status"] in {"confirmed", "scheduled"} for d in decisions)
        breaches = sum(d.get("verification") == "breach" for d in decisions)
        metrics.update(
            apply_requests=sum(d["execution"]["verb"] == "apply" for d in decisions),
            applied_or_scheduled=applied, verification_breaches=breaches,
            breach_rate=breaches / applied if applied else None,
            rollback_requests=sum(d["execution"]["verb"] == "restore" for d in decisions),
            rollback_acknowledgements=sum(d["execution"]["verb"] == "restore" and
                                          d["execution"]["status"] in {"confirmed", "scheduled"} for d in decisions),
            rollback_confirmations=sum(d["reason"] == "rollback_confirmed" for d in decisions),
            rollback_failures=sum(
                (d["execution"]["verb"] == "restore" and d["execution"]["status"] == "rejected")
                or d["reason"] in {"rollback_unconfirmed", "rollback_infeasible_or_unconfirmed"}
                for d in decisions
            ),
            simulated_radio_site_energy_j=sum(site["energy_j"] for site in frames[-1]["cells"]),
        )
        llm_requests = [d["llm"] for d in decisions if "llm" in d]
        elapsed = sorted(r["elapsed_seconds"] for r in llm_requests)
        from statistics import median
        from math import ceil
        metrics.update(llm_calls=len(llm_requests), llm_valid=sum(r["status"] == "valid" for r in llm_requests),
                       llm_timeouts=sum(r["status"] == "timeout" for r in llm_requests),
                       llm_inference_wall_seconds=sum(elapsed), llm_accepted_choices=sum("llm_choice" in d for d in decisions),
                       llm_p50_seconds=median(elapsed) if elapsed else None,
                       llm_p95_seconds=elapsed[ceil(.95 * len(elapsed)) - 1] if elapsed else None,
                       llm_generated_tokens=sum((r.get("usage") or {}).get("completion_tokens", 0) for r in llm_requests),
                       llm_disagreements=sum(d.get("llm_disagreed", False) for d in decisions),
                       llm_stale_plans=sum(d.get("llm_stale_plan", False) for d in decisions))
        offered = sum(u["offered"] for f in frames for u in f["users"])
        delivered = sum(u["received"] for f in frames for u in f["users"])
        metrics.update(
            offered_packets=offered, delivered_packets=delivered,
            undelivered_at_stop_fraction=(offered - delivered) / offered if offered else None,
        )
        write_json(out / "metrics.json", metrics)
        metadata["status"] = "complete"
    except BaseException as error:
        metadata.update(status="failed", error=str(error))
        raise
    finally:
        elapsed_wall = time.monotonic() - start
        if monitor:
            stop_monitor.set()
            monitor.join(timeout=4)
            write_json(out / "gpu-samples.json", samples)
            metadata["peak_total_gpu_vram_mib"] = max((sample["vram_mib"] for sample in samples), default=None)
        trace_files = ("telemetry.jsonl", "events.jsonl", "decisions.jsonl", "simulator-stdout.log", "gpu-samples.json")
        metadata.update(
            wall_seconds=elapsed_wall - branch_wait_seconds,
            wall_seconds_including_branch_wait=elapsed_wall,
            checkpoint_child_wait_seconds=branch_wait_seconds,
            simulator_peak_ram_kib=peak_branch_ram if checkpoint else parse_peak(stats),
            controller_process_peak_ram_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            trace_bytes={name: (out / name).stat().st_size for name in trace_files if (out / name).exists()},
        )
        metadata["trace_total_bytes"] = sum(metadata["trace_bytes"].values())
        metadata["trace_sha256"] = {name: digest(out / name) for name in metadata["trace_bytes"]}
        write_json(out / "manifest.json", metadata)
    return frames, decisions


def run_pilot(binary, c, episode, out):
    pilot = c["pilot"]
    out.mkdir(parents=True, exist_ok=False)
    at = pilot["apply_epoch"]
    action = Action("power", pilot["target_cell"], value=c["power_step_db"])
    with Checkpoint(binary, c, episode, out) as checkpoint:
        treatment = []
        def branch(process, frames, decisions):
            if frames[-1]["epoch"] == at:
                treatment.append(simulation(binary, c, episode, "pilot", out / "power", script={at: action},
                                            checkpoint=checkpoint, source_process=process,
                                            prefix_frames=frames, prefix_decisions=decisions))
        control, _ = simulation(binary, c, episode, "B0", out / "noop", checkpoint=checkpoint, at_epoch=branch)
        treated, decisions = treatment[0]
    saved = c["power_dbm"]
    seen = treated[at]["cells"][action.target]["power_dbm"]
    restored = any(
        row["execution"] == {"verb": "restore", "status": "confirmed",
                             "before": saved + action.value, "after": saved}
        for row in decisions
    )
    fault = c["fault_epoch"]
    critical_before = [f["critical"] for f in control[c["warmup_epochs"] - 1:fault - 1]
                       if f["critical"] is not None]
    critical_after = [f["critical"] for f in control[fault:at] if f["critical"] is not None]
    effect = {
        "matched_prefix": control[:at] == treated[:at],
        "fault_cell_offline": control[fault]["cells"][0]["online"] == 0,
        "observed_critical_degradation": bool(critical_before and critical_after)
        and max(critical_after) < min(critical_before),
        "applied_setting_observed": seen == saved + action.value,
        "restored_setting_observed": restored and treated[-1]["cells"][action.target]["power_dbm"] == saved,
    }
    # Service and PHY changes are observations for pilot review, never assumed effects.
    def target_radio(frames):
        from telemetry import average

        users = [u for frame in frames[at:at + c["verify_epochs"]] for u in frame["users"]
                 if u["cell"] == action.target]
        return {key: average(u[key] for u in users)
                for key in ("rsrp_dbm", "sinr_db", "goodput_kbps", "delay_ms")}

    write_json(out / "pilot-checks.json", {
        **effect, "critical_pre": critical_before, "critical_post": critical_after,
        "no_op_power_dbm": control[at]["cells"][action.target]["power_dbm"],
        "action_power_dbm": seen, "final_power_dbm": treated[-1]["cells"][action.target]["power_dbm"],
        "no_op_target_measurements": target_radio(control),
        "action_target_measurements": target_radio(treated),
    })
    if not all(effect.values()):
        raise RuntimeError(f"Pilot checks need review: {effect}")


def replay(binary, c, episode, out, epochs, max_candidates, prefix, protocol_id=None):
    out.mkdir(parents=True, exist_ok=False)
    with Checkpoint(binary, c, episode, out) as checkpoint:
        replay_branches(binary, c, episode, out, epochs, max_candidates, prefix, checkpoint, protocol_id)


def replay_branches(binary, c, episode, out, epochs, max_candidates, prefix, checkpoint, protocol_id=None):
    anchor_arm = "replay" if prefix else "B0"
    observer = Observation(c)
    collected = {}
    def branch_at(process, frames, decisions):
        frame = frames[-1]
        observer.update(frame)
        epoch = frame["epoch"]
        if epoch not in epochs:
            return
        latest = observer.latest()
        if latest is None or epoch - latest["epoch"] > c["max_age_epochs"]:
            return
        available = sorted(candidates(latest, c, episode), key=lambda a: ranking(a, latest, c, episode))
        import random
        rng = random.Random(c["seed"] * 1009 + epoch)
        rng.shuffle(available)
        first_by_type = {}
        for action in available:
            first_by_type.setdefault(action.kind, action)
        prioritized = list(first_by_type.values()) + [a for a in available if first_by_type[a.kind] != a]
        branches = []
        for index, action in enumerate(prioritized[:max_candidates]):
            branch, log = simulation(binary, c, episode, "replay", out / f"e{epoch:03d}-a{index:02d}",
                script={**prefix, epoch: action}, checkpoint=checkpoint, source_process=process,
                prefix_frames=frames, prefix_decisions=decisions, finish_epoch=epoch + c["horizon"],
                protocol_id=protocol_id)
            if branch[:epoch] != frames:
                raise RuntimeError(f"Decision checkpoint prefix diverged at epoch {epoch}")
            branches.append((action, branch, log))
        collected[epoch] = (latest, observer.features(epoch), branches)
    base, decisions = simulation(binary, c, episode, anchor_arm, out / "anchor", script=prefix,
                                 checkpoint=checkpoint, at_epoch=branch_at, protocol_id=protocol_id)
    if prefix and any(decisions[t - 1]["execution"]["status"] not in {"confirmed", "scheduled"} for t in prefix):
        raise RuntimeError("At least one shared prefix action failed")
    label_path = out / "labels.jsonl"
    branch_status = []
    with label_path.open("w", encoding="utf-8") as labels:
        for epoch, (latest, features, branches) in collected.items():
            no_action = base[epoch:epoch + c["horizon"]]
            forecast_future = base[epoch:epoch + c.get("forecast_horizon", c["horizon"])]
            if len(forecast_future) != c.get("forecast_horizon", c["horizon"]) or any(f["critical"] is None for f in forecast_future):
                continue
            if not complete_window(no_action, c):
                continue
            pair = f'{episode["episode_id"]}:{fingerprint({t: asdict(a) for t, a in prefix.items()})}:{epoch}'
            row = {
                "episode_id": episode["episode_id"], "seed_group": episode["seed_group"],
                "split": episode["split"], "pair": pair,
                "epoch": epoch, "features": features, "prefix_sha256": fingerprint(base[:epoch]),
            }
            store_label(labels, row, Action(), latest, episode, no_action, c, forecast_future)
            for action, branch, log in branches:
                if branch[:epoch] != base[:epoch]:
                    raise RuntimeError(f"Replay prefix diverged before action at epoch {epoch}")
                execution = log[epoch - 1]["execution"]
                status = {"epoch": epoch, "action": asdict(action), "execution": execution,
                          "prefix_sha256": row["prefix_sha256"]}
                if execution["status"] not in {"confirmed", "scheduled"}:
                    branch_status.append(dict(status, label_status="rejected"))
                    continue
                future = branch[epoch:epoch + c["horizon"]]
                if complete_window(future, c):
                    if action.kind == "handover":
                        observed = any(f["users"][action.subject]["cell"] == action.target and
                                       f["users"][action.subject]["connected"] for f in future)
                    else:
                        key = "priority" if action.kind == "priority" else "power_dbm"
                        observed = any(f["cells"][action.target][key] == execution["after"] for f in future)
                    # An acknowledged attempt that does not become effective remains a real outcome.
                    status["label_status"] = "observed" if observed else "attempt_unconfirmed"
                    branch_status.append(status)
                    row["execution_observed"] = observed
                    store_label(labels, row, action, latest, episode, future, c)
                else:
                    branch_status.append(dict(status, label_status="incomplete_window"))
    write_json(out / "branch-status.json", branch_status)
    write_json(out / "replay-summary.json", {
        "status": "complete", "episode_id": episode["episode_id"], "labels_sha256": digest(label_path),
        "protocol_id": protocol_id,
    })


def complete_window(future, c):
    return len(future) == c["horizon"] and all(
        frame["critical"] is not None and frame["unaffected"] is not None for frame in future
    )


def store_label(stream, row, action, latest, episode, future, c, forecast_future=None):
    from statistics import mean
    from controller import action_features

    risk_future = forecast_future or future
    demand = mean(frame["demand_kbps"] for frame in risk_future)
    if c.get("protocol", 1) == 2:
        demand /= max(1, sum(user["critical"] for user in episode["users"]))
    json_line(stream, {
        **row, "action": asdict(action), "action_features": action_features(action, latest, episode),
        "risk": int(any(frame["critical"] < c["target"] for frame in risk_future)),
        "demand_kbps": demand,
        "service": [mean(frame[key] for frame in future) for key in ("critical", "unaffected")],
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("prepare", "pilot", "replay", "evaluate"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--family", choices=FAMILIES)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--execute", action="store_true", help="explicitly launch the requested simulations")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--arms", nargs="+", choices=(*ARMS, *ABLATIONS, "A-alt"))
    parser.add_argument("--alternate-config", type=Path, help="Alternate model artifact settings for matched A / A-alt")
    parser.add_argument("--epochs", nargs="+", type=int)
    parser.add_argument("--max-candidates", default=4, type=int)
    parser.add_argument("--prefix", type=Path,
                        help="optional JSON epoch-to-action map shared by replay branches")
    parser.add_argument("--split", choices=("train", "validation", "test", "pilot"))
    parser.add_argument("--protocol-id", help="Frozen protocol identity supplied by the held-out campaign launcher")
    args = parser.parse_args()
    c = load_config(args.config, seed=args.seed, family=args.family)
    args.arms = args.arms or (ARMS if c.get("protocol", 1) == 2 else ORIGINAL_ARMS)
    episode = generate(c)
    if args.split and args.split != episode["split"]:
        if args.mode == "prepare":
            parser.error(f"This episode has split {episode['split']}")
        parser.error(f"Split mismatch. This episode belongs to {episode['split']}")
    if args.mode == "prepare":
        args.out.mkdir(parents=True, exist_ok=False)
        write_json(args.out / "config.json", c)
        write_json(args.out / "exogenous.json", episode)
        write_input(args.out / "scenario.input", c, episode)
        return
    if not args.execute:
        parser.error("This command launches a simulation and requires --execute")
    if (args.mode == "pilot") != ("pilot" in c):
        parser.error("Use the pilot configuration only with the pilot mode")
    if args.mode in {"replay", "evaluate"} and args.split is None:
        parser.error("Specify the intended split to prevent accidental held-out access")
    if args.split == "test" and c.get("protocol", 1) == 2 and not (
        args.protocol_id and len(args.protocol_id) == 64
        and all(character in "0123456789abcdef" for character in args.protocol_id)
    ):
        parser.error("Use the campaign launcher with a verified frozen protocol for held-out runs")
    if args.binary:
        binary = args.binary
    else:
        pointer = ROOT / ".work/simulator-path"
        if not pointer.exists():
            parser.error("Build with bash study/build.sh or provide --binary")
        binary = Path(pointer.read_text(encoding="utf-8").strip())
    if not binary.is_file():
        parser.error(f"Simulator binary does not exist: {binary}")
    if args.mode == "pilot":
        run_pilot(binary, c, episode, args.out)
    elif args.mode == "replay":
        final_branch_epoch = c["epochs"] - max(c["horizon"], c.get("forecast_horizon", c["horizon"]))
        if (not args.epochs or args.max_candidates < 1 or
                any(not c["reasoning_start"] <= t <= final_branch_epoch for t in args.epochs)):
            parser.error("Provide valid replay --epochs and a positive --max-candidates")
        prefix = {} if not args.prefix else {
            int(epoch): Action(**fields) for epoch, fields in
            json.loads(args.prefix.read_text(encoding="utf-8")).items()
        }
        if (len(prefix) >= c["max_actions"] or any(
            not c["reasoning_start"] <= epoch < min(args.epochs) for epoch in prefix
        )):
            parser.error("Prefix actions must precede all branch points and leave an action in budget")
        replay(binary, c, episode, args.out, set(args.epochs), args.max_candidates, prefix, args.protocol_id)
    else:
        from models import Models

        if len(set(args.arms)) != len(args.arms):
            parser.error("Each comparison arm must appear once")
        if any(arm not in {"B0", "B1"} for arm in args.arms) and not args.models:
            parser.error("Provide a fitted model bundle for B2, B3, B4 and P")
        models = {arm: Models(args.models, c, telemetry_only=arm == "B3") for arm in args.arms
                  if arm not in {"B0", "B1"}}
        planners = {}
        arm_cfg = {arm: c for arm in args.arms}
        model_comparison = set(args.arms) == set(MODEL_PAIR)
        if args.alternate_config or "A-alt" in args.arms:
            if not (args.alternate_config and model_comparison):
                parser.error("Compare A and A-alt together with --alternate-config")
            alt = json.loads(args.alternate_config.read_text(encoding="utf-8"))
            if (set(alt) - set(LLM_ARTIFACT_KEYS) or not alt.get("llm_model_sha256")
                    or not alt.get("llm_model") or alt["llm_model"] == c["llm_model"]):
                parser.error("Specify a distinct alternate alias and artifact hash with only LLM artifact settings")
            arm_cfg["A-alt"] = dict(c, **alt)
        if any(arm in LLM_ARMS for arm in args.arms):
            from planner import Planner
            planners = {arm: Planner(arm_cfg[arm]) for arm in args.arms if arm in LLM_ARMS}
        args.out.mkdir(parents=True, exist_ok=False)
        all_llm = all(a in LLM_ARMS for a in args.arms)
        with (exclusive_llm() if all_llm else nullcontext()), Checkpoint(binary, c, episode, args.out) as checkpoint:
            primary_pair = c.get("protocol", 1) == 2 and {"P", "B2"} <= set(args.arms)
            trunk = "P" if primary_pair else next((a for a in args.arms if a not in LLM_ARMS), args.arms[0])
            shadow = Controller("B2", c, episode, models["B2"]) if primary_pair else None
            shadow_decisions = []
            shadow_forked = False
            pending_shadow = None
            def acknowledge_shadow(decisions):
                if pending_shadow is None:
                    return
                epoch, verb, action, decision = pending_shadow
                execution = decisions[-1]["execution"]
                shadow.acknowledge(epoch, verb, action, execution["status"], execution["before"], execution["after"])
                shadow_decisions.append({**decision, "execution": execution})

            def warm(arm):
                if model_comparison:
                    # Router load/warmup occurs outside the measured operational decisions.
                    from planner import LocalLLM
                    client = LocalLLM(dict(arm_cfg[arm], llm_timeout_seconds=90))
                    result = client.request({"candidates": [{"id": "noop"}], "critical_attainment": 1})
                    write_json(args.out / f"warmup-{arm}.json", result)
                    if result["status"] != "valid":
                        raise RuntimeError(f"Model warmup failed for {arm}. See the per-arm warmup log.")
            def compare_primary(process, frames, decisions, primary_verb, primary_action):
                nonlocal pending_shadow, shadow_forked
                frame = frames[-1]
                if shadow is not None and not shadow_forked:
                    acknowledge_shadow(decisions)
                    if len(shadow_decisions) != len(decisions):
                        raise RuntimeError("Incomplete primary matched-command history")
                    verb, action, details = shadow.tick(frame)
                    if (verb, action) != (primary_verb, primary_action):
                        shadow_forked = True
                        simulation(binary, c, episode, "B2", args.out / "B2", model=models["B2"],
                                   checkpoint=checkpoint, source_process=process, prefix_frames=frames,
                                   prefix_decisions=shadow_decisions, protocol_id=args.protocol_id)
                    else:
                        pending_shadow = (frame["epoch"], verb, action, details)
            def branch(process, frames, decisions):
                if frames[-1]["epoch"] == c["reasoning_start"]:
                    for arm in args.arms:
                        if arm == trunk or (primary_pair and arm == "B2"):
                            continue
                        with (exclusive_llm() if arm in LLM_ARMS and not all_llm else nullcontext()):
                            warm(arm)
                            simulation(binary, arm_cfg[arm], episode, arm, args.out / arm, model=models.get(arm),
                                planner=planners.get(arm), checkpoint=checkpoint,
                                source_process=process, prefix_frames=frames, prefix_decisions=decisions,
                                protocol_id=args.protocol_id)
                    warm(trunk)
            _, decisions = simulation(binary, arm_cfg[trunk], episode, trunk, args.out / trunk, model=models.get(trunk),
                planner=planners.get(trunk), checkpoint=checkpoint, at_epoch=branch, protocol_id=args.protocol_id,
                before_command=compare_primary if primary_pair else None)
            if shadow is not None and not shadow_forked:
                acknowledge_shadow(decisions)
                shared_policy_trace(args.out / trunk, args.out / "B2", "B2", shadow_decisions, c["reasoning_start"])


if __name__ == "__main__":
    main()
