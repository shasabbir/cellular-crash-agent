"""CPU-only, grouped development and simultaneous menu calibration."""

import math
import pickle
import time
from collections import defaultdict

import numpy as np
from design import atomic, read, require, save, sha
from scipy.stats import beta
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupKFold


def bound(n, bad):
    return 1.0 if bad == n else float(beta.ppf(0.95, bad + 1, n - bad))


def q90(values):
    i = math.ceil(0.90 * (len(values) + 1)) - 1
    return max(0.0, sorted(values)[i]) if i < len(values) else 2.0


def forest(seed, leaf=5):
    return ExtraTreesRegressor(
        n_estimators=32, min_samples_leaf=leaf, random_state=seed, n_jobs=1
    )


def unpack(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["pair"]].append(r)
    for pair, group in groups.items():
        require(
            group[0]["kind"] == "noop" and len({r["prefix"] for r in group}) == 1,
            "missing paired anchor",
        )
    return list(groups.values())


def softmax(x):
    p = np.exp(x - np.max(x))
    return p / p.sum()


def ppo(menus, seed, out, epochs=16):
    """Clipped actor-critic for terminal contextual episodes with variable feasible menus."""
    rng = np.random.default_rng(seed)
    d = len(menus[0][0][0])
    theta = np.zeros(d)
    critic = np.zeros(d)
    path = out / f"actor-{seed}.json"
    start = 0
    history = []
    if path.exists():
        old = read(path)
        theta = np.array(old["theta"])
        critic = np.array(old["critic"])
        rng.bit_generator.state = old["random"]
        start = old["epoch"]
        history = old["history"]
    for epoch in range(start, epochs):
        begin = time.monotonic()
        batch = []
        for idx in rng.permutation(len(menus)):
            x, rewards = menus[idx]
            p = softmax(x @ theta)
            k = rng.choice(len(p), p=p)
            batch.append((x, k, p[k], rewards[k], rewards[k] - x[0] @ critic))
        for _ in range(4):
            grad = np.zeros(d)
            delta = np.zeros(d)
            for x, k, old, reward, adv in batch:
                p = softmax(x @ theta)
                ratio = p[k] / old
                if (adv > 0 and ratio <= 1.2) or (adv < 0 and ratio >= 0.8):
                    grad += adv * ratio * (x[k] - p @ x)
                delta += (reward - x[0] @ critic) * x[0]
            theta += 0.15 * grad / max(len(batch), np.linalg.norm(grad))
            critic += 0.01 * delta / max(len(batch), np.linalg.norm(delta))
        history.append(
            dict(
                epoch=epoch,
                reward=float(np.mean([b[3] for b in batch])),
                transitions=len(batch),
                seconds=time.monotonic() - begin,
            )
        )
        save(
            path,
            dict(
                theta=theta.tolist(),
                critic=critic.tolist(),
                random=rng.bit_generator.state,
                epoch=epoch + 1,
                optimizer="full-batch SGD, no momentum",
                history=history,
            ),
        )
    return theta


def policy_x(x, z):
    # Cross the action vector with service, overload, exposure and missingness.
    return np.outer(
        [1.0, *x[-11:], x[-35], x[-33]],
        np.tanh(
            np.array(z) / np.array([1] * 5 + [30, 1, 250, 13, 250, 195, 480, 50, 1, 1])
        ),
    ).ravel()


