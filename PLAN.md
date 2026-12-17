# Project Continuation Plan

**Project:** Agentic Digital Twin for Forecast-Guided and Verified Disaster Recovery in 5G/6G Cellular Networks  
**Team:** Sabbir Hossain (26-94030-1), Pritam Banik (25-93822-2)  
**Handoff date:** 2026-11-05  
**Current stage:** Proposal prepared. Simulator setup, implementation, dataset generation, and experiments are pending.

## 1. How to resume this project on another PC

1. Copy the entire `Disaster` folder to the new PC.
2. Open this folder as the project/workspace.
3. Read this plan and the [proposed methodology](paper/sections/methodology.tex). Use the methodology for the detailed experiment protocol and [the short proposal](Paper%20Topic.md) for the project overview.
4. The architecture, data pipeline, and experiment protocol describe planned work. Record what runs and what the measurements show as implementation proceeds.
5. Begin with **Milestone 0**. Build and run the simulator example, then test one reversible recovery action in a small outage scenario.
6. Update the status table and decision log after each milestone so a later session can resume without relying on chat history.

The proposal materials include `Paper Topic.md`, the IEEE proposal, and the extended IEEE-format proposal under `paper/`. Build notes and supporting files are listed in [paper/README.md](paper/README.md). Local build artifacts in `tmp/` can be skipped during transfer.

## 2. Current project snapshot

| Item | State | Evidence | Next action |
|---|---|---|---|
| Proposal | Prepared | `Paper Topic.md`, `Paper Topic.pdf`, `IEEE Proposal.tex`, and `paper/` | Carry the proposal and planned methodology to the new PC |
| Three seed-paper identities and DOIs | Metadata checked | References in Section 12 | Perform full-text competitor and novelty audit |
| Q1 statement | Checked for 2025 SCImago/SJR scheme | Journal-level classification, *Computer Networks and Communications* | Recheck if a different ranking database/year is required |
| System architecture | Proposed | Sections 4-5 of this plan | Validate through a small simulator feasibility spike |
| Simulator | Compatibility and runtime untested | ns-3 + 5G-LENA is the preferred platform | Run the NR example and one-action feasibility test |
| Dataset | Not created | Simulator-generated data is planned | Define schema, then generate pilot runs |
| Forecasting model | Not implemented | Candidate models listed below | Build only after dataset sanity checks |
| Digital twin | Not implemented | Predictive surrogate design below | Compare against non-twin baselines |
| Recovery agent | Not implemented | Bounded action design below | Implement deterministic agent first |
| Experiments/results | Not started | No raw runs or measured findings exist | Pilot, freeze protocol, then execute main study |
| Empirical manuscript | Pending | `paper/` contains proposal-stage text, methodology, and research records | Add evidence after the experiments |

## 3. Research objective

Develop and evaluate a bounded agentic controller that uses:

- short-horizon failure and traffic forecasting;
- a continuously updated cellular-network digital twin;
- counterfactual testing of candidate recovery actions;
- explicit safety constraints;
- post-action verification and rollback.

The target setting is a simulated 5G New Radio (NR) radio access network experiencing base-station failures, backhaul loss, limited power, mobility, and sudden emergency traffic. The proposal discusses possible relevance to future 6G networks.

### Primary research question

Can forecast-guided, digital-twin-verified agentic control restore critical cellular service faster and with fewer harmful actions than reactive or unverified recovery methods under compound disaster conditions?

### Working hypotheses

- **H1:** Forecast guidance reduces time to recovery relative to an otherwise matched reactive controller when failures or demand surges have usable precursors.
- **H2:** Digital-twin action screening reduces invalid or harmful actions relative to the same controller without screening.
- **H3:** Post-action verification and rollback reduce sustained service degradation when forecasts or twin predictions are wrong.
- **H4:** The complete framework reduces capped critical-service recovery time while keeping service loss for unaffected users within the preset margin.

### Falsifiers

The central idea is weakened if the complete framework does not improve the primary recovery metric over strong reactive baselines, if the twin frequently ranks actions incorrectly, if rollback adds more disruption than it prevents, or if gains disappear under unseen failure patterns, mobility, or forecast error. Negative or inconclusive findings must remain in the record.

## 4. Proposed system architecture

