"""Development-only fit of a sustained single-site overload exception."""
import json
from pathlib import Path
from statistics import mean


def saturated(frame, target, c):
    if not frame:
        return False
    sites = [s for s in frame["cells"] if s["online"]]
    if len(sites) != 1 or sites[0]["id"] != target or sites[0]["backhaul"] != 1:
        return False
    site = sites[0]
    capacity = c["backhaul_packets_per_tick"] * c["epoch_ms"] / c["tick_ms"]
    return site["offered"] >= 1.8 * capacity and site["admitted"] >= .95 * capacity


def eligible(previous, latest, target, c):
    if not all(saturated(f, target, c) for f in (previous, latest)):
        return False
    critical = [u for u in latest["users"] if u["critical"]]
    return (latest["critical"] is not None and latest["critical"] < .5
            and latest["unaffected"] is not None and latest["unaffected"] <= c["loss_limit"]
            and bool(critical) and all(u["connected"] and u["cell"] == target for u in critical)
            and 0 < sum(u["offered"] for u in critical)
            <= c["backhaul_packets_per_tick"] * c["epoch_ms"] / c["tick_ms"])


def prepare():
    from campaign import build_twin_validation_matrix, fingerprint, load_config
    from run import digest, write_json, SOURCE_SHA256
    out = Path("runs/twin-overload")
    old = Path("runs/pre-main-readiness")
    cfg = load_config(old / "selected-policy-config.json")
    base = old / "joint_action_slack-calibrated-development-model.json"
    model = json.loads(base.read_text())
    groups, traces, rows = set(), {}, []
    for root in sorted(Path("runs/twin-primary-validation/validation").glob("*")):
        if not root.is_dir():
            continue
        pair = []
        for arm in ("P", "B2"):
            m = json.loads((root / arm / "manifest.json").read_text())
            if m["split"] != "validation" or m["status"] != "complete":
                raise ValueError(root)
            groups.add(m["seed_group"])
            path = root / arm / "telemetry.jsonl"
            traces[str(path)] = digest(path)
            states = []
            for line in path.read_text().splitlines():
                f = json.loads(line)
                for s in f["cells"]:
                    if saturated(f, s["id"], cfg) and s["priority"] == int(arm == "B2"):
                        states.append(f)
            if len(states) >= cfg["horizon"]:
                pair.append(dict(job=root.name, arm=arm, epochs=len(states),
                                 means=[mean(f[k] for f in states) for k in ("critical", "unaffected")]))
        if len(pair) == 2:
            rows.extend(pair)
    if len(groups) != 24 or len(rows) < 8:
        raise ValueError((len(groups), rows))
    def envelope(arm, bound):
        return [bound(r["means"][i] for r in rows if r["arm"] == arm) for i in range(2)]
    model["overload"] = dict(reference=envelope("P", max), priority=envelope("B2", min),
                             development_groups=sorted(groups), rows=rows, traces=traces,
                             base_sha256=digest(base), calibrated=False)
    model["validation_selection_groups"] = sorted(groups.union(model["validation_selection_groups"]))
    jobs = build_twin_validation_matrix(cfg, 320000)
    if len(jobs) != 24 or any(j["split"] != "validation" for j in jobs):
        raise ValueError("Expected 24 development validation jobs")
    (out / "configs").mkdir()
    for j in jobs:
        write_json(out / "configs" / f'validation-{j["id"]}.json', j["config"])
    write_json(out / "models.json", model)
    write_json(out / "manifest.json", dict(status="proposed", sha256=fingerprint(jobs), jobs=jobs))
    write_json(out / "fit.json", dict(source=SOURCE_SHA256, model=digest(out / "models.json"),
                                      jobs=fingerprint(jobs), fit=model["overload"]))
    print(rows)


if __name__ == "__main__":
    prepare()
