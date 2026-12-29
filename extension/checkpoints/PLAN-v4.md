# Project Continuation Plan

**Persistent checkpoint rule (user instruction, 2026-12-23).** Every simulation or analysis stage must preserve completed job identities, raw artifacts, failure attempts, and the next unfinished phase. Resume from a verified checkpoint after interruption. For v4, repeat the authorized stage command without a resume flag. Historical campaigns use `--resume` with their original manifest, output root, and protocol. Preserve incomplete attempts and rerun the entire affected matched episode when needed. All authorized stages have completed. Preserve the sealed records separately from future work. The current checkpoint is [runs/pre-main-readiness/study-checkpoint.json](runs/pre-main-readiness/study-checkpoint.json).

**Project:** Agentic Digital Twin for Forecast-Guided and Verified Disaster Recovery in 5G/6G Cellular Networks  
**Team:** Sabbir Hossain (26-94030-1), Pritam Banik (25-93822-2)  
**Handoff date:** 2026-11-05  
**Last updated:** 2026-12-29

**Current stage** All 994 included jobs finished. The primary and diagnostic stages retain v4. The 602 exploratory jobs follow the prospective [v4r timing amendment](results/amendment.md) made during the campaign. Earlier planner outputs are archived separately and excluded. See the [verified stage counts](results/verification.json), [final checkpoint](results/combined.json), [resource ledger](results/records.csv) and [recovery guide](README.md). No further simulations are needed.

The [lock](runs/final-protocol-v4/lock.json) binds the corrected P, original B2, scheduler-matched B2M, simulator, libraries, models, stage matrix and analysis. [Read the offline checks](runs/final-protocol-v4/offline.json) and [independent development findings](paper/research/independent-matched.md). The scheduler-matched advantage depended on backhaul, and the cascade protection was shared by both policies.

**Completed development:** The 300 base episodes and 60 prior-action replays yielded 4,956 labels and 3,945 exact replay-prefix matches. The earlier 24-episode A/R evaluation found no LLM-induced action changes in the 20 disruption episodes. The offline audit found differences in 36 of 232 arm pairs before their commands differed. These findings motivated the revised P/B2 comparison and repeatability check.

## Current research direction — calibrated twin-guided recovery

The [frozen protocol](paper/research/final-protocol-v4.md) governs execution. The [earlier research plan](paper/research/llm-study-plan.md) documents design history. The [closest-competitor review and journal assessment](paper/research/llm-related-work.md) covers 12 closely related published papers and additional recent overlap. The 2026 literature includes post-disaster twin synchronization/resource allocation, digital-twin handover validation, LLM-assisted recovery and safe agentic RAN optimization. The primary question is whether calibrated twin-guided action selection reduces critical-service deficit within a five-point ordinary-service protection margin. The first target is **IEEE Transactions on Network and Service Management**, Q1 in SCImago 2025 Computer Networks and Communications; TCCN is the alternative.

- **Secondary planner:** Qwen3.8-27B Q4_K_M had lower measured regret than Gemma 4 26B-A4B Q4_0 on seven labeled development menus. Gemma is the alternate. The LangGraph planner permits four requests per episode with an 8-second timeout, simulated inference delay, revalidation and deterministic fallback.
- **Method** — Use the corrected twin and two forecast heuristics. B2 retains strict priority. B2M shares rotating priority and bounded radio recovery with P. Record infeasible offline restorations separately and retain them in the unresolved count. Preserve the original development evidence.
- **Outcome** — Test P versus B2 first, then P versus B2M in a fixed sequence. Require lower critical deficit and less than five percentage points of protected harm using the one-sided bounds. Report both contrasts, family effects and leave-one-family-out sensitivity.
- **Allocation** — The [updated sizing](runs/final-protocol-v4/sizing.json) uses 50 seeds per family for a 0.5 s planning effect. The pre-outcome amendment retains the 210 original nominal seeds and adds 140. The [matrix](runs/final-protocol-v4/manifest.json) covers 300 disruptions and 50 clean controls. The 1,050 nominal policy records and six companion arms on the same seeds have separate execution stages. Preserve the 42 diagnostic, 126 robustness, 42 ablation, 42 alternate and 42 scale cases as exploratory work.
- **Primary result** P met both criteria against B2. The critical deficit bound failed against B2M. Removing backhaul reversed the mean critical advantage against each comparator. See the [analysis](results/nominal-report.md).
- **Next milestone** Complete the author and journal checks in the [final review](paper/research/final-review.md). Preserve the failure cases and null findings in any revision.

