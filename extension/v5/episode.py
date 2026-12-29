"""Linux-only measured episode execution. Called exclusively by an authorized stage."""

import random
from collections import defaultdict
from dataclasses import asdict
from statistics import mean

from design import DEV, LEGACY, PILOTS, fingerprint, read, require, save, scenario
import run
from capacity import NOOP, Action, encode, label, menu, state, restore_risk
from learning import load
from models import Models
from policy import policies, policy
from telemetry import Observation


def cmd(d):
    v = d["execution"]["verb"]
    return v, d.get("action") if v == "apply" else d.get(
        "restore"
    ) if v == "restore" else None


def paired(first, other):
    for i, (d1, d2) in enumerate(zip(first[1], other[1], strict=True)):
        require(first[0][i] == other[0][i], ("prefix mismatch", i + 1))
        if cmd(d1) != cmd(d2):
            return i + 1
        require(d1["execution"] == d2["execution"], ("ack mismatch", i + 1))
    return None


def observed_changes(frames, decisions, window):
    """An ACK alone does not establish that the commanded state took effect."""
    seen = []
    for d in decisions:
        ack = d["execution"]
        if ack["verb"] != "apply" or ack["status"] not in ("confirmed", "scheduled"):
            continue
        a = Action(**d["action"])
        t = d["epoch"]
        for f in frames[t : t + window]:
            cell = f["cells"][a.target]
            if not cell["online"]:
                continue
            if a.kind == "handover":
                u = f["users"][a.subject]
                ok = u["connected"] and u["cell"] == a.target
            elif a.kind == "power":
                ok = cell["power_dbm"] == ack["before"] + a.value
            else:
                ok = cell["priority"] == a.value
            if ok:
                seen.append(label(a))
                break
    return seen


def endpoints(frames, decisions, c, e, folder):
    m = read(folder / "metrics.json")
    m.update(policies.rollback_counts(decisions))
    start = e["fault_epoch"]
    length = 180 if c["epochs"] == 240 else 48
    f = frames[start : start + length]
    require(
        len(f) == length and len(decisions) == len(frames) == c["epochs"],
        "incomplete trajectory",
    )
    a = [(x["critical"] or 0) >= c["target"] for x in f]
    recovered = next((i for i in range(len(a) - 2) if all(a[i : i + 3])), None)
    gaps = defaultdict(int)
    worst = 0
    for x in f:
        for u in x["users"]:
            gaps[u["id"]] = (
                gaps[u["id"]] + 1
                if (
                    not u["critical"]
                    and u["connected"]
                    and u["offered"]
                    and not u["service"]
                )
                else 0
            )
            worst = max(worst, gaps[u["id"]])
    m.update(
        observed_changes=len(observed_changes(frames, decisions, c["verify_epochs"])),
        six_epoch_gap=worst >= 6,
        deadline_overruns=sum(
            d["decision_ns"] > 1e6 * c["epoch_ms"] for d in decisions
        ),
        below_floor_05=sum((x["unaffected"] or 0) < 0.05 for x in f),
        below_floor_10=sum((x["unaffected"] or 0) < 0.10 for x in f),
        below_floor_20=sum((x["unaffected"] or 0) < 0.20 for x in f),
        four_epoch_floor_shortfall=mean(
            max(0, 0.1 - mean(x["unaffected"] or 0 for x in f[i : i + 4]))
            for i in range(len(f) - 3)
        ),
        extended_window=len(f),
        extended_deficit=0.5 * sum(1 - (x["critical"] or 0) for x in f),
        relapse=recovered is not None and not all(a[recovered + 3 :]),
        worst_gap=worst,
        below_floor={
            str(p): sum((x["unaffected"] or 0) < p for x in f)
            for p in [0.05, 0.10, 0.20]
        },
        decision_max_ms=max(d["decision_ns"] for d in decisions) / 1e6,
    )
    offered = sum(u["offered"] for x in frames for u in x["users"])
    admitted = sum(u["admitted"] for x in frames for u in x["users"])
    require(m["delivered_packets"] <= admitted <= offered, "packet accounting")
    if c["profile"] == "mixed":
        q = [
            list(map(int, l.split(",")[1:]))
            for l in (folder / "simulator-stdout.log").read_text().splitlines()
            if l.startswith("QUEUE,")
        ]
        require(len(q) == len(frames) * len(e["users"]), "missing queue rows")
        m.update(
            residual=sum(y[2] for y in q if y[0] == len(frames)),
            drops=sum(y[3] for y in q),
            uplink_admitted=sum(y[4] for y in q),
        )
        require(m["drops"] + m["residual"] + admitted == offered, "queue conservation")
    save(folder / "metrics.json", m)
    return m


