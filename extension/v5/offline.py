"""E0. Read saved v4 data only. No policy execution or synthetic rollout."""

import collections
import csv
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "study")
from models import Models


def read(p):
    return json.loads(p.read_bytes())


def trace(p):
    return [json.loads(l) for l in p.read_bytes().splitlines()]


def describe(v):
    v = np.sort(v)
    return dict(
        n=len(v),
        mean=float(v.mean()),
        quantiles=np.quantile(v, [0.25, 0.5, 0.75, 0.90, 0.95, 1]).tolist(),
        cvar90=tail(v, 0.10),
        cvar95=tail(v, 0.05),
    )


def tail(v, q):
    k = int(q * len(v))
    rem = q * len(v) - k
    return float((sum(v[len(v) - k :]) + rem * v[-k - 1]) / (k + rem))


def main(root, out):
    out.mkdir(parents=True, exist_ok=True)
    runs = root / "runs/final-campaign"
    ledger = list(csv.DictReader((root / "results/nominal-endpoints.csv").open()))
    assert len(ledger) == 1050
    rows = collections.defaultdict(dict)
    for r in ledger:
        family = r["family"]
        key = (family, int(r["seed"]))
        arm = r["arm"]
        assert arm not in rows[key]
        folder = runs / "nominal" / f"{family}-{r['seed']}" / arm
        m = read(folder / "metrics.json")
        for k in ("critical_deficit_seconds", "protected_time_mean", "apply_requests"):
            assert abs(float(r[k]) - m[k]) < 1e-9
        m["relapse"] = 0
        if family in ("cascade", "backhaul"):
            t = read(folder / "exogenous.json")["fault_epoch"]
            f = trace(folder / "telemetry.jsonl")[t : t + 48]
            a = [(x["critical"] or 0) >= 0.8 for x in f]
            start = next((i for i in range(46) if all(a[i : i + 3])), None)
            m["relapse"] = int(start is not None and not all(a[start + 3 :]))
            d = trace(folder / "decisions.jsonl")
            m["handovers"] = sum(
                x["execution"]["verb"] == "apply" and x["action"]["kind"] == "handover"
                for x in d
            )
        rows[key][arm] = m
    assert len(rows) == 350 and all(set(g) == {"P", "B2", "B2M"} for g in rows.values())
    report = {
        "scope": "Exploratory v4 only. Quantiles 25/50/75/90/95/100. Intervals 95%, 10000 paired stratified seed draws."
    }
    rng = np.random.default_rng(42107)
    ecdf = []
    for family in ["disrupted"] + sorted({k[0] for k in rows}):
        group = [
            rows[k]
            for k in sorted(rows)
            if (k[0] != "clean" if family == "disrupted" else k[0] == family)
        ]
        n = len(group)
        draws = np.hstack(
            [rng.integers(i, i + 50, (10000, 50)) for i in range(0, n, 50)]
        )

        def v(arm, k):
            return np.array([float(x[arm][k]) for x in group])

        block = report[family] = {}

        def interval(x):
            return [
                float(x.mean()),
                *np.quantile(x[draws].mean(axis=1), [0.025, 0.975]).tolist(),
            ]

        for arm in ("P", "B2", "B2M"):
            d = v(arm, "critical_deficit_seconds")
            loss = 1 - v(arm, "protected_time_mean")
            for i, (x, y) in enumerate(zip(sorted(d), sorted(loss)), 1):
                ecdf.append([family, arm, i / n, x, y])
            data = block[arm] = dict(deficit=describe(d), ordinary_loss=describe(loss))
            for k in (
                "simulated_radio_site_energy_j",
                "apply_requests",
                "verification_breaches",
                "rollback_failures",
                "late_worst_gap",
                "late_starved_users",
                "late_zero_epochs",
                "rollback_confirmations",
                "rollback_offline",
                "rollback_pending_at_stop",
                "recovery_seconds",
                "recovered",
                "relapse",
                "handovers",
            ):
                if (
                    group[0][arm].get(k) is None
                    or k == "relapse"
                    and family != "cascade"
                    or k == "handovers"
                    and family != "backhaul"
                ):
                    continue
                z = v(arm, k)
                data[k] = dict(
                    total=float(z.sum()), mean_ci=interval(z), any_ci=interval(z > 0)
                )
            for num, den in [
                ("verification_breaches", "applied_or_scheduled"),
                ("rollback_rejected", "rollback_requests"),
            ]:
                x, y = v(arm, num), v(arm, den)
                data[num + "_per_" + den] = [
                    int(x.sum()),
                    int(y.sum()),
                    float(x.sum() / y.sum()) if y.sum() else None,
                ]
            if arm != "P":
                x = v("P", "critical_deficit_seconds") - d
                y = 1 - v("P", "protected_time_mean") - loss
                data["P_minus_arm"] = dict(
                    deficit=interval(x),
                    loss=interval(y),
                    win_tie_loss=[
                        int(t.sum()) for t in (x < -1e-9, abs(x) <= 1e-9, x > 1e-9)
                    ],
                    both_better=interval((x < -1e-9) & (y < -1e-9)),
                    both_worse=interval((x > 1e-9) & (y > 1e-9)),
                )
    with (out / "ecdf.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["scope", "arm", "cdf", "deficit_quantile", "ordinary_loss_quantile"]
        )
        w.writerows(ecdf)
    model = Models(
        root / "runs/late-cascade/model.json",
        read(root / "runs/pre-main-readiness/selected-policy-config.json"),
    )
    a, b = model.calibration_bounds()
    events = []
    for file in sorted((runs / "diagnostics").glob("*/labels.jsonl")):
        ep = read(file.parent / "anchor/exogenous.json")
        for name, it in itertools.groupby(trace(file), lambda r: r["pair"]):
            menu = list(it)
            ref = next(x for x in menu if x["action"]["kind"] == "noop")
            x = ref["features"]
            forecast = model.forecast(x)
            base = model.twin(x + forecast + ref["action_features"])
            for item in menu:
                if item is ref:
                    continue
                assert item["prefix_sha256"] == ref["prefix_sha256"]
                inp = x + forecast + item["action_features"]
                pred = model.twin(inp)
                ok = model.supported(inp)
                passed = (
                    ok
                    and pred[0] - base[0] - a >= 0.05
                    and base[1] - pred[1] + b <= 0.10
                )
                good = (
                    item["service"][0] - ref["service"][0] >= 0.05
                    and ref["service"][1] - item["service"][1] <= 0.10
                )
                outcome = (
                    ("true_pass" if good else "false_pass")
                    if passed
                    else ("miss" if good else "abstain")
                )
                events.append(
                    [
                        file.parent.name,
                        item["epoch"] - ep["fault_epoch"],
                        name,
                        item["action"]["kind"],
                        item["action"]["target"],
                        forecast[0],
                        ok,
                        outcome,
                    ]
                )
    assert len(events) == 480 and sum(e[-1] == "false_pass" for e in events) == 12
    with (out / "gate.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "family_seed",
                "relative_epoch",
                "pair",
                "kind",
                "target",
                "risk",
                "supported",
                "classification",
            ]
        )
        w.writerows(events)
    report["gate"] = dict(collections.Counter(e[-1] for e in events))
    (out / "audit.json").write_bytes(
        (json.dumps(report, indent=2, allow_nan=False) + "\n").encode()
    )
    print(report["gate"], report["disrupted"]["P"]["deficit"])


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "."), Path("extension/v5/e0"))
