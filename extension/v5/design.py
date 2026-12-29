"""Deterministic inputs, cohorts, and restart-safe files. No simulator imports."""

import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "study"))
from scenario import FAMILIES, fingerprint, generate, validate

V5 = Path(__file__).resolve().parent
BASE = ROOT / "runs/pre-main-readiness/selected-policy-config.json"
LEGACY = ROOT / "runs/late-cascade/model.json"
ARMS = ["V5", "P4", "B1", "B2", "B2M", "MPC", "rank", "PPO", "greedy"]
ABL = [
    "V5",
    "no-cut",
    "neutral",
    "point",
    "pooled",
    "no-restore",
    "no-radio",
    "no-rotation",
]
FOUR = ["V5", "B2M", "MPC", "greedy"]
STRESS = ["delay", "noise", "actuation", "mixed", "regional", "unseen"]
DEV = ["fit", "select", "refresh", "transfer", "calibrate"]
TEST = ["diagnostic", "nominal", "ablation", "stress", "long", "scale7", "scale19"]
PILOTS = ["pilot3-" + str(n) for n in [16, 20, 22, 24]] + [
    "pilot7-20",
    "pilot7-24",
    "short19",
    "pilot19",
]
CASES = [
    "power",
    "handover",
    "rotation",
    "debt",
    "offline",
    "clean",
    "adaptive",
    "mixed",
    "delay",
    "noise",
    "actuation",
    "regional",
]


def read(p):
    return json.loads(Path(p).read_bytes())


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(v, msg):
    if not v:
        raise ValueError(str(msg))