def sample(actions, rng):
    groups = defaultdict(list)
    for a in actions:
        groups[label(a)].append(a)
    return [(NOOP, 1.0)] + [(rng.choice(v), 1 / len(v)) for v in groups.values()]


def bundle(binary, c, e, j, folder, cp, seal, twin):
    t = e["fault_epoch"]
    times = [t - 2, t + 3, t + 14, t + 30]
    obs = Observation(c)
    items = []
    stage = j["stage"]

    def branch(proc, frames, decisions):
        f = frames[-1]
        obs.update(f)
        at = f["epoch"]
        if at not in times:
            return
        require(obs.latest() is f, "labels require timely observations")
        x, certificate = state(obs, at, c, e)
        prefix = {
            i + 1: (verb, Action(**a))
            for i, d in enumerate(decisions)
            for verb, a in [cmd(d)]
            if verb != "none"
        }
        rng = random.Random(j["seed"] * 137 + at)
        subset = sample(menu(f, c, e), rng)
        horizon = 12 if rng.random() < 0.25 else 8
        digest = fingerprint(frames)
        events = [k for ep, k, site, value in e["events"] if ep <= at]
        # Training targets only. Decisions never receive event times or event types.
        target = [
            int("cell_off" in events),
            int("backhaul" in events),
            int(any(s["offered"] > 250 and s["admitted"] >= 225 for s in f["cells"])),
            int("surge" in events),
            int("backup" in events),
        ]
        for idx, (a, prob) in enumerate(subset):
            leaf = folder / f"b{at:03d}-{idx}"
            commands = dict(prefix)
            if a != NOOP:
                commands[at] = ("apply", a)
            trajectory, log = run.simulation(
                binary,
                c,
                e,
                "replay",
                leaf,
                recorded_commands=commands,
                checkpoint=cp,
                source_process=proc,
                prefix_frames=frames,
                prefix_decisions=decisions,
                finish_epoch=at + horizon,
                protocol_id=seal,
            )
            require(trajectory[:at] == frames, "branch diverged")
            ack = log[at - 1]["execution"]
            window = trajectory[at : at + 4]
            future = trajectory[at : at + 8]
            late = trajectory[at + 4 :]
            unavailable = a != NOOP and (
                ack["status"] == "rejected"
                or not window[-1]["cells"][a.target]["online"]
            )
            if a.kind == "handover":
                src = f["users"][a.subject]["cell"]
                unavailable |= (
                    not window[-1]["cells"][src]["online"]
                    or window[-1]["users"][a.subject]["cell"] != a.target
                )
            items.append(
                dict(
                    group=e["seed_group"],
                    split=stage,
                    epoch=at,
                    pair=e["episode_id"] + "-" + str(at),
                    prefix=digest,
                    x=x,
                    z=encode(a, f, e),
                    prob=prob,
                    restore_risk=restore_risk(a, f, c),
                    kind=label(a),
                    action=asdict(a),
                    ack=ack,
                    forecast=[
                        int(any((b["critical"] or 0) < 0.8 for b in future)),
                        mean(b["demand_kbps"] for b in future),
                        *target,
                    ],
                    outcome=[
                        mean(b["critical"] or 0 for b in window),
                        mean(b["unaffected"] or 0 for b in window),
                        int(unavailable),
                        mean(b["critical"] or 0 for b in late),
                    ],
                    follow_up=horizon,
                    support=certificate["status"],
                    attempts=sum(v == "apply" for v, a in prefix.values()),
                    since_change=at - max(prefix, default=0),
                )
            )

    arm = (
        "point"
        if stage in ("refresh", "calibrate")
        else "V5"
        if stage == "diagnostic"
        else "B0"
    )
    run.simulation(
        binary,
        c,
        e,
        arm,
        folder / "anchor",
        checkpoint=cp,
        at_epoch=branch,
        protocol_id=seal,
        model=twin,
    )
    require(len({r["pair"] for r in items}) == len(times), "incomplete menus")
    save(folder / "labels.json", items)


def pilot(c, e, j):
    case = j["case"]
    if j["profile"]:
        return "B2M", {}
    if case in ("clean", "adaptive"):
        return ("B0" if case == "clean" else "B2M"), {}
    require(c.get("force_verification_failure"), "pilot forcing flag")
    if case in ("power", "offline"):
        return "feasibility", {8: Action("power", 0, value=3)}
    return "probe", {}