The [completed manuscript](paper/manuscript.pdf) includes the ordered tests, diagnostic failures, planner comparisons and limitations. Use [paper/manuscript.tex](paper/manuscript.tex) as the only entry point.

## Historical planning notes

The [compiled manuscript](paper/manuscript.pdf) now follows v4 through Methodology. The [study review](paper/research/v4-review.md) documents the matched sensitivity and calibration limitations. Historical sections describe earlier designs. Keep Results and Discussion pending measured evidence.

## 1. Resume this workspace

Use [paper/manuscript.tex](paper/manuscript.tex) as the manuscript entry point. [Paper Topic.md](Paper%20Topic.md), [IEEE Proposal.tex](IEEE%20Proposal.tex), and their PDFs are the original proposals. The current manuscript and research records are in [paper/](paper/README.md). Build and run instructions are in [study/README.md](study/README.md).

The user must explicitly authorize any simulation, including an official NR example, smoke run, one-action pilot, or replay that generates a dataset.

## 2. Current project snapshot

| Item | State | Evidence and unresolved verification |
|---|---|---|
| IEEE Transactions draft | Compiled through Methodology | [Editable source](paper/manuscript.tex), [PDF](paper/manuscript.pdf), [bibliography](paper/references.bib), and [audit notes](paper/research/review-notes.md). Results and Discussion need measurements. |
| Simulator environment | Pinned, patched and built | [Build](study/build.sh) pins ns-3.49, 5G-LENA v5.3 and the SGW/X2/P2P patches. Ubuntu 24.04 WSL2, GCC 14, Python, CUDA llama.cpp and model artifacts are documented in the [runbook](study/README.md). |
| Scenario and measurement | Expanded implementation exercised | Seven families completed nominal three-cell engineering pairs with shared prefixes. The repaired seven-cell, 56-user recorded-action run completed all 80 epochs. Logs preserve seeded faults, raw telemetry, action/verification, runtime, peak RSS and trace size. |
| Forecast and twin | Implemented and checked with synthetic records | Out-of-fold forecasts, ridge and tree options, independent calibration buffers, loss and gain diagnostics, and robust baseline selection. Actual fitting and efficacy await development authorization. |
| Recovery and comparators | Three actions, reversal and reassociation verified | [Actuator checks](runs/feasibility-final-actuators/feasibility-summary.json) verify power 24→27→24 dBm, handover 0→1→0, transport priority 0→1→0 and native reassociation for four disconnected users. |
| Replay and controller | Decision barrier fixed and verified | The [original pilot rerun](runs/feasibility-live-checkpoint-pilot/pilot-checks.json) passes exact pre-action matching. Three v2 duplicate tests and a horizon-limited action branch passed. The live LLM path ran with a synthetic numerical twin. See [feasibility evidence](paper/research/feasibility-evidence.md). |

## 3. Research objective

Develop and evaluate a bounded agentic controller that uses:

- short-horizon failure and traffic forecasting;
- a continuously updated cellular-network digital twin;
- counterfactual testing of candidate recovery actions;
- explicit safety constraints;
- post-action verification and rollback.

The target setting is a simulated 5G New Radio (NR) radio access network experiencing base-station failures, backhaul loss, limited power, mobility, and sudden emergency traffic. The proposal discusses possible relevance to future 6G networks.

### Primary research question

Does calibrated twin-guided recovery reduce critical unmet-service time compared with a forecast-triggered heuristic while protecting ordinary users under the same physical and rollback constraints?

### Working hypotheses

- **H1:** Forecast guidance reduces time to recovery relative to an otherwise matched reactive controller when failures or demand surges have usable precursors.
- **H2:** Digital-twin action screening reduces invalid or harmful actions relative to the same controller without screening.
- **H3:** Post-action verification and rollback reduce sustained service degradation when forecasts or twin predictions are wrong.
- **H4:** P reduces critical unmet-service time relative to B2 while keeping ordinary-service loss below five percentage points.

### Falsifiers

The central idea is weakened if the complete framework does not improve the primary recovery metric over the forecast-triggered B2 baseline, if the twin frequently ranks actions incorrectly, if rollback adds more disruption than it prevents, or if gains disappear under unseen failure patterns, mobility, or forecast error. Negative or inconclusive findings must remain in the record.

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

