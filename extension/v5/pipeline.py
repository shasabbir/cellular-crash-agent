"""Explicit CPU study entry point. All simulator paths require the run subcommand."""

import os

for name in [
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
]:
    os.environ[name] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import argparse
import fcntl
import platform
import resource
import shutil
import subprocess
import sys
import threading
import time
import traceback
import uuid
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import numpy as np
from design import (
    BASE,
    DEV,
    LEGACY,
    PILOTS,
    ROOT,
    TEST,
    V5,
    fingerprint,
    matrix,
    read,
    registry,
    require,
    save,
    sha,
)
from inference import coverage, inference, power, tail
from evidence import audit_job, label_audit, check_schedule
from learning import diagnostics, fit, load, persist

ORDER = PILOTS + DEV + ["tune", "validation"]
BPATH = ROOT / ".work/v5-build/.work/simulator-path"


def now():
    return datetime.now(timezone.utc).isoformat()


def code():
    return {
        p.name: sha(p)
        for p in sorted(V5.iterdir())
        if p.suffix in (".py", ".sh", ".patch", ".txt")
    }


def binary():
    b = Path(BPATH.read_text().strip()).resolve()
    build = b.with_suffix(".build.txt")
    adapter = BPATH.parent.parent / "study/disaster-study.cc"
    require(b.is_file() and build.is_file() and adapter.exists(), "build first")
    text = build.read_text()
    require(
        sha(b) in text
        and sha(adapter) in text
        and "cell.priority == 3" in adapter.read_text(),
        "wrong adapter",
    )
    return b


def environment():
    import scipy
    import sklearn

    b = binary()
    libs = {p.name: sha(p) for p in (b.parents[1] / "lib").glob("libns3*.so")}
    require(libs, "shared libraries missing")
    return dict(
        code=code(),
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        sklearn=sklearn.__version__,
        binary=sha(b),
        build=sha(b.with_suffix(".build.txt")),
        libraries=libs,
        legacy=sha(LEGACY),
        config=sha(BASE),
        sources={
            p.relative_to(ROOT).as_posix(): sha(p)
            for p in sorted((ROOT / "study").rglob("*.py"))
        },
    )


def design_id(root):
    meta = read(root / "design.json")
    require(meta["seal"] == fingerprint(meta["inputs"]), "design identity")
    require(
        meta["inputs"]["jobs"] == sha(root / "jobs.json")
        and meta["inputs"]["env"] == environment(),
        "input changed",
    )
    return meta["seal"]


def prepare(root, n, revision):
    require(not (root / "design.json").exists(), "existing study, use status")
    subprocess.run([sys.executable, "extension/check.py"], check=True)
    jobs = registry(matrix(n, revision))
    # Scan every historical physical input, including engineering and excluded attempts.
    seen = set()
    physical = set()
    for p in (ROOT / "runs").glob("*/**/exogenous.json"):
        if p.relative_to(ROOT / "runs").parts[0] == "v5":
            continue
        ep = read(p)
        if "seed_group" in ep:
            seen.add(ep["seed_group"])
        if "users" in ep and "cells" in ep:
            physical.add(fingerprint([ep["cells"], ep["users"]]))
    require(
        len(seen) >= 350 and len(physical) >= 350, "restore all historical runs first"
    )
    require(
        not any(j["group"] in seen or j["physical"] in physical for j in jobs),
        "historical overlap",
    )
    save(root / "jobs.json", jobs)
    inputs = dict(
        jobs=sha(root / "jobs.json"),
        env=environment(),
        n=n,
        revision=revision,
        historical_groups=len(seen),
        historical_geometries=len(physical),
        counts=dict(Counter(j["stage"] for j in jobs)),
    )
    save(root / "design.json", dict(utc=now(), inputs=inputs, seal=fingerprint(inputs)))
    print(inputs["counts"], "Prepared without simulator execution.")


def folder(root, j):
    return root / "jobs" / j["stage"] / j["id"]


