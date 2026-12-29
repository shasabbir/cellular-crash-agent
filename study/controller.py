"""Bounded recovery policies, candidate encoding and observed reversal."""

from dataclasses import asdict, dataclass
import math

from telemetry import Observation, average
from overload import eligible
from planner import action_id, bounded_context, delay_epochs


@dataclass(frozen=True)
class Action:
    kind: str = "noop"
    target: int = -1
    subject: int = -1
    value: float = 0

    def command(self, verb):
        return f"{verb} {self.kind} {self.target} {self.subject} {self.value}\n"


NOOP = Action()
LLM_ARMS = {"A", "A-alt", "A-point", "A-no-twin", "A-no-rollback", "A-zero-delay"}
FORECAST = {"B2", "B4", "P", "R", *LLM_ARMS}
SCREEN = {"B3", "B4", "P", "R", *(LLM_ARMS - {"A-no-twin"})}
ROLLBACK = {"B1", "B2", "B3", "P", "R", "pilot", "feasibility", *(LLM_ARMS - {"A-no-rollback"})}


def distance(user, site, episode):
    x, y, z = episode["cells"][site]
    return math.sqrt((user["x"] - x)**2 + (user["y"] - y)**2 + (z - 1.5)**2)


def power_required(c, dbm):
    watts = c["base_watts"] + 10**(dbm / 10) / (1000 * c["radio_efficiency"])
    return c["energy_reserve_j"] + watts * c["epoch_ms"] / 1000


def candidates(frame, c, episode):
    if not frame:
        return []
    menu = []
    for site in frame["cells"]:
        target = site["id"]
        if not site["online"] or site["backhaul"] <= 0:
            continue
        power = site["power_dbm"] + c["power_step_db"]
        battery = site["battery_j"]
        if ("power" in c["actions"] and power <= c["max_power_dbm"]
                and (battery < 0 or battery >= power_required(c, power))):
            menu.append(Action("power", target, value=c["power_step_db"]))
        if ("priority" in c["actions"] and not site["priority"]
                and any(u["cell"] == target and u["critical"] and u["connected"] for u in frame["users"])):
            menu.append(Action("priority", target, value=1))
        if "handover" not in c["actions"] or site["users"] >= c["max_users_per_target"]:
            continue
        for user in frame["users"]:
            source = user["cell"]
            if (user["critical"] and user["service"] == 0 and user["connected"]
                    and source >= 0 and source != target and frame["cells"][source]["online"]
                    and distance(user, target, episode) <= c["max_handover_distance_m"]):
                menu.append(Action("handover", target, user["id"], 1))
    return menu


def ranking(action, frame, c, episode):
    site = frame["cells"][action.target]
    headroom = 1 - site["offered"] / (
        c["backhaul_packets_per_tick"] * c["epoch_ms"] / c["tick_ms"] * site["backhaul"]
    )
    # Prefer handover for reachable stranded users, then local prioritization, then power.
    type_order = {"handover": 0, "priority": 1, "power": 2}
    path = distance(frame["users"][action.subject], action.target, episode) if action.subject >= 0 else 0
    return (type_order[action.kind], -headroom, path, action.target, action.subject)


def action_features(action, frame, episode):
    kinds = [float(action.kind == kind) for kind in ("noop", "power", "handover", "priority")]
    if action == NOOP or frame is None:
        return kinds + [0.0] * 9
    cell = frame["cells"][action.target]
    users = [u for u in frame["users"] if u["cell"] == action.target]
    subject = frame["users"][action.subject] if action.subject >= 0 else None
    return kinds + [
        action.value, cell["power_dbm"], cell["backhaul"], cell["offered"], cell["users"],
        sum(u["offered"] for u in users if u["critical"]),
        distance(subject, action.target, episode) if subject else 0,
        subject["goodput_kbps"] if subject else 0,
        cell["battery_j"] if cell["battery_j"] >= 0 else 0,
    ]