```text
Network-under-test (ns-3/5G-LENA)
        |
        v
Telemetry collector and state window
        |
        +---------------------> Failure/traffic forecaster
        |                               |
        v                               v
Continuously updated digital-twin state and short-horizon surrogate
        |
        v
Bounded recovery agent -> candidate actions -> twin counterfactual scoring
        |
        v
Safety gate -> selected action or no-op -> simulator executor
        |
        v
Post-action monitor -> accept action or rollback -> audit log
```

The network under test and the digital twin must be distinct. For the minimum viable study, the network under test will be an ns-3/5G-LENA simulation, while the twin will be a separate predictive surrogate updated from its telemetry. Merely running a static simulator and calling it a digital twin is insufficient.

### Planned telemetry

- Per-cell: active/failure state, transmit power, physical resource-block utilization, throughput, connected users, handover failures, backhaul state, and backup-energy state.
- Per-user or aggregated user groups: serving cell, location or mobility state, RSRP, SINR, throughput, latency, packet loss, and critical/non-critical service class.
- Context: simulated time, disaster event, traffic demand, weather or hazard severity if modeled, recovery actions, and action outcomes.

### Initial bounded action set

1. No action.
2. Reassociate eligible users with a neighboring cell.
3. Adjust a neighboring cell's transmit power within a predefined safe range.
4. Adjust scheduling priority for critical traffic flows.

The verification step can restore the saved configuration for an applied action when reversal is feasible. The first run uses only no-op and one bounded transmit-power adjustment. The primary comparison uses fixed terrestrial infrastructure. UAVs, cells on wheels, antenna tilt, and backhaul rerouting are possible extensions.

### Safety gate

Reject a candidate action if the twin predicts any hard constraint violation, including excessive degradation to unaffected users, energy-budget violation, prohibited oscillation, action-rate limits, or failure to improve the recovery objective beyond a defined margin. All thresholds must be versioned in configuration files rather than embedded in analysis code.

## 5. Recommended implementation path

### Default platform

- **Operating environment:** WSL2 Ubuntu or native Linux.
- **Network simulator:** ns-3 with a compatible 5G-LENA NR release.
- **Control and analysis:** Python 3.11 or a version confirmed compatible during setup.
- **Simulator/controller bridge:** select after a compatibility spike among a supported shared-memory, socket, or file-based interface. Do not assume an ns-3 bridge works with the chosen 5G-LENA version without testing it.
- **Configuration:** YAML or JSON files committed with every run.
- **Data:** Parquet for telemetry and CSV/JSON for compact run summaries and manifests.

Do not pin ns-3, 5G-LENA, compiler, CUDA, or bridge versions until Milestone 0 successfully builds and runs a small example. After that test, record exact versions in an environment manifest and do not silently upgrade during the main study.

### Hardware and run budget

| Machine | Planned use |
|---|---|
| Ryzen 7 7700, 8 cores / 16 threads, about 16 GB RAM, integrated Radeon graphics | Development, simulator setup, small runs, and lightweight CPU models |
| Core i9, RTX 4090, 64 GB RAM (team-reported) | Preferred for the full campaign and parallel simulator episodes. The GPU is optional for the initial CPU models. |

Start with one simulation job and measure wall-clock time, peak RAM, and trace size on the target machine. Use those measurements to choose the worker count, estimate storage for training replays and held-out runs, and size the campaign. Record the receiving PC's OS, exact CPU model, available RAM and disk space, and simulator build versions. Throughput and storage estimates are pending the pilot.

### Agent design

The minimum viable agent should be deterministic and auditable:

1. Observe a fixed telemetry window.
2. Read forecast probabilities and expected demand.
3. Generate only actions permitted by the action schema.
4. Ask the twin to predict each candidate's short-horizon outcomes.
5. Apply the safety gate and choose the best feasible candidate, including no-op.
6. Execute one action.
7. Verify observed outcomes over a fixed window.
8. Accept or roll back and log the complete decision trace.

This perceive-plan-act-verify loop is the agentic contribution. An LLM is **not required** for the control loop and should not be added unless it provides a testable benefit. If later used, restrict it to structured candidate generation or explanation; schema validation, safety constraints, execution, and rollback must remain deterministic.

## 6. Data plan

The initial study uses simulator-generated telemetry and automatic labels from event logs and measured service outcomes. It can begin without operator data or manual labeling. The team still needs to set plausible scenario ranges, review service thresholds, and check simulated behavior. Conclusions apply to the tested simulation conditions. Field validation would require operational traces or a physical testbed.

