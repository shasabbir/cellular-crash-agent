# Move the study to the CPU-only i9-14900KF

**Resume point** — [01-cpu](checkpoints/current.json), before E0. The [plan](../PLAN.md) preserves all 3,778 proposed simulation jobs. No new simulator launch, training or protocol freeze is part of this transfer. The commands below never run ns-3. Existing papers, results, telemetry, models, historical LLM responses and checkpoints are in Git or its 18 evidence parts.

## 1. Prepare the machine

- Use the i9-14900KF and 64 GB of system RAM. A compute GPU, CUDA, Colab, model weights and an LLM server are unnecessary for this workflow. Intel's [F-series graphics guidance](https://www.intel.com/content/www/us/en/support/articles/000058487/processors.html) applies to the KF. For local video provide a display adapter. For a headless host, verify motherboard support, reboot and working remote login before relying on unattended access.
- Prefer native Ubuntu 24.04 x86-64. For Windows follow [Microsoft's WSL instructions](https://learn.microsoft.com/en-us/windows/wsl/install). In Administrator PowerShell run `wsl --install -d Ubuntu-24.04` if absent, restart if prompted and check `wsl --list --verbose` for version 2. Use the Linux home directory for code, builds and raw traces.
- Allow at least 9 GB for restoring the reference alone. Reserve additional space for the separate build, future raw data and backups. Recalculate space from pilot trace sizes before a campaign. Under WSL also check the Windows drive. No script edits boot settings, power limits or WSL configuration.

## 2. Retrieve and verify everything

Run in **Ubuntu**. Use fresh paths. If the repository needs authentication, sign in to GitHub with an authorized account through your Git credential manager or GitHub CLI.

```bash
sudo apt update
sudo apt install -y ca-certificates git python3 python3-venv
cd ~
git clone --branch i9-cpu-handoff-01 https://github.com/shasabbir/cellular-crash-agent.git cellular-reference
cd ~/cellular-reference
git rev-parse HEAD
bash extension/i9.sh full
git status --short
```

The tag intentionally opens a detached reference. Keep this copy as evidence. For an offline Git bundle use the same clone command with the local bundle path in place of the URL. For later pushes from that copy, set `git remote set-url origin https://github.com/shasabbir/cellular-crash-agent.git`.

Expect **Verified raw job hashes and matched all five regenerated files byte for byte** and an inventory with `production_cap` unset. The restore checks the 124,524 archived files, the original source lock, both v5 designs, the paired analysis and 994 completed v4/v4r jobs. A short interruption is recoverable by repeating the same command. Existing files are skipped after verification. If any content differs, preserve the discrepancy and restore to a new directory. Keep Python 3.12 for parity with the original analysis. The shared archive utility is named `restore-omen.sh` for historical reasons. It applies no laptop-specific settings.

## 3. Create the development worktree once

```bash
cd ~/cellular-reference
git worktree add -b research/v5-i9 ~/cellular-v5 HEAD
cd ~/cellular-v5
bash extension/i9.sh quick
cat extension/checkpoints/current.json
python3 extension/cpu.py --workers 20
```

After reboot, just return to `~/cellular-v5` and run `python3 extension/check.py`. The quick check restores the readiness subset in this tree. Use `~/cellular-reference` for the complete historical runs. Each successful setup command writes a timestamped local inventory to `.work/cpu-handoff/` with the checked commit, CPU, memory, Linux kernel and available disk. Its candidate caps reflect visible processor slots only. It does not qualify production or validate the physical machine's installed RAM. Check actual limits, cooling and storage on the new host.

Give the next session this instruction in the development tree.

> Read PLAN.md, extension/I9-CPU.md and extension/checkpoints/current.json. Verify extension/check.py. Begin E0 offline analysis using ~/cellular-reference as the immutable source. Preserve all scientific comparisons, save the next numbered checkpoint and do not launch simulators.

## 4. Build and run synthetic checks on the development tree

These steps can follow E0. They prepare the existing simulator adapter and regression checks. The v5 extensions in E1–E4 still require implementation.

```bash
cd ~/cellular-v5
sudo apt install -y build-essential g++-14 cmake ninja-build pkg-config libeigen3-dev libsqlite3-dev python3-dev python3-numpy time
BUILD_JOBS=4 bash extension/i9.sh build
python3 -m venv --system-site-packages .work/cpu-env
.work/cpu-env/bin/python -m pip install -r study/requirements.txt
bash extension/i9.sh checks
```

The build downloads ns-3.49 and 5G-LENA v5.3 into `~/.local/share/cellular-v5-i9/ns-3.49`, checks revisions and patches, and writes `.work/simulator-build.txt` and `.work/simulator-path`. Resume with the same command after a build interruption. Lower `BUILD_JOBS` for memory pressure. This is compile parallelism only. The synthetic checks use the existing [pinned packages](../study/requirements.txt). Compare with [the archived environment](../results/python-environment.txt) if installation fails. Keep future v5 solver and learning dependencies in a separate CPU environment and lock versions before training. Never replace the frozen v4 lock with new machine paths.

## 5. CPU execution and future recovery

1. Keep [the profile](cpu-profile.json) and [budget](cpu-budget.json) as planning data. Run `python3 extension/cpu.py` to reproduce the four scenarios. The extra 48 hours are a provisional training allowance. No GPU delay has been measured. Test actual CPU training cost on development data before committing to a schedule.
2. Qualify 16, 20, 22 and 24 workers using the planned E2 experiment after authorization. Cap concurrency at available CPU and memory, including WSL allocation. Only measure the highest counts if safe. Unavailable levels retain their job count at the lower cap and must be labeled with actual concurrency. Record process-tree RAM, sustained throughput, replay identity and trace bytes. The 19-site timing is an extrapolation.
3. Set single-thread BLAS and solver limits per simulator worker, specify CPU in the training backend and schedule offline fits separately. The setup wrapper applies thread limits and masks accelerators only to its own subprocesses. Future v5 launchers must enforce the same policy. No legacy launch command should be used to resume this work.
4. The current checkpoint protects the design and handoff. The E0 successor is 02 offline evidence. Commit new manifests and the updated state separately from generated files. Archive each new block outside the working drive and verify restoration. Git ignores `runs/` and `.work/`. A Git push alone cannot back up future raw runs. Keep old checkpoint hashes verifiable under their tags. Future v5 seed-level resumption and training snapshots must be implemented and tested before production. No live simulator process is transferred.
