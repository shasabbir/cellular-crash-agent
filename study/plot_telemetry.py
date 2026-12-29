"""Plot telemetry and export a small, source-linked sanity sample without running ns-3."""

import argparse
import csv
import json
from pathlib import Path

from run import digest, read_rows, write_json


def plot_run(run, output, sample, ue):
    from matplotlib import use
    use("Agg")
    from matplotlib import pyplot as plt

    trace = run / "telemetry.jsonl"
    frames = read_rows(trace)
    if not frames or ue not in {user["id"] for user in frames[0]["users"]}:
        raise ValueError("Choose a UE present in the saved telemetry")
    users = [next(user for user in frame["users"] if user["id"] == ue) for frame in frames]
    times = [frame["measurement_ms"] / 1000 for frame in frames]
    cells = [site["id"] for site in frames[0]["cells"]]
    config = json.loads((run / "config.json").read_text(encoding="utf-8"))
    stage = [row for row in read_rows(run / "decisions.jsonl") if row["execution"]["verb"] in {"apply", "restore"}]
    fig, (radio, service, load, association) = plt.subplots(4, 1, sharex=True, figsize=(9, 9), layout="constrained")
    fig.suptitle(f"5G NR feasibility telemetry | UE {ue}")
    signal = radio.twinx()
    radio.plot(times, [user["rsrp_dbm"] for user in users], color="#176373", label="RSRP")
    signal.plot(times, [user["sinr_db"] for user in users], color="#96582e", linestyle="--", label="SINR")
    radio.set_ylabel("RSRP (dBm)", color="#176373")
    signal.set_ylabel("SINR (dB)", color="#96582e")
    service.plot(times, [user["goodput_kbps"] for user in users], color="#214a77")
    floor = config["critical_floor_kbps"] if users[0]["critical"] else config["ordinary_floor_kbps"]
    service.axhline(floor, color="#8d3d3a", linestyle=":", label="Service floor")
    service.set_ylabel("Goodput (kb/s)")
    service.legend(loc="lower right")
    for site_id in cells:
        line, = load.plot(times, [frame["cells"][site_id]["admitted"] for frame in frames], label=f"Cell {site_id}")
        load.plot(times, [frame["cells"][site_id]["offered"] for frame in frames], color=line.get_color(), linestyle=":")
    load.set_ylabel("Packets / epoch")
    load.set_title("Transport load (solid admitted, dotted offered)", loc="left", fontsize=10)
    load.legend(loc="upper right", ncol=min(3, len(cells)))
    association.step(times, [user["cell"] if user["connected"] else -1 for user in users], where="post", color="#4b3268")
    association.set_yticks([-1, *cells], ["Detached", *map(str, cells)])
    association.set_ylabel("Serving cell")
    association.set_xlabel("Simulation time (s)")
    for axis in (radio, service, load, association):
        axis.grid(axis="y", alpha=.24)
        for row in stage:
            moment = row["epoch"] * config["epoch_ms"] / 1000
            axis.axvline(moment, color="#6a6272", linewidth=.8, alpha=.65)
            if axis is radio:
                axis.text(moment, .97, row["execution"]["verb"].capitalize(), transform=axis.get_xaxis_transform(),
                          va="top", ha="center", fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)
    sample.parent.mkdir(parents=True, exist_ok=True)
    keys = ("id", "cell", "connected", "rsrp_dbm", "sinr_db", "goodput_kbps", "delay_ms", "offered", "admitted", "received", "service")
    with sample.open("x", newline="", encoding="utf-8") as stream:
        rows = csv.writer(stream)
        rows.writerow(("measurement_ms", "receipt_epoch", *keys))
        for frame, user in zip(frames, users, strict=True):
            rows.writerow((frame["measurement_ms"], frame["receipt_epoch"], *(user[key] for key in keys)))
    write_json(sample.with_suffix(".json"), {"trace": str(trace), "trace_sha256": digest(trace), "ue": ue, "rows": len(frames),
        "figure_sha256": digest(output), "sample_sha256": digest(sample), "simulation_launches": 0})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--ue", type=int, default=0)
    args = parser.parse_args()
    if any(path.exists() for path in (args.out, args.sample, args.sample.with_suffix(".json"))):
        parser.error("Use new plot and sample output paths")
    plot_run(args.run, args.out, args.sample, args.ue)


if __name__ == "__main__":
    main()
