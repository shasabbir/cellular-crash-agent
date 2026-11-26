# Project Continuation Plan

**Project:** Agentic Digital Twin for Forecast-Guided and Verified Disaster Recovery in 5G/6G Cellular Networks  
**Team:** Sabbir Hossain (26-94030-1), Pritam Banik (25-93822-2)  
**Handoff date:** 2026-11-05  
**Current stage:** Proposal and study planning; implementation and experiments have not started.

## 1. How to resume this project on another PC

1. Copy the entire `Disaster` folder to the new PC.
2. Open this folder as the project/workspace.
3. Read this file first, then read `Paper Topic.md`.
4. Treat every architecture, metric, scenario, and result described below as **proposed** until code and recorded runs exist.
5. Begin with **Milestone 0: portability and simulator feasibility**. Do not start model training or manuscript claims before the simulator, telemetry, and failure injection are checked.
6. Update the status table and decision log after each milestone so a later session can resume without relying on chat history.

The `tmp/` directory contains disposable PDF-generation artifacts and is not required for the research implementation. The authoritative proposal source is `Paper Topic.md`; `Paper Topic.pdf` is its rendered submission copy.

## 2. Current project snapshot

| Item | State | Evidence | Next action |
|---|---|---|---|
| Research topic and group information | Checked | `Paper Topic.md` and rendered `Paper Topic.pdf` | Preserve unless the team changes scope |
| Three seed-paper identities and DOIs | Metadata checked | References in Section 12 | Perform full-text competitor and novelty audit |
| Q1 statement | Checked for 2025 SCImago/SJR scheme | Journal-level classification, *Computer Networks and Communications* | Recheck if a different ranking database/year is required |
| System architecture | Proposed | Sections 4-5 of this plan | Validate through a small simulator feasibility spike |
| Simulator | Not installed or selected by an executed test | Default recommendation: ns-3 + 5G-LENA | Complete Milestone 0 |
| Dataset | Not created | Simulator-generated data is planned | Define schema, then generate pilot runs |
| Forecasting model | Not implemented | Candidate models listed below | Build only after dataset sanity checks |
| Digital twin | Not implemented | Predictive surrogate design below | Compare against non-twin baselines |
| Recovery agent | Not implemented | Bounded action design below | Implement deterministic agent first |
| Experiments/results | Not started | No raw runs or measured findings exist | Pilot, freeze protocol, then execute main study |
| Journal manuscript | Not started | Only the short proposal exists | Begin after defensible experimental evidence exists |

## 3. Research objective

Develop and evaluate a bounded agentic controller that uses:

- short-horizon failure and traffic forecasting;
- a continuously updated cellular-network digital twin;
- counterfactual testing of candidate recovery actions;
- explicit safety constraints;
- post-action verification and rollback.

The target setting is a simulated 5G/6G radio access network experiencing base-station failures, backhaul loss, limited power, mobility, and sudden emergency traffic.

### Primary research question

Can forecast-guided, digital-twin-verified agentic control restore critical cellular service faster and with fewer harmful actions than reactive or unverified recovery methods under compound disaster conditions?

### Working hypotheses

- **H1:** Forecast guidance reduces time to recovery relative to an otherwise matched reactive controller when failures or demand surges have usable precursors.
- **H2:** Digital-twin action screening reduces invalid or harmful actions relative to the same controller without screening.
- **H3:** Post-action verification and rollback reduce sustained service degradation when forecasts or twin predictions are wrong.
- **H4:** The complete framework improves critical-service continuity without unacceptable degradation to unaffected users or excessive recovery energy.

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
4. Prioritize the emergency-service slice or traffic class.
5. Activate a pre-positioned UAV base station or cell-on-wheels abstraction.
6. Roll back the most recent action when verification fails.

Keep the action set small for the first study. Antenna tilt, backhaul rerouting, and multi-UAV placement are optional extensions only after the core study works.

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

No large external dataset or manual annotation is required for the initial study. The simulator will generate telemetry, failure ground truth, actions, and outcomes. Manual work is still required to design plausible scenarios, validate parameter ranges, and check whether simulator behavior is credible.

### Independent experimental unit

One complete scenario run, identified by topology, workload, failure configuration, method, and random seed. Individual time steps from the same run are not independent samples for uncertainty estimates.

### Proposed run identifiers

```text
scenario_id
topology_id
workload_id
failure_id
method_id
seed
config_hash
code_revision
start_time
completion_status
```

### Split strategy