def fit(rows, selection, out, actors=True):
    require(
        {r["split"] for r in rows} <= set(["fit", "refresh", "transfer"]),
        "training leakage",
    )
    require({r["split"] for r in selection} == {"select"}, "selection leakage")
    train = unpack(rows)
    test = unpack(selection)
    group = np.array([g[0]["group"] for g in train])
    require(
        set(group).isdisjoint(r["group"] for r in selection), "overlapping selection"
    )
    x = np.array([g[0]["x"] for g in train])
    y = np.array([g[0]["forecast"] for g in train])
    oof = np.zeros_like(y, dtype=float)
    for i, (a, b) in enumerate(GroupKFold(5).split(x, y, group)):
        oof[b] = forest(i).fit(x[a], y[a]).predict(x[b])
    # Fit marginal monotone probability maps to grouped out-of-fold scores only.
    maps = {
        i: IsotonicRegression(out_of_bounds="clip").fit(oof[:, i], y[:, i])
        for i in range(y.shape[1])
        if i != 1
    }

    def calibrated(values):
        values = values.copy()
        for i, m in maps.items():
            values[:, i] = m.predict(values[:, i])
        return values

    predictor = forest(103).fit(x, y)
    xx = []
    yy = []
    w = []
    counts = defaultdict(set)
    menus = []
    for g, p in zip(train, oof):
        for r in g:
            counts[r["kind"]].add(r["group"])
            xx.append([*r["x"], *p, *r["z"]])
            yy.append(r["outcome"])
            w.append(1 / r["prob"])
        menus.append(
            (
                np.stack([policy_x(r["x"], r["z"]) for r in g]),
                np.array([reward(r) for r in g]),
            )
        )
    raw = predictor.predict([g[0]["x"] for g in test])
    xp = calibrated(raw)
    targets = np.array([g[0]["forecast"] for g in test])
    rules = np.asarray([g[0]["x"][-11:-6] for g in test])
    # Evaluate the mechanism classifier separately from the continuous demand target.
    mechanism = dict(
        raw_brier=((raw[:, 2:] - targets[:, 2:]) ** 2).mean(axis=0).tolist(),
        calibrated_brier=((xp[:, 2:] - targets[:, 2:]) ** 2).mean(axis=0).tolist(),
        rule_brier=((rules - targets[:, 2:]) ** 2).mean(axis=0).tolist(),
    )
    xt = [[*r["x"], *p, *r["z"]] for g, p in zip(test, xp) for r in g]
    yt = [r["outcome"] for g in test for r in g]
    options = []
    for leaf in (3, 8, 16):
        twin = forest(113, leaf).fit(xx, yy, sample_weight=w)
        options.append((float(mean_absolute_error(yt, twin.predict(xt))), leaf, twin))
    error, leaf, twin = min(options)
    # Independent direct utility model. No forecast or calibration is used here.
    ranker = forest(126).fit(
        [r["x"] + r["z"] for r in rows], [reward(r) for r in rows], sample_weight=w
    )
    scores = []
    theta = None
    if actors:
        for seed in range(341, 346):
            candidate = ppo(menus, seed, out)
            scores.append(
                (
                    float(
                        np.mean(
                            [
                                reward(
                                    max(
                                        g,
                                        key=lambda r: (
                                            policy_x(r["x"], r["z"]) @ candidate
                                        ),
                                    )
                                )
                                for g in test
                            ]
                        )
                    ),
                    seed,
                    candidate,
                )
            )
        theta = max(scores, key=lambda a: a[:2])[2]
    oof_metrics = dict(
        risk_brier=float(np.mean((oof[:, 0] - y[:, 0]) ** 2)),
        demand_mae=float(np.mean(abs(oof[:, 1] - y[:, 1]))),
    )
    seen = {k: len(v) for k, v in counts.items()}
    qual = {
        k: len(
            {
                g[0]["group"]
                for g in train
                for r in g
                if r["kind"] == k and qualifies(g[0], r)
            }
        )
        for k in counts
    }
    report = dict(
        eligible_groups=seen,
        qualifying_groups=qual,
        selected_leaf=leaf,
        mae=error,
        forecast=oof_metrics,
        mechanism_selection=mechanism,
        ppo=[(score, i) for score, i, _ in scores],
        alternatives=[(a, b) for a, b, _ in options],
    )
    save(out / "fit.json", report)
    result = Twin(
        predictor, twin, ranker, theta, seen, np.min(x, axis=0), np.max(x, axis=0)
    )
    result.maps = maps
    return result


def reward(r):
    c, u, fail, late = r["outcome"]
    return (
        c
        + 0.20 * u
        - 0.25 * max(0.1 - u, 0)
        - 0.08 * fail
        - 0.01 * (r["kind"] != "noop")
        + 0.25 * late
    )