class Probe(policies.Standard):
    def __init__(self, c, e, case):
        super().__init__("feasibility", c, e)
        self.case = case

    def tick(self, f):
        if (
            not self.actions
            and f["epoch"] >= self.c["reasoning_start"]
            and f["epoch"] <= self.c["epochs"] - 6
        ):
            a = next(
                (a for a in menu(f, self.c, self.episode) if label(a) == self.case),
                None,
            )
            if a:
                t = f["epoch"]
                self.observations.update(f)
                self.pending = dict(
                    action=a,
                    epoch=t,
                    status=None,
                    prior=None,
                    critical=f["critical"],
                    unaffected=f["unaffected"],
                    reactive=True,
                    deadline=t + self.c["verify_epochs"],
                )
                return "apply", a, dict(epoch=t, reason="probe", action=asdict(a))
        return super().tick(f)


def execute(j, folder, binary, seal, artifact, weights):
    c, e = scenario(j)
    stage = j["stage"]
    require(
        fingerprint(c) == j["config_sha256"] and fingerprint(e) == j["input_sha256"],
        "exogenous mismatch",
    )
    legacy = Models(LEGACY, c)
    twin = load(*artifact) if artifact else None
    if twin:
        twin.identity = artifact[1]

    def factory(arm, config, episode, model, script, planner):
        if arm == "probe":
            return Probe(config, episode, j["case"])
        if arm == "feasibility":
            return policies.factory(arm, config, episode, legacy, script)
        return policy(arm, config, episode, legacy, twin, weights)

    run.Controller = factory
    ispilot = stage in PILOTS
    if ispilot:
        arm, script = pilot(c, e, j)
    interrupted = None
    if stage == "pilot3-16" and j["index"] == 0:
        # Deliberate process interruption at a decision boundary in an isolated pilot only.
        # Its partial attempt is retained and excluded from the completed trajectory.
        class PilotInterruption(Exception):
            pass

        def interrupt(process, frames, decisions):
            if len(frames) == 10:
                raise PilotInterruption

        leaf = folder / "interrupted"
        with run.Checkpoint(binary, c, e, folder / "restart-fixture") as first:
            try:
                run.simulation(
                    binary,
                    c,
                    e,
                    arm,
                    leaf,
                    checkpoint=first,
                    model=legacy,
                    script=script,
                    protocol_id=seal,
                    at_epoch=interrupt,
                )
            except PilotInterruption:
                interrupted = run.read_rows(leaf / "telemetry.jsonl")
                require(len(interrupted) == 10, "incomplete restart fixture")
            else:
                raise RuntimeError("restart fixture was not interrupted")
    summary = {}
    with run.Checkpoint(binary, c, e, folder) as cp:
        if stage in DEV + ["diagnostic"]:
            bundle(binary, c, e, j, folder, cp, seal, twin)
        elif ispilot:
            f, d = run.simulation(
                binary,
                c,
                e,
                arm,
                folder / "pilot",
                checkpoint=cp,
                model=legacy,
                script=script,
                protocol_id=seal,
            )
            if interrupted is not None:
                require(
                    f[: len(interrupted)] == interrupted,
                    "restart diverged at pilot prefix",
                )
            if j["profile"] == "mixed":
                stats = endpoints(f, d, c, e, folder / "pilot")
                require(
                    stats["uplink_admitted"] > 0, "mixed pilot needs uplink admission"
                )
            summary = dict(
                restart_checked=interrupted is not None,
                observed=observed_changes(f, d, c["verify_epochs"]),
                digest=fingerprint([f, [(cmd(r), r["execution"]) for r in d]]),
                applied=[
                    label(Action(**r["action"]))
                    for r in d
                    if r["execution"]["verb"] == "apply"
                    and r["execution"]["status"] in ("confirmed", "scheduled")
                ],
                confirmed=any(r["reason"] == "rollback_confirmed" for r in d),
                offline=any(r["reason"] == "rollback_target_offline" for r in d),
                power_seen=any(x["cells"][0]["power_dbm"] == 27 for x in f),
                clean_service=mean(x["critical"] or 0 for x in f[c["warmup_epochs"] :]),
            )
        else:
            trajectories = []
            for arm in j["arms"]:
                leaf = folder / arm
                f, d = run.simulation(
                    binary,
                    c,
                    e,
                    arm,
                    leaf,
                    checkpoint=cp,
                    model=twin or legacy,
                    protocol_id=seal,
                )
                summary[arm] = endpoints(f, d, c, e, leaf)
                require(
                    sum(x["execution"]["verb"] == "apply" for x in d)
                    <= c["max_actions"],
                    "attempt limit",
                )
                for k, x in enumerate(d):
                    require(
                        x["epoch"] == k + 1
                        and x["execution"]["status"]
                        in ("noop", "scheduled", "confirmed", "rejected"),
                        "ack",
                    )
                    require(
                        x["execution"]["verb"] != "apply"
                        or x.get("measurement_epoch") is not None,
                        "missing measurement",
                    )
                for other in trajectories:
                    paired(other, (f, d))
                trajectories.append((f, d))
    return summary