- Split by complete scenario runs, never by randomly mixing time steps.
- Fit preprocessing and learned models on training runs only.
- Use validation runs for thresholds, model selection, and tuning.
- Keep final test runs untouched until the protocol is frozen.
- Include tests with unseen seeds, at least one unseen failure combination, and preferably an unseen traffic or mobility profile.
- Record any topology used during tuning; it cannot later be called an unseen test topology.

## 7. Disaster scenarios and workloads

Start with a small multi-cell topology and expand only after the pilot. The feasibility spike should determine a realistic user count and simulation duration that run reliably on the available PC.

Minimum scenario family:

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
- **B2 - Unverified controller:** same candidate generator as the proposed method but no twin screening.
- **B3 - Digital twin without forecast:** twin screening begins only after observed failure.
- **B4 - Forecast without twin verification:** forecast-guided action selection without counterfactual safety screening.
- **P - Full framework:** forecast + twin screening + bounded execution + verification/rollback.

All methods must receive the same allowed telemetry, scenario seeds, resource limits, and action bounds except where an ablation intentionally removes information.

### Metrics

**Primary metric:** Time to recovery, defined before the main study as the elapsed simulated time from disruption to continuous restoration of the critical-user service target for a fixed verification window.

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

- Run a pilot with at least five paired seeds per method/scenario to estimate runtime and variability.
- Select the main repetition count using the pilot's variance and the desired interval precision; use at least 20 independent scenario runs per main comparison when feasible.
- Pair methods on the same scenario configurations and seeds.
- Report effect sizes and confidence intervals at the complete-run level.
- Preserve failed, crashed, excluded, and rerun cases with reasons.

### Claim-test map

| Intended claim | Required comparison | Measurement | Unit/uncertainty | Failure interpretation |
|---|---|---|---|---|
| Forecasting improves proactive recovery | P vs. B3; B4 vs. reactive counterpart | Time to recovery, availability | Paired scenario runs and confidence interval | Narrow claim to conditions with usable precursors or remove forecast claim |
| Twin screening prevents harmful actions | P vs. B2 and B4 | Invalid-action rate, unaffected-user degradation | Scenario runs; paired comparison | Revise twin, safety gate, or claim |
| Verification/rollback limits damage from wrong decisions | Full framework vs. identical method with rollback disabled | Duration/severity of post-action degradation | Stress-test runs with forecast/twin error | Remove rollback-benefit claim if no effect |
| Full framework improves disaster recovery | P vs. B1-B4 | Primary recovery metric plus availability | Paired scenario runs and intervals | Report no advantage or reduce system complexity |
| Benefits generalize beyond trained conditions | P and strongest baseline on held-out failure/workload/topology | Recovery and safety metrics | Held-out scenario runs | Restrict scope to tested conditions |

## 9. Milestones

### Milestone 0 - Transfer and simulator feasibility

- [ ] Copy the full project folder and verify the source hashes in Section 13.
- [ ] Initialize Git if no repository exists; commit the proposal and this plan.
- [ ] Record OS, CPU, GPU if any, RAM, storage, Python, compiler, and simulator versions.
- [ ] Install a compatible ns-3 + 5G-LENA environment.
- [ ] Build and run one official NR example.
- [ ] Export at least RSRP/SINR, throughput, cell load, and association data.
- [ ] Measure runtime and memory for a small multi-cell run.

**Exit criterion:** a documented command reproduces a small 5G run and produces readable telemetry. If this fails, record the error and test Simu5G as the fallback rather than starting model development.

### Milestone 1 - Scenario engine and baseline network

- [ ] Create configuration-driven topology, traffic, mobility, and seed handling.
- [ ] Add warm-up, measurement, failure, and recovery windows.
- [ ] Implement single base-station failure and no-recovery baseline.
- [ ] Add manifest, logs, configuration snapshot, and completion status for every run.
- [ ] Add sanity plots for signal quality, throughput, cell load, and user association.

**Exit criterion:** repeated seeds produce plausible variation, failure causes measurable degradation, and the raw output can be traced to its configuration.

### Milestone 2 - Recovery actions and reactive baseline

- [ ] Implement the bounded action schema and validation.
- [ ] Implement user reassociation, safe power adjustment, emergency prioritization, and UAV/cell-on-wheels activation as supported by the simulator.
- [ ] Add no-op and rollback primitives.
- [ ] Implement B1 reactive heuristic.

**Exit criterion:** each action has an isolated test showing when it is allowed, rejected, applied, and reversed.