- Per-cell: active/failure state, transmit power, offered and admitted packet load, connected users, backhaul state, and backup-energy state. Transport load is the measured load indicator. Physical resource-block utilization is outside the current measurement plan.
- Per-user or aggregated user groups: serving cell, location or mobility state, RSRP, SINR, throughput, latency, packet loss, and critical/non-critical service class.
- Context: simulated time, disaster event, traffic demand, weather or hazard severity if modeled, recovery actions, and action outcomes.

### Initial bounded action set

1. No action.
2. Reassociate eligible users with a neighboring cell.
3. Adjust a neighboring cell's transmit power within a predefined safe range.
4. Adjust transport-admission priority for critical traffic flows.

The verification step can restore the saved configuration for an applied action when reversal is feasible. The first run uses only no-op and one bounded transmit-power adjustment. The primary comparison uses fixed terrestrial infrastructure. UAVs, cells on wheels, antenna tilt, and backhaul rerouting are possible extensions.

### Safety gate

Reject a candidate action if the twin predicts any hard constraint violation, including excessive degradation to unaffected users, energy-budget violation, prohibited oscillation, action-rate limits, or failure to improve the recovery objective beyond a defined margin. All thresholds must be versioned in configuration files rather than embedded in analysis code.

## 5. Recommended implementation path

### Default platform

Ubuntu 24.04 under WSL2 or native Linux. The local distribution is `EcoStreamUbuntu`. [build.sh](study/build.sh) pins ns-3.49 and 5G-LENA v5.3 at their inspected release commits. The adapter and Python controller exchange synchronous typed messages per observation epoch. JSON records the inputs, decisions, outcomes, and manifests without a separate data service. The successful compile and link qualify the version pair for the pilot. Freeze the campaign environment after checking its runtime behavior.

### Hardware and run budget

| Machine | Planned use |
|---|---|
| Ryzen 7 7700, 8 cores / 16 threads, about 16 GB RAM, integrated Radeon graphics | Development, simulator setup, small runs, and lightweight CPU models |
| Core i9-14900KF, RTX 4090, about 64 GiB physical RAM | Measured feasibility and inference host. The GPU is optional for the initial CPU models. |

The [feasibility record](paper/research/feasibility-evidence.md) documents the observed host, toolchain, wall time, RAM and trace sizes. The first authorized development batch will establish longer-run throughput and storage before expanding the campaign.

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

This is the existing perceive-plan-act-verify controller and will remain an essential comparator. The [LLM-enhanced protocol](paper/research/llm-study-plan.md) adds a testable structured action-ranking and replanning policy with bounded calls and simulated inference delay. Schema validation, safety constraints, execution and rollback remain deterministic.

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

**Original six-arm primary metric.** Capped time to sustained critical-service recovery, measured from disruption to the start of the first full window that meets the service target throughout. Runs without recovery within the horizon contribute the cap and are flagged separately. The current P versus B2 protocol uses critical unmet-service time and ordinary-service noninferiority as the joint main criterion, retaining capped recovery time as a secondary measure.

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

- [ ] Copy the project to a receiving machine when a destination is specified. The proposal source hashes were verified in this workspace.
- [x] Confirm the current workspace is under Git and the original proposal has a committed revision.
- [x] Record the current host and toolchain in the [feasibility evidence](paper/research/feasibility-evidence.md).
- [x] Install and build the pinned ns-3.49 + 5G-LENA v5.3 environment.
- [ ] Validate the official NR example if that scope is authorized and record its output. The current build compiles the study executable.
- [x] Export a [telemetry sample](runs/implementation-audit/telemetry-sanity.csv) with timestamps, user ID, signal quality, packet load, association and measured service.
- [x] Run the authorized one-action pilot and record wall time, peak RAM, trace size, applied power and rollback (Section 15).

**Exit criterion.** The documented study executable runs the matched pilot, exports readable telemetry and exercises the required runtime controls. The standalone NR example is a separate optional compatibility check if authorized.

#### First implementation run

1. Use a small multicell scenario with critical and ordinary traffic. Schedule one simulated base-station outage and verify that the affected cohort's service degrades.
2. Run a matched no-op episode and a repeat with one bounded transmit-power adjustment at a surviving cell. Check that the simulator applies the new setting and that its effect is observable in telemetry.
3. Exercise the rollback path and confirm that it restores the recorded configuration setting. Keep elapsed time, lost packets, and the outage in the run history.
4. Save the pre-action, applied, and restored settings, the service traces, run configuration, seed, elapsed wall time, peak RAM, and trace size. Use this evidence to decide when to add more actions and how far to scale dataset generation.

