"""Observation-only v5 decisions with the historical acknowledgement state machine."""

import sys
import time
from dataclasses import asdict
from statistics import mean

import numpy as np
from design import ROOT

sys.path.insert(0, str(ROOT / "study/final"))
import policies
from capacity import encode, label, menu, projection, restore_risk, state
from controller import NOOP, Action, Controller, distance
from learning import policy_x
from policies import LiveRestore, Matched

TUNING = [(arm, k) for arm in ("V5", "MPC", "PPO", "rank") for k in (0.5, 1.0, 2.0)]


def measured(f, c):
    if c.get("profile") != "noise":
        return f
    return dict(
        f,
        cells=[dict(s, offered=round(s["offered"] * 1.12)) for s in f["cells"]],
        users=[
            dict(u, sinr_db=None if u["sinr_db"] is None else u["sinr_db"] + 3)
            for u in f["users"]
        ],
    )


def reversal(a, f, c, e):
    if not f or a.target < 0 or not f["cells"][a.target]["online"]:
        return False
    if a.kind != "handover":
        return True
    u = f["users"][a.subject]
    site = f["cells"][a.target]
    return (
        u["connected"]
        and u["cell"] >= 0
        and f["cells"][u["cell"]]["online"]
        and u["cell"] != a.target
        and site["backhaul"] > 0
        and site["users"] < c["max_users_per_target"]
        and distance(u, a.target, e) <= c["max_handover_distance_m"]
    )