def atomic(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, p)
    if os.name == "posix":
        fd = os.open(p.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def save(p, x):
    atomic(
        p, (json.dumps(x, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    )


def matrix(n=140, revision=0):
    require(140 <= n <= 5000 and 0 <= revision < 100, "allocation")
    jobs = []

    def add(stage, seed, family, i, arms, sites=3, profile="", case=""):
        jobs.append(
            dict(
                stage=stage,
                id=f"{stage}-{family}-{i:04d}" + ("-" + profile if profile else ""),
                seed=seed,
                family=family,
                sites=sites,
                profile=profile,
                arms=arms,
                case=case,
                index=i,
            )
        )

    for j, stage in enumerate(PILOTS):
        sites = 19 if "19" in stage else int(stage[5])
        wave = {"short19": 1, "pilot19": 12}.get(stage) or int(stage.split("-")[1])
        for i in range(2 * wave):
            ix = i % wave
            case = CASES[ix % len(CASES)] if stage != "short19" else "clean"
            family = {
                "offline": "backhaul",
                "clean": "clean",
                "adaptive": "cascade",
            }.get(case, "surge")
            # Matched waves within and across loads. Distinct short fixtures.
            add(
                stage,
                10000000
                + revision * 1000000
                + sites * 100
                + ix
                + (50 if stage == "short19" else 0),
                family,
                i,
                ["pilot"],
                sites,
                profile=case if case in STRESS else "",
                case=case,
            )
    for f, family in enumerate(FAMILIES):
        pool = {}
        for j, (stage, size) in enumerate(
            [
                ("fit", 70),
                ("select", 20),
                ("refresh", 40),
                ("transfer", 6),
                ("calibrate", 30),
                ("tune", 12),
                ("validation", 30),
                ("diagnostic", 30),
                ("nominal", n),
                ("long", 12),
                ("scale7", 12),
                ("scale19", 6),
            ]
        ):
            for i in range(size):
                seed = 10000000 + revision * 1000000 + 10000 + j * 70000 + f * 6000 + i
                sites = (
                    7
                    if stage in ("transfer", "scale7")
                    else 19
                    if stage == "scale19"
                    else 3
                )
                arms = (
                    ["bundle"]
                    if stage in DEV + ["diagnostic"]
                    else [f"tune-{k}" for k in range(12)]
                    if stage == "tune"
                    else ARMS
                    if stage in ("nominal", "validation")
                    else FOUR[:3]
                    if sites == 19
                    else FOUR
                )
                add(stage, seed, family, i, arms, sites)
                if stage == "nominal":
                    pool[seed] = fingerprint(["balanced", seed])
        for i, seed in enumerate(sorted(pool, key=pool.get)[:20]):
            add("ablation", seed, family, i, ABL)
            if i < 12:
                for profile in STRESS:
                    add("stress", seed, family, i, FOUR, profile=profile)
    require(
        len({j["id"] for j in jobs}) == len(jobs) == 3778 + 7 * (n - 140),
        "job allocation",
    )
    return jobs


def scenario(j):
    p = j["profile"]
    sites = j["sites"]
    stage = j["stage"]
    c = read(BASE)
    c.update(
        seed=j["seed"],
        ns_seed=518509,
        family=j["family"],
        cells=sites,
        suite="recovery-v5",
        telemetry_delay_epochs=2 if p == "delay" else 0,
        telemetry_drop_probability=0.1 if p == "delay" else 0,
        action_delay_epochs=2 if p == "actuation" else 0,
        forecast_bias=0.15 if p == "noise" else 0,
        epochs=240 if stage == "long" else 80,
        profile=p,
    )
    if j["case"] in ("power", "offline", "handover", "debt", "rotation"):
        c.update(force_verification_failure=True)
    if stage == "short19":
        c.update(
            epochs=20,
            fault_min_epoch=9,
            fault_max_epoch=10,
            fault_epoch=9,
            recovery_cap_epochs=6,
        )
    # Reuse the pinned generator. Relocate UEs with their sites in ring two.
    validate(dict(c, cells=min(sites, 12)))
    require(sites in (3, 7, 19) and sites * c["users_per_cell"] <= 256, "geometry")
    e = generate(c)
    if sites == 19:
        for i in range(1, 19):
            r = 1 if i <= 6 else 2
            theta = (i - (1 if r == 1 else 7)) * math.pi / (3 * r)
            radius = c["site_spacing_m"] * (
                1 if r == 1 else math.sqrt(3) if i % 2 == 0 else 2
            )
            old = e["cells"][i]
            new = [
                round(radius * math.cos(theta), 4),
                round(radius * math.sin(theta), 4),
                10.0,
            ]
            for u in e["users"]:
                if u["home"] == i:
                    for k, key in enumerate(["x", "y"]):
                        u[key] = round(u[key] + new[k] - old[k], 4)
            e["cells"][i] = new
    t = e["fault_epoch"]
    v = e["victim_cell"]
    w = e["secondary_cell"]
    ev = e["events"]
    if p == "mixed":
        ev.append((0, "mixed", 0, 1))
    if j["family"] != "clean":
        if p == "actuation":
            ev.append((t + 2, "cell_off", w, 0))
        if p == "delay":
            e["delivery"] = [
                x - 2 if x and i % 11 == 0 else x
                for i, x in enumerate(e["delivery"], 1)
            ]
        if p == "unseen":
            # Synthetic holdout with reversed order of post-onset events.
            last = max(y[0] for y in ev)
            ev[:] = [
                (
                    t + last - a if a >= t else a,
                    b,
                    k,
                    x * 1.25 if b == "surge" else x * 0.7 if b == "backup" else x,
                )
                for a, b, k, x in ev
            ]
            ev.extend(
                [
                    (t + 1, "backhaul", w, 0.35),
                    (t + 18, "restore_site", v, 0.5),
                    (t + 26, "restore_site", v, 1),
                ]
            )
        if p == "regional" or (sites > 3 and j["index"] % 2):
            near = sorted(
                (k for k in range(sites) if k != v),
                key=lambda k: math.dist(e["cells"][v], e["cells"][k]),
            )
            for a, k in enumerate(near[: max(1, sites // 3)]):
                ev.extend(
                    [
                        (t + 1, "backup", k, 32 + 4 * a),
                        (t + 4, "cell_off", k, 0),
                        (t + 16 + 2 * a, "restore_site", k, 0.5),
                        (t + 27 + 2 * a, "restore_site", k, 1),
                    ]
                )
        if stage == "long":
            ev.extend(
                [
                    (t + 60, "restore_site", v, 0.5),
                    (t + 90, "restore_site", v, 1),
                    (t + 100, "restore_site", w, 1),
                ]
            )
    if j["case"] == "offline":
        ev.append((9, "cell_off", 0, 0))
    if j["case"] == "handover":
        ev.append((6, "backhaul", v, 0))
    ev.sort()
    e["split"] = stage
    e["episode_id"] = fingerprint(
        {
            k: e[k]
            for k in ["users", "cells", "events", "ns_seed", "ns_run", "fault_epoch"]
        }
        | {"epochs": c["epochs"]}
    )
    return c, e


def registry(jobs):
    groups = {}
    geometry = {}
    manifest = []
    for j in jobs:
        c, e = scenario(j)
        physical = fingerprint([e["cells"], e["users"]])
        require(
            geometry.setdefault(physical, j["seed"]) == j["seed"],
            "overlapping physical scenario",
        )
        cohort = (
            "engineering"
            if j["stage"] in PILOTS
            else "nominal"
            if j["stage"] in ["ablation", "stress"]
            else j["stage"]
        )
        require(groups.setdefault(e["seed_group"], cohort) == cohort, "cohort leakage")
        manifest.append(
            dict(
                j,
                config_sha256=fingerprint(c),
                input_sha256=fingerprint(e),
                physical=physical,
                group=e["seed_group"],
            )
        )
    return manifest