class Controller:
    def __init__(self, arm, c, episode, model=None, script=None, planner=None):
        self.arm, self.c, self.episode, self.model = arm, c, episode, model
        self.script = script or {}
        self.planner = planner
        self.observations = Observation(c)
        self.overload_used = False
        self.fair_active = None
        self.pending = None
        self.restore_pending = None
        self.last_change = -c["cooldown_epochs"]
        self.actions = 0
        self.llm_calls = 0
        self.plan_pending = None
        self.last_plan_context = None
        self.action_pending = None
        self.recent = []

    def tick(self, frame):
        c, arm = self.c, self.arm
        self.observations.update(frame)
        epoch = frame["epoch"]
        latest = self.observations.latest()
        record = {"epoch": epoch, "measurement_epoch": latest["epoch"] if latest else None}
        if self.plan_pending and epoch > self.plan_pending["due"] + c["max_age_epochs"]:
            self.plan_pending = None
            record["llm_stale_plan"] = True
        if self.restore_pending is not None:
            restore = self.restore_pending
            observed = self._setting(restore["action"], latest)
            if latest is not None and latest["epoch"] > restore["epoch"] and observed == restore["expected"]:
                self.restore_pending = None
                record.update(reason="rollback_confirmed", observed=observed)
            elif epoch >= restore["deadline"]:
                self.restore_pending = None
                record.update(reason="rollback_unconfirmed", observed=observed)
            else:
                record["reason"] = "rollback_pending"
            return "none", NOOP, record

        if self.pending is not None:
            if epoch < self.pending["deadline"]:
                record["reason"] = "verification_pending"
                return "none", NOOP, record
            return self._verify(epoch, latest, record)

        if self.fair_active and latest:
            start, target, prior = self.fair_active
            end = latest["epoch"]
            window = [self.observations.received.get(t) for t in range(end - 5, end + 1)]
            if end >= start + 6 and all(window):
                failed = [u["id"] for u in latest["users"] if not u["critical"] and all(
                    f["users"][u["id"]]["connected"] and f["users"][u["id"]]["offered"]
                    and not f["users"][u["id"]]["service"] for f in window)]
                if failed or average(f["unaffected"] for f in window[-3:]) < .10:
                    self.fair_active = None
                    restore = Action("priority", target, value=prior)
                    record.update(reason="ordinary_service_guard", starved=failed, restore=asdict(restore))
                    return "restore", restore, record

        if arm == "B0" or epoch < c["reasoning_start"] or (
            epoch > c["epochs"] - 2 * (c["verify_epochs"] + c["telemetry_delay_epochs"])
            and arm != "replay"
        ):
            record["reason"] = "no_decision"
            return "none", NOOP, record
        if latest is None or epoch - latest["epoch"] > c["max_age_epochs"]:
            record["reason"] = "stale_or_missing_telemetry"
            return "none", NOOP, record
        if self.actions >= c["max_actions"] or epoch - self.last_change < c["cooldown_epochs"]:
            record["reason"] = "action_budget_or_cooldown"
            return "none", NOOP, record

        menu = candidates(latest, c, self.episode)
        breach = latest["critical"] is not None and latest["critical"] < c["target"]
        features = self.observations.features(epoch)
        context = []
        if arm in FORECAST:
            context = self.model.forecast(features)
            context[0] = max(0.0, min(1.0, context[0] + c["forecast_bias"]))
            record["forecast"] = {"risk": context[0], "demand_kbps": context[1]}
        if arm in {"replay", "pilot", "feasibility"}:
            action = self.script.get(epoch, NOOP)
            if (arm == "replay" and action.kind == "priority" and action.value == 2
                    and Action("priority", action.target, value=1) in menu):
                menu.append(action)
            if action != NOOP and action not in menu:
                record.update(reason="script_candidate_infeasible", requested=asdict(action))
                return "none", NOOP, record
        elif self.action_pending or self.plan_pending or breach or (context and context[0] >= c["forecast_threshold"]):
            passing = self._screen(menu, latest, features + context, record)
            if self.action_pending:
                scheduled = self.action_pending
                if epoch < scheduled["due"]:
                    record["reason"] = "actuation_delay"
                    return "none", NOOP, record
                self.action_pending = None
                action = scheduled["action"] if scheduled["action"] in passing else NOOP
                record["delayed_action_revalidated"] = action != NOOP
            else:
                action = self._select(passing, latest, features + context, record)
                if arm in LLM_ARMS:
                    action = self._plan_action(epoch, latest, passing, record, action, breach)
                if action != NOOP and c.get("action_delay_epochs", 0):
                    self.action_pending = {"action": action, "due": epoch + c["action_delay_epochs"]}
                    record.update(reason="actuation_delay", deferred_action=asdict(action))
                    return "none", NOOP, record
        else:
            record["reason"] = "no_trigger"
            return "none", NOOP, record
        if action == NOOP:
            record["reason"] = "no_eligible_action"
            return "none", NOOP, record
        record.update(reason="selected", reactive=breach, action=asdict(action))
        if action.kind == "priority" and record.get("overload_admitted"):
            self.overload_used = True
        if arm != "replay":
            self.pending = {
                "action": action, "epoch": epoch, "status": None, "prior": None,
                "critical": latest["critical"], "unaffected": latest["unaffected"],
                "reactive": breach,
                "deadline": epoch + c["verify_epochs"] + c["telemetry_delay_epochs"],
            }
        return "apply", action, record

    def _screen(self, menu, latest, features, record):
        if self.arm not in SCREEN:
            return menu
        c = self.c
        base = self.model.twin(features + action_features(NOOP, latest, self.episode))
        record["noop_prediction"] = base
        record["screen"] = []
        passing = []
        benefit, loss_buffer = c["benefit_buffer"], c["loss_buffer"]
        if self.arm == "A-point":
            benefit, loss_buffer = 0, 0
        elif c.get("protocol", 1) == 2:
            benefit, loss_buffer = self.model.calibration_bounds()
        for action in menu:
            inputs = features + action_features(action, latest, self.episode)
            supported = self.model.supported(inputs) if hasattr(self.model, "supported") else True
            predicted = self.model.twin(inputs)
            gain = predicted[0] - base[0]
            loss = base[1] - predicted[1]
            allowed = supported and gain - benefit >= c["min_gain"] and loss + loss_buffer <= c["loss_limit"]
            if (self.arm == "P" and action.kind == "priority"
                    and getattr(self.model, "bundle", {}).get("overload", {}).get("mode") == "rotating"
                    and sum(s["online"] for s in latest["cells"]) == 1):
                allowed = False
            record["screen"].append({
                "action": asdict(action), "prediction": predicted, "gain": gain,
                "loss": loss, "gain_lower": gain - benefit, "loss_upper": loss + loss_buffer,
                "feature_support": supported, "allowed": allowed,
            })
            if allowed:
                passing.append(action)
        fit = getattr(self.model, "bundle", {}).get("overload")
        if not passing and fit and not self.overload_used and self.arm in FORECAST:
            previous = self.observations.received.get(latest["epoch"] - 1)
            for action, row in zip(menu, record["screen"]):
                if (action.kind != "priority" or not row["feature_support"]
                        or not eligible(previous, latest, action.target, c)):
                    continue
                ref, pred = fit["reference"], fit["priority"]
                gain, loss = pred[0] - ref[0], ref[1] - pred[1]
                row["original"] = row.copy()
                if fit.get("mode") == "rotating":
                    if not fit["calibrated"] or self.arm != "P":
                        continue
                    action = Action("priority", action.target, value=2)
                    row["action"] = asdict(action)
                    benefit = loss_buffer = fit["joint_buffer"]
                allowed = gain - benefit >= c["min_gain"] and loss + loss_buffer <= c["loss_limit"]
                row.update(source="overload_calibrated" if action.value == 2 else "overload_empirical",
                           reference=ref, prediction=pred,
                           gain=gain, loss=loss, gain_lower=gain-benefit,
                           loss_upper=loss+loss_buffer, allowed=allowed)
                if allowed:
                    record["overload_admitted"] = True
                    passing.append(action)
        return passing

    def _select(self, passing, latest, features, record):
        if not passing:
            return NOOP
        if self.arm not in SCREEN:
            return min(passing, key=lambda a: ranking(a, latest, self.c, self.episode))
        scores = {action_id(Action(**entry["action"])): entry for entry in record["screen"]}
        if self.arm not in LLM_ARMS | {"R"}:
            return min(passing, key=lambda a: (-scores[action_id(a)]["gain"], ranking(a, latest, self.c, self.episode)))
        weights = self.c.get("robust_weights", {"loss": .8, "energy": .02, "load": .05, "failure": .1})
        if hasattr(self.model, "robust_weights") and self.model.robust_weights():
            weights = self.model.robust_weights()
        def utility(action):
            entry = scores[action_id(action)]
            site = latest["cells"][action.target]
            load = site["users"] / self.c["max_users_per_target"]
            cost = action.value / self.c["power_step_db"] if action.kind == "power" else 0
            failures = sum(r.get("action") == action_id(action) and r["outcome"] != "pass" for r in self.recent)
            learned = self.model.rank_utility(features + action_features(action, latest, self.episode)) if hasattr(self.model, "rank_utility") else None
            if learned is not None:
                return learned - weights["failure"] * failures
            return entry["gain_lower"] - weights["loss"] * max(0, entry["loss_upper"]) - weights["energy"] * cost - weights["load"] * load - weights["failure"] * failures
        record["robust_scores"] = {action_id(a): utility(a) for a in passing}
        best = max(passing, key=lambda a: (utility(a), -a.target, -a.subject, a.kind))
        return best if utility(best) > 0 else NOOP

    def _plan_action(self, epoch, latest, passing, record, fallback, breach):
        c = self.c
        available = {action_id(a): a for a in passing}
        available["noop"] = NOOP
        if self.plan_pending:
            pending = self.plan_pending
            if epoch >= pending["due"]:
                self.plan_pending = None
                for candidate in pending["ids"]:
                    if candidate in available:
                        record.update(llm_choice=candidate, llm_disagreed=candidate != action_id(fallback),
                                      llm_request_epoch=pending["epoch"])
                        return available[candidate]
                record["llm_stale_plan"] = True
            else:
                record["llm_pending_until"] = pending["due"]
                return fallback if breach else NOOP
        if not self.planner or len(passing) < 2 or self.llm_calls >= c["max_llm_calls"]:
            return fallback
        # Limit the visible menu to the strongest deterministic candidates and keep IDs stable.
        scores = record.get("robust_scores", {})
        ordered = sorted(passing, key=lambda a: (-scores.get(action_id(a), 0), ranking(a, latest, c, self.episode)))[:12]
        context_key = (tuple(action_id(a) for a in ordered), breach, round(record.get("forecast", {}).get("risk", 0), 1),
                       tuple((r["action"], r["outcome"]) for r in self.recent[-2:]))
        if context_key == self.last_plan_context:
            return fallback
        self.last_plan_context = context_key
        if self.arm == "A-no-twin":
            entries = [{"id": action_id(a), "action": asdict(a)} for a in ordered]
        else:
            screened = {action_id(Action(**e["action"])): e for e in record["screen"]}
            entries = [dict(screened[action_id(a)], id=action_id(a), robust_score=scores.get(action_id(a))) for a in ordered]
        entries.append({"id": "noop"})
        context = bounded_context(latest, record.get("forecast"), entries, self.recent, c["max_actions"] - self.actions)
        result = self.planner.plan(context)
        self.llm_calls += 1
        record["llm"] = result
        if result["status"] != "valid":
            return fallback
        delay = delay_epochs(result, c, self.arm == "A-zero-delay")
        ids = result["plan"]["ranked_action_ids"]
        record["llm_delay_epochs"] = delay
        if delay == 0:
            choice = next((candidate for candidate in ids if candidate in available), None)
            if choice is not None:
                record.update(llm_choice=choice, llm_disagreed=choice != action_id(fallback))
                return available[choice]
            return fallback
        self.plan_pending = {"epoch": epoch, "due": epoch + delay, "ids": ids}
        record["llm_pending_until"] = epoch + delay
        return fallback if breach else NOOP

    @staticmethod
    def _setting(action, latest):
        if latest is None:
            return None
        if action.kind == "handover":
            user = latest["users"][action.subject]
            return user["cell"] if user["connected"] else None
        key = "power_dbm" if action.kind == "power" else "priority"
        return latest["cells"][action.target][key]

    def _verify(self, epoch, latest, record):
        prior = self.pending
        self.pending = None
        c = self.c
        action = prior["action"]
        measured = [self.observations.received.get(t) for t in range(
            prior["epoch"] + 1, prior["epoch"] + 1 + c["verify_epochs"]
        )]
        complete = all(frame is not None for frame in measured)
        critical = average(frame["critical"] for frame in measured) if complete else None
        unaffected = average(frame["unaffected"] for frame in measured) if complete else None
        observed = self._setting(action, latest)
        expected = (action.target if action.kind == "handover" else
                    prior["prior"] + action.value if action.kind == "power" else action.value)
        reference_c = prior["critical"]
        reference_u = prior["unaffected"]
        floor = (min(c["target"], reference_c + c["min_gain"]) if prior["reactive"] else reference_c
                 ) if reference_c is not None else None
        healthy = complete and all(
            frame["critical"] is not None and frame["unaffected"] is not None
            and frame["cells"][action.target]["online"]
            and (frame["cells"][action.target]["battery_j"] < 0
                 or frame["cells"][action.target]["battery_j"] >= c["energy_reserve_j"])
            for frame in measured
        )
        forced = (self.arm == "pilot" and c["pilot"]["force_verification_failure"]) or (
            self.arm == "feasibility" and c.get("force_verification_failure", False))
        passed = (
            healthy and observed == expected and floor is not None and reference_u is not None
            and critical >= floor and unaffected >= reference_u - c["loss_limit"] and not forced
        )
        if action.kind == "priority" and action.value == 2:
            passed = passed and unaffected >= .10
            if passed:
                self.fair_active = (prior["epoch"], action.target, prior["prior"])
        record.update(verification="pass" if passed else "breach", action=asdict(action),
                      critical=critical, unaffected=unaffected, complete=complete, forced=forced,
                      action_epoch=prior["epoch"], expected=expected, observed=observed)
        self.recent.append({"action": action_id(action), "outcome": "pass" if passed else "breach", "epoch": epoch})
        if passed or self.arm not in ROLLBACK:
            record["reason"] = "retained" if passed else "rollback_suppressed"
            return "none", NOOP, record
        if latest is None or latest["epoch"] < prior["epoch"] + 1 or (
            action.kind == "handover" and observed != expected
        ):
            record["reason"] = "rollback_infeasible_or_unconfirmed"
            return "none", NOOP, record
        restore = Action(
            action.kind, int(prior["prior"]) if action.kind == "handover" else action.target,
            action.subject, 0 if action.kind == "handover" else prior["prior"],
        )
        record.update(reason="rollback_requested", restore=asdict(restore))
        return "restore", restore, record

    def acknowledge(self, epoch, verb, action, status, before, after):
        if verb == "apply":
            self.last_change = epoch
            self.actions += 1  # Each attempted change consumes the configured action budget.
            if status in {"confirmed", "scheduled"} and self.pending is not None:
                self.pending.update(status=status, prior=before)
            else:
                self.pending = None
        elif verb == "restore":
            self.last_change = epoch
            if status in {"scheduled", "confirmed"}:
                self.restore_pending = {
                    "action": action,
                    "epoch": epoch,
                    "expected": action.target if action.kind == "handover" else action.value,
                    "deadline": epoch + self.c["verify_epochs"] + self.c["telemetry_delay_epochs"],
                }
            if status == "confirmed" and after != action.value:
                raise RuntimeError("Restoration acknowledgement differs from the saved value")
