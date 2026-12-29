"""Static and synthetic-record checks. This module has no simulator launcher."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze import paired, size_from_development
from controller import Action, Controller, NOOP
from models import Models, train
from scenario import ARMS, ORIGINAL_ARMS, FAMILIES, generate, load_config
from telemetry import Observation, recovery, snapshot
import json

CONFIG = Path(__file__).resolve().parent / "config"


class StubModel:
    def forecast(self, features):
        return [0.9, 500.0]

    def twin(self, features):
        return [0.85, 0.90] if features[-12] else [0.4, 0.92]

    def calibration_bounds(self):
        return 0, 0


def frame(epoch, cfg, episode, critical_receives):
    users = []
    for i, static in enumerate(episode["users"]):
        received = 30 if critical_receives or not static["critical"] else 0
        users.append(dict(epoch=epoch, id=i, cell=static["home"], connected=1, x=static["x"],
                          y=static["y"], offered=30, admitted=30, received=received,
                          delay_ms=10 if received else None, rsrp_dbm=-85, sinr_db=12))
    cells = [dict(epoch=epoch, id=i, online=1, backhaul=1, power_dbm=cfg["power_dbm"],
                  priority=0, battery_j=-1, energy_j=18, offered=120, admitted=120, users=4)
             for i in range(cfg["cells"])]
    return snapshot(epoch, users, cells, cfg, episode)


def controller_check():
    c = load_config(CONFIG / "pilot.json")
    episode = generate(c)
    assert episode == generate(c) and episode["split"] == "pilot"
    first = c["reasoning_start"]
    for arm in ORIGINAL_ARMS:
        controller = Controller(arm, c, episode, StubModel())
        verb, action, record = controller.tick(frame(first, c, episode, False))
        if arm == "B0":
            assert action == NOOP
            continue
        assert verb == "apply" and action.kind == "power"
        assert ("forecast" in record) == (arm in {"B2", "B4", "P"})
        assert ("screen" in record) == (arm in {"B3", "B4", "P"})
        controller.acknowledge(first, verb, action, "confirmed", 24, 27)
        for t in range(first + 1, first + c["verify_epochs"] + 1):
            obs = frame(t, c, episode, False)
            obs["cells"][action.target]["power_dbm"] = 27
            verb, restored, record = controller.tick(obs)
        assert record["verification"] == "breach"
        assert verb == ("none" if arm == "B4" else "restore")
        if arm != "B4":
            assert restored == Action("power", action.target, value=24)
            controller.acknowledge(t, verb, restored, "confirmed", 27, 24)
            _, _, confirmation = controller.tick(frame(t+1, c, episode, True))
            assert confirmation["reason"] == "rollback_confirmed" and confirmation["observed"] == 24

    proactive = Controller("P", c, episode, StubModel())
    verb, action, _ = proactive.tick(frame(first, c, episode, True))
    assert verb == "apply"
    proactive.acknowledge(first, verb, action, "confirmed", 24, 27)
    for t in range(first + 1, first + c["verify_epochs"] + 1):
        obs = frame(t, c, episode, True)
        obs["cells"][action.target]["power_dbm"] = 27
        verb, _, record = proactive.tick(obs)
    assert verb == "none" and record["verification"] == "pass"
    reactive = Controller("B3", c, episode, StubModel())
    assert reactive.tick(frame(first, c, episode, True))[1] == NOOP

    delayed = dict(c, telemetry_delay_epochs=2)
    delayed_episode = generate(delayed)
    observer = Observation(delayed)
    for t in range(1, 4):
        observer.update(frame(t, delayed, delayed_episode, True))
        assert (observer.latest() is not None) == (t >= 3)
    assert observer.latest()["epoch"] == 1
    assert len(observer.features(3)) == 24 * delayed["history"]

    frames = [frame(t, c, episode, t > c["fault_epoch"] + 2) for t in range(1, c["epochs"] + 1)]
    assert recovery(frames, c)["recovery_seconds"] == 1
    for label in FAMILIES:
        case = load_config(CONFIG / "study.json", family=label)
        assert generate(case) == generate(case)
        assert (generate(case)["events"] == []) == (label == "clean")
    c = load_config(CONFIG / "study.json")
    assert generate(c)["split"] in {"reserved", "test"}
    delayed = generate(dict(c, telemetry_delay_epochs=2, forecast_bias=0.2))
    assert delayed["episode_id"] == generate(c)["episode_id"]
    assert delayed["split"] == generate(c)["split"]


def model_check():
    c = load_config(CONFIG / "study.json")
    rows = []
    for i in range(6):
        for branch in (False, True):
            rows.append({
                "episode_id": str(i), "seed_group": str(i),
                "split": "validation" if i == 5 else "train",
                "pair": str(i), "action": {"kind": "power" if branch else "noop"},
                "features": [float(i % 3), 1.0, 1.0, 1.0, float(i) + 2, 1.0] + [0.0] * 18
                + [0.0] * (24 * (c["history"] - 1)),
                "action_features": [float(branch)] * 13, "risk": i % 2,
                "demand_kbps": 300 + 20 * i, "service": [0.8 if branch else 0.3, 0.9],
            })
    bundle = train(rows, c, folds=3)
    assert len(bundle["folds"]) == 5 and bundle["validation"]["forecast_brier"] >= 0
    with TemporaryDirectory() as directory:
        path = Path(directory) / "fits.json"
        path.write_text(json.dumps(bundle), encoding="utf-8")
        model = Models(path, c)
        no_change, changed = rows[:2]
        features = no_change["features"]
        f = model.forecast(features)
        assert 0 < f[0] < 1 and f[1] > 0
        assert model.twin(features + f + changed["action_features"])[0] > model.twin(
            features + f + no_change["action_features"]
        )[0]
        raw = Models(path, c, telemetry_only=True)
        assert raw.twin(features + changed["action_features"])[0] > raw.twin(
            features + no_change["action_features"]
        )[0]


def analysis_check():
    baseline = dict(recovery_seconds=4.0, recovered=True, unaffected_attainment=0.9,
                    critical_availability=0.6, verification_breaches=1, apply_requests=1)
    synthetic = {arm: deepcopy(baseline) for arm in ORIGINAL_ARMS}
    synthetic["P"].update(recovery_seconds=3.0, unaffected_attainment=0.89)
    report = paired({"a": ("compound", synthetic), "b": ("compound", synthetic)}, 2, 1000, 7)
    assert report["contrasts"]["P_minus_B1_recovery_seconds"]["estimate"] == -1
    assert report["primary_joint_criterion_met"]
    enhanced = {arm: dict(baseline, critical_deficit_seconds=5.) for arm in ARMS}
    enhanced["A"].update(critical_deficit_seconds=3., unaffected_attainment=.89)
    report = paired({"a": ("compound", enhanced), "b": ("compound", enhanced)}, 5, 1000, 7)
    assert report["contrasts"]["A_minus_R_deficit_seconds"]["estimate"] == -2
    assert report["primary_joint_criterion_met"]
    enhanced["P"]["critical_deficit_seconds"] = 4.
    for metrics in enhanced.values():
        metrics["protected_time_mean"] = metrics["unaffected_attainment"]
    report = paired({"a": ("compound", enhanced), "b": ("compound", enhanced)}, 5, 1000, 7,
                    primary_pair=("P", "B2"))
    assert report["contrasts"]["P_minus_B2_deficit_seconds"]["estimate"] == -1
    assert report["primary_joint_criterion_met"]
    assert "secondary_holm_p_value" in report["contrasts"]["A_minus_R_deficit_seconds"]
    for arm in enhanced.values():
        arm["protected_time_mean"] = arm["unaffected_attainment"]
    assert size_from_development({"a": ("compound", enhanced), "b": ("compound", enhanced)}, 1., 5.)["recommended_per_family"] == 6


def enhanced_check():
    from audit_labels import audit
    from audit_validation import joint_sample_size
    from freeze_protocol import freeze, verify
    from run import digest
    from planner import Planner, action_id, validate_plan
    from campaign import build_matrix, build_validation_matrix
    from scenario import fingerprint

    c = load_config(CONFIG / "llm-study.json")
    ep = generate(c)
    assert ep == generate(c) and c["fault_min_epoch"] <= ep["fault_epoch"] <= c["fault_max_epoch"]
    class FakeModel(StubModel):
        def twin(self, features):
            return [0.4, .95] if features[-13] else [.85, .94]
    class FakeClient:
        def request(self, context):
            ids = [option["id"] for option in context["candidates"]]
            return {"status": "valid", "elapsed_seconds": 1.1,
                    "plan": {"ranked_action_ids": [ids[0]], "strategy": "restore_coverage",
                             "replan_on": "risk_change", "reason": "valid fixture"}}
    planner = Planner(c, FakeClient())
    controller = Controller("A", c, ep, FakeModel(), planner=planner)
    first = c["reasoning_start"]
    healthy = frame(first, c, ep, True)
    verb, action, record = controller.tick(healthy)
    assert verb == "none" and action == NOOP and record["llm_pending_until"] == first + 3
    controller.acknowledge(first, verb, action, "noop", None, None)
    for t in range(first+1, first+4):
        verb, action, record = controller.tick(frame(t, c, ep, True))
        if t < first+3:
            assert verb == "none"
        else:
            assert verb == "apply" and record["llm_choice"] == action_id(action)
    assert controller.llm_calls == 1
    try:
        validate_plan({"ranked_action_ids": ["invalid"], "strategy": "observe", "replan_on": "none", "reason": "x"}, ["noop"])
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid LLM action ID accepted")
    jobs = build_matrix(c)
    counts = {stage: sum(j["stage"] == stage for j in jobs) for stage in {j["stage"] for j in jobs}}
    assert counts == {"development": 300, "prefix": 60, "nominal": 210, "diagnostics": 42,
                      "robustness": 126, "ablation": 42, "alternate": 42, "scale": 42}
    assert all(j["config"]["family"] != "compound" for j in jobs if j["stage"] in {"development", "prefix"})
    assert sum(j.get("batch") == "initial" for j in jobs) == 60
    assert all(j["arms"] == ["A", "A-alt"] for j in jobs if j["stage"] == "alternate")
    assert sum(j["config"]["telemetry_delay_epochs"] == 1 for j in jobs if j["stage"] == "development") == 60
    validation_jobs = build_validation_matrix(c)
    assert len(validation_jobs) == 24 and all(j["split"] == "validation" for j in validation_jobs)
    assert {j["config"]["seed"] for j in validation_jobs}.isdisjoint(j["config"]["seed"] for j in jobs)
    assert {j["config"]["family"] for j in validation_jobs if len(j["arms"]) == 8} == {
        "cell_outage", "backhaul", "cascade", "clean"
    }
    assert sum(len(j["arms"]) for j in validation_jobs) == 112
    estimates = joint_sample_size({"backhaul": [(0., 0.), (10., 20.), (-10., -20.), (0., 0.)]},
                                  delta=1., margin=5., expected_harm=0.)
    assert estimates["recommended_per_family"] > 30
    assert estimates["per_family_with_double_compound_variance"] > estimates["recommended_per_family"]
    assert all(max(j["epochs"]) + max(c["horizon"], c["forecast_horizon"]) <= c["epochs"]
               for j in jobs if j["mode"] == "replay")

    # Fully synthetic development rows verify model selection, serialized trees,
    # independent episode calibration and usable bounds without a simulation.
    rows = []
    for i in range(44):
        for kind in ("noop", "power"):
            branch = kind == "power"
            features = list(map(float, [i % 6 / 6, 1, .8, 1, 350+i, 1] + [0] * 18)) * c["history"]
            a = [float(not branch), float(branch), 0., 0., 3. if branch else 0.] + [0.] * 8
            rows.append({"episode_id": str(i), "seed_group": str(i), "pair": str(i),
                         "split": "train" if i < 20 else "validation", "action": {"kind": kind},
                         "features": features, "action_features": a, "risk": i % 2,
                         "demand_kbps": 300 + i, "service": [.8 if branch else .3, .9]})
    bundle = train(rows, c, 3)
    assert bundle["protocol"] == 2 and bundle["calibration"]["twin_forecast"]["usable"]
    assert "selection" in bundle and "robust_weights" in bundle
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        path = directory / "fits.json"
        label_fixture = directory / "synthetic-labels.json"
        label_fixture.write_text(json.dumps(rows), encoding="utf-8")
        path.write_text(json.dumps({**bundle, "input_labels": {str(label_fixture): digest(label_fixture)}}),
                        encoding="utf-8")
        model = Models(path, c)
        assert max(model.calibration_bounds()) <= 1
        probe = rows[0]["features"] + model.forecast(rows[0]["features"]) + rows[0]["action_features"]
        assert len(model.twin(probe)) == 2 and model.supported(probe)
        matrix = {"jobs": jobs, "sha256": fingerprint(jobs)}
        manifest = directory / "manifest.json"
        manifest.write_text(json.dumps(matrix), encoding="utf-8")
        report = audit(matrix, directory / "unrun", "development", "initial")
        assert report["jobs"] == {"unstarted": 60} and report["total_labels"] == 0
        job = next(j for j in jobs if j.get("batch") == "initial")
        saved = directory / "saved" / job["stage"] / job["id"]
        anchor = saved / "anchor"
        anchor.mkdir(parents=True)
        ep_fixture = generate(job["config"])
        point = job["epochs"][0]
        frames = [{"epoch": t} for t in range(1, point + 1)]
        manifest_fixture = {"status": "complete", "episode_id": job["episode_id"], "split": job["split"],
                            "config_sha256": fingerprint(job["config"]), "seed_group": ep_fixture["seed_group"]}
        (anchor / "manifest.json").write_text(json.dumps(manifest_fixture), encoding="utf-8")
        (anchor / "config.json").write_text(json.dumps(job["config"]), encoding="utf-8")
        (anchor / "telemetry.jsonl").write_text("\n".join(map(json.dumps, frames)), encoding="utf-8")
        label = {"episode_id": job["episode_id"], "split": job["split"], "seed_group": ep_fixture["seed_group"],
                 "pair": "fixture", "epoch": point, "risk": 1, "action": {"kind": "noop"},
                 "prefix_sha256": fingerprint(frames)}
        labels = saved / "labels.jsonl"
        labels.write_text(json.dumps(label), encoding="utf-8")
        (saved / "replay-summary.json").write_text(json.dumps(
            {"status": "complete", "labels_sha256": digest(labels)}), encoding="utf-8")
        (saved / "branch-status.json").write_text("[]", encoding="utf-8")
        report = audit(matrix, directory / "saved", "development", "initial")
        assert report["jobs"] == {"complete": 1, "unstarted": 59} and report["total_labels"] == 1
        assert report["details"][0]["missing_noop_epochs"] == job["epochs"][1:]
        assert report["no_action_risk_by_split"][job["split"]] == {"positive": 1}
        binary_fixture = directory / "synthetic-binary"
        binary_fixture.write_bytes(b"static binary digest fixture")
        settings = {"margin_pp": 5., "draws": 10000, "seed": 18753}
        alternate = {"alias": "synthetic-alternate-model", "sha256": "b" * 64}
        readiness = directory / "readiness.json"
        report = {"ready_to_freeze": True, "models_sha256": digest(path), "margin_pp": 5.,
                  "primary": {"alias": c["llm_model"], "sha256": c["llm_model_sha256"], "runtime": c["llm_runtime"]},
                  "sizing": {"recommended_per_family": 30}, "validation_manifest_sha256": fingerprint(validation_jobs)}
        readiness.write_text(json.dumps(report), encoding="utf-8")
        frozen = freeze(manifest, path, binary_fixture, settings, alternate, readiness)
        assert frozen["readiness"]["sha256"] == digest(readiness)
        readiness.write_text(json.dumps({**report, "ready_to_freeze": False}), encoding="utf-8")
        try:
            freeze(manifest, path, binary_fixture, settings, alternate, readiness)
        except ValueError as error:
            assert "passing independent validation" in str(error)
        else:
            raise AssertionError("Protocol freeze accepted a failed readiness audit")
        lock = directory / "lock.json"
        lock.write_text(json.dumps(frozen), encoding="utf-8")
        assert len(verify(lock, manifest, path, binary_fixture)["nominal_episodes"]) == 210
        path.write_text("changed model bundle", encoding="utf-8")
        try:
            verify(lock, manifest, path, binary_fixture)
        except ValueError as error:
            assert "models_sha256" in str(error)
        else:
            raise AssertionError("Protocol verification accepted a changed model bundle")


if __name__ == "__main__":
    controller_check()
    model_check()
    analysis_check()
    enhanced_check()
    print("Scenario determinism, original and enhanced policies, delayed planner, rollback, models, matrix and paired analysis passed.")