| Dataset | How to generate it |
|---|---|
| Forecasting | At each decision time, collect telemetry available by then. Label whether critical service falls below its target over the forecast horizon under no new intervention. Record future offered demand as a separate target. Include disruptions with observable precursors and abrupt failures handled reactively. Keep the scheduled future fault and ground truth out of the input features. |
| Digital twin | Replay the same episode up to a decision point for each feasible action, including no-op. Keep topology, previous actions, traffic and mobility inputs, and fault schedule matched across branches. Check that pre-action telemetry agrees at the decision point. Record the resulting critical and unaffected service fractions over the fixed horizon. Use documented random streams and pre-generated exogenous inputs where practical. |
| Final evaluation | Run the methods from Section 8 on the same held-out episode conditions. Save telemetry, disruption and action logs, recovery time, and service attainment for both user groups. Save per-run configuration and seed so outcomes can be reproduced. |

### Independent experimental unit

One matched scenario episode is the independent unit. An episode shares topology, workload, fault configuration, and exogenous inputs across methods and replay branches. Use separate identifiers for each run within the episode. Compute uncertainty over matched episodes.

### Proposed run identifiers

```text
scenario_id
episode_id
run_id
topology_id
workload_id
failure_id
method_id
replay_action_id
seed
split
config_hash
code_revision
start_time
completion_status
```

### Split strategy

- Assign whole episodes to train, validation, or test before generating overlapping telemetry windows. Keep all methods, matched action replays, and windows from a given episode in the same split.
- Fit preprocessing and learned models on training runs only.
- Generate forecast features for twin training out of fold using episode groups.
- Use validation runs for thresholds, model selection, and tuning.
- Keep final test runs untouched until the protocol is frozen.
- Include tests with unseen seeds, at least one unseen failure combination, and preferably an unseen traffic or mobility profile.
- Record any topology used during tuning; it cannot later be called an unseen test topology.

## 7. Disaster scenarios and workloads

Start with a small multi-cell topology and one simulated cell outage. The pilot will determine a workable user count, simulation duration, and telemetry frequency.

Scenarios for the expanded study:

1. Single base-station failure.
2. Two-stage cascading base-station failure.
3. Backhaul loss with radio hardware still active.
4. Emergency traffic surge with user mobility.
5. Base-station failure combined with limited backup power.
6. Forecast error or telemetry delay stress test.

Each scenario must specify the pre-failure warm-up period, failure time, recovery window, affected components, traffic distribution, mobility model, energy assumptions, and success threshold.

## 8. Evaluation protocol

### Baselines

- **B0 - No recovery:** records natural degradation and establishes scenario severity.
- **B1 - Reactive heuristic:** fixed threshold and rule-based action without forecast or twin.
- **B2 - No twin screening:** retain the forecast trigger and hard action limits. Rank feasible actions using the fixed load-aware heuristic.
- **B3 - No forecast:** trigger on an observed service breach and use the telemetry-only twin.
- **B4 - No rollback:** keep post-action monitoring and breach logging while suppressing restoration.
- **P - Full framework:** forecast + twin screening + bounded execution + verification/rollback.

All methods must receive the same allowed telemetry, scenario seeds, resource limits, and action bounds except where an ablation intentionally removes information.

### Metrics

**Primary metric.** Capped time to sustained critical-service recovery, measured from disruption to the start of the first full window that meets the service target throughout. Runs without recovery within the horizon contribute the cap and are flagged separately. The primary comparison is the full controller versus the reactive heuristic on held-out episodes. Success also requires staying within the preset service-loss margin for unaffected users over the same horizon. Use the [proposed methodology](paper/sections/methodology.tex) for the confirmation window and interval rules.

**Secondary metrics:**

- critical-user service availability over the recovery horizon;
- percentage of critical users meeting the defined signal/throughput/latency target;
- network capacity scalability or an explicitly documented equivalent;
- fifth-percentile user throughput;
- packet loss, latency, and service-level violations;
- degradation experienced by unaffected users;
- invalid-action rate and no-op rate;
- rollback frequency and rollback success;
- recovery energy cost under the simulator's stated energy model;
- forecast discrimination/calibration and twin prediction error;
- controller decision latency and simulation runtime.

