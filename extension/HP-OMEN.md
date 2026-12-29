# Continue the 5G disaster recovery study on the HP Omen

The [v5 plan](../PLAN.md) is at [checkpoint 01-design](checkpoints/current.json). **Resume at E0, the offline evidence audit.** No v5 simulations have run. Preserve completed v4/v4r and use a separate development tree for new work. The commands here restore and check saved evidence or compile code. None launch simulations or require an LLM.

## 1. Install Ubuntu under Windows

Use the [Microsoft WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install). In Administrator PowerShell on the Omen, check existing distributions before installing.

```powershell
wsl --list --verbose
wsl --list --online
wsl --install -d Ubuntu-24.04
```

Skip installation if Ubuntu 24.04 is already present. Restart if prompted. Open Ubuntu, create your Linux user and password, then confirm version 2 with `wsl --list --verbose` in PowerShell. Use `wsl -d Ubuntu-24.04` to reopen it. If the distribution is named differently, substitute that name.

## 2. Restore a clean reference copy

Run these commands in **Ubuntu**. Keep the checkout in Linux home for the many small files. Allow at least 9 GB free for the archive restore, plus space for builds and future data. Check the Windows drive backing WSL as well. No model download is required. Use a new directory if one of these names already exists.

```bash
sudo apt update
sudo apt install -y git ca-certificates python3 python3-venv
cd ~
git clone --branch main https://github.com/shasabbir/cellular-crash-agent.git cellular-reference
cd ~/cellular-reference
git rev-parse HEAD
git merge-base --is-ancestor c46ced1 HEAD && echo "v5 design present"
python3 --version
bash extension/restore-omen.sh full
git status --short
```

If Git requests credentials, use a GitHub account with repository access. For a private repository, Ubuntu's `gh` package supports `gh auth login` followed by `gh auth setup-git`. Keep tokens out of notebooks and URLs. To reproduce this exact handoff after future changes, use `git switch --detach omen-v5-design-01` inside the clean reference checkout before restoring.

The reference uses Python 3.12.3. A full restore checks 18 compressed parts, 124,524 archived files, the v5 snapshot, the paired estimates and all 994 jobs. Five regenerated files are compared to their references in temporary storage. Expect **Restore and offline checks passed** and no tracked changes. If only a quick check is needed, substitute `quick` for `full`. This restores the readiness group, verifies archive part hashes and reproduces the paired analysis. Run `full` before auditing raw evidence.

After interruption, repeat the same command. Files with matching hashes are skipped. If a file differs, keep it and investigate in a second clean clone. The archive intentionally preserves original machine paths in logs. Never run archived launchers or replace old locks to make them match the Omen.

## 3. Continue in an isolated worktree

After restoring, create the new branch once. The reference holds raw evidence. The worktree has its own ignored files and build paths.

```bash
cd ~/cellular-reference
git worktree add -b research/v5 ~/cellular-v5 HEAD
cd ~/cellular-v5
bash extension/restore-omen.sh quick
cat extension/checkpoints/current.json
python3 extension/estimate.py --workers 4
free -h
nproc
df -h ~
```

The estimator is the original workstation model. Its `--workers` option changes production concurrency only. The pilot sizes still assume the original 24-worker machine. Do not use that number as an Omen completion deadline. With 16 GB RAM, start future throughput measurements conservatively, test 2 and 4 workers first and try 6 only if the processor and memory allow. Measure the 19-site footprint separately before pooling. Keep at least 20% memory headroom, avoid swap and record sustained throughput. Use AC power for sustained jobs.

Open `~/cellular-v5` in the WSL editor. A suitable first instruction for the next session is

> Read PLAN.md and extension/checkpoints/current.json. Verify the snapshot with python3 extension/check.py. Continue E0 using the preserved evidence in ~/cellular-reference. Keep v4 read-only, save a new checkpoint and report discrepancies. Do not launch simulations.

Work on the new methodology under `extension/v5/`, new runs under `runs/v5/<protocol-id>/` and the eventual manuscript under `paper/` using `paper/manuscript.tex`. When advancing past the design checkpoint, retain the old design and checker together at the handoff tag. The checker hashes the original PLAN.md and study sources. Version future checkers and manifests so legitimate plan revisions do not silently bypass the historical check. Record and push new source and checkpoints after each stage. Raw `runs/` and `.work/` are ignored. Back up new data separately as verified, versioned archives before leaving a machine.

## 4. Optional compile-only setup for later implementation

Run in Ubuntu in the development worktree when needed. The [build script](../study/build.sh) pins ns-3.49 and 5G-LENA v5.3 and checks the local patches. This builds the existing adapter. V5 including the 19-site extension still needs implementation.

```bash
cd ~/cellular-v5
sudo apt install -y build-essential g++-14 cmake ninja-build pkg-config libeigen3-dev libsqlite3-dev python3-dev python3-numpy time
export NS3_DIR="$HOME/.local/share/cellular-v5/ns-3.49"
BUILD_JOBS=2 bash study/build.sh
test -x "$(cat .work/simulator-path)" && cat .work/simulator-build.txt
python3 -m compileall -q study
```

Use `BUILD_JOBS=1` if compilation exhausts RAM. Keep the new build metadata. Upstream checkouts, Linux libraries, compiled binaries, Python environments, llama.cpp and the original 33.6 GB of GGUF weights must be installed separately if needed. The [study notes](../study/README.md) list model sources and hashes. Skip the historical planner stack for E0. If recreating the historical Python checks, use a separate environment and retain the pins.

```bash
cd ~/cellular-v5
python3 -m venv --system-site-packages .work/llm-env
.work/llm-env/bin/python -m pip install -r study/requirements.txt
.work/llm-env/bin/python -m pip check
.work/llm-env/bin/python study/check.py
```

Compare package versions to [the original environment](../results/python-environment.txt). A dependency mismatch requires documenting a new environment and rerunning equivalence checks before data generation. The [paper build instructions](../paper/README.md) are independent of the simulator.

## 5. Optional Google Colab

Download [colab-check.ipynb](colab-check.ipynb) from GitHub or open the local file through **File → Upload notebook** in [Colab](https://colab.research.google.com/). Choose CPU and run all cells. The notebook embeds the compact v4/v4r ledger and two analysis files, checks their hashes and repeats the paired bootstrap. Keep it private if the research data are private. It needs neither a GitHub token nor Drive access. It contains no v5 training pipeline.

If the balance is 200 **Colab compute units**, divide 200 by the actual rate shown for the selected runtime. Example rates of 2, 5 and 10 units/hour would allow 100, 40 or 20 aggregate hours. Those are arithmetic examples. Check the plan, available hardware and balance in your account. A Google Cloud credit balance is a different budget.

Reserve paid GPU time for future accelerator-enabled training or batched experiments once the code and data exist. The ns-3 workload uses CPU and can exceed a session. Google [describes variable runtime limits and temporary VMs](https://research.google.com/colaboratory/faq.html). Keep the main queue on a persistent Linux host. For future Colab work, upload only approved development splits, record the commit, environment, training and split IDs and save model, optimizer, random state and metrics after each epoch to durable storage. Verify recovery from a new session before scaling. Never leave the only copy on the VM.
