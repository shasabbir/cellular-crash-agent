"""Independent checks from durable trajectory files, without starting a simulator."""

from collections import defaultdict
from statistics import mean
from design import fingerprint, read, require, sha, scenario
import json
import math
from telemetry import recovery


def rows(p):
    return [json.loads(x) for x in p.read_bytes().splitlines()]


def critical_deficit(f):
    return sum(1 - (x["critical"] or 0) for x in f) * 0.5


def check_schedule(p, c, e):
    actual = [
        (r["time_ms"], r["kind"], r["cell"], r["value"])
        for r in rows(p / "events.jsonl")
        if r["kind"] != "battery_empty"
    ]
    expected = [(t * c["epoch_ms"], k, b, v) for t, k, b, v in e["events"]]
    require(actual == expected, ("exogenous event mismatch", p, actual, expected))


def check_arm(j, folder, arm, seal):
    p = folder / arm
    f = rows(p / "telemetry.jsonl")
    d = rows(p / "decisions.jsonl")
    m = read(p / "manifest.json")
    c, e = scenario(j)
    check_schedule(p, c, e)
    require(
        m["protocol_id"] == seal
        and m["episode_id"] == e["episode_id"]
        and m["arm"] == arm,
        p,
    )
    require(
        fingerprint(read(p / "config.json")) == j["config_sha256"]
        and fingerprint(read(p / "exogenous.json")) == j["input_sha256"],
        "exogenous drift",
    )
    require(len(d) == len(f) == c["epochs"], "length")
    for name, digest in m["trace_sha256"].items():
        require(sha(p / name) == digest, p / name)
    spent = 0
    last = -100
    available = []
    for t, (x, y) in enumerate(zip(f, d), 1):
        require(
            t == x["epoch"] == y["epoch"]
            and x["receipt_epoch"] == e["delivery"][t - 1],
            (p, t),
        )
        require(
            len(x["cells"]) == j["sites"] and len(x["users"]) == 8 * j["sites"],
            "geometry",
        )
        available.extend(i + 1 for i, a in enumerate(e["delivery"]) if a == t)
        require(
            y["measurement_epoch"] == max(available, default=None),
            "future or missing information",
        )
        v = y["execution"]["verb"]
        if v == "apply":
            spent += 1
            require(
                spent <= c["max_actions"] and t - last >= c["cooldown_epochs"],
                "control budget",
            )
            require(t - max(available) <= c["max_age_epochs"], "stale command")
        if v != "none":
            last = t
    metrics = read(p / "metrics.json")
    primary = f[e["fault_epoch"] : e["fault_epoch"] + 48]
    require(
        math.isclose(critical_deficit(primary), metrics["critical_deficit_seconds"])
        and math.isclose(
            mean(x["unaffected"] for x in primary), metrics["protected_time_mean"]
        ),
        "outcomes",
    )
    require(
        all(metrics[k] == v for k, v in recovery(f, c, e).items()), "recovery mismatch"
    )
    return f, d, metrics


def audit_job(j, folder, seal, s):
    from episode import paired

    traces = []
    for arm in j["arms"]:
        f, d, m = check_arm(j, folder, arm, seal)
        require(m == s[arm], "summary differs")
        for prev in traces:
            paired(prev, (f, d))
        traces.append((f, d))
    return sum(len(f) for f, d in traces)


def label_audit(j, folder):
    c, e = scenario(j)
    check_schedule(folder / "anchor", c, e)
    saved = read(folder / "labels.json")
    anchor = rows(folder / "anchor/telemetry.jsonl")
    indexes = defaultdict(int)
    for label in saved:
        t = label["epoch"]
        p = folder / f"b{t:03d}-{indexes[t]}"
        indexes[t] += 1
        branch = rows(p / "telemetry.jsonl")
        require(
            label["group"] == j["group"] and label["split"] == j["stage"], "label split"
        )
        require(
            fingerprint(anchor[:t]) == label["prefix"] and anchor[:t] == branch[:t],
            "counterfactual mismatch",
        )
        require(
            0 < label["prob"] <= 1 and len(branch) == t + label["follow_up"], "horizon"
        )
        require(
            label["outcome"][:2]
            == [
                mean(x[k] or 0 for x in branch[t : t + 4])
                for k in ["critical", "unaffected"]
            ],
            "label mismatch",
        )
    require(len(indexes) == 4, "missing menus")