def receipt(root, j, seal):
    p = folder(root, j)
    done = p / "complete.json"
    if not done.exists():
        return None
    r = read(done)
    require(
        r["job"] == fingerprint(j) and r["seal"] == seal and r["exit_code"] == 0, done
    )
    for name, h in r["files"].items():
        require(sha(p / name) == h, p / name)
    require(
        r["digest"] == fingerprint({k: v for k, v in r.items() if k != "digest"}),
        "receipt checksum",
    )
    return r


def monitor(stop, path, peak):
    me = os.getpid()
    while not stop.is_set():
        todo = [me]
        rss = 0
        while todo:
            pid = todo.pop()
            try:
                rss += int(
                    Path(f"/proc/{pid}/statm").read_text().split()[1]
                ) * os.sysconf("SC_PAGE_SIZE")
                todo.extend(
                    map(
                        int,
                        Path(f"/proc/{pid}/task/{pid}/children").read_text().split(),
                    )
                )
            except (OSError, IndexError, ValueError):
                pass
        peak[0] = max(peak[0], rss)
        save(path, dict(utc=now(), pid=me, rss=rss, peak_tree_rss=peak[0]))
        stop.wait(5)


def worker(root, j, seal, artifact, weights):
    from episode import execute

    p = folder(root, j)
    if p.exists():
        require(not (p / "complete.json").exists(), "completed job changed")
        target = root / "attempts" / j["id"] / uuid.uuid4().hex
        target.parent.mkdir(parents=True, exist_ok=True)
        p.rename(target)
    p.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    stop = threading.Event()
    peak = [0]
    before = os.times()
    info = dict(
        job=fingerprint(j),
        seal=seal,
        started=now(),
        seed=j["seed"],
        group=j["group"],
        artifact=artifact[1] if artifact else None,
        weights=weights,
        device="cpu",
        vram_bytes=None,
    )
    save(p / "started.json", dict(info, config=j))
    heartbeat = threading.Thread(
        target=monitor, args=(stop, p / "heartbeat.json", peak), daemon=True
    )
    heartbeat.start()
    try:
        result = execute(j, p, binary(), seal, artifact, weights)
        save(p / "summary.json", result)
    except BaseException:
        save(
            p / "failed.json",
            dict(
                info,
                exit_code=1,
                wall_s=time.monotonic() - start,
                peak=peak[0],
                error=traceback.format_exc(),
            ),
        )
        raise
    finally:
        stop.set()
        heartbeat.join()
    after = os.times()
    manifests = [
        read(m) for m in p.glob("*/manifest.json") if m.parent.name != "interrupted"
    ]
    require(
        manifests
        and all(m["status"] == "complete" and m["exit_code"] == 0 for m in manifests),
        "exit state",
    )
    files = {str(f.relative_to(p)): sha(f) for f in sorted(p.rglob("*")) if f.is_file()}
    info.update(
        exit_code=0,
        ended=now(),
        wall_s=time.monotonic() - start,
        files=files,
        cpu_s=sum(after[:4]) - sum(before[:4]),
        tree_peak_sample_bytes=peak[0],
        controller_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        simulator_peak_kib=max(m["simulator_peak_ram_kib"] or 0 for m in manifests),
        trace_bytes=sum(m["trace_total_bytes"] for m in manifests),
    )
    info["digest"] = fingerprint(info)
    save(p / "complete.json", info)
    return j["id"], info["digest"]


