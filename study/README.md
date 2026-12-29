# Cellular disaster-recovery study

## Completed campaign

The 350 nominal triplets and 42 diagnostic jobs ran under v4. All exploratory planner jobs ran under [v4r](../results/amendment.md). Use the [repository guide](../README.md) to reproduce the analysis and restore raw evidence. The original environment checks below require the original absolute executable and library paths. No launch is needed to inspect results.

Use the [v4 specification](../paper/research/final-protocol-v4.md), [lock](../runs/final-protocol-v4/lock.json) and [checkpoint](../runs/final-protocol-v4/checkpoint.json). The nominal stage uses 50 seeds in each of seven families, including clean controls, and pairs corrected P, original B2 and scheduler-matched B2M. The companion stage keeps B0, B1, B3, B4, R and A on the same seed identities. Only nominal uses corrected P. In sensitivity stages P denotes the earlier base controller. The nominal stage does not require an LLM server.

From the WSL project root, verify without launching any simulator.

```bash
.work/llm-env/bin/python study/final/protocol.py verify
.work/llm-env/bin/python study/final/check.py
.work/llm-env/bin/python study/final/launch.py nominal
```

The original nominal execution command was `.work/llm-env/bin/python study/final/launch.py nominal --execute --workers 12`. This version automatically verifies and skips completed jobs. Do not append the historical resume flag. Check that no prior runner still owns the stage. Keep the output root, lock and manifest unchanged. Each stage saves a checkpoint under `runs/final-campaign/<stage>/` with completion hashes. After full completion use `.work/llm-env/bin/python study/final/analysis.py nominal`. Authorize other stages separately.

## Historical commands and development background

The remaining instructions describe the previous runner. Do not use those commands for v4.

The ns-3 adapter executes the modeled network and reports packet, cell, and user observations. Python implements delayed delivery, deterministic and LLM-enhanced control, matched replay labeling, grouped model fitting, uncertainty calibration and paired analysis. The proposed eight-arm design is in the [research protocol](../paper/research/llm-study-plan.md) and [manuscript methodology](../paper/sections/methodology.tex). The [feasibility record](../paper/research/feasibility-evidence.md) describes measured checks and pending scientific validation.

## Build and checks

### Interruptions and resumption

Campaign jobs checkpoint at the completed matched-episode boundary. Keep the original manifest, output root, model bundle and protocol lock. After an interruption, verify that the previous runner has exited and append `--resume` to the original command. Completed jobs are reused only after checking recorded identities and trace hashes. Incomplete jobs and previous execution ledgers are moved into the output root's `attempts/` history before a fresh paired retry. Development repairs with a changed simulator build are explicitly mapped to their accepted paths in the pre-main audit. A held-out protocol must be frozen and authorized before running or resuming it.

The primary P/B2 evaluation uses one physical trajectory until the controllers first issue different commands. If they never differ, B2 retains its own decision log and references the shared physical trajectory. Its manifest leaves incremental simulator wall time and peak RSS unset. The independent P/B2 development matrix is prepared with `campaign.py prepare --twin-validation`. The separate `verify_continuations.py` diagnostic checks repeated command streams on validation-only seeds and saves each completed seed, original command digest and simulator digest. Its completed seed cases can be reused by repeating the same command and output path. Run both simulation stages only within explicitly authorized scope.