Do not claim physical energy savings unless the measurement boundary and energy model justify that claim. In a simulation-only study, describe simulated energy cost.

### Repetition and uncertainty

- Use a small paired pilot to estimate runtime and variability.
- Set the main repetition count from observed variability, desired interval precision, and the available run budget.
- Pair methods on the same scenario configuration, exogenous inputs, and seed.
- Report effect sizes and confidence intervals over matched episodes, retaining the pairing in the analysis.
- Preserve failed, crashed, excluded, and rerun cases with reasons.

### Claim-test map

| Intended claim | Required comparison | Measurement | Unit/uncertainty | Failure interpretation |
|---|---|---|---|---|
| Forecasting improves proactive recovery | P vs. B3 | Capped recovery time, availability | Paired episodes with and without usable precursors | Restrict the forecast claim to supported conditions |
| Twin screening prevents harmful actions | P vs. B2 | Post-action breach rate, unaffected-user service loss | Paired episodes | Reassess twin ranking and screening thresholds |
| Rollback limits damage from wrong decisions | P vs. B4 | Duration and severity of post-action degradation | Matched stress episodes with forecast or twin error | Reassess the rollback benefit |
| Full framework improves disaster recovery | P vs. B1 on held-out episodes | Capped recovery time and unaffected-user service attainment | Paired episodes with the joint recovery and service-loss criterion | Report which criterion the controller meets |
| Benefits generalize beyond trained conditions | P and strongest baseline on held-out failure/workload/topology | Recovery and safety metrics | Held-out scenario runs | Restrict scope to tested conditions |

## 9. Milestones

### Milestone 0 - Transfer and simulator feasibility

- [ ] Copy the full project folder and verify the source hashes in Section 13.
- [ ] Initialize Git if no repository exists; commit the proposal and this plan.
- [ ] Record OS, CPU, GPU if any, RAM, storage, Python, compiler, and simulator versions.
- [ ] Install a compatible ns-3 + 5G-LENA environment.
- [ ] Build and run one official NR example. Save the exact build and run commands.
- [ ] Export a small telemetry sample with timestamps, cell or user IDs, and measured service. Check which signal-quality, cell-load, and association traces are available in the chosen version.
- [ ] Start the one-action feasibility test below and record wall-clock time, peak RAM, and trace size.

**Exit criterion.** A documented command runs the NR example and exports readable telemetry. The one-action test checks whether the same simulator supports the required runtime controls. If an essential control remains unsupported, document which operation failed and evaluate Simu5G as the fallback.

#### First implementation run

1. Use a small multicell scenario with critical and ordinary traffic. Schedule one simulated base-station outage and verify that the affected cohort's service degrades.
2. Run a matched no-op episode and a repeat with one bounded transmit-power adjustment at a surviving cell. Check that the simulator applies the new setting and that its effect is observable in telemetry.
3. Exercise the rollback path and confirm that it restores the recorded configuration setting. Keep elapsed time, lost packets, and the outage in the run history.
4. Save the pre-action, applied, and restored settings, the service traces, run configuration, seed, elapsed wall time, peak RAM, and trace size. Use this evidence to decide when to add more actions and how far to scale dataset generation.

### Milestone 1 - Scenario engine and baseline network

- [ ] Create configuration-driven topology, traffic, mobility, and seed handling.
- [ ] Add warm-up, measurement, failure, and recovery windows.
- [ ] Implement single base-station failure and no-recovery baseline.
- [ ] Add manifest, logs, configuration snapshot, and completion status for every run.
- [ ] Add sanity plots for signal quality, throughput, cell load, and user association.

**Exit criterion:** repeated seeds produce plausible variation, failure causes measurable degradation, and the raw output can be traced to its configuration.

### Milestone 2 - Recovery actions and reactive baseline

- [ ] Implement the bounded action schema and validation.
- [ ] Validate the power adjustment from the first run, then add user reassociation and critical-flow prioritization as supported by the simulator.
- [ ] Add no-op and rollback primitives.
- [ ] Implement B1 reactive heuristic.

**Exit criterion:** each action has an isolated test showing when it is allowed, rejected, applied, and reversed.

### Milestone 3 - Dataset v0 and forecasting