### Milestone 1 - Scenario engine and baseline network

- [x] Create configuration-driven topology, traffic, mobility, and seed handling.
- [x] Add warm-up, measurement, failure, and recovery windows.
- [x] Implement the single base-station outage model and no-recovery baseline. Verify the runtime effects separately.
- [x] Implement manifests, logs, configuration snapshots, and per-run completion status.
- [x] Plot signal quality, throughput, cell load and user association from [saved handover feasibility telemetry](paper/research/telemetry-sanity.png).

**Exit criterion:** repeated seeds produce plausible variation, failure causes measurable degradation, and the raw output can be traced to its configuration.

### Milestone 2 - Recovery actions and reactive baseline

- [x] Implement the bounded action schema and validation.
- [x] Wire the power, native handover, and transport-priority actions.
- [x] Add no-op and rollback primitives and the B1 reactive heuristic.
- [x] Verify actual power application and restoration in the one-action pilot.
- [x] Verify [native reassociation, commanded X2 handover and reversal, and transport prioritization and reversal](runs/feasibility-final-actuators/feasibility-summary.json).

**Exit criterion:** each action has an isolated test showing when it is allowed, rejected, applied, and reversed.

### Milestone 3 - Dataset v0 and forecasting

- [x] Generate and audit the initial 60 training and validation episodes without using final test configurations.
- [x] Generate and audit the remaining 240 development and 60 prior-action replays.
- [x] Implement seed-group partitions and matched episode identifiers.
- [x] Implement the [offline label audit](study/audit_labels.py) for prefix provenance, no-op coverage, action types, branch completion and balance by development split.
- [x] Implement the logistic risk and ridge demand models with persistence and training-frequency references.
- [x] Fit and select the paired-effect models and decision-calibration margins using all authorized development labels.
- [ ] Evaluate discrimination, calibration, horizon sensitivity, and false alarms.

**Exit criterion:** the forecast has a documented input window, horizon, label, split, and baseline comparison. If no useful precursor exists, retain a reactive framework and narrow H1.

### Milestone 4 - Digital twin surrogate

- [x] Implement the replay prefix-equality check and both action-conditioned twin models.
- [x] Add direct paired-effect fitting and compare candidates on group-weighted validation effect errors. Report absolute service error and keep calibration independent by family.
- [x] Verify matched pre-action agreement on [duplicate engineering continuations](runs/feasibility-v2-duplicate-continuations/feasibility-summary.json) and a [complete short outcome window](runs/feasibility-short-counterfactual/feasibility-summary.json).
- [x] Generate and audit the initial scientific development replay labels.
- [ ] Measure short-horizon prediction errors and validate any selected screening buffers.
- [ ] Test ranking accuracy: whether the twin selects the better of two candidate actions.
- [ ] Test prediction drift under unseen loads/failures.

**Exit criterion:** the twin is updated from live telemetry and predicts action-conditioned outcomes better than a simple baseline. Otherwise use the simpler model and narrow the digital-twin claim.

### Milestone 5 - Agentic closed loop

- [x] Integrate observation, forecast, selection, screening, actuation, verification, and rollback.
- [x] Record telemetry, predicted outcomes, screening decisions, execution acknowledgements, and verification outcomes.
- [x] Implement the no-screening, no-forecast, and no-rollback ablations in the shared controller.
- [x] Check policy branches, delayed observations, and verification and rollback decisions with synthetic inputs.
- [x] Validate [stale-telemetry abstention and the forward-action budget](runs/feasibility-observation-guard/summary.json) in a paired engineering run.

**Exit criterion:** one controlled scenario completes the full loop with an auditable decision trace.

### Milestone 6 - Pilot and protocol freeze

- [x] Exercise eight methods with a synthetic forecast/twin and live A inference in the [engineering replay](runs/feasibility-verified-eight-policies/summary.json). Record wall time, peak RAM, trace size and failures.
- [x] Stage 24 independent policy-validation episodes, including four complete eight-arm comparisons, without launching them.
- [x] Run and audit the 24 independent validation episodes. The A-versus-R exposure gate failed and the observed variance is unsuitable as evidence of readiness.
- [x] Implement the [protocol freeze and identity check](study/freeze_protocol.py) required by the held-out campaign launcher.
- [x] Implement the [independent policy audit](study/audit_validation.py) and require a passing readiness report in the held-out lock.
- [ ] Finalize thresholds, primary metric, tuning budget, seeds, and test scenarios.
- [ ] Save the frozen protocol and identify any deviations after this point.