def training(root, jobs, stage):
    def gather(names):
        return [
            r
            for j in jobs
            if j["stage"] in names
            for r in read(folder(root, j) / "labels.json")
        ]

    out = root / "training"
    out.mkdir(exist_ok=True)
    if stage == "select":
        warm = out / "warm"
        warm.mkdir(exist_ok=True)
        model = fit(gather(["fit"]), gather(["select"]), warm, actors=False)
        persist(warm / "initial.pkl", model)
    if stage == "transfer":
        model = fit(gather(["fit", "refresh", "transfer"]), gather(["select"]), out)
        persist(out / "raw.pkl", model)
    if stage == "calibrate":
        model = load(
            out / "raw.pkl",
            read(root / "stages/transfer.json")["outputs"]["training/raw.pkl"],
        )
        calibration = model.calibrate(gather(["select"]), gather(["calibrate"]))
        persist(out / "model.pkl", model)
        save(out / "calibration.json", calibration)
    if stage == "tune":
        from policy import TUNING

        scores = []
        selected = {}
        for i, (arm, w) in enumerate(TUNING):
            values = [
                read(folder(root, j) / "summary.json")[f"tune-{i}"]
                for j in jobs
                if j["stage"] == "tune" and j["family"] != "clean"
            ]
            avg = mean(m["protected_time_mean"] for m in values)
            d = np.array([m["critical_deficit_seconds"] for m in values])
            scores.append((arm, w, avg, float(tail(d)), float(d.mean())))
        for arm in sorted({x[0] for x in scores}):
            selected[arm] = min(
                (x for x in scores if x[0] == arm),
                key=lambda x: (x[2] < 0.1, x[3], x[4], abs(x[1] - 1)),
            )[1]
        save(out / "tuning.json", dict(scores=scores, weights=selected))
    if stage == "validation":
        rows = [
            (j, read(folder(root, j) / "summary.json"))
            for j in jobs
            if j["stage"] == stage
        ]
        n = sum(j["family"] == "clean" and j["stage"] == "nominal" for j in jobs)
        save(out / "power.json", power(rows, n))
        save(out / "coverage.json", coverage(rows))
        save(out / "validation.json", inference(rows, 30))
    if stage == "diagnostic":
        model = load(
            out / "model.pkl",
            read(root / "stages/calibrate.json")["outputs"]["training/model.pkl"],
        )
        save(
            root / "diagnostics.json",
            diagnostics(
                model,
                gather(["diagnostic"]),
                read(out / "tuning.json")["weights"]["V5"],
            ),
        )


def pilot_audit(root, stage, group):
    pairs = defaultdict(list)
    observed = set()
    for j in group:
        s = read(folder(root, j) / "summary.json")
        pairs[j["seed"]].append(s["digest"])
        from design import scenario

        check_schedule(folder(root, j) / "pilot", *scenario(j))
        observed.update(s["observed"])
        if stage == "pilot3-16" and j["index"] == 0:
            require(s["restart_checked"], "restart test absent")
        if j["case"] == "power":
            require(s["confirmed"] and s["power_seen"], "failed power/restore")
        if j["case"] == "offline":
            require(s["offline"], "failed offline interlock")
        if j["case"] == "clean":
            require(s["clean_service"] > 0, "no clean service")
    require(
        all(len(x) == 2 and x[0] == x[1] for x in pairs.values()),
        "duplicate divergence",
    )
    if stage != "short19":
        require(
            {"handover", "power", "rotation", "debt"} <= observed,
            ("unexercised actions", observed),
        )
    return dict(pairs=len(pairs), applied=sorted(observed))


OUTPUTS = {
    "select": ["training/warm/initial.pkl", "training/warm/fit.json"],
    "transfer": ["training/raw.pkl", "training/fit.json"]
    + [f"training/actor-{i}.json" for i in range(341, 346)],
    "calibrate": ["training/model.pkl", "training/calibration.json"],
    "tune": ["training/tuning.json"],
    "validation": [
        "training/power.json",
        "training/coverage.json",
        "training/validation.json",
    ],
    "diagnostic": ["diagnostics.json"],
}


def stage_lock(root, stage, seal):
    p = root / "stages" / (stage + ".json")
    r = read(p)
    require(
        r["seal"] == seal
        and r["stage"] == stage
        and r["checksum"]
        == fingerprint({k: v for k, v in r.items() if k != "checksum"}),
        p,
    )
    for k, v in r["outputs"].items():
        require(sha(root / k) == v, k)
    return r


def completed(root, group, seal):
    r = {j["id"]: receipt(root, j, seal) for j in group}
    require(all(r.values()), "unfinished group")
    return {k: v["digest"] for k, v in r.items()}


