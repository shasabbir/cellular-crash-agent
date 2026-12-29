"""Offline CPU planning and Linux host inventory. No simulation or training entry point."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

import estimate

ROOT = Path(__file__).resolve().parents[1]
PROFILE = json.loads((ROOT / "extension/cpu-profile.json").read_bytes())


def budget(workers, n, exponent=None, slowdown=1.0):
    """Retain every fixture even when the host cannot run a full pilot wave."""
    if workers < 1 or n < 1 or not math.isfinite(slowdown) or slowdown <= 0:
        raise ValueError("Expected positive worker count, sample size and slowdown")
    base = estimate.estimate(n, workers, exponent, slowdown)
    extra = 0.0
    pilots = []
    for row in base["stages"]:
        if not row["stage"].startswith("pilot"):
            continue
        cap = min(row["worker_cap"], workers)
        waves = math.ceil(row["jobs"] / cap)
        extra += (waves - row["waves"]) * row["hours"] / row["waves"]
        pilots.append(dict(stage=row["stage"], jobs=row["jobs"], cap=cap, waves=waves))
    extra *= 1 + base["overhead"]
    sim = base["pooled_hours"] + extra
    return dict(workers=workers, n=n, jobs=base["total_jobs"], pilots=pilots,
                worker_hours=round(base["worker_hours"], 2),
                pre_freeze_hours=round(base["pre_freeze_hours"] + extra, 2),
                simulation_hours=round(sim, 2), simulation_days=round(sim / 24, 2),
                days_with_training_allowance=round((sim + PROFILE["training_allowance_hours"]) / 24, 2))


def limits():
    # Linux affinity includes cpuset restrictions. Also respect container quota
    # and memory ceilings where exposed by cgroup v2 or legacy WSL mounts.
    cpus = len(os.sched_getaffinity(0))
    mem = {k: int(v.split()[0]) * 1024 for k, v in
           (line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())}
    total, free = mem["MemTotal"], mem["MemAvailable"]
    cg = Path("/sys/fs/cgroup")
    if (cg / "cpu.max").exists():
        quota, period = (cg / "cpu.max").read_text().split()
    elif (cg / "cpu/cpu.cfs_quota_us").exists():
        quota = (cg / "cpu/cpu.cfs_quota_us").read_text().strip()
        period = (cg / "cpu/cpu.cfs_period_us").read_text().strip()
    else:
        quota, period = "max", 1
    if quota != "max" and int(quota) > 0:
        cpus = min(cpus, max(1, int(quota) // int(period)))
    for cap, used in [("memory.max", "memory.current"),
                      ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes")]:
        if (cg / cap).exists() and (cg / used).exists():
            limit = (cg / cap).read_text().strip()
            if limit.isdigit():
                total = min(total, int(limit))
                free = min(free, max(0, int(limit) - int((cg / used).read_text())))
    return cpus, total, free


def inventory(step):
    if sys.platform != "linux":
        raise SystemExit("Use Ubuntu or WSL2 for host inventory.")
    cpus, total, available = limits()
    def gib(value):
        return round(value / 2**30, 2)
    model = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                  if s.startswith("model name")), "unknown")
    now = datetime.now(timezone.utc)
    info = dict(utc=now.isoformat(), step=step, profile=PROFILE["profile"],
                git=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                cpu=model, kernel=platform.release(), python=platform.python_version(),
                cpu_slots=cpus, memory_gib=gib(total), available_gib=gib(available),
                disk_free_gib=gib(shutil.disk_usage(ROOT).free),
                candidate_caps=[w for w in PROFILE["planning_workers"] if w <= cpus],
                production_cap=None, simulation_authorized=False)
    dest = ROOT / ".work/cpu-handoff"
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest, delete=False, mode="w") as temp:
        json.dump(info, temp, indent=2)
        temp.flush()
        os.fsync(temp.fileno())
    target = dest / (now.strftime("%Y%m%dT%H%M%S%fZ") + "-" + step + ".json")
    os.replace(temp.name, target)
    fd = os.open(dest, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    print(target.relative_to(ROOT))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=range(1, 33), metavar="1..32")
    parser.add_argument("--n", type=int, default=PROFILE["planning_n"])
    parser.add_argument("--slowdown", type=float, default=1.0)
    parser.add_argument("--exponent", type=float)
    parser.add_argument("--inventory", choices=["quick", "full", "build", "checks"])
    options = parser.parse_args()
    if options.inventory:
        inventory(options.inventory)
    else:
        caps = [options.workers] if options.workers else PROFILE["planning_workers"]
        print(json.dumps([budget(w, options.n, options.exponent, options.slowdown)
                          for w in caps], indent=2))