### Milestone 3 - Dataset v0 and forecasting

- [ ] Generate training/validation scenario runs without using final test configurations.
- [ ] Create split manifests by complete runs.
- [ ] Establish persistence and simple statistical forecasting baselines.
- [ ] Train a lightweight outage-risk and/or traffic-demand model.
- [ ] Evaluate discrimination, calibration, horizon sensitivity, and false alarms.

**Exit criterion:** the forecast has a documented input window, horizon, label, split, and baseline comparison. If no useful precursor exists, retain a reactive framework and narrow H1.

### Milestone 4 - Digital twin surrogate

- [ ] Define the twin input as current state + candidate action + forecast context.
- [ ] Predict short-horizon recovery outcomes and uncertainty or error bounds.
- [ ] Test ranking accuracy: whether the twin selects the better of two candidate actions.
- [ ] Test prediction drift under unseen loads/failures.

**Exit criterion:** the twin is updated from live telemetry and predicts action-conditioned outcomes better than a simple baseline. Otherwise use the simpler model and narrow the digital-twin claim.

### Milestone 5 - Agentic closed loop

- [ ] Integrate observe, forecast, plan, screen, act, verify, and rollback.
- [ ] Log state, candidates, predicted outcomes, rejected actions, selected action, observed outcome, and rollback reason.
- [ ] Implement B2-B4 ablations using the same code path where possible.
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

### Milestone 8 - Manuscript

- [ ] Complete the full-text literature and closest-competitor audit.
- [ ] Create a claim-evidence register linking every main claim to runs and analysis.
- [ ] Write methods from the actual implementation, not this proposal.
- [ ] Report simulation boundaries, negative findings, limitations, and reproducibility details.
- [ ] Select a target journal only after scope, evidence, fees, and current requirements are checked.

## 10. Planned project structure

Create directories only as implementation begins; do not add empty structure merely for appearance.

```text
Disaster/
├── PLAN.md
├── Paper Topic.md
├── Paper Topic.pdf
├── architecture.svg              # editable proposal architecture diagram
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
├── results/                      # aggregate tables and figures
├── research/                     # literature ledger and claim-evidence register
└── manuscript/                   # created only after evidence exists
```

Never store the only copy of raw results inside a temporary directory. Large generated data may be transferred separately, but its manifest, hash, generator configuration, and code revision must remain with the project.

## 11. Portability and transfer checklist

- [ ] Copy `PLAN.md`, `Paper Topic.md`, `Paper Topic.pdf`, and `architecture.svg`.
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

If either source is intentionally edited, update its hash and record the change in the decision log. A hash mismatch after a simple copy may indicate an incomplete or altered transfer.

## 14. Decision and deviation log

| Date | Decision or deviation | Reason | Evidence/impact |
|---|---|---|---|
| 2026-11-05 | Selected the agentic digital-twin cellular disaster-recovery topic | Best alignment with agentic AI, digital twins, forecasting, streaming telemetry, and disaster recovery | Proposal created |
| 2026-11-05 | Use simulator-generated data for the initial study | Avoids dependence on unavailable operator data and manual labeling | Limits claims to simulation until external validation |
| 2026-11-05 | Recommend ns-3 + 5G-LENA as the first implementation path | Open-source, cellular-focused, and portable through Linux/WSL2 | Compatibility must be demonstrated in Milestone 0 |
| 2026-11-05 | Keep the agent bounded and auditable; LLM optional | Safety and reproducibility are central to the research question | LLM cannot directly bypass action validation or the safety gate |

Append future decisions rather than rewriting history. Record protocol changes after Milestone 6 as deviations, with the affected runs and required reruns.

## 15. Exact next task

On the new PC, do **only Milestone 0 first**:

1. Inspect the transferred files and verify the two hashes above.
2. Initialize or inspect Git without deleting any user changes.
3. Document the new PC's OS and hardware.
4. Install and run a compatible ns-3/5G-LENA NR example.
5. Save the exact installation/build/run commands and version identifiers in `environment/` and `README.md`.
6. Export a minimal telemetry file and report its schema, runtime, and any blocker.
7. Update the snapshot and decision log in this file.

### Suggested restart prompt

> Read `PLAN.md` and `Paper Topic.md` completely, inspect the project tree, and continue from Milestone 0. Preserve the proposed/implemented/measured/checked distinction. Do not invent results or claim novelty from the proposal. First verify the transferred files and establish a reproducible ns-3 + 5G-LENA smoke test, then update the plan with the actual environment and outcome.