def qualifies(ref, r):
    return (
        r["outcome"][0] - ref["outcome"][0] >= 0.05
        and ref["outcome"][1] - r["outcome"][1] <= 0.10
    )


class Twin:
    def __init__(self, fore, tree, rank, theta, seen, lo, hi):
        self.fore = fore
        self.tree = tree
        self.rank = rank
        self.theta = theta
        self.seen = seen
        self.lo = lo
        self.hi = hi
        self.scale = {}
        self.buffer = {}
        self.pooled = 0.0

    def forecast(self, x):
        y = self.fore.predict([x])[0].tolist()
        for k, m in self.maps.items():
            y[k] = float(m.predict([y[k]])[0])
        return y

    def evaluate(self, x, z, kinds, p=None):
        p = self.forecast(x) if p is None else p
        a = np.asarray([[*x, *p, *v] for v in z], dtype=np.float32)
        trees = np.stack(
            [t.predict(a, check_input=False) for t in self.tree.estimators_]
        )
        y = trees.mean(axis=0)
        drift = int(
            np.sum((np.array(x) < self.lo - 1e-6) | (np.array(x) > self.hi + 1e-6))
        )
        support = [self.seen.get(k, 0) >= 30 and drift <= 4 for k in kinds]
        return y, trees, support, drift

    def calibrate(self, selection, cal):
        require(
            {r["split"] for r in cal} == {"calibrate"}
            and {r["group"] for r in selection}.isdisjoint(r["group"] for r in cal),
            "calibration leakage",
        )

        def errors(data):
            for g in unpack(data):
                y, _, _, _ = self.evaluate(
                    g[0]["x"], [r["z"] for r in g], [r["kind"] for r in g]
                )
                for r, v in zip(g[1:], y[1:]):
                    diff = (v[:2] - y[0, :2]) - (
                        np.array(r["outcome"][:2]) - g[0]["outcome"][:2]
                    )
                    yield r["group"], r["kind"], float(max(diff))

        scales = defaultdict(list)
        for _, kind, z in errors(selection):
            scales[kind].append(abs(z))
        self.scale = {
            k: max(0.025, float(np.mean(scales[k]))) if scales[k] else 1.0
            for k in self.seen
        }
        grouped = defaultdict(list)
        pooled = defaultdict(list)
        for key, k, z in errors(cal):
            grouped[key].append(z / self.scale.get(k, 1.0))
            pooled[key].append(z)
        require(len(grouped) >= 30, "insufficient calibration groups")
        factor = q90([max(v) for v in grouped.values()])
        self.pooled = q90([max(v) for v in pooled.values()])
        self.buffer = {k: s * factor for k, s in self.scale.items()}
        return dict(
            factor=factor,
            buffers=self.buffer,
            pooled=self.pooled,
            menus_by_seed=len(grouped),
        )


def score_menu(model, y, trees, support, kinds, risks, arm, weight, c):
    """Single scoring rule for policy execution and independent sampled-menu audits."""
    from inference import tail

    scores, screen = [], []
    for i, kind in enumerate(kinds):
        m = (
            0
            if arm == "point"
            else model.pooled
            if arm == "pooled"
            else model.buffer.get(kind, 2)
        )
        gain = y[i, 0] - y[0, 0]
        loss = y[0, 1] - y[i, 1]
        d = (
            c["epoch_ms"]
            / 1000
            * (
                4 * (1 - trees[:, i, 0])
                + 44 * (1 - (0.25 * trees[:, i, 3] + 0.75 * trees[:, 0, 3]))
            )
        )
        risk_tail = float(tail(d))
        restore = 0 if arm == "no-restore" else 0.4 * (risks[i] + y[i, 2])
        score = -(
            d.mean()
            + 2 * max(0, 0.1 - y[i, 1])
            + 0.05 * (i > 0)
            + restore
            + (0 if arm == "neutral" else weight * risk_tail)
        )
        eligible = bool(
            support[i] and (kind not in ("rotation", "debt") or y[i, 1] >= 0.1)
        )
        ok = bool(
            i == 0
            or (eligible and gain - m >= c["min_gain"] and loss + m <= c["loss_limit"])
        )
        scores.append(float(score) if ok else -1e6)
        screen.append(
            dict(
                gain=float(gain),
                loss=float(loss),
                margin=m,
                supported=bool(support[i]),
                eligible=eligible,
                allowed=ok,
                tail=risk_tail,
                restore_risk=float(risks[i]),
            )
        )
    return scores, screen


