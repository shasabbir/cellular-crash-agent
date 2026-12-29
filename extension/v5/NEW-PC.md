# Start v5 on the i9-14900KF with 64 GB RAM

Resume at checkpoint **03a handoff audit**, before the first v5 pilot. No v5 trajectories are distributed. The 3,778-job allocation is provisional until independent validation. Use a fresh Linux filesystem. Do not copy an old WSL image, virtual environment, model server or compiled simulator. The CPU-only build targets Ubuntu 24.04 x86-64 with Python 3.12 and GCC 14. No graphics or cloud runtime is needed for computation. A KF host needs separate display hardware for a local screen or verified headless access.

## 1. Install and restore

If using Windows, install Ubuntu 24.04 in WSL2 first. See [the CPU guide](../I9-CPU.md) for boot and WSL help only. Use the commands here for v5. In Ubuntu use a normal user and Linux home storage. Allow 9 GB for restoration alone, additional space for compilation and ample SSD capacity for later traces. Check both WSL and host space. Use a new path on first install.

```bash
sudo apt update
sudo apt install -y git ca-certificates python3 python3-venv python3-dev python3-numpy build-essential g++-14 cmake ninja-build pkg-config libeigen3-dev libsqlite3-dev time patch
cd ~
git clone --branch v5-cpu-prepilot-03a https://github.com/shasabbir/cellular-crash-agent.git cellular-v5
cd ~/cellular-v5
git switch -c research/v5-cpu
bash extension/i9.sh full
python3 -m venv .work/cpu-env
source .work/cpu-env/bin/activate
python -m pip install --only-binary=:all: -r extension/v5/requirements.txt
python -m pip check
python -m pip freeze > .work/v5-environment.txt
```

The full restore is essential. The historical policies load the late-cascade model and original decisions from the archived runs. A quick restore alone is insufficient. The script checks the earlier locked source, all 18 evidence parts and the original 994 jobs. Keep these files unchanged. Check the [historical environment](../../results/python-environment.txt) if package resolution fails. Avoid changing pins silently. No external GPU packages or LLM weights are required.

## 2. Compile and check without launching

```bash
cd ~/cellular-v5
source .work/cpu-env/bin/activate
BUILD_JOBS=4 bash extension/v5/build.sh
python extension/v5/checks.py
python extension/v5/pipeline.py prepare
python extension/v5/pipeline.py status --verify
python extension/v5/pipeline.py status
python extension/v5/pipeline.py run pilot3-16 --workers 16
python extension/v5/timing.py --workers 24
```

All commands above are offline checks or setup. The last run command prints **Preview only**. Tests disable both ns-3 launch paths, check saved decisions and use fixed training fixtures. The build fetches the pinned ns-3 and NR trees and applies the original patches and the separate v5 adapter patch. Its output is under `~/.local/share/cellular-v5-protocol` and `.work/v5-build/`. The old i9 build command compiles v4 only.

Preparation creates a machine-specific design seal and seed registry in `runs/v5/cpu01/`. Check that all stages have zero completions before the first launch. Save the printed seal on a second disk, together with the local design and jobs JSON files. The [audit](HANDOFF-AUDIT.md) explains which files are historical. Prepare once per protocol. To change allocation before a campaign use a new ID and unused revision, for example `python extension/v5/pipeline.py --id cpu02 prepare --n 180 --revision 1`. Put the same global ID option before every subcommand. Never reuse a revision for independently redrawn validation or test groups.

## 3. First simulation command, only after authorization

The following command launches **only the first 32 three-site engineering jobs**, two matched sets at a cap of 16 workers. The very first fixture intentionally interrupts one child after observation 10, saves that partial attempt and checks the same prefix after restart. The other fixtures test power reversal, handover, rotation, service debt, offline rollback, clean service and stress inputs. The 32 jobs exclude the interrupted prefix from efficacy.

```bash
cd ~/cellular-v5
source .work/cpu-env/bin/activate
python extension/v5/pipeline.py run pilot3-16 --workers 16 --execute
```

No later stage is launched automatically. Inspect the stage seal and pilot report in `runs/v5/cpu01/stages/pilot3-16.json`. An unexercised action or divergence stops qualification. Examine the first differing command, acknowledgement, event and telemetry sample. Retain the evidence and repair before a new protocol. Do not skip failed seeds.

## 4. Continue in order within the approved scope

Use `python extension/v5/pipeline.py run STAGE --workers N` to preview. Only append `--execute` for an approved stage. Choose N at or below measured CPU, RAM and storage limits. For native 64 GB, the script checks Linux-visible memory. Under WSL check the actual allocation with `nproc`, `free -h` and `df -h .`.

