"""Integer packet admission relaxation. No decisions depend on fault identity."""

import math
from collections import deque
from itertools import product
from statistics import mean

from design import require
from controller import (
    NOOP,
    Action,
    action_features,
    candidates,
    distance,
    power_required,
    ranking,
)


def cut(demand, capacity, edges):
    # Edmonds-Karp with list adjacency and integral residual capacities.
    n, m = len(demand), len(capacity)
    source = n + m
    sink = source + 1
    g = [{} for _ in range(sink + 1)]

    def link(a, b, c):
        g[a][b] = c
        g[b][a] = 0

    total = sum(demand)
    for u, d in enumerate(demand):
        link(source, u, d)
        for b in edges[u]:
            link(u, n + b, total + 1)
    for b, v in enumerate(capacity):
        link(n + b, sink, v)
    flow = 0
    while True:
        pred = {source: None}
        queue = deque([source])
        while queue and sink not in pred:
            a = queue.popleft()
            for b, left in g[a].items():
                if left > 0 and b not in pred:
                    pred[b] = a
                    queue.append(b)
        if sink not in pred:
            break
        v = sink
        z = total
        while v != source:
            z = min(z, g[pred[v]][v])
            v = pred[v]
        v = sink
        while v != source:
            a = pred[v]
            g[a][v] -= z
            g[v][a] += z
            v = a
        flow += z
    return dict(
        flow=flow,
        demand=total,
        shortfall=total - flow,
        users=[u for u in range(n) if u in pred],
        sites=[b for b in range(m) if n + b in pred],
    )


def exact(demand, capacity, edges):
    require(len(demand) <= 8, "toy enumeration only")
    return any(
        all(
            sum(d for d, t in zip(demand, a) if t == i) <= b
            for i, b in enumerate(capacity)
        )
        for a in product(*edges)
    )


def assess(f, c, e):
    cells = f["cells"]
    users = f["users"]
    ticks = c["epoch_ms"] // c["tick_ms"]
    cap = []
    edges = []
    d = []
    for s in cells:
        t = ticks
        if s["battery_j"] >= 0:
            consumption = power_required(c, s["power_dbm"]) - c["energy_reserve_j"]
            t = max(
                0,
                min(
                    ticks,
                    int(ticks * (s["battery_j"] - c["energy_reserve_j"]) / consumption),
                ),
            )
        cap.append(
            int(s["online"])
            * t
            * math.floor(c["backhaul_packets_per_tick"] * s["backhaul"])
        )
    for u in users:
        floor = c["critical_floor_kbps"] if u["critical"] else c["ordinary_floor_kbps"]
        d.append(
            math.ceil(floor * c["epoch_ms"] / (8 * c["packet_bytes"]))
            if u["offered"]
            else 0
        )
        edges.append(
            [
                b
                for b, x in enumerate(cap)
                if x
                and (
                    b == u["cell"] or distance(u, b, e) <= c["max_handover_distance_m"]
                )
            ]
        )
    r = cut(d, cap, edges)
    status = (
        "empty"
        if not sum(d)
        else "infeasible"
        if not r["flow"]
        else "partial"
        if r["shortfall"]
        else "uncertain"
        if any(not u["connected"] for u in users)
        else "relaxed"
    )
    r.update(status=status, budgets=cap, rho=sum(cap) / sum(d) if sum(d) else None)
    return r


def mechanism(f, prev, c):
    sites = f["cells"]
    cap = c["backhaul_packets_per_tick"] * c["epoch_ms"] / c["tick_ms"]
    result = [
        any(not s["online"] for s in sites)
        or any(u["sinr_db"] is not None and u["sinr_db"] < 0 for u in f["users"]),
        any(s["backhaul"] < 1 for s in sites),
        any(
            s["online"]
            and s["offered"] > 1.2 * cap * s["backhaul"]
            and s["admitted"] >= 0.9 * cap * max(0.1, s["backhaul"])
            for s in sites
        ),
        f["demand_kbps"]
        > 1.35 * c["critical_kbps"] * sum(u["critical"] for u in f["users"]),
        any(s["battery_j"] >= 0 for s in sites),
    ]
    slope = (
        0
        if not prev
        else max(
            [0]
            + [
                p["battery_j"] - s["battery_j"]
                for p, s in zip(prev["cells"], sites)
                if min(p["battery_j"], s["battery_j"]) >= 0
            ]
        )
    )
    return list(map(int, result)) + [slope, int(not any(result))]


