"""Paired mixture CVaR, joint ordered inference, power planning and locked comparisons."""

from collections import defaultdict

import numpy as np
from design import ARMS, FAMILIES, require

ORDER = ["B2M", "greedy", "MPC", "P4"]
MARGINS = np.array([0.0, 0.25, 5.0])


def tail(x, alpha=0.90):
    size = x.shape[-1] * (1 - alpha)
    k = int(size + 1e-10)
    x = np.sort(x, axis=-1)
    return (x[..., x.shape[-1] - k :].sum(axis=-1) + (size - k) * x[..., -k - 1]) / size


def contrast(x):
    # shape [..., arm, seed, metric], deficit and ordinary attainment.
    d = x[..., 0]
    u = x[..., 1]
    return np.stack(
        [
            np.diff(-tail(d), axis=-1)[..., 0],
            (d[..., 0, :] - d[..., 1, :]).mean(axis=-1),
            100 * (u[..., 1, :] - u[..., 0, :]).mean(axis=-1),
        ],
        axis=-1,
    )


def block(x):
    return contrast(x.reshape(*x.shape[:-4], -1, 2, 2).swapaxes(-2, -3))


def data(rows, ref, n):
    by = defaultdict(dict)
    for j, s in rows:
        if j["family"] == "clean":
            continue
        require(
            set(s) == set(ARMS) and j["seed"] not in by[j["family"]],
            "arm identity or duplicate",
        )
        by[j["family"]][j["seed"]] = [
            [s[a][k] for k in ("critical_deficit_seconds", "protected_time_mean")]
            for a in ("V5", ref)
        ]
    require(
        len({s for g in by.values() for s in g}) == 6 * n,
        "duplicate seeds across families",
    )
    require(
        set(by) == set(FAMILIES[:-1]) and all(len(g) == n for g in by.values()),
        "unbalanced sample",
    )
    x = np.array(
        [[v[s] for s in sorted(v)] for v in [by[f] for f in FAMILIES[:-1]]], dtype=float
    )
    require(
        np.isfinite(x).all()
        and np.all((x[..., 0] >= 0) & (x[..., 0] <= 24))
        and np.all((x[..., 1] >= 0) & (x[..., 1] <= 1)),
        "endpoint range",
    )
    return x


def bootstrap(x, draws, seed):
    rng = np.random.default_rng(seed)
    f, n = x.shape[:2]
    result = []
    for offset in range(0, draws, 100):
        idx = rng.integers(0, n, (min(100, draws - offset), f, n))
        result.extend(block(x[np.arange(f)[None, :, None], idx]))
    return np.array(result)


def inference(rows, n):
    permitted = True
    answer = {}
    for a in ORDER + [a for a in ARMS[1:] if a not in ORDER]:
        x = data(rows, a, n)
        draws = bootstrap(x, 10000, 510092)
        ci = np.quantile(draws, [0.025, 0.95, 0.975], axis=0)
        significant = bool((ci[1] < MARGINS).all())
        eligible = permitted and a in ORDER
        answer[a] = dict(
            estimate=block(x).tolist(),
            bounds=ci.tolist(),
            confirmatory=eligible,
            passes=significant if eligible else None,
            strict_mean_below_zero=bool(ci[1, 1] < 0),
            families={
                f: block(x[i : i + 1]).tolist() for i, f in enumerate(FAMILIES[:-1])
            },
            leave_out={
                f: block(np.delete(x, i, axis=0)).tolist()
                for i, f in enumerate(FAMILIES[:-1])
            },
            double_weight={
                f: block(np.concatenate([x, x[i : i + 1]])).tolist()
                for i, f in enumerate(FAMILIES[:-1])
            },
            ordinary_guard_only=bool(ci[1, 2] < 5),
        )
        permitted = eligible and significant
    return answer


def coverage(rows, repetitions=200, draws=250):
    """Pre-freeze diagnostic only. Null centering preserves repeated values and paired seeds."""
    x = data(rows, "B2M", 30)
    rng = np.random.default_rng(94752)
    results = {}
    for name, fixture in [
        ("empirical", x),
        ("rounded", np.round(x, 1)),
        ("rare", x.copy()),
    ]:
        if name == "rare":
            fixture[:, 0, 0, 0] = 24.0
            fixture[:, 1, 1, 0] = 24.0
        truth = block(fixture)
        hits = []
        for i in range(repetitions):
            sample = fixture[np.arange(6)[:, None], rng.integers(0, 30, (6, 30))]
            upper = np.quantile(bootstrap(sample, draws, i + 2649), 0.95, axis=0)
            hits.append(upper < truth)
        results[name] = dict(
            null_rejection=np.mean(hits, axis=0).tolist(),
            replicates=repetitions,
            inner=draws,
        )
    return results


def power(rows, n, draws=2000):
    # Validation resampling under a specified joint alternative. Recenter endpoint
    # errors, preserving dependence. Marginal null rates use a Gaussian planning SE.
    report = {}
    for a in ORDER:
        x = data(rows, a, 30)
        rng = np.random.default_rng(82940)
        z = []
        for _ in range(draws // 50):
            ix = rng.integers(0, 30, (50, 6, n))
            z.extend(block(x[np.arange(6)[None, :, None], ix]))
        z = np.array(z)
        err = z - block(x)
        upper = err + 1.644853627 * err.std(axis=0, ddof=1)
        report[a] = dict(
            n=n,
            draws=len(z),
            joint_power=float(
                np.mean(np.all(upper + [-1.0, 0.0, 0.0] < MARGINS, axis=1))
            ),
            marginal_null_rates=(upper < 0).mean(axis=0).tolist(),
            variation=err.std(axis=0).tolist(),
        )
    return report
