"""Simulator protocol decoding, delayed observations and measured endpoints."""

from collections import defaultdict
import math
from statistics import mean


UE_FIELDS = (
    "epoch", "id", "cell", "connected", "x", "y", "offered", "admitted", "received",
    "delay_ms", "rsrp_dbm", "sinr_db", "on_time",
)
CELL_FIELDS = (
    "epoch", "id", "online", "backhaul", "power_dbm", "priority", "battery_j", "energy_j",
    "offered", "admitted", "users",
)


def number(value):
    try:
        return int(value)
    except ValueError:
        result = float(value)
        return result if math.isfinite(result) else None


def decode(fields, values):
    if len(values) != len(fields):
        raise ValueError(f"Unexpected telemetry width {len(values)} for {fields}")
    return dict(zip(fields, map(number, values), strict=True))


def average(values):
    valid = [value for value in values if value is not None]
    return mean(valid) if valid else None


def snapshot(epoch, users, cells, c, episode):
    if [u["id"] for u in users] != list(range(len(episode["users"]))) or [
        site["id"] for site in cells
    ] != list(range(len(episode["cells"]))):
        raise ValueError("Missing or out-of-order telemetry records")
    conversion = c["packet_bytes"] * 8 / c["epoch_ms"]
    counts = {"critical": [0, 0], "unaffected": [0, 0]}
    for obs, static in zip(users, episode["users"], strict=True):
        obs["critical"] = static["critical"]
        obs["unaffected"] = static["unaffected"]
        obs["goodput_kbps"] = obs["received"] * conversion
        floor = c["critical_floor_kbps"] if obs["critical"] else c["ordinary_floor_kbps"]
        obs["service"] = None if not obs["offered"] else int(
            obs["goodput_kbps"] >= floor and obs["delay_ms"] is not None
            and obs["delay_ms"] <= c["delay_ceiling_ms"]
        )
        cohort = "critical" if obs["critical"] else "unaffected" if obs["unaffected"] else None
        if cohort and obs["service"] is not None:
            counts[cohort][0] += obs["service"]
            counts[cohort][1] += 1
    return {
        "epoch": epoch, "measurement_ms": epoch * c["epoch_ms"],
        "receipt_epoch": episode["delivery"][epoch - 1], "users": users, "cells": cells,
        "critical": counts["critical"][0] / counts["critical"][1] if counts["critical"][1] else None,
        "unaffected": counts["unaffected"][0] / counts["unaffected"][1] if counts["unaffected"][1] else None,
        "counts": counts,
        "demand_kbps": sum(u["offered"] for u in users if u["critical"]) * conversion,
    }


class Observation:
    def __init__(self, config):
        self.config = config
        self.pending = defaultdict(list)
        self.received = {}

    def update(self, frame):
        epoch = frame["epoch"]
        receipt = frame["receipt_epoch"]
        if receipt is not None:
            if receipt < epoch:
                raise ValueError("Telemetry cannot arrive before its measurement")
            self.pending[receipt].append(frame)
        for available in self.pending.pop(epoch, []):
            self.received[available["epoch"]] = available

    def latest(self):
        return self.received[max(self.received)] if self.received else None

    def features(self, epoch):
        # A fixed-size vector per epoch carries a value and an explicit availability bit.
        result = []
        for time in range(epoch - self.config["history"] + 1, epoch + 1):
            frame = self.received.get(time)
            if frame is None:
                result.extend([0.0, 0.0] * 12)
                continue
            cells = frame["cells"]
            critical = [u for u in frame["users"] if u["critical"]]
            energy = [site["battery_j"] for site in cells if site["battery_j"] >= 0]
            extended = self.config.get("protocol", 1) == 2
            load = max(site["offered"] for site in cells)
            users = max(site["users"] for site in cells)
            demand = frame["demand_kbps"]
            if extended:
                capacity = self.config["backhaul_packets_per_tick"] * self.config["epoch_ms"] / self.config["tick_ms"]
                load /= capacity
                users /= self.config["max_users_per_target"]
                demand /= max(1, len(critical))
            features = [
                frame["critical"], frame["unaffected"], demand,
                mean(site["online"] for site in cells), min(site["backhaul"] for site in cells),
                mean(site["power_dbm"] for site in cells), mean(site["priority"] for site in cells),
                min(energy) if energy else None, users, load,
                average(u["rsrp_dbm"] for u in critical), average(u["sinr_db"] for u in critical),
            ]
            for value in features:
                result.extend((float(value) if value is not None else 0.0, float(value is not None)))
        return result


def recovery(frames, c, episode=None):
    cap = c["recovery_cap_epochs"]
    # The disruption occurs at the boundary. The next row is the first fully exposed interval.
    first = (episode["fault_epoch"] if episode else c["fault_epoch"]) + 1
    by_epoch = {frame["epoch"]: frame for frame in frames}
    window = c["recovery_confirm_epochs"]
    elapsed = None
    for start in range(first, first + cap + 1):
        values = [by_epoch[epoch]["critical"] for epoch in range(start, start + window)]
        if all(value is not None and value >= c["target"] for value in values):
            elapsed = start - first
            break
    horizon = [by_epoch[epoch] for epoch in range(first, first + cap)]
    result = {
        "recovery_seconds": (cap if elapsed is None else elapsed) * c["epoch_ms"] / 1000,
        "recovered": elapsed is not None,
        "critical_deficit_seconds": sum(1 - (f["critical"] or 0) for f in horizon) * c["epoch_ms"] / 1000,
    }
    if episode is not None:
        final = max((event[0] for event in episode["events"]), default=first - 1) + 1
        final_cap = max(0, first + cap - final)
        final_recovery = next((t - final for t in range(final, final + final_cap + 1)
                               if all(by_epoch[e]["critical"] is not None and
                                      by_epoch[e]["critical"] >= c["target"]
                                      for e in range(t, t + window))), None)
        result["last_shock_recovery_seconds"] = (final_cap if final_recovery is None else final_recovery) * c["epoch_ms"] / 1000
        result["last_shock_recovered"] = final_recovery is not None
    for cohort, name in (("critical", "critical_availability"), ("unaffected", "unaffected_attainment")):
        attained = sum(frame["counts"][cohort][0] for frame in horizon)
        eligible = sum(frame["counts"][cohort][1] for frame in horizon)
        result[name] = attained / eligible if eligible else None
    result["protected_time_mean"] = average(frame["unaffected"] for frame in horizon)
    goodput = sorted(u["goodput_kbps"] for frame in horizon for u in frame["users"] if u["offered"])
    result["p05_goodput_kbps"] = goodput[max(0, math.ceil(0.05 * len(goodput)) - 1)] if goodput else None
    delays = sorted(u["delay_ms"] for frame in horizon for u in frame["users"] if u["delay_ms"] is not None)
    result["p95_epoch_user_mean_delay_ms"] = delays[max(0, math.ceil(.95 * len(delays)) - 1)] if delays else None
    users = defaultdict(list)
    for frame in horizon:
        for user in frame["users"]:
            if user["offered"]:
                users[user["id"]].append(user["goodput_kbps"])
    rates = [mean(values) for values in users.values()]
    squares = sum(rate * rate for rate in rates)
    result["jain_user_goodput_fairness"] = sum(rates)**2 / (len(rates) * squares) if squares else None
    if c["family"] == "clean":
        result.update(recovery_seconds=None, recovered=None, last_shock_recovery_seconds=None, last_shock_recovered=None)
    return result
