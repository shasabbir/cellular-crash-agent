"""Small authorized engineering runs; produces no training labels or test statistics."""

import argparse
from dataclasses import asdict
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from controller import Action
from checkpoint import Checkpoint
from run import ROOT, simulation, write_json
from scenario import fingerprint, generate, load_config


def first_difference(a, b):
    for frame_a, frame_b in zip(a, b):
        if frame_a != frame_b:
            differences = []
            for field in ("users", "cells"):
                for x, y in zip(frame_a[field], frame_b[field]):
                    if x != y:
                        differences.append({"type": field, "id": x["id"], "fields": {
                            key: [value, y[key]] for key, value in x.items() if value != y[key]}})
            return {"epoch": frame_a["epoch"], "differences": differences}
    return None if len(a) == len(b) else {"different_lengths": [len(a), len(b)]}


def controlled_case(name):
    c = load_config(ROOT / "study/config/pilot.json")
    c.pop("pilot")
    c.update(suite="actuator-feasibility", force_verification_failure=True, max_actions=1,
             family="backhaul" if name == "handover" else "surge" if name == "priority" else "cell_outage",
             actions=[name], backhaul_packets_per_tick=4 if name == "priority" else 14)
    episode = generate(c)
    # Reserve an engineering-only group. Sustain partial backhaul failure so X2 can reverse to a live source.
    episode["split"] = "feasibility"
    if name == "handover":
        episode["events"] = [(c["fault_epoch"], "backhaul", 0, 0.12)]
    if name == "priority":
        episode["events"] = [(c["fault_epoch"], "surge", -1, 3.0)]
    episode["episode_id"] = fingerprint({"physical": episode["episode_id"], "events": episode["events"], "feasibility": name})
    action = {"power": Action("power", 1, value=3), "handover": Action("handover", 1, 0, 1),
              "priority": Action("priority", 0, value=1)}[name]
    return c, episode, action


