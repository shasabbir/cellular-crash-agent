"""No launches. Replay recorded observations through Python, check static fixtures."""

import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pipeline
import numpy as np
from capacity import NOOP, assess, cut, encode, exact, label, menu, state
from design import (
    ABL,
    ARMS,
    LEGACY,
    ROOT,
    fingerprint,
    matrix,
    read,
    registry,
    save,
    scenario,
    sha,
)
from episode import cmd, paired, run
from inference import block, bootstrap, data, tail
from learning import diagnostics, fit, load, persist, ppo
from models import Models
from policy import policy
from telemetry import Observation


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jobs = matrix()
        cls.c, cls.e = scenario(next(j for j in cls.jobs if j["stage"] == "nominal"))
        cls.legacy = Models(LEGACY, cls.c)
        root = ROOT / "runs/final-campaign/nominal"
        cls.folder = next(iter(sorted(root.glob("cascade-*/P"))))
        cls.frames = run.read_rows(cls.folder / "telemetry.jsonl")

    def test_matrix(self):
        j = registry(self.jobs)
        import gzip, json
        from design import V5

        with gzip.open(V5 / "matrix.json.gz", "rt") as source:
            self.assertEqual(j, json.load(source))
        self.assertEqual(len(j), 3778)
        self.assertEqual(len(matrix(180)), 4058)
        self.assertEqual(
            sum(len(x["arms"]) for x in j if x["stage"] == "nominal"), 8820
        )
        for stage in ["scale19", "short19", "pilot19"]:
            c, e = scenario(next(x for x in j if x["stage"] == stage))
            self.assertEqual(len(e["users"]), 152)
            self.assertEqual(len({tuple(s) for s in e["cells"]}), 19)
            self.assertEqual(
                sum(math.dist(s, e["cells"][0]) < 250 for s in e["cells"]), 7
            )

    def test_cut(self):
        self.assertEqual(cut([], [], [])["flow"], 0)
        self.assertEqual(cut([19], [0], [[0]])["shortfall"], 19)
        self.assertEqual(cut([19, 13], [25, 25], [[0], [0]])["shortfall"], 7)
        self.assertEqual(cut([19], [10, 10], [[0, 1]])["shortfall"], 0)
        self.assertFalse(exact([19], [10, 10], [[0, 1]]))
        for n in range(21):
            d, c, links = [19, 13], [n, 32 - n], [[0, 1], [1]]
            if exact(d, c, links):
                self.assertEqual(cut(d, c, links)["shortfall"], 0)
        f = dict(
            self.frames[10],
            cells=[dict(s, battery_j=0) for s in self.frames[10]["cells"]],
        )
        self.assertEqual(assess(f, self.c, self.e)["flow"], 0)

    def test_legacy(self):
        # Replay historical controller decisions only. No new network observations.
        for arm in ("P", "B2M", "B2"):
            p = self.folder.parent / arm
            c = read(p / "config.json")
            e = read(p / "exogenous.json")
            c["profile"] = ""
            ctrl = policy("P4" if arm == "P" else arm, c, e, self.legacy, None, {})
            for f, d in zip(
                run.read_rows(p / "telemetry.jsonl"),
                run.read_rows(p / "decisions.jsonl"),
                strict=True,
            ):
                v, a, r = ctrl.tick(f)
                x = d["execution"]
                self.assertEqual((v, vars(a) if v != "none" else None), cmd(d))
                ctrl.acknowledge(f["epoch"], v, a, x["status"], x["before"], x["after"])

    def test_b2m_port_full_archive(self):
        # Exercise the actual transfer code, bypassing the nominal factory shortcut.
        from policy import MatchedPort

        folders = sorted((ROOT / "runs/final-campaign/nominal").glob("*/B2M"))
        self.assertEqual(len(folders), 350)
        for p in folders:
            c = dict(read(p / "config.json"), profile="transfer-check")
            e = read(p / "exogenous.json")
            ctrl = policy("B2M", c, e, self.legacy, None, {})
            self.assertIsInstance(ctrl, MatchedPort)
            frames = run.read_rows(p / "telemetry.jsonl")
            self.assertEqual(len(frames), c["epochs"])
            for f, d in zip(frames, run.read_rows(p / "decisions.jsonl"), strict=True):
                v, a, r = ctrl.tick(f)
                self.assertEqual(
                    (v, vars(a) if v != "none" else None), cmd(d), (p, f["epoch"])
                )
                self.assertEqual(r["reason"], d["reason"], (p, f["epoch"]))
                x = d["execution"]
                ctrl.acknowledge(f["epoch"], v, a, x["status"], x["before"], x["after"])

    def test_replay(self):
        none = dict(execution=dict(verb="none"))
        self.assertIsNone(paired(([1], [none]), ([1], [none])))
        with self.assertRaises(ValueError):
            paired(([1], [none]), ([2], [none]))
        self.assertEqual(
            paired(([1], [none]), ([1], [dict(execution=dict(verb="apply"))])), 1
        )

    def test_scheduled_is_not_observed(self):
        from episode import observed_changes

        command = dict(
            epoch=1,
            action=dict(kind="handover", subject=0, target=1),
            execution=dict(verb="apply", status="scheduled"),
        )

        def frame(b):
            return dict(
                cells=[{}, dict(online=True)], users=[dict(cell=b, connected=1)]
            )

        self.assertEqual(observed_changes([frame(0), frame(0)], [command], 3), [])
        self.assertEqual(
            observed_changes([frame(0), frame(1)], [command], 3), ["handover"]
        )

    def test_events_and_floor(self):
        from evidence import check_schedule
        from learning import score_menu
        from types import SimpleNamespace

        e = read(self.folder / "exogenous.json")
        check_schedule(self.folder, self.c, e)
        with self.assertRaises(ValueError):
            check_schedule(self.folder, self.c, dict(e, events=[]))
        y = np.array([[0.3, 0.12, 0.0, 0.3], [0.9, 0.09, 0.0, 0.9]])
        model = SimpleNamespace(buffer={"debt": 0.01})

        def screen():
            return score_menu(
                model,
                y,
                np.repeat(y[None, :, :], 32, axis=0),
                [True, True],
                ["noop", "debt"],
                [0, 0],
                "V5",
                1,
                self.c,
            )

        self.assertFalse(screen()[1][1]["allowed"])
        y[1, 1] = 0.15
        self.assertTrue(screen()[1][1]["allowed"])
        self.assertEqual(np.argmax(screen()[0]), 1)

    def test_stats(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0])
        self.assertAlmostEqual(tail(x), (11 + 1) / 1.1)
        a = np.zeros((6, 30, 2, 2))
        a[:, :, 1, 0] = 1
        a[:, :, 0, 1] = 0.5
        self.assertTrue(np.allclose(block(a), [-1, -1, -50]))
        self.assertTrue(np.allclose(bootstrap(a, 101, 8), [-1, -1, -50]))
        with self.assertRaises(ValueError):
            data([], "B2", 30)

    def test_train(self):
        obs = Observation(self.c)
        for f in self.frames[:12]:
            obs.update(f)
        x, _ = state(obs, 12, self.c, self.e)
        actions = [NOOP] + menu(obs.latest(), self.c, self.e)[:2]

        def rows(split, n):
            return [
                dict(
                    x=x,
                    z=encode(a, obs.latest(), self.e),
                    kind=label(a),
                    prob=1,
                    restore_risk=0.0,
                    split=split,
                    group=split + str(i),
                    pair=split + str(i),
                    prefix="ok",
                    forecast=[i % 2, 420, 1, 0, 1, 0, 0],
                    outcome=[0.5 + 0.1 * j, 0.8, 0, 0.5],
                )
                for i in range(n)
                for j, a in enumerate(actions)
            ]

        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            sel = rows("select", 10)
            model = fit(rows("fit", 40), sel, p)
            model.calibrate(sel, rows("calibrate", 32))
            persist(p / "model", model)
            m = load(p / "model", sha(p / "model"))
            self.assertEqual(diagnostics(m, sel)["seed_groups"], 10)
            for name in set(ARMS + ABL + ["tune-" + str(i) for i in range(12)]):
                ctrl = policy(name, self.c, self.e, self.legacy, m, {})
                for f in self.frames[:30]:
                    v, a, r = ctrl.tick(f)
                    if v != "none":
                        ctrl.acknowledge(f["epoch"], v, a, "rejected", 0, 0)
            for j in self.jobs:
                if (
                    j["stage"] == "stress"
                    and j["family"] == "cascade"
                    and j["index"] == 0
                ):
                    c, e = scenario(j)
                    ctrl = policy("V5", c, e, self.legacy, m, {})
                    for f, t in zip(self.frames[:32], e["delivery"]):
                        v, a, r = ctrl.tick(dict(f, receipt_epoch=t))
                        if v != "none":
                            ctrl.acknowledge(f["epoch"], v, a, "rejected", 0, 0)
            fixture = [(np.eye(2), np.array([1.0, 0.0]))] * 10
            ppo(fixture, 771, p, 2)
            resume = ppo(fixture, 771, p, 4)
            (p / "restart").mkdir()
            self.assertTrue(np.array_equal(resume, ppo(fixture, 771, p / "restart", 4)))

    def test_profiles_and_labels(self):
        from episode import sample, pilot
        import random
        from design import PILOTS, STRESS

        for j in self.jobs:
            if j["stage"] in PILOTS:
                c, e = scenario(j)
                key = fingerprint(c)
                pilot(c, e, j)
                self.assertEqual(key, fingerprint(c))
            elif j["stage"] == "stress" and j["index"] == 0:
                c, e = scenario(j)
                self.assertIn(c["profile"], STRESS)
                self.assertTrue(
                    all(t is None or t >= i for i, t in enumerate(e["delivery"], 1))
                )
                self.assertTrue(all(0 <= t < c["epochs"] for t, *_ in e["events"]))
        actions = menu(self.frames[10], self.c, self.e)
        selected = sample(actions, random.Random(413))
        self.assertEqual(selected[0], (NOOP, 1.0))
        for a, p in selected[1:]:
            self.assertAlmostEqual(p * sum(label(b) == label(a) for b in actions), 1.0)

    def test_aged_and_offline_restore(self):
        from controller import Action

        for age in [0, 2, 4]:
            c = dict(self.c, profile="delay", telemetry_delay_epochs=age)
            ctrl = policy("B2M", c, self.e, self.legacy, None, {})
            for i, f in enumerate(self.frames[:8], 1):
                _, _, r = ctrl.tick(dict(f, receipt_epoch=i + age))
                if i <= age:
                    self.assertIsNone(r["measurement_epoch"])
                else:
                    self.assertEqual(r["measurement_epoch"], i - age)
            ctrl.restore_pending = dict(
                action=Action("power", 0, value=24), epoch=8, expected=24, deadline=14
            )
            frame = self.frames[8]
            cells = [dict(s, online=0, power_dbm=24) for s in frame["cells"]]
            _, _, r = ctrl.tick(dict(frame, cells=cells, receipt_epoch=9))
            self.assertEqual(r["reason"], "rollback_target_offline")

    def test_heldout_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with self.assertRaises(FileNotFoundError):
                pipeline.run_batch(root, self.jobs, "seal", "heldout", 1)
            with self.assertRaises(FileNotFoundError):
                pipeline.run_batch(root, self.jobs, "seal", "fit", 1)

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            j = self.jobs[0]
            p = pipeline.folder(root, j)
            save(p / "record", {"seed": 1})
            r = dict(
                job=fingerprint(j),
                seal="a",
                exit_code=0,
                files={"record": sha(p / "record")},
            )
            r["digest"] = fingerprint(r)
            save(p / "complete.json", r)
            self.assertTrue(pipeline.receipt(root, j, "a"))
            save(p / "record", {"seed": 2})
            with self.assertRaises(ValueError):
                pipeline.receipt(root, j, "a")
            with self.assertRaises(FileNotFoundError):
                pipeline.frozen(root, self.jobs, "a")

    def test_backup_roundtrip(self):
        from backup import export
        from design import ROOT
        import tarfile

        j = self.jobs[0]
        with tempfile.TemporaryDirectory(dir=ROOT / ".work") as td:
            base = Path(td)
            root = base / "campaign"
            p = pipeline.folder(root, j)
            save(p / "record", j)
            save(root / "jobs.json", [j])
            meta = {"jobs": sha(root / "jobs.json")}
            seal = fingerprint(meta)
            save(root / "design.json", dict(seal=seal, inputs=meta))
            r = dict(
                job=fingerprint(j),
                seal=seal,
                exit_code=0,
                files={"record": sha(p / "record")},
            )
            r["digest"] = fingerprint(r)
            save(p / "complete.json", r)
            s = dict(
                seal=seal, stage=j["stage"], outputs={}, receipts={j["id"]: r["digest"]}
            )
            s["checksum"] = fingerprint(s)
            save(root / "stages" / (j["stage"] + ".json"), s)
            save(root / "logs" / "fixture.json", {})
            dest = base / "fixture.tar.gz"
            export(root, j["stage"], dest)
            self.assertEqual(read(str(dest) + ".json")["sha256"], sha(dest))
            with tarfile.open(dest) as archive:
                archive.extractall(base / "restore", filter="data")
            pipeline.validate_chain(
                base / "restore" / root.relative_to(ROOT), [j["stage"]], [j], seal, True
            )


if __name__ == "__main__":
    with (
        patch.object(
            run, "simulation", side_effect=AssertionError("simulation forbidden")
        ),
        patch.object(
            run, "Checkpoint", side_effect=AssertionError("simulation forbidden")
        ),
    ):
        unittest.main(verbosity=2)
