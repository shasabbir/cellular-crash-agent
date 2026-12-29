"""Offline workload scenarios, plus optional stage-level measurements from the target."""

from pathlib import Path
import argparse, math, heapq, sys, json
from design import ROOT, PILOTS, read, matrix

sys.path.append(str(ROOT / "extension"))
import estimate


def project(w, n, branches, root=None):
    old = estimate.estimate(n, w)
    sec = old["per_arm_s"]
    paid = {}
    if root:
        for p in sorted((root / "stages").glob("*.json")):
            r = read(p)
            paid[r["stage"]] = r["wall_quantiles"][1]
        for k, stage in [(19, "pilot19"), (7, "pilot7-24"), (3, "pilot3-24")]:
            if stage in paid:
                sec[k] = paid[stage]
    # Four menus, anchor plus one continuation per sampled type including no-op.
    # 8 or 12 post-action epochs. This estimates radio time, excluding training.
    multiplier = 1 + 4 * branches * 9 / 80
    counts = {}
    for j in matrix(n):
        counts.setdefault(j["stage"], []).append(j)
    stages = PILOTS + [
        "fit",
        "select",
        "refresh",
        "transfer",
        "calibrate",
        "tune",
        "validation",
    ]
    pre = 0
    tasks = []
    for stage, js in counts.items():
        if stage in paid:
            continue
        first = js[0]
        seconds = sec[first["sites"]]
        if stage in PILOTS:
            cap = min(w, int(stage.split("-")[1]) if "-" in stage else len(js))
            cost = seconds * (0.25 if stage == "short19" else 1)
        else:
            cap = w
            cost = (
                seconds
                * (multiplier if first["arms"] == ["bundle"] else len(first["arms"]))
                * (3 if stage == "long" else 1)
            )
        if stage in stages:
            pre += math.ceil(len(js) / cap) * cost
        else:
            tasks.extend([cost] * len(js))
    slots = [0.0] * w
    for t in sorted(tasks, reverse=True):
        heapq.heapreplace(slots, slots[0] + t)
    return dict(
        workers=w,
        branches=branches,
        work_factor=multiplier,
        completed=list(paid),
        remaining_sim_days=round((pre + max(slots)) * 1.15 / 86400, 2),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path)
    ap.add_argument("--workers", type=int, default=24)
    a = ap.parse_args()
    if a.workers < 1:
        ap.error("positive worker count required")
    n = read(a.root / "design.json")["inputs"]["n"] if a.root else 140
    print(json.dumps([project(a.workers, n, b, a.root) for b in [3, 5, 6]], indent=2))
