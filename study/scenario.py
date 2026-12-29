"""Generate deterministic exogenous inputs without calling the simulator."""

import hashlib
import json
import math
import random
from pathlib import Path

FAMILIES = ("cell_outage", "cascade", "backhaul", "surge", "backup", "compound", "clean")
ORIGINAL_ARMS = ("B0", "B1", "B2", "B3", "B4", "P")
ARMS = (*ORIGINAL_ARMS, "R", "A")
ABLATIONS = ("A-point", "A-no-twin", "A-no-rollback", "A-zero-delay")
MODEL_PAIR = ("A", "A-alt")
LLM_ARTIFACT_KEYS = ("llm_model", "llm_model_sha256", "llm_runtime", "llm_endpoint", "llm_windows_bridge")
ACTIONS = ("power", "handover", "priority")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def validate(c):
    if c["family"] not in FAMILIES or c["cells"] not in range(3, 13):
        raise ValueError("Use a supported scenario family and 3–12 cells")
    positive_ints = (
        "seed", "ns_seed", "epoch_ms", "tick_ms", "epochs", "warmup_epochs", "fault_epoch",
        "users_per_cell", "packet_bytes", "backhaul_packets_per_tick", "history", "horizon",
        "verify_epochs", "max_actions", "max_users_per_target", "recovery_confirm_epochs",
        "recovery_cap_epochs",
    )
    for key in positive_ints:
        if type(c[key]) is not int or c[key] <= 0:
            raise ValueError(f"{key} must be a positive integer")
    for key in ("telemetry_delay_epochs", "max_age_epochs", "cooldown_epochs"):
        if type(c[key]) is not int or c[key] < 0:
            raise ValueError(f"{key} must be a nonnegative integer")
    for key in ("target", "forecast_threshold", "telemetry_drop_probability", "min_gain",
                "loss_limit", "benefit_buffer", "loss_buffer", "radio_efficiency"):
        if not 0 <= c[key] <= 1:
            raise ValueError(f"{key} must be in [0, 1]")
    for key in ("site_spacing_m", "packet_bytes", "bandwidth_hz", "carrier_hz", "critical_kbps",
                "ordinary_kbps", "critical_floor_kbps", "ordinary_floor_kbps", "delay_ceiling_ms",
                "power_step_db", "max_handover_distance_m", "base_watts", "backup_joules"):
        if not math.isfinite(c[key]) or c[key] <= 0:
            raise ValueError(f"{key} must be positive and finite")
    for key in ("energy_reserve_j", "speed_mps"):
        if not math.isfinite(c[key]) or c[key] < 0:
            raise ValueError(f"{key} must be nonnegative and finite")
    for key in ("power_dbm", "outage_dbm", "max_power_dbm", "forecast_bias", "surge_multiplier"):
        if not math.isfinite(c[key]):
            raise ValueError(f"{key} must be finite")
    if not 0 < c["ns_seed"] < 2**31 or c["users_per_cell"] < 3 or c["users_per_cell"] * c["cells"] > 256:
        raise ValueError("Invalid cell population or ns-3 seed")
    if c["epoch_ms"] % c["tick_ms"] or not 0 < c["reasoning_start"] <= c["warmup_epochs"]:
        raise ValueError("Use whole ticks and a valid controller start")
    if not c["warmup_epochs"] + 1 < c["fault_epoch"] or (
        c["fault_epoch"] + c["recovery_cap_epochs"] + c["recovery_confirm_epochs"] > c["epochs"]
    ):
        raise ValueError("The run must contain warm-up and the complete recovery window")
    if (not c["radio_efficiency"] or not c["outage_dbm"] < c["power_dbm"] <= c["max_power_dbm"]
            or c["surge_multiplier"] < 1 or c["packet_bytes"] > 1400):
        raise ValueError("Invalid RF, workload or packet-size configuration")
    if not set(c["actions"]) <= set(ACTIONS) or len(set(c["actions"])) != len(c["actions"]):
        raise ValueError("Invalid or duplicate action types")
    if c.get("protocol", 1) == 2:
        if (c.get("channel_condition") not in {"LOS", "NLOS", "Default"}
                or c["fault_min_epoch"] <= c["warmup_epochs"] + 1
                or c["fault_max_epoch"] < c["fault_min_epoch"]
                or c["fault_max_epoch"] + c["recovery_cap_epochs"] + c["recovery_confirm_epochs"] > c["epochs"]
                or not 0 < c["forecast_horizon"] < c["epochs"]
                or c["max_llm_calls"] < 1 or c["llm_timeout_seconds"] <= 0
                or c["llm_max_tokens"] < 1 or c["action_delay_epochs"] < 0
                or not 0 < c["calibration_coverage"] < 1 or c["llm_delay_multiplier"] < 0):
            raise ValueError("Invalid v2 timing, channel or calibration configuration")
    if "pilot" in c:
        pilot = c["pilot"]
        if (c["family"] != "cell_outage" or c["actions"] != ["power"] or c["max_actions"] != 1
                or not 1 <= pilot["target_cell"] < c["cells"]
                or not c["fault_epoch"] < pilot["apply_epoch"] <= c["epochs"] - c["verify_epochs"]
                or c["power_dbm"] + c["power_step_db"] > c["max_power_dbm"]):
            raise ValueError("Invalid one-action pilot settings")
    return c


def load_config(path, **overrides):
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    config.update({key: value for key, value in overrides.items() if value is not None})
    config["reasoning_start"] = config.get("reasoning_start", config["warmup_epochs"])
    return validate(config)