def diagnostics(model, rows, weight=1.0):
    from design import BASE

    c = read(BASE)
    errors = []
    regrets = []
    admit = []
    risks = []
    false = set()
    groups = set()
    eligible = set()
    curve = defaultdict(list)
    continuation = []
    history = defaultdict(int)
    for g in unpack(rows):
        groups.add(g[0]["group"])
        history[str(g[0].get("attempts", 0))] += 1
        y, trees, support, drift = model.evaluate(
            g[0]["x"], [r["z"] for r in g], [r["kind"] for r in g]
        )
        risks.append((model.forecast(g[0]["x"])[0], g[0]["forecast"][0]))
        scores, screen = score_menu(
            model,
            y,
            trees,
            support,
            [r["kind"] for r in g],
            [r["restore_risk"] for r in g],
            "V5",
            weight,
            c,
        )
        regrets.append(max(reward(r) for r in g) - reward(g[int(np.argmax(scores))]))
        for i, r in enumerate(g[1:], 1):
            m = screen[i]["margin"]
            gate = screen[i]["allowed"]
            good = qualifies(g[0], r)
            continuation.append(abs(y[i, 3] - r["outcome"][3]))
            for multiplier in [0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]:
                a = (
                    screen[i]["eligible"]
                    and y[i, 0] - y[0, 0] - m * multiplier >= c["min_gain"]
                    and y[0, 1] - y[i, 1] + m * multiplier <= c["loss_limit"]
                )
                curve[str(multiplier)].append((bool(a), bool(good)))
            if gate:
                eligible.add(r["group"])
                if not good:
                    false.add(r["group"])
            admit.append((r["kind"], bool(gate), bool(good), bool(support[i])))
            errors.append(abs(y[i, 0] - r["outcome"][0]))
    by = {}
    for k in sorted(set(a[0] for a in admit)):
        a = [r for r in admit if r[0] == k]
        by[k] = dict(
            candidates=len(a),
            admitted=sum(r[1] for r in a),
            hits=sum(r[1] and r[2] for r in a),
            qualifying=sum(r[2] for r in a),
            supported=sum(r[3] for r in a),
        )
    for key, b in by.items():
        b["precision"] = b["hits"] / b["admitted"] if b["admitted"] else None
        b["recall"] = b["hits"] / b["qualifying"] if b["qualifying"] else None
    curve = {
        k: dict(
            coverage=sum(a for a, g in v) / len(v),
            false_passes=sum(a and not g for a, g in v),
            admitted=sum(a for a, g in v),
        )
        for k, v in curve.items()
    }
    return dict(
        risk_coverage=curve,
        history=dict(history),
        continuation_mae=float(np.mean(continuation)),
        seed_groups=len(groups),
        with_admission=len(eligible),
        false_groups=len(false),
        upper95=bound(len(groups), len(false)),
        conditional_upper95=bound(len(eligible), len(false)),
        forecast_brier=float(np.mean([(x - y) ** 2 for x, y in risks])),
        by_action=by,
        reliability=[
            [i, len(b), sum(b)]
            for i in range(10)
            for b in [[y for x, y in risks if min(9, int(x * 10)) == i]]
        ],
        critical_mae=float(np.mean(errors)),
        risk_weight=weight,
        menus=len(regrets),
        claim_withdrawn=bound(len(groups), len(false)) > 0.10,
        sampled_menu_regret=float(np.mean(regrets)),
    )


def persist(path, model):
    atomic(path, pickle.dumps(model, protocol=5))


def load(path, expected):
    require(sha(path) == expected, "model digest mismatch")
    return pickle.loads(path.read_bytes())  # local fitted artifact only