- [ ] Generate training/validation scenario runs without using final test configurations.
- [ ] Create split manifests by matched episode, with all replay branches grouped together.
- [ ] Establish persistence and simple statistical forecasting baselines.
- [ ] Train a lightweight outage-risk and/or traffic-demand model.
- [ ] Evaluate discrimination, calibration, horizon sensitivity, and false alarms.

**Exit criterion:** the forecast has a documented input window, horizon, label, split, and baseline comparison. If no useful precursor exists, retain a reactive framework and narrow H1.

### Milestone 4 - Digital twin surrogate

- [ ] Generate matched action replays and verify that the branches agree before action. Define the twin input as current state + candidate action + forecast context.
- [ ] Predict short-horizon recovery outcomes and uncertainty or error bounds.
- [ ] Test ranking accuracy: whether the twin selects the better of two candidate actions.
- [ ] Test prediction drift under unseen loads/failures.

**Exit criterion:** the twin is updated from live telemetry and predicts action-conditioned outcomes better than a simple baseline. Otherwise use the simpler model and narrow the digital-twin claim.

### Milestone 5 - Agentic closed loop

- [ ] Integrate observe, forecast, plan, screen, act, verify, and rollback.
- [ ] Log state, candidates, predicted outcomes, rejected actions, selected action, observed outcome, and rollback reason.
- [ ] Implement the no-screening, no-forecast, and no-rollback ablations using the same code path where possible.
- [ ] Add tests for missing telemetry, delayed data, infeasible actions, and oscillation.

**Exit criterion:** one controlled scenario completes the full loop with an auditable decision trace.

### Milestone 6 - Pilot and protocol freeze

- [ ] Run all methods on a small set of scenarios and paired seeds.
- [ ] Measure wall time, memory, failure rate, and metric variance.
- [ ] Finalize thresholds, primary metric, tuning budget, seeds, and test scenarios.
- [ ] Save the frozen protocol and identify any deviations after this point.

### Milestone 7 - Main experiments and analysis

- [ ] Run the frozen comparison matrix.
- [ ] Preserve every run manifest and failure log.
- [ ] Aggregate only through versioned scripts.
- [ ] Produce confidence intervals, ablations, robustness tests, and efficiency results.
- [ ] Check tables and plots against raw runs.

### Milestone 8 - Empirical manuscript

- [ ] Complete the full-text literature and closest-competitor audit.
- [ ] Update the existing claim-evidence register with links from the main claims to runs and analysis.
- [ ] Update the proposed methodology to describe the implementation and experiment protocol used.
- [ ] Report simulation boundaries, negative findings, limitations, and reproducibility details.
- [ ] Select a target journal only after scope, evidence, fees, and current requirements are checked.

## 10. Planned project structure

Create directories only as implementation begins; do not add empty structure merely for appearance.

```text
Disaster/
├── PLAN.md
├── Paper Topic.md
├── Paper Topic.pdf
├── IEEE Proposal.tex
├── IEEE Proposal.pdf
├── architecture.svg              # editable proposal architecture diagram
├── paper/                        # IEEE-format proposal, source files and research records
├── README.md                     # setup and reproduction entry point
├── environment/                  # pinned versions and installation notes
├── configs/                      # topology, scenarios, methods, protocol
├── simulator/                    # ns-3/5G-LENA integration and failure injection
├── src/
│   ├── telemetry/
│   ├── forecasting/
│   ├── digital_twin/
│   ├── agent/
│   └── evaluation/
├── tests/
├── data/
│   ├── manifests/
│   ├── raw/                      # immutable generated telemetry
│   └── processed/                # reproducibly derived data
├── runs/                         # per-run configs, logs, and summaries
└── results/                      # aggregate tables and figures
```

Never store the only copy of raw results inside a temporary directory. Large generated data may be transferred separately, but its manifest, hash, generator configuration, and code revision must remain with the project.

## 11. Portability and transfer checklist

- [ ] Copy `PLAN.md`, `Paper Topic.md`, `Paper Topic.pdf`, `IEEE Proposal.tex`, `IEEE Proposal.pdf`, `architecture.svg`, and the entire `paper/` folder. Include `paper/` explicitly when transferring via Git, since it was untracked at the handoff review.
- [ ] Include all code, configuration, environment, tests, manifests, and research records once they exist.
- [ ] Include Git history or the `.git` directory if a repository has been initialized.
- [ ] Do not rely on absolute paths such as `D:\1.msc\Disaster`; resolve paths from the project root.
- [ ] Keep secrets and API keys outside the project and document required variable names only.
- [ ] Record large files omitted from transfer and how to regenerate or retrieve them.
- [ ] Verify hashes of important source, configuration, and raw-result files after transfer.
- [ ] On the new PC, rerun the smallest smoke test before continuing experiments.
- [ ] Do not combine results produced by changed simulator/configuration versions without documenting and testing compatibility.