Use Ubuntu 24.04 under WSL2 or native Linux. The local WSL distribution is `EcoStreamUbuntu`. The build pins [ns-3.49](https://github.com/nsnam/ns-3-dev-git/tree/ns-3.49) at `418210e8914e9f6bcb5cddbcc94a2cecb7853b68` and [5G-LENA v5.3](https://gitlab.com/cttc-lena/nr/-/tree/v5.3) at `54a4bfa15f39da749151132b42d8c5e13a776211`. The compatibility pairing comes from the [5G-LENA installation matrix](https://cttc-lena.gitlab.io/nr/html/index.html). The build uses GCC 14, CMake, and Ninja.

On this workstation use `NS3_DIR="$HOME/.local/share/cellular-crash-agent/ns-3.49-wire-candidate" BUILD_JOBS=4 bash study/build.sh` to rebuild the active checkout. The [study checkpoint](../runs/pre-main-readiness/study-checkpoint.json) records the authorized duplicate and validation commands. After an interruption, use `.work/llm-env/bin/python study/prepare_twin.py --execute` from the project root in WSL once the previous process exits. The runner checks the simulator and saved evidence, resumes incomplete jobs, and requires seven passing seeds before launching the independent P/B2 stage. A failed report stays closed until a repaired native build is available. Use `--repair-attempt N` only for a new build and a fresh numbered output directory. The workflow can freeze a prospective manifest but never executes held-out jobs.

```bash
sudo apt-get install -y git g++-14 cmake ninja-build libeigen3-dev libsqlite3-dev python3 python3-numpy time
bash study/build.sh
python3 -m compileall -q study
```

For the enhanced protocol, install pinned Python dependencies in the workspace environment and use its interpreter for checks, training, policy evaluation and the LLM benchmark.

```bash
python3 -m venv --system-site-packages .work/llm-env
.work/llm-env/bin/pip install -r study/requirements.txt
.work/llm-env/bin/python -m compileall -q study
.work/llm-env/bin/python study/check.py
```

The simulator adapter supports Linux process checkpointing at the live observation barrier. A treatment copies the live anchor's event queue, radio and EPC state, packet counters and RNG state before the anchor applies its decision. `prefix_sha256` records the complete common observation history. Main comparison arms share the first actionable observation barrier, while action labels share the exact individual intervention barrier. An action-label branch stops after its complete outcome window and the anchor continues. Independent RNG streams are assigned after installing the radio, EPC and IP stacks. A branch records wall time exclusive of child wait, peak RSS and trace bytes and hashes. LLM arms also record GPU samples and per-request timing. Simulator patches pin the [stale SGW TEID guard](patches/5g-lena-stale-downlink-teid.patch) and the [ns-3 point-to-point](patches/ns3-p2p-packet-ownership.patch) and [5G-LENA X2](patches/5g-lena-x2-packet-ownership.patch) packet-copy changes triggered by feasibility failures. The [network-order store patch](patches/ns3-network-order-stores.patch) writes complete 16- and 32-bit fields in network byte order via alignment-safe copies. The adapter checks point-to-point receive frames against the study’s fixed IPv4 address inventory and stops on malformed headers or unknown unicast destinations. Each successful simulator stdout log includes a cumulative TRANSPORT_CHECKED count, including the inherited prefix. The duplicate gate requires all three counts to agree. The build records the patch hashes and rejects unrelated simulator source changes.

Omit `sudo` in a root shell. The build stages the adapter into the pinned ns-3 tree under `~/.local/share/cellular-crash-agent/ns-3.49` and applies the [5G-LENA patch for packets arriving after tunnel release](patches/5g-lena-stale-downlink-teid.patch). Set `NS3_DIR` to use a different checkout and `BUILD_JOBS` to adjust parallelism. It writes the executable location, patch hash, and toolchain versions to `.work/`. The listed checks cover configuration, telemetry availability and endpoint arithmetic, all six policy branches, rollback decisions, grouped model fitting, and paired analysis with synthetic records. The build and checks do not call the simulator.

## One-action pilot

From this workspace in PowerShell, the exact command is below. Run it only when the pilot has been explicitly authorized.

```powershell
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- python3 study/run.py pilot --config study/config/pilot.json --out runs/one-action-pilot --execute
```

This runs two matched 12-second episodes at seed 87021 with three cells, 12 users, and 500-ms measurement intervals. Cell 0 loses radio power and transport admission at 4 s. The treatment requests one +3 dB power adjustment to cell 1 at 5 s. A forced verification failure exercises restoration, which should return the setting from 27 dBm to 24 dBm. The no-op arm gets the same physical inputs without the controller adjustment. The pilot report checks matched pre-action telemetry, observed service degradation, and the applied and restored settings. It also records NR and service observations during the action interval for review. The forced breach is a feasibility device for this pilot.

The runner keeps each arm under a unique output directory. It saves the input configuration, exogenous inputs, seed, source and executable hashes, event/decision/raw telemetry logs, stdout/stderr, wall time, GNU time peak simulator RSS in KiB, and trace byte counts. The pilot adds `pilot-checks.json`. An interrupted or failed branch retains its logs and manifest. Use a different output directory for a deliberate rerun.

The 2026-12-18 pilot confirmed the 24 to 27 dBm adjustment and the 27 to 24 dBm rollback. The first no-op arm had stopped after the outage because the SGW attempted to forward through a missing tunnel. The versioned patch drops that packet. The [completed rerun](../runs/one-action-pilot-rerun/pilot-checks.json) flagged the difference in pre-action packet telemetry across independent arms. The 2026-12-19 [live-checkpoint pilot](../runs/feasibility-live-checkpoint-pilot/pilot-checks.json) and [actuator checks](../runs/feasibility-live-checkpoint-actuators/feasibility-summary.json) completed with exact inherited prefixes and observed power, X2 handover, priority and rollback. Duplicate no-op continuation from the shared live barrier matched in the actuator check. All diagnostics and original artifacts are preserved.

## Authorized feasibility runs

These commands exercise engineering controls and record traces without constructing training labels. Use fresh output paths for repetitions. Only run a declared scope with authorization.

```powershell
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- python3 study/feasibility.py --out runs/feasibility-checks --duplicate --execute
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- python3 study/feasibility.py --out runs/feasibility-duplicate-v2 --v2-duplicates --execute
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- .work/llm-env/bin/python study/feasibility_matrix.py --out runs/feasibility-v2-check --workers 4 --execute
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- .work/llm-env/bin/python study/feasibility_matrix.py --out runs/feasibility-observation-guard-repeat --observation-guard --execute
```

The eight-policy engineering exercise uses a clearly identified synthetic forecast/twin to test controller integration. It supplies no learned policy efficacy evidence. The local model server must be running to exercise A with actual inference.

```powershell
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- .work/llm-env/bin/python study/feasibility_matrix.py --out runs/feasibility-policy-check --policies --live-model gemma-4-26B-A4B-it-Q4_0 --windows-bridge --execute
```

Regenerate the handover sanity plot and CSV from the existing telemetry using fresh output paths.

```bash
.work/llm-env/bin/python study/plot_telemetry.py --run runs/feasibility-final-actuators/handover/action --out .work/telemetry-sanity.png --sample .work/telemetry-sanity.csv
```

## Local LLM benchmark

The two locally benchmarked model files and runtime use these pinned sources. They reside under `.work/llm/` and are reproducible downloads rather than manuscript files. The user has authorized the local feasibility benchmark. The model files are large, and checksums should be verified after retrieval.

| Artifact | Pinned version / SHA256 |
|---|---|
| llama.cpp CUDA Windows runtime | [b13368](https://github.com/ggml-org/llama.cpp/releases/tag/b13368), commit `7b923e60a`, CUDA 12.4 binary and matching `cudart` archive |
| Qwen3.8-27B Q4_K_M | [GGUF revision cc54a8a](https://huggingface.co/ggml-org/Qwen3.8-27B-GGUF/blob/cc54a8a3955ee1a099011952d0ef2eab24a7eab3/Qwen3.8-27B-Q4_K_M.gguf), SHA256 `c600de0300ae8a0eb3a6c0b8b5561b8b96f16bd2c863c2a66c42de29d391a747` |
| Gemma 4 26B-A4B Q4_0 | [GGUF revision 1ca99aae](https://huggingface.co/ggml-org/gemma-4-26B-A4B-it-GGUF/blob/1ca99aae748b4b01f609fa51eb23682ee5f00b85/gemma-4-26B-A4B-it-Q4_0.gguf), SHA256 `d208665ab1cd3a69f7a9a4bc59430e8448c8093d9b06334f566ac59d6d504a03` |

The server is native Windows CUDA and binds to loopback. Use a single resident model with one server slot. The WSL runner uses native Windows curl through the local bridge; a native Linux server can use `llm_windows_bridge=false`. The recorded launch arguments and server logs appear in [Qwen benchmark](../runs/llm-benchmark-qwen38/server-launch.json) and [Gemma benchmark](../runs/llm-benchmark-gemma4/server-launch.json).

Example startup from the project root, using the downloaded Gemma artifact:

```powershell
$exe = (Resolve-Path .work/llm/runtime/llama-server.exe).Path
$model = (Resolve-Path .work/llm/models/gemma-4-26B-A4B-it-Q4_0.gguf).Path
$server = Start-Process -FilePath $exe -ArgumentList @('-m',$model,'--host','127.0.0.1','--port','8089','-c','4096','-ngl','999','-np','1','--alias','gemma-4-26B-A4B-it-Q4_0','--reasoning','off','--jinja') -WindowStyle Hidden -PassThru
Invoke-RestMethod http://127.0.0.1:8089/health
```

Run the benchmark after health returns `ok` (no simulator launch).

```powershell
wsl -d EcoStreamUbuntu --cd /mnt/d/Sabbir/M/cellular-crash-agent -- .work/llm-env/bin/python study/benchmark_llm.py --config study/config/llm-study.json --out runs/llm-fixtures-gemma --cases 24 --windows-bridge --model gemma-4-26B-A4B-it-Q4_0 --model-file .work/llm/models/gemma-4-26B-A4B-it-Q4_0.gguf
```

These 24 synthetic decision fixtures measure schema validity, simple preference checks, latency, output tokens and GPU memory. They do not establish selected-action regret against simulator counterfactuals. The labeled development decision benchmark will require authorization for the development replay dataset. Measured summaries: [Qwen](../runs/llm-benchmark-qwen38/fixture-run/summary.json) and [Gemma](../runs/llm-benchmark-gemma4/fixture-run/summary.json). Stop the server process you started when the authorized benchmark and integration check are complete.

## Development replay and policy evaluation

Planning and input generation are available without launching ns-3. For example, from a Linux shell at the repository root:

```bash
python3 study/run.py prepare --config study/config/study.json --family cell_outage --seed 87022 --split train --out .work/episode-87022
```

After the relevant run is authorized, `study/run.py replay` uses the same configuration flags and adds `--epochs`, `--max-candidates`, and `--execute`. For a post-recovery branch, `--prefix` accepts a JSON mapping from earlier epoch to an action with `kind`, `target`, `subject`, and `value`. Each replay produces an anchor and action branches, then writes `labels.jsonl` and its completion record. Check replay equality and missing or rejected outcomes before using these records. Seed groups determine partitions before windowing. Compound scenarios are eligible only when using a held-out seed group. Use distinct episode seeds across primary-test families.

After development traces exist, train offline with `python3 study/models.py --config study/config/study.json --labels <completed labels.jsonl paths> --output <new model JSON>`. Validation diagnostics include Brier score, demand and service errors, ranking regret, and screening residuals. Inspect them before freezing thresholds and margins.

The `evaluate` mode requires `--execute`, a declared `--split`, and `--models` for learned arms. The original configuration retains **B0, B1, B2, B3, B4, P**. The v2 configuration also includes **R** (validation-tuned robust or learned deterministic selector) and **A** (latency-aware LangGraph planner with R fallback). A-point, A-no-twin, A-no-rollback and A-zero-delay are explicitly selectable mechanism ablations. Mixed stages serialize LLM-bearing branches through a local lock so model queuing does not distort decision latency. Test runs require the frozen configuration and preselected seed list. `study/analyze.py` analyzes matched episode directories, including optional subsets through `--arms`; `study/diagnostics.py` scores frozen models on completed independent diagnostic labels. Both are offline.

### Proposed main campaign (authorization pending)

Create the matrix without launching simulations. `prepare` emits the independently seeded development, nominal, diagnostic, stress, scale, ablation and alternative-model job configurations. The manifest is proposed until feasibility review, sample-size adjustment and protocol freeze.

```bash
python3 study/campaign.py prepare --manifest .work/campaign-v2-final/manifest.json
```

Example executable command for the development-label stage after explicit authorization (subsequent stages require their own appropriate authorization and fitted/frozen models).

```bash
.work/llm-env/bin/python study/campaign.py run --manifest .work/campaign-v2-final/manifest.json --stage development --batch initial --out runs/campaign-v2 --workers 4 --execute
```

The initial batch contains 60 episodes, stratified 8 train and 2 validation per eligible family. Audit saved results and quantify coverage without launching ns-3 using the command below. Use `--batch remaining` after the initial labels pass inspection and the remaining scope is authorized.

```bash
.work/llm-env/bin/python study/audit_labels.py --manifest .work/campaign-v2-final/manifest.json --runs runs/campaign-v2 --batch initial --output .work/initial-development-audit.json
```

Fit with `study/models.py` on completed development labels. Use `study/audit_opportunities.py --config ... --labels ... --models ... --output ...` to count measured safe-gain opportunities and calibrated menus with two or more interventions. The output labels any uncalibrated point-estimate counts as diagnostic. `study/benchmark_llm.py --labels ... --models ... --eligible-only` compares checkpoints on validation-selection menus with at least two passing interventions. This benchmark uses saved outcomes for scoring without exposing them to the planner or launching ns-3. Keep both calibrated and observed opportunity counts with its results.

The independent policy-validation manifest at `.work/policy-validation-eight-arm/manifest.json` uses 24 development-only seeds across six non-compound families. The first outage, backhaul, cascade and clean episodes use all eight arms. The other 20 use B0, P, R and A, for 112 possible continuations. Prepare a fresh validation manifest with the configured final primary model if it differs from the provisional checkpoint. After policy-validation scope is authorized and the chosen LLM and numerical models are available, use `--stage validation --models ...` with `campaign.py run`. Then verify matched provenance, treatment exposure and the proposed sample size with an offline audit. The compound family stays sealed and sizing uses variability from the other disruptions.

```bash
.work/llm-env/bin/python study/audit_validation.py --manifest "$validation_manifest" --runs "$validation_runs" --models "$fitted_bundle" --output "$readiness_report" --delta-seconds 1 --margin-pp 5
```

Prepare the final matrix with the chosen `--test-per-family` and a configuration carrying the chosen model alias and hash. Save the freeze with the fitted model, alternate artifact hash and predeclared margin. The freeze command performs no simulation.

```bash
.work/llm-env/bin/python study/freeze_protocol.py create --manifest "$final_manifest" --models "$fitted_bundle" --readiness "$readiness_report" --lock "$protocol_lock" --margin-pp "$protection_margin_pp" --alternate-model "$alternate_alias" --alternate-model-sha256 "$alternate_sha256"
```

Pass the lock to `campaign.py run --protocol-lock ...` for each authorized held-out stage. Use the same lock with `analyze.py` and `diagnostics.py` to check provenance. The all-arm primary analysis requires the frozen nominal episode set, margin, seed and bootstrap draw count. Keep the earlier manifests, stage outputs, and logs for deviations and retries.

Use `campaign.py status --manifest ... --out ...` to report missing or incomplete outputs offline. A complete paired episode keeps one live checkpoint session, including in any deliberate rerun. `replay_decisions.py --run ... --models ... --out ...` reconstructs controller decisions from saved observations and inference replies without starting ns-3 or the model server. The [engineering replay report](../runs/feasibility-verified-eight-policies/decision-reconstruction.json) reproduced all 40 decisions from the live A run using its recorded inference and synthetic feasibility twin.

In the alternate-model stage, both A and A-alt branch from the same live state. Start llama.cpp in router mode on the same loopback port with both files in `.work/llm/models` and `--models-max 1` to load one model at a time. Use the model IDs reported by `/v1/models` and the matching SHA256 values. The runner warms each model under the GPU lock, saves the warmup evidence and excludes it from per-decision delay. The paired analysis accepts `--arms A A-alt`. Keep timeout and controller settings identical across models.

## Modeling boundary

The radio and its NR handover requests run in 5G-LENA. The simulated fault closes cell user-plane admission and reduces transmit power. Backhaul capacity and critical-flow priority act at a transport admission point, with round-robin radio scheduling. The energy model approximates site consumption. Telemetry includes RSRP, downlink SINR, association, and admitted and offered packet load. Feasibility runs verified actuation, observed restoration, and phase-matched replay. The development fit and campaign will measure the forecasting, decision and sustained-service effects.