| Stage order | Count | Purpose |
|---|---:|---|
| pilot3-16, pilot3-20, pilot3-22, pilot3-24 | 32, 40, 44, 48 | CPU concurrency and deterministic duplicate checks |
| pilot7-20, pilot7-24 | 40, 48 | Repeat for 56 users |
| short19, pilot19 | 2, 24 | Start with at most 2 short fixtures, then qualify full 152-user cases at measured safe cap |
| fit, select | 490, 140 | Grouped menus, candidate comparison and provisional fit |
| refresh, transfer | 280, 42 | Prior-policy histories, seven-site development and final training |
| calibrate | 210 | Separate scale-adjusted seed calibration |
| tune, validation | 84, 210 | Twelve shortlisted policy configurations, nine fixed arms, power and coverage diagnostics |
| heldout | 2,044 | All seven post-freeze blocks in one queue, only after the separate release below |

Use the highest stable throughput per topology, favoring the smaller count within 3%. Record true concurrency if a nominal load cannot be reached. Require at least 20% RAM headroom, no swapping and enough space for the next wave plus backup. The common held-out cap must work for the largest jobs too. Check progress and storage before raising concurrency. Recompute the unfinished stage budget after each pilot with `python extension/v5/timing.py --root runs/v5/cpu01 --workers 20`. This uses p90 measurements from sealed pilot stages and treats partial stages as unfinished. Validate actual replay overhead separately.

## 5. Interruptions, checksums and backups

- After power loss, reopen Ubuntu, go to `~/cellular-v5`, activate the environment, run `python extension/check.py` and `python extension/v5/pipeline.py status`. Verify that the previous parent and all workers have exited. Then run `python extension/v5/pipeline.py status --verify` to check design, artifacts and file hashes including completed jobs in unsealed stages. A plain status is only an inventory. Repeat the **same authorized stage command** with unchanged inputs. Never repeat installation, checkout, prepare or compilation just to resume.
- The exclusive lease prevents a simultaneous launcher on the same local filesystem. A job is complete only after its receipt and all referenced hashes verify. Interrupted job directories move to `attempts/`. That entire matched seed restarts. The system does not serialize a live ns-3 process across power loss. Actor training resumes from a saved epoch. The tree ensemble can refit from verified inputs. A changed binary, source, model or damaged receipt must be investigated.
- Check the timestamped `logs/` including the 10% progress snapshots, per-seed `heartbeat.json`, simulator output, commands, telemetry, `summary.json` and `complete.json`. RSS is sampled and sums processes including shared pages. It can miss short peaks. Simulator and controller high-water marks are separate. The Python worker high-water mark can cover previous jobs in that process.
- After a stage seals and the launcher exits, export to a real second disk. Example after mounting a backup volume at /media/backup with write access, run `python extension/v5/backup.py pilot3-16 /media/backup/cpu01-pilot3-16.tar.gz`. Keep both archive and adjacent SHA-256 JSON. This verifies contents against disk. Retain each completed stage and test recovery into a separate checkout. Archive members use paths relative to the project. Check the archive hash before extraction. Only load trusted local training artifacts. Git ignores new raw runs and environments.

## 6. Freeze and evaluation

After validation inspect `training/fit.json`, `calibration.json`, `tuning.json`, `validation.json`, `power.json` and `coverage.json` under the campaign root. Use the [method notes](METHODS.md). Document margins, inference validity, split isolation, exposure, actuator verification, observed throughput, deadline overruns, and action support. If revisions are needed, preserve the first validation as development evidence and draw fresh independent data. The old v4 test set cannot validate v5.

Copy [review.template.json](review.template.json) to the campaign directory. Supply the design seal, substantive review notes and a real release decision. Freezing alone never starts a job. The software checks prerequisites, but it cannot assess scientific justification. Keep the frozen hash on an independent device.

```bash
python extension/v5/pipeline.py freeze runs/v5/cpu01/review.json
sha256sum runs/v5/cpu01/freeze.json
```

Only after separate authorization for the full held-out study, use the recorded digest and the measured worker cap in place of the placeholders. The audit runs after all seven blocks finish.

```bash
python extension/v5/pipeline.py run heldout --workers N --freeze-sha256 DIGEST --execute
python extension/v5/pipeline.py audit
```

Retain the original manuscript until the post-freeze analysis passes. Report negative findings and every failed gate. No efficacy claims follow from the offline checks.