def validate_chain(root, stages, jobs, seal, deep=False):
    for stage in stages:
        r = stage_lock(root, stage, seal)
        group = [j for j in jobs if j["stage"] == stage]
        require(set(r["receipts"]) == {j["id"] for j in group}, "missing stage records")
        if deep:
            require(completed(root, group, seal) == r["receipts"], stage)


def freeze(root, jobs, seal, review):
    validate_chain(root, ORDER, jobs, seal, True)
    r = read(review)
    for field in [
        "pilot_review",
        "ordinary_margin",
        "mean_margin",
        "power_and_coverage",
        "safety",
        "throughput",
        "split_audit",
    ]:
        require(isinstance(r.get(field), str) and len(r[field].strip()) >= 20, field)
    require(r["seal"] == seal and r["approved"] is True, "review scope")
    require(
        read(root / "training/power.json")["B2M"]["joint_power"] >= 0.8,
        "increase prospective n before freeze",
    )
    require(not (root / "freeze.json").exists(), "already frozen")
    require(
        max(
            max(x["null_rejection"])
            for x in read(root / "training/coverage.json").values()
        )
        <= 0.10,
        "empirical error diagnostic above 10%. Revise inference before freezing.",
    )
    save(
        root / "freeze.json",
        dict(
            utc=now(),
            seal=seal,
            review=r,
            stages={s: sha(root / "stages" / (s + ".json")) for s in ORDER},
            order=TEST,
            thresholds=[0, 0.25, 5],
            draws=10000,
        ),
    )


def frozen(root, jobs, seal):
    f = read(root / "freeze.json")
    require(
        f["seal"] == seal and f["review"]["approved"] is True and f["order"] == TEST,
        "freeze mismatch",
    )
    validate_chain(root, ORDER, jobs, seal)
    require(
        set(f["stages"]) == set(ORDER)
        and f["thresholds"] == [0, 0.25, 5]
        and f["draws"] == 10000,
        "frozen tests",
    )
    for s in ORDER:
        require(sha(root / "stages" / (s + ".json")) == f["stages"][s], s)