### Milestone 7 - Main experiments and analysis

- [ ] Run the frozen comparison matrix.
- [x] Implement per-arm manifests, per-job logs, and stage execution records, including failure status.
- [x] Implement versioned analysis with matched provenance checks and an analysis path that consumes the frozen settings.
- [ ] Produce confidence intervals, ablations, robustness tests, and efficiency results.
- [ ] Check tables and plots against raw runs.

### Milestone 8 - Empirical manuscript

- [ ] Complete the full-text literature and closest-competitor audit.
- [ ] Update the existing claim-evidence register with links from the main claims to runs and analysis.
- [x] Align the draft methodology with the current adapter, controller, and prospective protocol.
- [ ] Reconcile the methodology with the frozen protocol and campaign runs.
- [ ] Report simulation boundaries, negative findings, limitations, and reproducibility details.
- [ ] Select a target journal only after scope, evidence, fees, and current requirements are checked.

## 10. Project layout

- [paper/](paper/README.md) contains the manuscript, bibliography, editable diagrams and table, compiled PDF, and claim records.
- [study/](study/README.md) contains the build script, simulator adapter, configurations, data pipeline, model fitting, controller, analysis, and checks.
- `runs/` will contain immutable run artifacts once a simulation is authorized. Keep managed copies of raw outputs and manifests when transferring or pruning local storage.
- `.work/` holds generated build metadata and local check artifacts. The pinned simulator builds inside the Linux filesystem.

## 11. Portability and transfer checklist

- [ ] Copy `PLAN.md`, `Paper Topic.md`, `Paper Topic.pdf`, `IEEE Proposal.tex`, `IEEE Proposal.pdf`, `architecture.svg`, and the entire `paper/` folder. Include the current `paper/` source, bibliography, and compiled PDF.
- [ ] Include all code, configuration, environment, tests, manifests, and research records once they exist.
- [ ] Include Git history or the `.git` directory if a repository has been initialized.
- [ ] Do not rely on absolute paths such as `D:\1.msc\Disaster`; resolve paths from the project root.
- [ ] Keep secrets and API keys outside the project and document required variable names only.
- [ ] Record large files omitted from transfer and how to regenerate or retrieve them.
- [ ] Verify hashes of important source, configuration, and raw-result files after transfer.
- [ ] After authorization, validate the smallest appropriate scenario before continuing experiments on a new PC.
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

The current PDF matches byte for byte. The Markdown and SVG match the recorded hashes with LF line endings. Git's Windows checkout uses CRLF for those text files.

## 14. Decision and deviation log