def generate(c):
    rng = random.Random(c["seed"])
    extended = c.get("protocol", 1) == 2
    if extended:
        # Center and a ring of neighbors; jitter site locations reproducibly.
        spacing = c["site_spacing_m"]
        cells = [[0.0, 0.0, 10.0]]
        for i in range(c["cells"] - 1):
            angle = 2 * math.pi * i / (c["cells"] - 1) + rng.uniform(-0.12, 0.12)
            radius = spacing * rng.uniform(0.90, 1.10)
            cells.append([round(radius * math.cos(angle), 4), round(radius * math.sin(angle), 4), 10.0])
        victim, second = rng.sample(range(c["cells"]), 2)
    else:
        cells = [[round(c["site_spacing_m"] * i, 4), 0, 10] for i in range(c["cells"])]
        victim, second = 0, 1
    users = []
    for site, (x, y, _) in enumerate(cells):
        for index in range(c["users_per_cell"]):
            side = 1 if site == 0 else -1
            offset = side * rng.uniform(0.15, 0.42) * c["site_spacing_m"]
            heading = rng.uniform(-math.pi, math.pi)
            # Keep some designated critical flows around the first surviving cell.
            critical = (site == victim and index % 2 == 0) or (site != victim and index == 0) if extended else (
                (site == 0 and index % 2 == 0) or (site == 1 and index == 0))
            rate = c["critical_kbps"] if critical else c["ordinary_kbps"]
            angle = rng.uniform(-math.pi, math.pi) if extended else 0
            dx = abs(offset) * math.cos(angle) if extended else offset
            dy = abs(offset) * math.sin(angle) if extended else rng.uniform(-25, 25)
            users.append({
                "home": site, "critical": critical, "unaffected": not critical if extended else site > 0 and not critical,
                "x": round(x + dx, 4), "y": round(y + dy, 4),
                "vx": round(c["speed_mps"] * math.cos(heading), 5),
                "vy": round(c["speed_mps"] * math.sin(heading), 5),
                "kbps": round(rate * rng.uniform(0.9, 1.1), 4),
                "phase": rng.random(),
            })
    fault = rng.randint(c["fault_min_epoch"], c["fault_max_epoch"]) if extended else c["fault_epoch"]
    precursor = rng.randint(4, 12) if extended else 2
    precursor_epoch = max(c["warmup_epochs"] + 1, fault - precursor)
    family = c["family"]
    events = []
    if family in ("cell_outage", "cascade"):
        events.append((fault, "cell_off", victim, 0))
    if family == "cascade":
        events.append((fault + 4, "cell_off", second, 0))
    if family in ("backhaul", "compound"):
        events.extend([(precursor_epoch, "backhaul", victim, 0.6), (fault, "backhaul", victim, 0)])
    if family == "surge":
        events.extend([(precursor_epoch, "surge", -1, 1.5), (fault, "surge", -1, c["surge_multiplier"])])
    if family in ("backup", "compound"):
        events.append((fault, "backup", victim, c["backup_joules"]))
    if family == "compound":
        events.extend([(fault + 3, "surge", -1, c["surge_multiplier"]),
                       (fault + 6, "cell_off", second, 0)])
    observation_rng = random.Random(c["seed"] ^ 0x6078)
    delivery = [
        None if observation_rng.random() < c["telemetry_drop_probability"]
        else epoch + c["telemetry_delay_epochs"]
        for epoch in range(1, c["epochs"] + 1)
    ]
    exogenous = {
        "cells": cells, "users": users, "events": sorted(events),
        "ns_seed": c["ns_seed"], "ns_run": c["seed"], "fault_epoch": fault,
        "victim_cell": victim, "secondary_cell": second,
    }
    physical_keys = ("epoch_ms", "tick_ms", "epochs", "packet_bytes", "bandwidth_hz", "carrier_hz",
                     "power_dbm", "outage_dbm", "backhaul_packets_per_tick", "base_watts",
                     "radio_efficiency")
    physical_config = {key: c[key] for key in physical_keys}
    physical_config["channel_condition"] = c.get("channel_condition", "LOS")
    identity = fingerprint({"family": family, "config": physical_config, "exogenous": exogenous})
    seed_group = fingerprint((c["ns_seed"], c["seed"]))
    bucket = int(seed_group[:8], 16) % 10
    split = "test" if bucket >= 8 else "validation" if bucket >= 6 else "train"
    if family == "compound" and split != "test":
        split = "reserved"  # Exclude this held-out family from fitting and validation.
    return {**exogenous, "delivery": delivery, "episode_id": identity, "seed_group": seed_group,
            "scenario_id": family,
            "split": "pilot" if "pilot" in c else split}


def write_input(path, c, episode):
    header = [
        c["ns_seed"], episode["ns_run"], c["epochs"], c["epoch_ms"], c["tick_ms"],
        c["packet_bytes"], c["bandwidth_hz"], c["carrier_hz"], c["power_dbm"], c["outage_dbm"],
        c["backhaul_packets_per_tick"], c["base_watts"], c["radio_efficiency"],
        c["max_power_dbm"], c["max_users_per_target"], c["max_handover_distance_m"],
        c["energy_reserve_j"], c["delay_ceiling_ms"],
        len(episode["cells"]), len(episode["users"]), len(episode["events"]),
        c.get("channel_condition", "LOS"),
    ]
    with Path(path).open("w", encoding="ascii", newline="\n") as out:
        for row in [header, *episode["cells"]]:
            print(*row, file=out)
        for user in episode["users"]:
            print(user["home"], int(user["critical"]), user["x"], user["y"], user["vx"],
                  user["vy"], user["kbps"], user["phase"], file=out)
        for event in episode["events"]:
            print(*event, file=out)