def run_batch(root, jobs, seal, batch, workers):
    import multiprocessing as mp
    from concurrent.futures import FIRST_COMPLETED, wait

    cap = workers
    if batch in PILOTS:
        cap = min(
            cap,
            {"short19": 2, "pilot19": 24}.get(batch, 0) or int(batch.split("-")[-1]),
        )
    if batch == "heldout":
        frozen(root, jobs, seal)
        stages = TEST
    else:
        require(not (root / "freeze.json").exists(), "development closed")
        validate_chain(root, ORDER[: ORDER.index(batch)], jobs, seal)
        stages = [batch]
    from cpu import limits

    slots, total, available = limits()
    require(
        1 <= cap <= min(slots, 24), "requested concurrency exceeds visible allocation"
    )
    require(available > 0.20 * total, "memory headroom")
    priority = [
        "scale19",
        "scale7",
        "long",
        "nominal",
        "ablation",
        "stress",
        "diagnostic",
    ]
    group = [j for j in jobs if j["stage"] in stages]
    if batch == "heldout":
        group.sort(key=lambda j: priority.index(j["stage"]))
    artifact = None
    weights = {}
    if batch in ["tune", "validation", "heldout"]:
        artifact = (
            root / "training/model.pkl",
            stage_lock(root, "calibrate", seal)["outputs"]["training/model.pkl"],
        )
    if batch == "refresh":
        artifact = (
            root / "training/warm/initial.pkl",
            stage_lock(root, "select", seal)["outputs"]["training/warm/initial.pkl"],
        )
    if batch == "calibrate":
        artifact = (
            root / "training/raw.pkl",
            stage_lock(root, "transfer", seal)["outputs"]["training/raw.pkl"],
        )
    if batch in ["validation", "heldout"]:
        weights = read(root / "training/tuning.json")["weights"]
    queue = []
    done = {}
    for j in group:
        r = receipt(root, j, seal)
        if r:
            require(
                r["weights"] == weights
                and r["artifact"] == (artifact[1] if artifact else None),
                "policy changed",
            )
            done[j["id"]] = r["digest"]
        else:
            queue.append(j)
    for s in stages:
        if (root / "stages" / (s + ".json")).exists():
            prior = stage_lock(root, s, seal)
            require(
                all(done.get(k) == v for k, v in prior["receipts"].items()),
                "sealed data changed",
            )
    epoch = root / "logs" / f"{batch}-{uuid.uuid4().hex}"
    started = time.monotonic()
    save(
        epoch / "start.json",
        dict(
            utc=now(),
            stage=batch,
            workers=cap,
            seal=seal,
            planned=len(group),
            reused=len(done),
            command=sys.argv,
            freeze=sha(root / "freeze.json") if batch == "heldout" else None,
        ),
    )
    active = {}
    start_count = len(done)
    swap = Path("/proc/vmstat")

    def swaps():
        return sum(
            int(l.split()[1])
            for l in swap.read_text().splitlines()
            if l.startswith("pswp")
        )

    initial = swaps()
    with ProcessPoolExecutor(cap, mp_context=mp.get_context("fork")) as pool:
        while queue or active:
            _, total, free = limits()
            space = shutil.disk_usage(root).free
            require(
                free >= 0.2 * total and space >= 2**30 and swaps() == initial,
                "memory, swap or storage threshold. Review before resuming.",
            )
            while queue and len(active) < cap:
                j = queue.pop(0)
                active[pool.submit(worker, root, j, seal, artifact, weights)] = j["id"]
            finished, _ = wait(active, timeout=30, return_when=FIRST_COMPLETED)
            for task in finished:
                key, digest = task.result()
                require(active.pop(task) == key, "worker identity")
                done[key] = digest
            elapsed = time.monotonic() - started
            progress = dict(
                utc=now(),
                stage=batch,
                active=list(active.values()),
                remaining=len(queue),
                completed=len(done),
                seconds=elapsed,
                available_bytes=free,
                free_disk=space,
                jobs_per_hour=(len(done) - start_count) * 3600 / max(elapsed, 0.001),
            )
            save(epoch / "progress.json", progress)
            # Keep progress generations in addition to per-seed completion receipts.
            for step in range(1, 11):
                snap = epoch / f"progress-{10 * step:03d}.json"
                if len(done) * 10 >= step * len(group) and not snap.exists():
                    save(snap, dict(progress, receipts=done, seal=seal))
            print(progress["utc"], batch, len(done), "/", len(group), flush=True)
    for stage in stages:
        output = root / "stages" / (stage + ".json")
        if output.exists():
            continue
        subset = [j for j in group if j["stage"] == stage]
        receipts = completed(root, subset, seal)
        if stage in DEV + ["diagnostic"]:
            for job in subset:
                label_audit(job, folder(root, job))
        if stage in ("validation", "tune"):
            for job in subset:
                p = folder(root, job)
                audit_job(job, p, seal, read(p / "summary.json"))
        pilot = pilot_audit(root, stage, subset) if stage in PILOTS else None
        if stage in [
            "select",
            "transfer",
            "calibrate",
            "tune",
            "validation",
            "diagnostic",
        ]:
            # The parent validates the input receipts before CPU fitting or evaluation.
            if stage in ("select", "transfer", "calibrate"):
                validate_chain(
                    root,
                    [
                        k
                        for k in ["fit", "select", "refresh", "transfer"]
                        if ORDER.index(k) < ORDER.index(stage)
                    ],
                    jobs,
                    seal,
                    True,
                )
            training(root, jobs, stage)
        times = [read(folder(root, j) / "complete.json") for j in subset]
        record = dict(
            stage=stage,
            utc=now(),
            seal=seal,
            pilot=pilot,
            receipts=receipts,
            wall_quantiles=np.quantile(
                [t["wall_s"] for t in times], [0.5, 0.90, 0.95]
            ).tolist(),
            peak_rss=max(t["tree_peak_sample_bytes"] for t in times),
            trace_bytes=sum(t["trace_bytes"] for t in times),
            outputs={p: sha(root / p) for p in OUTPUTS.get(stage, [])},
        )
        record["checksum"] = fingerprint(record)
        save(output, record)
    save(
        epoch / "finish.json",
        dict(utc=now(), seconds=time.monotonic() - started, completed=len(done)),
    )