| Date | Decision or deviation | Reason | Evidence/impact |
|---|---|---|---|
| 2026-11-05 | Selected the agentic digital-twin cellular disaster-recovery topic | Best alignment with agentic AI, digital twins, forecasting, streaming telemetry, and disaster recovery | Proposal created |
| 2026-11-05 | Use simulator-generated data for the initial study | Avoids dependence on unavailable operator data and manual labeling | Limits claims to simulation until external validation |
| 2026-11-05 | Recommend ns-3 + 5G-LENA as the first implementation path | Open-source, cellular-focused, and portable through Linux/WSL2 | Compatibility must be demonstrated in Milestone 0 |
| 2026-11-05 | Keep the agent bounded and auditable; LLM optional | Safety and reproducibility are central to the research question | LLM cannot directly bypass action validation or the safety gate |
| 2026-12-17 | Pin ns-3.49 with 5G-LENA v5.3, and use GCC 14 | Matches the published compatibility matrix and avoids a GCC 13 internal compiler error | Compile and link passed. Runtime controls await the pilot. |
| 2026-12-17 | Apply flow priority at transport admission and model battery depletion explicitly | Gives versioned, observable actuators in the initial adapter | Radio MAC remains round-robin. Power and X2 handover use native NR APIs. |
| 2026-12-17 | Keep a fixed pilot no-op/power pair and force one verification breach | Isolates restoration mechanics before fitting models | The pilot checks application, reversal, and observable service, with no policy efficacy claim. |
| 2026-12-18 | Drop SGW downlink packets whose tunnel identifier is missing after flow release | The original no-op arm stopped with a `map::at` exception after the outage | Both arms completed after the local [simulator patch](study/patches/5g-lena-stale-downlink-teid.patch). The pilot still rejected exact pre-action telemetry matching. |
| 2026-12-19 | Propose latency-aware LLM extension with eight core arms and calibrated action-effect screening | Recent peer-reviewed work overlaps with the general digital-twin/LLM architecture; a matched incremental recovery test provides a specific, falsifiable networking contribution | [Study protocol](paper/research/llm-study-plan.md) and [closest-competitor review](paper/research/llm-related-work.md). No additional simulation run authorized or launched. |
| 2026-12-19 | Implement live branching, bounded LLM control and paired model comparison | Independent process restarts sometimes diverged before intervention. Live forks provide a common measured state, and short branch horizons avoid repeated simulation of unused intervals. | [Feasibility evidence](paper/research/feasibility-evidence.md) and [study runbook](study/README.md). Development and test runs remain unopened. |
| 2026-12-20 | Audit implementation and stage protocol enforcement | Confirmed stale-input and action-budget behavior. Added label coverage auditing, a four-episode full-arm validation subset, and held-out launch checks. | [Engineering audit](paper/research/feasibility-evidence.md). The recorded guard exercise generated no scientific labels. |
| 2026-12-20 | Run and audit the authorized initial development batch | Establish replay fidelity, action and outcome coverage, and empirical cost before expansion. | [Coverage](runs/campaign-v2/initial-label-coverage.json) and [replay and resource audit](runs/campaign-v2/initial-replay-resource-audit.json). |
| 2026-12-23 | Fit direct paired-effect candidates and add pre-main gates | Detect absent LLM decisions before opening the held-out runs and plan co-primary power with a compound-variance sensitivity check. | [Readiness and literature review](paper/research/main-readiness.md). The initial fit remains provisional. |

Append future decisions rather than rewriting history. Record protocol changes after Milestone 6 as deviations, with the affected runs and required reruns.

## 15. Exact next task

The authorized pilot ran on 2026-12-18 with scenario seed 87021, ns-3 seed 14809, and ns-3 run 87021. The completed arms report 9.216 s and 9.224 s of runner wall time, 59,584 KiB and 59,736 KiB of peak simulator RSS, and 120,190 and 120,747 trace bytes for the no-op and power runs, respectively. The controller deliberately failed verification to exercise restoration. The surviving cell's transmit-power telemetry and its users' mean reference signal readings both show the increase and its reversal. [No-op manifest](runs/one-action-pilot-rerun/noop/manifest.json) · [Power manifest](runs/one-action-pilot-rerun/power/manifest.json) · [Decision log](runs/one-action-pilot-rerun/power/decisions.jsonl)

The original failures, retries and feasibility traces are kept under `runs/`. The [runbook](study/README.md) documents the verified pilot command and separate batch commands. The initial development batch has completed. The other simulation stages remain subject to explicit authorization.

## 16. Initial development batch

The 2026-12-20 batch ran exactly 60 configured episodes, 48 training and 12 validation, across six families. The 60 distinct scenario seeds range from 91000 to 91684 and use ns-3 seed 14809 with each scenario seed as its ns-3 run number. The [scope snapshot](runs/campaign-v2/initial-authorized-scope.json) preserves the selected configurations and matrix identity. The [execution record](runs/campaign-v2/development-initial-execution.jsonl) links individual job logs.

- **Replay and coverage.** All 700 counterfactual branches had exact pre-action telemetry matches to their anchors, shared their checkpoint session, and completed their outcome horizon. The 878 verified labels comprise 180 no-op windows and 698 action outcomes. Two backup-power branches rejected a transport-priority request and were excluded from action labels. Of 30 handover labels, 29 came from backhaul and one from a clean episode. No-action labels contain 108 breaches and 72 nonbreaches. Surge and clean were nonbreach-only in the sampled windows. The current calibration split yields six independent groups, below the required ten. [Coverage audit](runs/campaign-v2/initial-label-coverage.json)
- **Resources.** Four workers took 45 min 49.92 s. Peak simulator RSS was 99,528 KiB. The sampled process tree reached 417,811 KiB proportional set size, with sampling starting after launch. Traces totaled 178,315,711 bytes. The run retained per-branch configurations, seeds, logs, raw telemetry, timing and hashes. [Batch timing](runs/campaign-v2/initial-batch-time.txt) · [Replay and resource audit](runs/campaign-v2/initial-replay-resource-audit.json)