class Extended(LiveRestore, Controller):
    def __init__(self, arm, c, e, model, weight=1.0):
        super().__init__("B2", c, e, model)
        self.name = arm
        self.weight = weight
        self.dead = set()
        self.guard = None
        self.rescue = False

    def tick(self, frame):
        epoch = frame["epoch"]
        f = measured(frame, self.c)
        before = self.pending
        # Reuse verification and command confirmation. Replace fair_active's timely-only path.
        if self.fair_active:
            self.guard = self.fair_active
            self.fair_active = None
        self.epoch = epoch
        verb, a, r = super().tick(f)
        latest = self.observations.latest()
        if (
            before
            and r.get("verification") == "pass"
            and label(before["action"]) in ("rotation", "debt")
        ):
            self.guard = (before["epoch"], before["action"].target, before["prior"])
        if r.get("verification") == "breach" and before:
            self.dead.add(before["action"])
        if verb == "restore" and (
            latest is None
            or epoch - latest["epoch"] > self.c["max_age_epochs"]
            or not reversal(a, latest, self.c, self.episode)
        ):
            r.update(reason="rollback_infeasible_or_unconfirmed")
            return "none", NOOP, r
        if (
            verb == "none"
            and self.guard
            and not self.pending
            and not self.restore_pending
            and latest
            and epoch - latest["epoch"] <= self.c["max_age_epochs"]
            and r["reason"]
            not in (
                "rollback_target_offline",
                "rollback_unconfirmed",
                "rollback_confirmed",
            )
        ):
            start, target, old = self.guard
            end = latest["epoch"]
            if end >= start + 4:
                win = [
                    self.observations.received.get(i) for i in range(end - 3, end + 1)
                ]
                if all(win) and all(x["unaffected"] is not None for x in win):
                    misses = [
                        u["id"]
                        for u in latest["users"]
                        if not u["critical"]
                        and all(
                            x["users"][u["id"]]["connected"]
                            and x["users"][u["id"]]["cell"] == target
                            and x["users"][u["id"]]["offered"]
                            and not x["users"][u["id"]]["service"]
                            for x in win
                        )
                    ]
                    r.update(ordinary_misses=misses)
                    if mean(x["unaffected"] for x in win[-3:]) < 0.10:
                        self.guard = None
                        self.action_pending = None
                        self.rescue = False
                        a = Action("priority", target, value=old)
                        r.update(restore=asdict(a))
                        if not reversal(a, latest, self.c, self.episode):
                            r.update(
                                reason="rollback_target_offline",
                                rollback_status="offline_before_request",
                            )
                            return "none", NOOP, r
                        r.update(reason="ordinary_service_guard")
                        return "restore", a, r
                    self.rescue = bool(misses)
        return verb, a, r

    def _verify(self, epoch, latest, r):
        attempt = self.pending
        v, a, r = super()._verify(epoch, latest, r)
        change = attempt["action"]
        if (
            r.get("verification") == "pass"
            and label(change) == "debt"
            and r["unaffected"] < 0.1
        ):
            self.recent[-1]["outcome"] = "breach"
            restore = Action("priority", change.target, value=attempt["prior"])
            r.update(
                verification="breach",
                reason="ordinary_service_guard",
                restore=asdict(restore),
            )
            return "restore", restore, r
        return v, a, r

    def _screen(self, actions, f, features, r):
        x, certificate = state(
            self.observations, self.epoch, self.c, self.episode, self.name == "no-cut"
        )
        r["capacity"] = certificate
        if self.name == "B2M":
            if self.rescue and self.guard:
                correction = [
                    a
                    for a in actions
                    if a.kind == "power"
                    and a.target == self.guard[1]
                    and a not in self.dead
                ]
                if correction:
                    self.rescue = False
                    r["radio_correction"] = True
                    return correction
            return Matched._screen(self, actions, f, features, r)
        allowed = [a for a in menu(f, self.c, self.episode) if a not in self.dead]
        if self.name == "no-rotation":
            allowed = [a for a in allowed if label(a) not in ("rotation", "debt")]
        if self.name != "no-cut" and certificate["shortfall"]:
            # Filter additional traffic to a saturated destination in a violated cut.
            allowed = [
                a
                for a in allowed
                if not (
                    a.kind == "handover"
                    and a.target in certificate["sites"]
                    and f["cells"][a.target]["admitted"]
                    >= certificate["budgets"][a.target]
                )
            ]
        active = [
            a
            for a in allowed
            if self.guard and a.kind == "power" and a.target == self.guard[1]
        ]
        if self.rescue and self.name not in ("no-radio", "no-rotation") and active:
            r["radio_correction"] = True
            return active
        return allowed

    def _select(self, passing, f, features, r):
        if not passing:
            return NOOP
        if self.name == "B2M":
            return super()._select(passing, f, features, r)
        if r.get("radio_correction"):
            self.rescue = False
            return passing[0]
        start = time.perf_counter()
        c = self.c
        e = self.episode
        actions = [NOOP] + passing
        x, cert = state(self.observations, self.epoch, c, e, self.name == "no-cut")
        z = [encode(a, f, e) for a in actions]
        kinds = [label(a) for a in actions]
        risks = np.array([restore_risk(a, f, c) for a in actions])
        weight = self.weight
        if self.name == "greedy":

            def merit(a):
                if a == NOOP:
                    return 0
                s = f["cells"][a.target]
                if a.kind == "handover":
                    source = f["cells"][f["users"][a.subject]["cell"]]
                    return 3 if source["backhaul"] == 0 else 0.6
                if (
                    label(a) == "debt"
                    and s["offered"] > s["admitted"]
                    and cert["shortfall"]
                ):
                    return 2
                return 0.8 if a.kind == "power" else 0.5

            scores = np.array([merit(a) for a in actions]) - 0.3 * risks
        elif self.name == "MPC":
            scores = (
                np.array([projection(a, f, c, e) for a in actions])
                - 0.03 * (weight - 1) * risks
            )
        elif self.name == "rank":
            scores = self.model.rank.predict([x + v for v in z]) - 0.08 * weight * risks
        elif self.name == "PPO":
            scores = (
                np.stack([policy_x(x, v) for v in z]) @ self.model.theta
                - 0.08 * weight * risks
            )
        else:
            p = self.model.forecast(x)
            p[0] = min(1.0, max(0.0, p[0] + c["forecast_bias"]))
            y, trees, support, drift = self.model.evaluate(x, z, kinds, p)
            r.update(mechanism_prob=p[2:], drift=drift, screen=[])
            scores = []
            duration = c["epoch_ms"] / 1000
            for i, a in enumerate(actions):
                m = (
                    0
                    if self.name == "point"
                    else self.model.pooled
                    if self.name == "pooled"
                    else self.model.buffer.get(kinds[i], 2)
                )
                gain = y[i, 0] - y[0, 0]
                loss = y[0, 1] - y[i, 1]
                # Pessimistic continuation after four measured epochs, with shrinkage to no-op.
                d = duration * (
                    4 * (1 - trees[:, i, 0])
                    + 44 * (1 - (0.25 * trees[:, i, 3] + 0.75 * trees[:, 0, 3]))
                )
                from inference import tail as fractional_tail

                tail = float(fractional_tail(d))
                restore = 0 if self.name == "no-restore" else 0.4 * (risks[i] + y[i, 2])
                score = -(
                    d.mean()
                    + 2 * max(0, 0.1 - y[i, 1])
                    + 0.05 * (i > 0)
                    + restore
                    + (0 if self.name == "neutral" else weight * tail)
                )
                ok = bool(
                    i == 0
                    or (
                        support[i]
                        and gain - m >= c["min_gain"]
                        and loss + m <= c["loss_limit"]
                    )
                )
                if i and label(a) in ("rotation", "debt") and y[i, 1] < 0.1:
                    ok = False
                scores.append(float(score) if ok else -1e6)
                r["screen"].append(
                    dict(
                        action=asdict(a),
                        gain=float(gain),
                        loss=float(loss),
                        margin=m,
                        supported=support[i],
                        allowed=ok,
                        tail=float(tail),
                        restore_risk=float(risks[i]),
                    )
                )
        i = int(np.argmax(scores))
        r.update(
            horizon=c["horizon"],
            selected_score=float(scores[i]),
            candidates=len(actions),
            computation_s=time.perf_counter() - start,
            enumeration_gap=0,
        )
        return actions[i]


class Adaptive(Extended):
    def __init__(self, arm, c, e, twin, weight):
        super().__init__(arm, c, e, twin, weight)
        # Controller.tick requests its forecast through this instance.
        self.model = View(twin, self)


class View:
    def __init__(self, twin, owner):
        self.twin = twin
        self.owner = owner

    def __getattr__(self, k):
        return getattr(self.twin, k)

    def forecast(self, features):
        o = self.owner
        if len(features) == 24 * o.c["history"]:
            features, _ = state(
                o.observations, o.epoch, o.c, o.episode, o.name == "no-cut"
            )
        return self.twin.forecast(features)


def policy(arm, c, e, legacy, twin, weights):
    if arm in ("P4", "B2", "B1", "B0", "replay", "pilot", "feasibility"):
        return policies.factory("P" if arm == "P4" else arm, c, e, legacy)
    if arm == "B2M":
        if c["cells"] == 3 and not c["profile"] and c["epochs"] == 80:
            return policies.factory(arm, c, e, legacy)
        return Extended(arm, c, e, policies.ForecastOnly(legacy))
    if arm.startswith("tune-"):
        arm, weight = TUNING[int(arm[5:])]
    else:
        weight = weights.get(arm, weights.get("V5", 1.0))
    if arm in ("greedy", "MPC"):
        return Extended(arm, c, e, policies.ForecastOnly(legacy), weight)
    return Adaptive(arm, c, e, twin, weight)