def analyze(root, jobs, seal):
    frozen(root, jobs, seal)
    validate_chain(root, ORDER + TEST, jobs, seal, True)
    rows = []
    frames_checked = 0
    extras = defaultdict(lambda: defaultdict(list))
    for j in jobs:
        if j["stage"] not in TEST or j["stage"] == "diagnostic":
            continue
        s = read(folder(root, j) / "summary.json")
        require(set(s) == set(j["arms"]), j["id"])
        frames_checked += audit_job(j, folder(root, j), seal, s)
        if j["stage"] == "nominal":
            rows.append((j, s))
        for arm, values in s.items():
            key = "/".join(
                [
                    j["stage"],
                    j["profile"],
                    j["family"],
                    ("regional" if j["index"] % 2 else "fixed")
                    if j["sites"] > 3
                    else "all",
                    arm,
                ]
            )
            for metric, val in values.items():
                if isinstance(val, (int, float)):
                    extras[key][metric].append(val)
    summary = {
        k: {m: dict(n=len(v), mean=mean(v)) for m, v in data.items()}
        for k, data in extras.items()
    }
    save(
        root / "analysis.json",
        dict(
            freeze=sha(root / "freeze.json"),
            verified_trajectory_frames=frames_checked,
            descriptive=summary,
            ordered=inference(rows, read(root / "design.json")["inputs"]["n"]),
            diagnostics=read(root / "diagnostics.json"),
        ),
    )


def main():
    require(Path.cwd() == ROOT, "run from the repository root")
    sys.path.append(str(V5.parent))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", default="cpu01")
    sub = ap.add_subparsers(dest="verb", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--n", type=int, default=140)
    prep.add_argument("--revision", type=int, default=0)
    launch = sub.add_parser("run")
    launch.add_argument("stage", choices=ORDER + ["heldout"])
    launch.add_argument("--workers", type=int, required=True)
    launch.add_argument("--execute", action="store_true")
    launch.add_argument("--freeze-sha256")
    sub.add_parser("status").add_argument("--verify", action="store_true")
    sub.add_parser("audit")
    sub.add_parser("freeze").add_argument("review", type=Path)
    a = ap.parse_args()
    require(a.id.isascii() and a.id.isalnum(), "campaign name")
    root = ROOT / "runs/v5" / a.id
    if a.verb == "prepare":
        root.mkdir(parents=True, exist_ok=True)
    if a.verb == "status" and not a.verify:
        print(read(root / "design.json")["seal"])
        for stage in ORDER + TEST:
            print(
                stage,
                len(list((root / "jobs" / stage).glob("*/complete.json"))),
                "sealed"
                if (root / "stages" / (stage + ".json")).exists()
                else "unverified",
            )
        return
    with (root / "lease").open("a") as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.verb == "prepare":
            return prepare(root, a.n, a.revision)
        seal = design_id(root)
        jobs = read(root / "jobs.json")
        if a.verb == "status":
            sealed = [
                s for s in ORDER + TEST if (root / "stages" / (s + ".json")).exists()
            ]
            validate_chain(root, sealed, jobs, seal, True)
            if (root / "freeze.json").exists():
                frozen(root, jobs, seal)
            verified = sum(
                j["stage"] in sealed or receipt(root, j, seal) is not None for j in jobs
            )
            print(
                "Verified",
                verified,
                "receipts and",
                len(sealed),
                "stage seals against",
                seal,
            )
            return
        if a.verb == "freeze":
            return freeze(root, jobs, seal, a.review)
        if a.verb == "audit":
            return analyze(root, jobs, seal)
        if not a.execute:
            print("Preview only", a.stage, "workers", a.workers, "seal", seal)
            return
        if a.stage == "heldout":
            require(
                a.freeze_sha256 == sha(root / "freeze.json"),
                "provide verified frozen protocol digest",
            )
        run_batch(root, jobs, seal, a.stage, a.workers)


if __name__ == "__main__":
    main()