def case(binary, root, name):
    c, episode, action = controlled_case(name)
    at = c["fault_epoch"] + 2
    directory = root / name
    directory.mkdir()
    with Checkpoint(binary, c, episode, directory) as checkpoint:
        treatment = []
        def fork_at(process, frames, decisions):
            if frames[-1]["epoch"] == at:
                treatment.append(simulation(binary, c, episode, "feasibility", directory / "action", script={at: action},
                    checkpoint=checkpoint, source_process=process, prefix_frames=frames, prefix_decisions=decisions))
        reference, _ = simulation(binary, c, episode, "B0", directory / "noop", checkpoint=checkpoint, at_epoch=fork_at)
        treated, decisions = treatment[0]
    prefix = first_difference(reference[:at], treated[:at])
    apply = decisions[at - 1]["execution"]
    rollback = [d for d in decisions if d["execution"]["verb"] == "restore"]
    if name == "handover":
        setting = lambda f: f["users"][action.subject]["cell"]
        original, expected = 0, action.target
        service = [{"epoch": f["epoch"], "cell": setting(f), "received": f["users"][action.subject]["received"]}
                   for f in treated]
    else:
        key = "power_dbm" if name == "power" else "priority"
        setting = lambda f: f["cells"][action.target][key]
        original, expected = (24, 27) if name == "power" else (0, 1)
        service = [{"epoch": f["epoch"], "critical_admitted": sum(u["admitted"] for u in f["users"]
                    if u["critical"] and u["cell"] == action.target),
                    "ordinary_admitted": sum(u["admitted"] for u in f["users"]
                    if not u["critical"] and u["cell"] == action.target)} for f in treated]
    effect = {"action": asdict(action), "prefix_equal": prefix is None, "first_difference": prefix,
              "apply_ack": apply, "applied_observed": any(setting(f) == expected for f in treated[at:]),
              "restore_acknowledgements": [row["execution"] for row in rollback],
              "restored_observed": bool(rollback) and setting(treated[-1]) == original,
              "setting_trace": [setting(f) for f in treated], "service_trace": service}
    if name == "power":
        # Natural RRC reestablishment following outage is distinct from the commanded action.
        original_users = [u for u in reference[at - 1]["users"] if u["cell"] == 0]
        effect["native_reassociated_users"] = [u["id"] for u in original_users if any(
            f["users"][u["id"]]["cell"] != 0 and f["users"][u["id"]]["connected"] and
            f["users"][u["id"]]["received"] > 0 for f in reference[at:])]
    write_json(directory / "checks.json", effect)
    return effect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--actions", nargs="+", choices=("power", "handover", "priority"), default=("power", "handover", "priority"))
    parser.add_argument("--duplicate", action="store_true")
    parser.add_argument("--v2-duplicates", action="store_true", help="Three short independent v2 duplicate-continuation checks")
    parser.add_argument("--short-branch", action="store_true", help="Validate early stopping after a complete intervention outcome window")
    args = parser.parse_args()
    if not args.execute:
        parser.error("This feasibility command launches ns-3; explicit --execute required")
    args.out.mkdir(parents=True, exist_ok=False)
    binary = Path((ROOT / ".work/simulator-path").read_text().strip())
    results = {}
    if args.short_branch:
        c, episode, action = controlled_case("power")
        at = c["fault_epoch"] + 2
        children = []
        with Checkpoint(binary, c, episode, args.out) as checkpoint:
            def fork_at(process, frames, decisions):
                if frames[-1]["epoch"] == at:
                    children.append(simulation(binary, c, episode, "replay", args.out / "short-action", checkpoint=checkpoint,
                        source_process=process, prefix_frames=frames, prefix_decisions=decisions, script={at: action},
                        finish_epoch=at+c["horizon"]))
            reference, _ = simulation(binary, c, episode, "B0", args.out / "anchor", checkpoint=checkpoint, at_epoch=fork_at)
        c_frames, log = children[0]
        report = {"prefix_equal": reference[:at] == c_frames[:at], "last_epoch": c_frames[-1]["epoch"],
                  "expected_end_epoch": at+c["horizon"], "observed_power": c_frames[at]["cells"][1]["power_dbm"],
                  "outcome_window_complete": len(c_frames[at:]) == c["horizon"]}
        write_json(args.out / "feasibility-summary.json", report)
        print(report)
        if not (report["prefix_equal"] and report["last_epoch"] == report["expected_end_epoch"] and report["outcome_window_complete"]):
            raise RuntimeError("The truncated counterfactual did not provide a complete matched window")
        return
    if args.v2_duplicates:
        config = load_config(ROOT / "study/config/llm-study.json")
        def duplicate_v2(index):
            c = dict(config, seed=850200+index, family=("cell_outage", "backhaul", "surge")[index],
                     epochs=36, fault_min_epoch=12, fault_max_epoch=16, fault_epoch=14, recovery_cap_epochs=14)
            episode = generate(c)
            episode["split"] = "feasibility"
            directory = args.out / f"v2-duplicate-{index}"
            directory.mkdir()
            child = []
            with Checkpoint(binary, c, episode, directory) as checkpoint:
                def fork_at(process, frames, decisions):
                    if frames[-1]["epoch"] == c["reasoning_start"]:
                        child.append(simulation(binary, c, episode, "B0", directory / "b", checkpoint=checkpoint,
                            source_process=process, prefix_frames=frames, prefix_decisions=decisions))
                a, _ = simulation(binary, c, episode, "B0", directory / "a", checkpoint=checkpoint, at_epoch=fork_at)
            diff = first_difference(a, child[0][0])
            return {"seed": c["seed"], "family": c["family"], "exact_match": diff is None, "first_difference": diff}
        with ThreadPoolExecutor(max_workers=3) as pool:
            results["v2_duplicates"] = list(pool.map(duplicate_v2, range(3)))
        write_json(args.out / "feasibility-summary.json", results)
        print(results)
        return
    if args.duplicate:
        c, episode, _ = controlled_case("power")
        with Checkpoint(binary, c, episode, args.out / "duplicates") as checkpoint:
            children = []
            def fork_at(process, frames, decisions):
                if frames[-1]["epoch"] == c["reasoning_start"]:
                    children.append(simulation(binary, c, episode, "B0", args.out / "duplicate-b", checkpoint=checkpoint,
                                    source_process=process, prefix_frames=frames, prefix_decisions=decisions))
            a, _ = simulation(binary, c, episode, "B0", args.out / "duplicate-a", checkpoint=checkpoint, at_epoch=fork_at)
            b, _ = children[0]
        diff = first_difference(a, b)
        results["duplicates"] = {"exact_match": diff is None, "first_difference": diff}
    for name in args.actions:
        try:
            results[name] = case(binary, args.out, name)
        except (RuntimeError, ValueError) as error:
            results[name] = {"error": str(error)}
    write_json(args.out / "feasibility-summary.json", results)
    print({name: {k: value for k, value in item.items() if k in {"exact_match", "prefix_equal", "applied_observed", "restored_observed", "error", "native_reassociated_users"}}
           for name, item in results.items()})


if __name__ == "__main__":
    main()