## 12. Verified seed references

1. Y. Huang, Y. Xie, Z. Chen, X. Xue, Q. Sun, N. Li, C.-L. I, and J. Qiao, “AI Empowered Modeling, Closed-Loop Optimization, and Field Trials of RAN Digital Twin,” *IEEE Network*, vol. 40, no. 1, pp. 154-164, 2026; published online 2025. https://doi.org/10.1109/MNET.2025.3565716.
2. M. Sheng, X. Chen, J. Liu, J. Li, and T. Q. S. Quek, “Toward Disaster-Resistant Cellular Communication Networks Based on Network Capacity Scalability,” *IEEE Transactions on Wireless Communications*, vol. 24, no. 6, pp. 5310-5322, 2025. https://doi.org/10.1109/TWC.2025.3546675.
3. W. Raza, M. U. B. Farooq, A. Ijaz, M. Manalastas, and A. Imran, “AI-Powered Resilience: A Dual-Approach for Outage Management in Dense Cellular Networks,” *Computer Communications*, vol. 236, art. 108129, 2025. https://doi.org/10.1016/j.comcom.2025.108129.

The DOI identities and journal metadata have been checked. The three journals were Q1 under the 2025 SCImago/SJR scheme in *Computer Networks and Communications*. This does not prove the proposed contribution is novel or guarantee publication. A full-text closest-competitor search and claim-support ledger remain required.

## 13. Transfer verification hashes

These hashes identify the proposal files at the time this handoff was created:

```text
Paper Topic.md
SHA256 F4190807F00EBDD14C163B079EEFB6332B9680C510905EBFACC437A8E24D5F84

Paper Topic.pdf
SHA256 E5E89CDFA0510829FB9B0B648F5CD0F28A80061E5853040DEBD0D8CE5BB76ED5

architecture.svg
SHA256 20FE5D6AD5EE718B8059179AA70C005DD7A81752F01154DAEEFCEF15D32E9166
```

If a listed file is intentionally edited, update its hash and record the change in the decision log. A hash mismatch after a simple copy may indicate an incomplete or altered transfer.

## 14. Decision and deviation log

| Date | Decision or deviation | Reason | Evidence/impact |
|---|---|---|---|
| 2026-11-05 | Selected the agentic digital-twin cellular disaster-recovery topic | Best alignment with agentic AI, digital twins, forecasting, streaming telemetry, and disaster recovery | Proposal created |
| 2026-11-05 | Use simulator-generated data for the initial study | Avoids dependence on unavailable operator data and manual labeling | Limits claims to simulation until external validation |
| 2026-11-05 | Recommend ns-3 + 5G-LENA as the first implementation path | Open-source, cellular-focused, and portable through Linux/WSL2 | Compatibility must be demonstrated in Milestone 0 |
| 2026-11-05 | Keep the agent bounded and auditable; LLM optional | Safety and reproducibility are central to the research question | LLM cannot directly bypass action validation or the safety gate |

Append future decisions rather than rewriting history. Record protocol changes after Milestone 6 as deviations, with the affected runs and required reruns.

## 15. Exact next task

On the new PC, start with Milestone 0.

1. Check the transfer checklist and verify all three hashes in Section 13.
2. Inspect the repository status and confirm that the proposal sources and `paper/` are present.
3. Record the new PC's OS and hardware. Build and run a compatible ns-3/5G-LENA NR example.
4. Save the installation, build, and run commands and version identifiers in `environment/` or the project root `README.md`.
5. Run the one-action feasibility test and save the telemetry, settings, runtime, peak RAM, and trace size.
6. Update the snapshot with the actual outcome and any blocker.

### Suggested restart prompt

> Read `PLAN.md` and the proposed methodology in `paper/sections/methodology.tex`. The project is at the proposal stage. Verify the transferred files, then run the ns-3/5G-LENA example and the one-action feasibility test in Milestone 0. Record the environment, telemetry, and measured resource use in the project and update the plan with the outcome.
