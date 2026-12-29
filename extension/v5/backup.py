"""Check and export an offline, immutable stage snapshot. No simulator access."""

import argparse
import fcntl
import tarfile
from pathlib import Path
from design import ROOT, require, read, sha, save
from pipeline import ORDER, TEST, validate_chain


def export(root, stage, destination):
    dest = destination.resolve()
    require(
        not dest.exists() and not dest.is_relative_to(root.resolve()),
        "choose a new external file",
    )
    jobs = read(root / "jobs.json")
    meta = read(root / "design.json")
    require(sha(root / "jobs.json") == meta["inputs"]["jobs"], "matrix changed")
    validate_chain(root, [stage], jobs, meta["seal"], True)
    items = [
        root / "jobs.json",
        root / "design.json",
        root / "stages" / (stage + ".json"),
        root / "jobs" / stage,
        root / "logs",
    ]
    items += [
        p
        for p in (
            root / "freeze.json",
            root / "training",
            root / "analysis.json",
            root / "diagnostics.json",
        )
        if p.exists()
    ]
    for j in jobs:
        if j["stage"] == stage and (root / "attempts" / j["id"]).exists():
            items.append(root / "attempts" / j["id"])
    dest.parent.mkdir(exist_ok=True, parents=True)
    temp = dest.with_suffix(dest.suffix + ".partial")
    with tarfile.open(temp, "x:gz", compresslevel=3) as archive:
        for p in items:
            archive.add(p, arcname=p.relative_to(ROOT))
    with tarfile.open(temp, "r|gz") as archive:
        import hashlib

        count = 0
        for f in archive:
            if f.isdir():
                continue
            require(
                f.isfile()
                and hashlib.file_digest(archive.extractfile(f), "sha256").hexdigest()
                == sha(ROOT / f.name),
                f.name,
            )
            count += 1
    temp.rename(dest)
    save(
        Path(str(dest) + ".json"),
        dict(stage=stage, files=count, sha256=sha(dest), protocol=meta["seal"]),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", default="cpu01")
    ap.add_argument("stage", choices=ORDER + TEST)
    ap.add_argument("destination", type=Path)
    a = ap.parse_args()
    require(a.id.isalnum(), "invalid id")
    root = ROOT / "runs/v5" / a.id
    with (root / "lease").open("a") as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        export(root, a.stage, a.destination)
