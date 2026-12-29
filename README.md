# 5G cellular disaster recovery

**CPU-only v5 handoff** — Start with [NEW-PC.md](extension/v5/NEW-PC.md) for the i9-14900KF with 64 GB of RAM. [Checkpoint 03](extension/checkpoints/current.json) is ready for local compilation and engineering qualification. No v5 simulation has run. See the [plan](PLAN.md), [methods](extension/v5/METHODS.md) and [exploratory audit](extension/v5/e0/README.md). The study below is the original v4/v4r record.

[IEEE Transactions manuscript](paper/manuscript.pdf) · [Editable paper](paper/manuscript-source.zip) · [Nominal report](results/nominal-report.md) · [Complete record ledger](results/records.csv) · [Archive index](evidence/index.json)

We evaluated a calibrated, action-conditioned digital twin against strict critical priority (B2) and a scheduler-matched heuristic (B2M). On 300 disruptions the proposed controller reduced critical deficit by 0.342 equivalent seconds and improved ordinary service by 6.33 percentage points against B2. It passed the prespecified joint test against B2. The corresponding critical effect against B2M was uncertain. Omitting backhaul reversed both mean critical differences. The exploratory language-model comparison found little change in commands or average deficit. These findings are conditional on the simulated stress mix.

## Read and reproduce the analysis

Use a short clone path on Windows. The evidence uses ordinary Git objects, with no LFS account or external download needed for the saved records. These commands use Python 3.12 or later from the root of a clean clone.

```sh
git clone https://github.com/shasabbir/cellular-crash-agent.git
cd cellular-crash-agent
python results/reanalyze.py
```

The last command recomputes the three sets of paired bootstrap estimates, confidence bounds and test decisions using the compact [records CSV](results/records.csv) and the original seed order. It needs only the Python standard library. See [results](results/) for all stage means, the timing ledger, primary contrasts and diagnostic decisions.

## Recover raw data on another PC

The [archive index](evidence/index.json) identifies 18 compressed parts containing 124,524 files and 5,657,663,699 uncompressed bytes. Allow at least 9 GB free for checkout, extraction and temporary files. Use the provided extractor instead of opening individual split parts. It verifies chunk and content SHA-256 hashes, rejects unsafe paths, skips identical files and refuses to overwrite a changed file.

```sh
python results/restore.py
python results/verify.py
python results/additional.py
python results/reanalyze.py
```

Use `python results/restore.py --check-only` to verify the streams without extracting. For only the nominal files, use `python results/restore.py --groups nominal protocols diagnostics-and-ops`. Restore all groups before the full verification. The archive reconstructs the original `runs/` tree and selected project scripts, historical manifests, review evidence and configuration files under `.work/`. These directories are intentionally ignored for subsequent development. The scripts above never launch simulations. They check individual file hashes, recompute summaries and regenerate the quantitative figure inputs. The [paper build guide](paper/README.md) covers plots, IEEEtran and the clean source package.

## Evidence map

| Stage | Included jobs | Evidence after restoration |
|---|---:|---|
| Nominal P, B2, B2M | 350 | runs/final-campaign/nominal |
| Diagnostic replays | 42 | runs/final-campaign/diagnostics |
| Six companion policies | 350 | runs/planner-v4r/companion |
| Three stress profiles | 126 | runs/planner-v4r/robustness |
| Planner ablations | 42 | runs/planner-v4r/ablation |
| Qwen and Gemma | 42 | runs/planner-v4r/alternate |
| Seven sites | 42 | runs/planner-v4r/scale |

The 994 included jobs yield 4,596 records including diagnostic continuations. Repeated seeds across stages and trajectories shared across policies are dependent. Each completed job retains configurations, seeds, manifests, trace checksums, telemetry, events, decisions, command outcomes and resource measurements. Resource fields for incremental shared trajectories are null. The [verification summary](results/verification.json) reports bytes and simulator peaks. Time-series resource snapshots, GNU time outputs and checkpoint backups are in each campaign's ops directory.

The v4 protocol is [documented here](paper/research/final-protocol-v4.md). The five planner stages use the [v4r amendment](results/amendment.md) and [request scheduler](runs/planner-v4r/ops/schedule.py). The earlier branch-reserved attempts, including partial jobs, are stored as `retired-planners` and excluded from analysis. The historical launch counter includes these 29 attempts. Never merge them with v4r. Records in development and feasibility directories document prior designs and tests.

## Code and environment

[study/](study/) contains the C++ simulator adapter, scenario generation, twin calibration, policies, Linux checkpoint code, patches, build scripts, regression checks and original bootstrap implementation. [Study notes](study/README.md) include pinned upstream versions and model acquisition links. [Environment](results/python-environment.txt) records local virtual-environment packages. The original study used Windows and WSL2 with Ubuntu, Python 3.12, GCC 14, ns-3.49, 5G-LENA v5.3, llama.cpp and an RTX 4090. Archived launch and resume scripts are provenance for a completed run. Do not execute them to read the results.

For a fresh simulation environment, use a separate working copy and the build instructions. The archived locks intentionally bind paths, compiled library hashes and model identities on the original PC. Rebuilding elsewhere can change these hashes. Preserve the archived evidence and issue a distinct protocol and output root for a replication. Upstream simulator checkouts, system libraries, virtual environments, local model weights and GPU server installation are external dependencies. None are required to reproduce the reported statistical analysis. [Submission checks and limitations](paper/research/final-review.md) are included.
