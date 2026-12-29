# New PC setup from checkpoint 03a

Copy the entire block into Codex on the new PC. This prompt is on `main` and uses the preserved `v5-cpu-prepilot-03a` tag for setup.

```text
I am continuing an existing research project from another PC.

Project: Agentic Digital Twin for 5G Cellular Disaster Recovery
Research version: V5 extended study
Target journal: Q1 IEEE Transactions
GitHub repository: https://github.com/shasabbir/cellular-crash-agent.git

Resume checkpoint: 03a-handoff
Git tag: v5-cpu-prepilot-03a
Expected commit: 2a52aca2e7168756051151e022d58ec351700409

TARGET HARDWARE
- Intel Core i9-14900KF
- 64 GB RAM
- No GPU
- CPU-only execution

Your task is to completely set up, restore and verify the research environment on this new PC before starting any simulations.

IMPORTANT RESTRICTION
DO NOT RUN ANY SIMULATIONS YET.

This includes:
- Official ns-3 or 5G-LENA examples
- Smoke-test simulations
- Engineering pilots
- Dataset generation
- Counterfactual replay simulations
- Development and validation simulations
- Held-out experiments
- Any command containing --execute

Compilation, installation, offline unit tests, static analysis, verification of existing recorded evidence, configuration generation and dry-run previews are authorized.

STEP 1 — Restore the project

1. Inspect the actual PC configuration, operating system, CPU, RAM, available storage, virtualization and WSL configuration.
2. Install and configure Ubuntu 24.04 through WSL2 if running Windows, or use native Ubuntu if available.
3. Use the Linux filesystem under the user's home directory for the project and simulation builds.
4. Clone the GitHub repository at tag v5-cpu-prepilot-03a.
5. Verify the expected commit and repository integrity.
6. Create a working branch named research/v5-cpu.
7. If the repository already exists, inspect it and preserve existing work before making changes.

STEP 2 — Understand the complete study

Read these files thoroughly before modifying anything:

- PLAN.md
- extension/v5/NEW-PC.md
- extension/v5/HANDOFF-AUDIT.md
- extension/v5/METHODS.md
- extension/checkpoints/current.json
- extension/checkpoints/03a-handoff.json
- extension/checkpoints/03-implementation.json
- extension/cpu-profile.json
- extension/v5/requirements.txt
- extension/v5/pipeline.py
- extension/v5/checks.py
- extension/v5/build.sh
- paper/manuscript.tex

Inspect the remaining implementation and historical research materials as necessary.

The calibrated twin-guided recovery controller is the primary research contribution. The previous LLM investigation remains secondary evidence. Preserve the full V5 research scope without reducing experiments, baselines, sample sizes or research objectives because of the absence of a GPU.

STEP 3 — Install and configure everything

Follow extension/v5/NEW-PC.md as the authoritative installation guide.

- Install all required system dependencies.
- Configure GCC/G++ 14, CMake, Ninja and Python 3.12.
- Restore all historical experimental evidence using:

  bash extension/i9.sh full

- Create an isolated CPU-only Python environment.
- Install the pinned dependencies from extension/v5/requirements.txt.
- Verify dependency compatibility.
- Install the pinned ns-3.49 and 5G-LENA v5.3 versions.
- Apply all required historical patches and the separate V5 adapter patch.
- Compile the V5 simulator using:

  BUILD_JOBS=4 bash extension/v5/build.sh

- Verify the resulting binary, build metadata, shared libraries and source hashes without executing the simulator.

Resolve installation and compilation errors autonomously wherever possible.

STEP 4 — Verify research integrity

Confirm the following:

- All 994 previous experimental jobs are restored.
- All 4,596 historical result records are preserved.
- All 18 archived evidence parts pass integrity verification.
- Historical statistical analyses reproduce correctly.
- The existing manuscript and results remain unchanged.
- All 3,778 provisional V5 jobs are registered.
- All nine nominal policies are present.
- All eight ablation arms are present.
- All six stress profiles are present.
- Three-site, seven-site and nineteen-site configurations are available.
- Training, selection, calibration, validation and held-out seed separation is correct.
- Checkpoint recovery and backup mechanisms are functional.
- The held-out experiment authorization and protocol-freeze gates remain intact.

Run the documented offline checks, including:

  python extension/check.py
  python extension/v5/checks.py
  python extension/v5/pipeline.py prepare
  python extension/v5/pipeline.py status --verify
  python extension/v5/pipeline.py status
  python extension/v5/pipeline.py run pilot3-16 --workers 16
  python extension/v5/timing.py --workers 24

The pilot command above must remain PREVIEW ONLY. Never append --execute.

If an existing valid preparation is present, verify and resume it instead of overwriting it.

STEP 5 — Optimize the new PC

Prepare the machine for maximum sustainable CPU-only throughput.

- Inspect actual CPU availability, memory limits and disk performance.
- Configure WSL resource allocation appropriately if applicable.
- Prevent CPU thread oversubscription.
- Configure numerical libraries for single-threaded execution per simulation worker.
- Assess storage requirements and available capacity.
- Prepare for reliable unattended execution and recovery after interruptions.
- Estimate recommended pilot concurrency and total experiment duration using the existing timing model.

Do not benchmark by launching simulations. Actual concurrency must be qualified later through authorized engineering pilots.

STEP 6 — Audit implementation completeness

Critically compare the implementation against the complete V5 plan.

Identify and fix any genuine installation, correctness, portability, reproducibility or checkpoint issues that can be addressed without simulations.

Preserve the frozen historical study, existing evidence and original checkpoint history. Do not silently change the scientific methodology or weaken any statistical or experimental requirements.

STEP 7 — Save a new checkpoint

Maintain persistent checkpoints throughout this work.

After successful installation and offline verification:

- Create a successor checkpoint named 03b-new-pc-ready.
- Preserve checkpoint 03a and its original hashes.
- Record hardware specifications, operating system, dependency versions, build information, binary hashes, verification results and machine-specific design seal.
- Update PLAN.md and the checkpoint pointer.
- Document any remaining issues.
- Save setup and verification logs.
- Commit and push the updated code, documentation and portable checkpoint metadata to GitHub.
- Verify the remote commit.

Do not commit credentials, virtual environments, temporary files or machine-specific compiled binaries.

FINAL REPORT

Report:

1. Installation status.
2. Hardware and resource configuration.
3. ns-3 and 5G-LENA build status.
4. Historical evidence restoration status.
5. Offline test results.
6. V5 implementation completeness.
7. Remaining issues requiring simulation verification.
8. Recommended initial worker count.
9. Estimated total research execution time.
10. New checkpoint and GitHub commit.
11. Exact command for the first authorized engineering pilot.

Continue working autonomously until all possible installation and offline verification tasks are complete. Do not stop after merely providing instructions.

ABSOLUTE FINAL RULE:
Stop at the verified pre-pilot checkpoint. Do not launch any simulation until I explicitly authorize it in a subsequent message.
```