def label(a):
    return (
        {2: "rotation", 3: "debt"}.get(a.value, "priority")
        if a.kind == "priority"
        else a.kind
    )


def menu(f, c, e):
    actions = sorted(candidates(f, c, e), key=lambda a: ranking(a, f, c, e))
    for a in list(actions):
        if a.kind == "priority":
            actions.extend([Action("priority", a.target, value=i) for i in (2, 3)])
    return actions


def state(obs, epoch, c, e, skip=False):
    f = obs.latest()
    r = (
        assess(f, c, e)
        if not skip
        else dict(status="ablated", shortfall=0, demand=0, rho=None)
    )
    recent = [obs.received.get(k) for k in range(f["epoch"] - 5, f["epoch"] + 1)]
    starved = [
        u["id"]
        for u in f["users"]
        if not u["critical"]
        and all(
            x
            and x["users"][u["id"]]["connected"]
            and x["users"][u["id"]]["offered"]
            and not x["users"][u["id"]]["service"]
            for x in recent
        )
    ]
    window = [x["unaffected"] for x in recent[-4:] if x and x["unaffected"] is not None]
    r.update(
        starved=starved,
        floor_slack=max(0, 0.1 - mean(window)) if len(window) == 4 else None,
    )
    rules = mechanism(f, recent[-2], c)
    x = (
        obs.features(epoch)
        + rules
        + [
            epoch - f["epoch"],
            len(starved) / len(f["users"]),
            r["shortfall"] / max(1, r["demand"]),
            min(5, r["rho"] or 0),
        ]
    )
    return x, r


def encode(a, f, e):
    return action_features(a, f, e) + [
        float(label(a) == k) for k in ("rotation", "debt")
    ]


def restore_risk(a, f, c):
    if a == NOOP:
        return 0.0
    sites = [a.target]
    if a.kind == "handover":
        sites.append(f["users"][a.subject]["cell"])

    def risk(s):
        if not s["online"]:
            return 1.0
        if s["battery_j"] < 0:
            return 0.0
        need = power_required(c, s["power_dbm"] + (a.value if a.kind == "power" else 0))
        return max(0.0, 1 - s["battery_j"] / (need * (1 + c["verify_epochs"])))

    return max(risk(f["cells"][i]) for i in sites)


def projection(a, f, c, e):
    """Four-step fluid queue MPC with one immediate move and hold."""
    duration = c["horizon"]
    cells = f["cells"]
    users = f["users"]
    backlog = [0.0] * len(cells)
    total = 0.0
    groups = [[] for _ in cells]
    for u in users:
        b = a.target if u["id"] == a.subject else u["cell"]
        if b >= 0 and u["connected"]:
            groups[b].append(u)
    for h in range(duration):
        critical = ordinary = 0.0
        for b, s in enumerate(cells):
            group = groups[b]
            if not group or not s["online"]:
                continue
            slots = (
                c["epoch_ms"]
                // c["tick_ms"]
                * math.floor(s["backhaul"] * c["backhaul_packets_per_tick"])
            )
            power = s["power_dbm"] + (
                a.value if a.kind == "power" and a.target == b else 0
            )
            if (
                s["battery_j"] >= 0
                and (h + 1) * power_required(c, power) > s["battery_j"]
            ):
                slots = 0
            mode = a.value if a.target == b and a.kind == "priority" else s["priority"]
            demand = sum(u["offered"] for u in group)
            available = max(0, slots - backlog[b])
            backlog[b] = (
                min(slots, max(0, backlog[b] + demand - slots))
                if c["profile"] == "mixed"
                else 0
            )
            crit = sum(u["critical"] for u in group)
            fraction = {1: 1, 2: 0.67, 3: 0.90}.get(mode, crit / len(group))
            reserved = min(available * fraction, 19 * crit)
            common = max(0, available - reserved)
            for u in group:
                if h == 0 and a.subject == u["id"]:
                    continue
                q = (
                    (u["sinr_db"] if u["sinr_db"] is not None else -5)
                    + power
                    - s["power_dbm"]
                )
                p = 1 / (1 + math.exp(-max(-30, min(30, (q + 4) / 5))))
                if u["critical"]:
                    critical += p * min(1, reserved / (19 * max(1, crit)))
                else:
                    ordinary += p * min(1, common / (13 * max(1, len(group) - crit)))
        total += critical + 0.15 * ordinary
    return (
        total / (duration * len(users))
        - 0.03 * restore_risk(a, f, c)
        - 0.001 * (a != NOOP)
    )
