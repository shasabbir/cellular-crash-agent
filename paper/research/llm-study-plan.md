# Calibrated digital-twin control for 5G disaster recovery

**Research protocol v0.3 — revised 2026-12-24**

**Working title** — Calibrated Digital-Twin Control for Verified Critical-Service Recovery in 5G Cellular Networks

**Target:** IEEE Transactions on Network and Service Management (TNSM). IEEE Transactions on Cognitive Communications and Networking (TCCN) is the cognitive-control alternative. Both were checked as Q1 in the 2025 SCImago Computer Networks and Communications category. See the [closest-competitor review](llm-related-work.md) for publications, scope and ranking sources.

**Current state** — The [readiness record](main-readiness.md) documents development, calibration, model selection and the independent validation gates. The [study checkpoint](../../runs/pre-main-readiness/study-checkpoint.json) records authorized work. The main campaign requires separate authorization.

## 1. Research objective and contributions

**Central question** — Does screening and selecting recovery actions with a calibrated digital twin reduce critical unmet-service time while protecting ordinary users, compared with a forecast-triggered heuristic under identical physical limits and rollback rules?

The [related-work review](llm-related-work.md) found direct precedents for post-disaster twin synchronization and allocation, learned outage compensation, AI-enabled RAN twin field trials, LLM-assisted RAN decisions and twin-based execution-time handover validation. Center the paper on the following testable contributions.

1. An action-conditioned twin learns from matched simulator counterfactuals. Its calibration uses the largest false-pass threshold slack per independent calibration group. Evaluate errors, ranking regret, false passes, abstention and shifts in telemetry and traffic.
2. A packet-level protocol compares P and B2 from one live state until their first different command. Measure loss, verification and recovery across disruptions, including unseen compound faults.
3. A secondary experiment measures whether a bounded LLM changes recovery decisions beyond the deterministic selector R after accounting for its inference delay and stale guidance.

### Research questions and success criteria

| Question | Pre-specified contrast/evidence | Expected informative outcome |
|---|---|---|
| RQ1. Does twin-guided recovery improve service? | P vs B2, paired critical-service deficit and ordinary-service noninferiority. | Estimate both effects with one-sided confidence bounds and report intervention exposure. |
| RQ2. Do calibrated estimates identify safer actions? | Held-out counterfactual diagnostics, A vs A-point and A-no-twin. | Measure false passes and missed benefits across supported actions. |
| RQ3. Does forecast guidance matter? | P vs B3; risk calibration, predictive lead time, false alarms, precursored vs abrupt events. | Recovery benefit concentrated where useful observable precursors exist. |
| RQ4. Does observed rollback improve service? | P vs B4 and A vs A-no-rollback. Measured harmful-action persistence, failed/confirmed reversals, critical availability and protected loss. | Understand whether rollback recovers service and under which failure types it helps or harms. |
| RQ5. Does the mechanism generalize and remain feasible? | Unseen compound family, delayed/dropped telemetry, forecast bias, latency stress, seven-cell transfer and a second LLM. | Quantified degradation, fallbacks, throughput and cost. |

The primary claim fails if P does not reduce critical deficit or exceeds the protected-service margin relative to B2. Report abstention, unreachable users, failures of rollback and the incremental effects of LLM advice even when these effects are inconclusive.

## 2. System design

The ns-3/5G-LENA network under test provides packet-level state and actual actuator outcomes. The separate data-driven twin consumes timestamped observations and predicts action effects. The planning layer receives only information available at its decision time.

```mermaid
flowchart TD
    N[5G NR network under test] --> T[Timestamped telemetry and history]
    T --> F[Failure and demand forecast]
    T --> C[Feasible recovery candidates]
    F --> D[Action-conditioned twin with calibrated uncertainty]
    C --> D
    D --> M[Safe candidate menu and context]
    M --> R[Fast deterministic recovery policy]
    M --> A[Event-triggered LLM planner]
    A --> Q[Deferred ranked plan]
    T --> G[Execution-time revalidation]
    R --> G
    Q --> G
    G --> X[Versioned actuator or no-op]
    X --> N
    N --> V[Observed action verification]
    V -->|retain or rollback| X
    V -->|outcome memory| T
```

### 2.1 Network and recovery actuators

Retain ns-3.49, 5G-LENA v5.3, GCC 14 and the [reviewable stale-TEID patch](../../study/patches/5g-lena-stale-downlink-teid.patch). Freeze build commits and executable hash after feasibility. The current study uses 3.5 GHz, 10 MHz NR, UMi default channel condition model, ideal direct-path beamforming, numerology 1, EPC, round-robin OFDMA, UDP application traffic, three sites with seeded geometry and 24 UEs. These are useful controlled starting conditions. The current handover algorithm is disabled for the explicitly commanded handover. Validate realistic attachment under failure, introduce seeded 2D site geometry and a supported mixed LOS/NLOS urban channel profile, and compare against the controlled LOS profile. Document the model's capability and service assumptions, realistic traffic and damage severity ranges. The planned primary run length is 40 simulated seconds to accommodate seconds-scale inference and multiple recovery interventions. See Section 5 for proposed values.

| Actuator | Implementation | Acceptance evidence |
|---|---|---|
| Tx power | Existing native PHY change, 3 dB step, initially 24 dBm with 30 dBm upper bound and explicit energy budget. | Acknowledgment, target PHY power, RSRP/SINR, goodput and interference to protected users, observed restoration to saved value. |
| Handover / reassociation | Existing X2 request requires an online source and connected UE. Use X2 for eligible connected users and verify a supported recovery/re-establishment path for UEs disconnected by an actual cell loss. | Correct target/source and completion event, end-to-end packets on target, disruption duration, explicit failure handling. Restore only when original attachment is feasible. |
| Critical packet priority | Current priority operates at cell transport admission under constrained backhaul. Verify queue/load and packet delivery for both service classes. | Changed admitted/delivered per-class traffic, acknowledgment and reversal. Label it as transport admission, since the radio MAC is round-robin. |
| No-op | Preserve current configuration and monitor. | No applied configuration change. Mandatory safe choice when all feasible options fail the gate or data are stale. |

The most important physical feasibility problem is service reachability. Currently a source that is fully offline cannot originate the X2 handover used by the controller. Raising neighbor power alone may leave the original UEs without a usable association. Verify realistic reattachment through supported NR mechanisms and measure transient interruption. Where the simulator lacks a suitable mechanism, restrict that actuator to verified online-source cases and explicitly report the outage reachability ceiling. Include at least one recoverable severe fault case and one capacity-infeasible case. Keep all arms on the same attachment and actuator implementation. Initial claims concern controlled 5G NR plus its modeled transport/network service layer. Assess future 6G relevance through the architecture.

### 2.2 Telemetry, state and forecast

- Use fixed user IDs, per-cell online/power/energy/backhaul/traffic counters, per-UE serving cell, connectivity, RSRP, SINR, offered/delivered packets, delay, position if observable, and service class. Expose timestamp, observation age and missingness for each feature. Use actual trace events for claims about radio metrics and handover. Attach service metrics to eligible offered traffic.
- Derive local candidate features and permutation-consistent aggregate state (neighbor headroom, victim/target load, critical attainment, ordinary attainment, energy reserve, recent trend, action and verification history). Preserve geometry and scale-dependent context without requiring a fixed cell count. Keep generator scenario family, future event schedule, seed and future observations out of all policy and prompt inputs. Randomize fault time and location to prevent shortcut learning.
- Use the existing regularized logistic risk predictor and ridge demand forecast as transparent starting models. Risk is probability of a critical-service breach within a frozen horizon. Compare persistence, logistic/ridge, and a tree-based alternative (e.g., gradient boosting) using grouped validation. Select the best justified model before testing. Forecasts and residual buffers are fitted on development data only.
- Report precision-recall curves, Brier score, calibration diagram, event-level recall/false alarm rate, time-to-warning distribution and demand MAE in kbps. Break out abrupt outages and observable precursors. Handle telemetry gaps with explicit masks and age; abstain/fallback if required measurements are unavailable.

### 2.3 Action-conditioned twin and uncertainty calibration

Let `s_t` be the received state at epoch t (with age/missingness), `a` a valid action and `a0` the no-op. Learn short-horizon mean critical and ordinary attainment, `f(s_t,a) = (C_hat,U_hat)`, from a no-op trajectory and matched intervention branches. The current ridge twins are the first models. Compare their out-of-sample accuracy with a nonlinear tree model trained on the same labels. If the nonlinear model improves decision-level validation, freeze that implementation. Maintain a telemetry-only twin for B3 and a forecast-conditioned twin for forecast arms. Generate out-of-fold train forecasts to prevent leakage.

Compute paired predicted gain `g_hat = C_hat(a) - C_hat(a0)` and predicted ordinary loss `l_hat = U_hat(a0) - U_hat(a)`. On held-out development calibration groups, compute the optimism residual `g_hat - g_observed` and loss-underestimation residual `l_observed - l_hat`. Estimate one-sided upper residual quantiles for useful strata (e.g., action type and observation age), pooling only as a pre-specified fallback for small sample counts. Account for simultaneous screening by calibrating maxima over candidate sets and aggregating within episodes. Use an independent calibration split or grouped cross-fit procedure after model selection; record empirical coverage and group sizes. Primary uncertainty score starts at 90% simultaneous calibration coverage, with thresholds fixed using validation. Under nonexchangeable unseen faults or unrepresented states, report actual coverage and abstain at a defined out-of-support threshold; no universal formal service guarantee is assumed.

Screen each action using conservative bounds `g_L = g_hat - q_gain` and `l_U = l_hat + q_loss`. Initially require `g_L >= 0.05` absolute critical-attainment gain and `l_U <= 0.10` absolute predicted ordinary-attainment loss. Validate risk/coverage and useful intervention rates before freeze. The deterministic rule layer also checks target existence/health, attachment feasibility, energy, power, load, headroom, observation freshness, conflicts, cooldown, action/rollback budgets and latest action state. Include the no-op in the menu. Recompute the gate after any delay using the current observation. Record every rejection and its reason.

On independent matched branches measure absolute error, action-vs-noop delta error, calibration coverage and confidence width, candidate ranking accuracy/regret, precision of passing options, false-safe fraction among passed candidates and missed-benefit fraction among blocked candidates. Evaluate these by action type, fault family, history and delay. Show safety/utility tradeoffs across calibration thresholds on development data and use one frozen threshold for all primary arms that screen. A point-estimate ablation gives the same twin with zero residual buffers. Label support must include states reached after earlier successful and failed interventions.

### 2.4 Agentic layer and model

Use one bounded LLM planner with deterministic orchestration tools. A large multi-agent conversation is unnecessary for the decision workload. Planned implementation uses Python LangGraph StateGraph for explicit state, guarded nodes and branching. The existing controller remains the actuator owner and deterministic fallback. Use one local llama.cpp server process with CUDA and schema-constrained JSON output. Ollama is a compatible alternate runtime if constrained decoding and timing logs can be verified; freeze one engine for a campaign. See [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) and [Ollama structured output](https://docs.ollama.com/capabilities/structured-outputs).

| Component | Role and decision |
|---|---|
| Alternate model | Gemma 4 26B-A4B instruction-tuned MoE in Q4_0. The local feasibility benchmark measured p95 of 1.24 s and 24 valid responses in 24 requests. [Model card](https://huggingface.co/google/gemma-4-26B-A4B-it) |
| Selected planner | Qwen3.8-27B dense Q4_K_M, same runtime and short-context schema. The local feasibility benchmark measured p95 of 3.67 s and 24 valid responses in 24 requests. [GGUF listing](https://huggingface.co/ggml-org/Qwen3.8-27B-GGUF/tree/main) |
| Optional offline alternative | GPT-OSS-20B (21B total, 3.6B active), low reasoning effort with bounded output. Outside the planned closed-loop comparison. [Model card](https://huggingface.co/openai/gpt-oss-20b) |
| Deployment hardware | Local Core i9-14900KF, 64 GB RAM, RTX 4090 24 GiB. CPU performs simulation and numerical models. GPU holds one LLM at a time. |

The [labeled menu comparison](main-readiness.md) selected Qwen on mean measured utility regret across seven eligible menus. Both models returned seven valid replies. Use the same frozen prompt, numerical screen and operating bounds for both models. Report case coverage and timing separately from the primary P/B2 comparison.

**Agent state and tools.** Record current observations, forecast and uncertainty, affected/protected service, ranked feasible action menu, active change, past rejected/failed/verified actions, remaining energy/time/action budgets and a short timestamped event history. Expose candidate generation and what-if results as numerical tool outputs calculated in one batch. LangGraph nodes `observe -> trigger -> twin_screen -> plan -> revalidate -> apply -> verify -> retain/restore` use the same typed interfaces. Observe, trigger, screen, apply and verify are deterministic. No shell, general-purpose network access or direct simulator command is available to the LLM. The executor owns all mutable settings. The planner receives compact summaries and a fixed policy description. Track the planner's short action justification for qualitative error taxonomy; causal evidence comes from measured effects.

Example output (IDs refer to the versioned menu at the request epoch):

```json
{
  "ranked_action_ids": ["ho_u07_c2", "priority_c1", "noop"],
  "strategy": "relieve_congestion",
  "replan_on": "verification_failure",
  "reason": "Move eligible critical demand away from the loaded surviving cell."
}
```

The schema limits ranking to valid current IDs (up to 3), fixed strategy/replan enums and a short reason. Numeric action parameters belong to deterministic candidates. The LLM can select a different passing action from the greedy or robust solver, decline intervention, or rank alternatives and replan after feedback. This is how its choices influence the control trajectory. The first still-feasible ranked action at execution time may be applied; each next step is conditioned on a fresh observation and a new gate. Capture rank conflicts and whether the planner caused a different choice than R. Avoid unsupported open-loop multi-step trajectory claims when the twin only estimates the current action's horizon.

**Bounded calls.** Initial budget is at most four LLM requests per episode, one outstanding request, no unbounded retries, no deliberation loop. Trigger on a significant risk change or verified service breach with multiple useful candidates, or after action failure/rollback when context changes. Deduplicate unchanged contexts and enforce cooldown and remaining verification horizon. Limit input to approximately 2,048–4,096 tokens, maximum 256 generated tokens total (including reasoning), deterministic/greedy decoding if the runtime supports it, and a local request deadline of 8 seconds with a single deterministic fallback. Use concise non-thinking mode initially. Benchmark all selected mode/template parameters. Freeze exact model ID, file SHA256, runtime commit, quantization, template, prompt, context length, sampling seed/settings, hardware and inference measurements. Keep the model resident and warm across episodes; log warm and cold starts separately.

### 2.5 Decision latency, fast fallback and execution verification

The current synchronous runner pauses the virtual clock at each telemetry epoch. Waiting for the LLM there can make simulated control appear instantaneous. At epoch t, obtain the response while recording request-start and response-completion wall timestamps (including prompt construction, queueing, prefill, decode, validation and timeout). Queue its plan for earliest simulated epoch `t + ceil(elapsed_seconds / 0.5)`; progress the intervening simulated epochs and their exogenous events. This can be implemented offline with a blocking inference call followed by virtual-time deferred application, while the fast controller logically continues at each intervening epoch. Record the messages and delays for exact policy trace replay. Freeze the timing method before test. Run one LLM episode worker with exclusive GPU inference to avoid simulator concurrency confounding decision timing. Include a zero-delay ablation as an optimistic bound and inflated delay in robustness testing.

On a hard service breach, the common fast robust policy R may act immediately while a plan is pending, under the same action/rollback budgets, pending verification lock and gate. This keeps urgent recovery responsive. A response is a conditional ranking; as its application epoch arrives, recheck stable candidate IDs against the latest generated options, active/pending actions, updated state and conservative twin bounds. Invalidate if required observations are stale, menu changes invalidate the ranking, target/attachment fails, time/budget expires, or a conflicting intervention is pending. Execute an eligible ranked candidate only when these checks pass. Invalid, missing and timed-out responses consume the call budget. Use R or no-op on rejection according to the common trigger/guard. Record useful advice, stale advice, disagreements, overrides, fallbacks and candidate availability. No LLM call is needed to actuate, verify or roll back.

Each applied action generates a transaction ID and saves previous setting, subject/target, configuration version, execution time and predicted service intervals. Require native acknowledgement and an observed setting/attachment. Sample after the application (or completed handover) for the frozen verification window. Compare actual service against critical recovery floor, protected service floor, energy and actuator validity. Keep observed reversible actions that satisfy these criteria. On failure, request deterministic reversal to the saved state if feasible, confirm completion in telemetry, and classify partial, impossible, failed or timed-out reversals. If a prior attachment is unavailable, choose safe containment/replanning and record inability to restore. Verification should distinguish configuration reversal from genuine improvement in service. Rollback gets separate reserved budget and remains actionable under an exhausted forward-action budget. Count rollback, delayed and rejected actions individually. Test uncertainty when measurements disappear and when new faults occur during the verification window.

## 3. Simulation feasibility and data creation

### Gate F0 — verify matched live checkpoints

The implemented correction forks the simulator at the actual decision barrier and reuses its observed prefix. Three v2 duplicate checks and the horizon-limited action check passed. The historical failure analysis below motivates this design. Each development replay will verify the action acknowledgement and log its per-branch prefix hash and label outcome status.

The [completed pilot](../../runs/one-action-pilot-rerun/pilot-checks.json) verified 24→27→24 dBm and corresponding RSRP change, and reported `matched_prefix = false`; it deliberately forced the rollback. Before any training, inspect cell/packet trace discrepancy, RNG assignment (including channel, scheduler, RRC, traffic and EPC paths), event tie ordering, measurement windows, uninitialized fields and container iteration order. Pin independent RNG streams and stable ordering where necessary. Compare exact identical no-op duplicates first, then no-op/action branches with identical exogenous input, binary, seeds, runtime steps and prefix actions. Require equality of decision-relevant pre-intervention cell/user/packet state and features, with any unavoidable representational rounding explicitly specified and justified before collecting labels. Extend prefix/hash checking to scheduled action and acknowledgement timestamps. If the deterministic approach cannot be established, revise the causal design to replicated randomized trajectories with uncertainty expressly estimated; revalidate labels and update the protocol before training. Do not pair mismatched trajectories as exact counterfactuals. The current replay command rejects unequal prefixes.

### Gate F1 — credible fault and actuation loop

With authorization, test each actuator, confirmation and reversal independently, including X2 eligibility and a disconnected-UE recovery path. Verify downlink/user-plane behavior after outage, backup energy model, service packet counts/delay and queue-level priority. Test single outage and cascade with recoverable overlap, partial/full backhaul outage with reachable source, emergency demands, backup depletion and clean cases. Check the absolute-time protocol and choose duration budgets. Confirm the adapter's patch scope and log its effects; check that it preserves normal packet delivery and clean control. Collect resource timing for 3 and 7 cells, 24 and 56 UEs, and 1/4/8 CPU workers with the GPU idle and one warmed LLM. Establish maximum safe concurrency from actual system and aggregate memory and disk use. A preliminary feasibility budget is 60–100 simulator launches, with deliberate failures and repetitions preserved.

### Dataset and label construction

1. Freeze a development seed list and a sealed independent held-out list by scenario and seed group; use the existing hash-based partition with prospectively enumerated seeds until the quotas are met (or an explicit versioned equivalent). Random seeds independently govern geometry/mobility/traffic/fault and ns-3 runs; use paired exogenous inputs across policy arms and branch runs. All versions of one underlying episode, including delays, alternative policies and prefixes, stay in its split.
2. For each base scenario, generate one no-new-action anchor. Sample three decision points stratified across warmup/precursor, near the first fault and post-fault state, conditional on feasibility and available horizon. At a decision state enumerate feasible actions and randomly sample up to four candidates with stratification by action type and varied targets. Store no-op outcome and matched action outcome with the same verified prefix. The baseline and treatment branch differ only by the intervention, starting at its true application epoch. Require acknowledgement/observed setting; classify rejected and incomplete trajectories rather than silently treating them as successful labels.
3. Add 60 development episodes with an additional anchor containing a controlled previous intervention; branch at two subsequent decision points with up to four candidates each. Sample prefixes that cover power, handover and priority, failed verification and reversion when physical feasibility permits. This reduces policy distribution shift after changes. Avoid injecting training benefits by using future ground truth to select online actions.
4. Record per-run model-ready features, actual and received timestamps, masks, cohort membership, configuration, generator input, ns seed/run, anchor/branch identity, prefix hash, action/ack, outcome horizon, output hashes, resource logs and trace bytes. Fit only on the training partition. Use grouped tuning and an independent calibration partition. Freeze label sampling strategy, thresholds and model selection before held-out generation. Report label acceptance/rejection counts and coverage by actuator, target, family and age. Reserve an independent held-out branch diagnostic subset of 42 episodes with identical branching rules for out-of-sample scoring; its labels are never used to fit or select.

## 4. Comparison arms

All controlled alternatives use the same telemetry timing, static feasible-action generator, physical constraints, safety timing (when applicable), network patch and actuator interfaces. The six original arms remain available. Screening arms share the calibrated gate except explicit ablations. The fast robust optimizer is an upgraded, validation-tuned comparison.

| Arm | Forecast | Action twin | Selection mechanism | Rollback |
|---|---|---|---|---|
| B0 | — | — | No action | — |
| B1 | — | — | Reactive demand/headroom heuristic | Yes |
| B2 | Yes | — | Forecast-triggered heuristic with hard physical gate | Yes |
| B3 | — | Yes, telemetry-only | Maximum screened benefit | Yes |
| B4 | Yes | Yes | Maximum screened benefit | No |
| P | Yes | Yes | Original complete deterministic greedy agent | Yes |
| R | Yes | Yes | Robust multiobjective constrained deterministic optimizer | Yes |
| **A** | Yes | Yes | Event-triggered LLM ranks/abstains and replans, R fallback, actual model-delay emulation | Yes |

R enumerates the same safe menu as A and uses current and recent telemetry, forecast, conservative benefit/loss, network headroom, energy, action type and unsuccessful earlier actions. Choose a normalized, validation-tuned utility (critical gain, protected loss, energy/switching cost, failure penalty) and deterministic tie-breaking. Include no-op utility and the same trigger/hysteresis. On development data benchmark a learned action ranker (e.g., gradient-boosted score from matched action outcomes) against this optimizer using the same menu and constraints. Freeze the stronger deterministic policy as R using a pre-specified validation objective and tuning budget. This meets the intent of the learned outage-compensation literature while using the actual available action set. If full-text review identifies a readily reproducible directly compatible RL comparator, implement it before freeze and budget its additional training/evaluation separately. Do not label R an exact reimplementation of another paper.

Focused LLM ablations on a stratified 42-episode subset: A-point (zero calibration buffers), A-no-twin (LLM ranks the feasible hard-constraint menu using common telemetry/forecast without twin outcomes, independent verification intact), A-no-rollback (same proposed agent with reversal disabled, fallback and other arms internally consistent), and A-zero-delay (same model/decision code with zero virtual inference delay, response timing still logged). A second model uses A's interface and frozen same prompt semantics on the same 42 episodes. Compare generated action decisions, service outcomes, timeout/fallback and actual inference cost. No-twin/no-rollback ablations are controlled simulator experiments with physical action limits. Analyze complete matched sets for each contrast and preserve the core planned sample independently of subset tests.

## 5. Scenario and experiment matrix

### Proposed common settings (freeze after feasibility)

| Setting | Proposed nominal value / variation |
|---|---|
| NR radio | 3.5 GHz, 10 MHz, 24 dBm nominal, maximum 30 dBm, site spacing around 180 m with layout variation |
| Topology | Three sites and 24 UEs primary; seven sites and 56 UEs transfer/scalability check; verify cell geometry and feature normalization |
| Virtual time | 80 × 0.5 s epochs (40 s), 20 ms traffic tick; warmup at least 3 s. First main disruption jittered between 8 and 12 s; cascading changes within next 3 s. |
| Workload | UDP 1000-byte packets, 480 kbps critical and 320 kbps ordinary nominal user demand (jitter); latency ceiling 100 ms, goodput floors 300/200 kbps. Vary load/speed and traffic burst location by seed. Model emergency critical traffic as application service. |
| Critical target | At least 80% eligible critical users satisfy goodput and latency per epoch. Fixed critical user classification at initialization. |
| Protected cohort | Fixed ordinary-user cohort defined before policy actions, including users in compensating sites. Include per-site/affected vs initially nonaffected breakdown, since cascade and surge can also affect ordinary traffic. Measure incremental paired controller harm. |
| Prediction | Four epochs for action impact and eight epochs for risk and demand forecasting. |
| Action timing | 3 observed verification epochs initially; 2-epoch cooldown; 4 forward action attempts, separately bounded restoration; max telemetry age 2 epochs initially; discrete 3 dB power and binary transport priority. |
| LLM timing | At most 4 calls, 8 s deadline, 256 total generated tokens; measured delay rounded up in virtual epochs. |
| Analysis windows | Fixed 24 s following first main shock; for last-shock recovery use a common remaining horizon/cap (e.g. 24 s from first shock minus elapsed to last), with additional confirmation epochs inside total duration. For clean runs use matched pseudo-onset defined by generator. |

Keep initial conditions stable across paired arms and enforce config validation for episode length after latest possible disturbance. Validate warmup health and feasible load ranges without choosing seeds based on favorable outcomes. Freeze the scenario-generation law, severity strata, observable precursor policy and primary/cohort thresholds before sealed testing.

| Family | Mechanism | Development | Held-out nominal episodes |
|---|---|---:|---:|
| Cell outage | Abrupt loss of one cell, variable victim and overlap | 50 | 30 |
| Cascade | Sequential failure of two cells | 50 | 30 |
| Backhaul | Gradual reduction then partial or full impairment | 50 | 30 |
| Surge | Rise in urgent traffic, varied duration and multiplier | 50 | 30 |
| Backup | Grid loss/limited energy with observable depletion | 50 | 30 |
| Clean | Ordinary load and mobility, no injected fault | 50 | 30 |
| Compound | Unseen combination of impaired backhaul, energy limits, demand and second-cell loss | 0 | 30 |
| **Total** | | **300** | **210** |

Of the 50 development episodes per eligible family start with 40 training and 10 validation; partition validation prospectively into tuning/selection and calibration groups, or grouped cross-fit and reserve independent calibration groups if samples are insufficient. The 30 nominal episodes per family are a budget estimate, with final repetitions determined by independent feasibility variance and practical-effect calculation. Use distinct episode seeds across families/partitions except intentionally paired stress/scale variants. Reserve additional held-out diagnostic seeds (6 per family) for twin validation; keep all test families inaccessible until protocol freeze.

### Campaign tiers

| Stage | Runs and experiment | Decision |
|---|---|---|
| FEAS | 60–100 authorized feasibility launches, static checks and offline inference benchmark | Pass prefix, actuator/reattachment, healthy baseline, observable precursors, latency calibration and performance budgets. |
| Development | 300 base × up to 13 runs, plus 60 prior-action prefixes × up to 9 runs | Fit and validate models; calibrate safety; tune R, planner prompt and fallback. Count pilot policy runs for validation separately if additional launches needed. |
| Nominal main | 210 paired episodes × 8 arms | Six disruption families plus clean; compound excluded from development. Primary P vs B2, with A vs R secondary. |
| Twin accuracy | 42 separate held-out diagnostic episodes × up to 13 runs | Compare outcomes and action ranking, stratify calibration failures. |
| Robustness | 42 nominal episode seeds (6 per family) × 3 stress profiles × 4 arms (B1, P, R, A) | (i) delay 2 epochs and 10% telemetry drop, (ii) forecast risk bias ±0.20 assigned by seed and unseen traffic/energy severity, (iii) one extra epoch of common actuation delay and inflated LLM request latency (2× measured, capped by timeout). Include nominal counterpart already in main; freeze profile before test. |
| Transfer / scale | 42 new seven-cell scenarios × 3 arms (P, R, A) | Test larger topology, more UEs, different failure locations and inference context/menu size. Use frozen models and topology-agnostic features; report candidate pruning and runtime scaling. |
| Mechanism | 42 nominal seeds × 5 arms (A and four ablations) | Compare calibration, twin evidence, rollback and timing with a live matched A control. |
| Model | 42 nominal seeds × 2 arms (A and alternate LLM) | Compare closed-loop recovery and decision delay from the same live checkpoint. A local router loads and warms one model at a time. |

The diagnostic/robustness/scale model comparisons use 6 repetitions per family as exploratory subgroup estimates. Report their uncertainty accordingly. Main paired repetitions can be increased before test access if the measured variation demands it. Vary the channel profile, site geometry, victim locations and traffic distributions prospectively within the scale/transfer group, and report how those settings differ from nominal. A public-data traffic sanity check or OAI signalling validation is a follow-on if a suitable dataset/testbed is available and the scope permits. The core campaign is reproducible using open-source simulation. Report the limits of the radio, traffic, protection-cohort and battery abstractions. A real field-deployment claim requires external validation.

**Development and validation.** The initial 60 episodes formed part of the 300-episode development set. The 60 prior-action replays and the first 24-episode eight-arm evaluation are documented in the readiness record. The primary P/B2 validation uses 24 fresh development-only seeds, four per family. Its launch requires all seven duplicate-command checks to pass. Its freeze requires matched prefixes, calibrated twins, distinct intervention sequences on at least one disruption seed and a variance estimate. The compound family remains sealed.

## 6. Statistical protocol and metrics

**Primary endpoint.** Critical unmet-service time in equivalent seconds, `D = sum_t (1 - C_t) * Δt` over the fixed 24 s post-onset window, where `C_t` is the proportion of eligible critical UEs meeting both throughput and latency targets. This counts both initial loss and later relapse during compound disruption, as well as nonrecovery. Compute D on actual network telemetry even when the controller's received telemetry is missing. Lower is better. Compare P vs B2, with equal weight for the six disruption families. The first 20 s pilot and existing capped recovery metric motivate adding this primary endpoint because recovery to threshold can occur before the next cascade. Report the original capped recovery metric as a secondary core endpoint, including time to sustained attainment after the final injected shock, confirmation duration and proportion unrecovered. Explicitly document cap/censoring; exclude clean family from the primary contrast and include it in false-intervention analysis.

**Co-primary protection condition.** The paired protected-service loss is 100 times the difference in ordinary-service attainment, B2 minus P. The margin is five percentage points, separate from the ten-point per-action screen. Require both one-sided 95% upper bounds to fall below their limits, zero for P minus B2 critical deficit and five points for protected loss. Report effect sizes in seconds and percentage points. Use a one-second deficit improvement for planning.

**Secondary / diagnostic endpoints.**

- Capped time to recovery to ≥80% critical attainment sustained ≥3 epochs; recovery rate; critical availability; tail goodput (5th percentile), latency (p95 with delivery fraction), packet loss, service deficit by cohort and per-site, protected-user harm and Jain fairness. Include energy consumed/joules and overload when trace support exists.
- Hazardous-action rate by realized service/energy breach; false-safe rate from held-out matched counterfactuals; gate coverage; abstention, unnecessary clean interventions, number/type of commands, actual application and verification breaches, confirmed/failed reversals, persistent harm after rollback, time to observed recovery and action oscillation.
- Forecast and twin errors/calibration as in Section 2, plus ranking regret and diagnostic coverage. Compare against no-change/persistence model. Record calibration coverage across missing-data/stress levels and uncertainty intervals.
- End-to-end planning and per-stage time, p50/p95 inference, generated tokens including reasoning, invalid IDs/schema, timeout/fallback, stale-plan cancellations, accepted LLM selections, disagreement with R and service outcomes, peak RAM/VRAM, trace bytes, total and per-run wall time. Report virtual modeled action latency and host wall time separately.

**Independent unit** is one complete seed-defined topology/workload/fault episode across arms. Use a stratified paired bootstrap (e.g., 10,000 draws, fixed analysis seed) resampling paired episodes within disruption families. If deliberately reusing seed groups across stress profiles, use clustered pairing at original episode group for joint contrasts. Provide estimates, two-sided 95% intervals and specified one-sided bounds. Check whether rare catastrophic failures affect results using per-family, median and tail estimates, and show individual paired distributions. Account for multiple secondary contrasts with Holm correction within each announced family of confirmatory secondary tests; present exploratory estimates/intervals without causal overclaims. Use a paired test sensitivity check when appropriate. Avoid treating epochs, users or counterfactual rows as independent trials. Include clean abstention and false-trigger rates.

**Repetition sizing.** Estimate paired variance separately for the five observed disruption families. Use the maximum observed variance for the unseen compound family and double that proxy for sensitivity. With six equally weighted families, size each endpoint for 90% marginal power at one-sided 5% significance, using a one-second benefit and zero assumed protected loss. Take the larger sample with a floor of 30 per family. This targets at least 80% joint power under the normal approximation. Preserve all failed attempts, rerun common infrastructure failures as complete matched episodes and report failure counts.

## 7. Runtime and resource estimate

The following table records the original planning extrapolation. The [measured feasibility update](feasibility-evidence.md) supersedes the per-run assumptions. The implemented matrix has 7,590 potential simulator continuations and at most 2,688 inference calls. Action-label branches stop after four outcome epochs, and the full 40-second continuations under the measured three-cell concurrent workload took a median 119.39 s. The initial label batch supplies the next estimate of sustained throughput and short-branch cost. The paired alternate-model subset adds cold activation/warmup overhead to host campaign time.

The only measured wall times are the completed one-action pilot, 9.216/9.224 s at 12 UEs and 24 half-second epochs. The simulator peak RSS for these processes was approximately 58 MiB and trace size about 120 kB each. A preliminary linear workload extrapolation for 24 UEs × 80 epochs is `9.22 × (24/12) × (80/24) ≈ 61.5 s` (rounded to 62 s). Actual radio scheduling, load, faults, I/O and concurrency can strongly change runtime. A seven-cell proxy estimate is 186 s per run (3× nominal), to be replaced by measurements. Both estimates are planning assumptions.

| Campaign stage | Maximum network launches | Approx. sequential network wall time |
|---|---:|---:|
| Base development | 300 × (1 + 3×4) = 3,900 | 67.17 h |
| Prior-intervention training | 60 × (1 + 2×4) = 540 | 9.30 h |
| Held-out twin diagnostics | 42 × (1 + 3×4) = 546 | 9.40 h |
| Main 8-arm comparison | 210 × 8 = 1,680 | 28.93 h |
| Robustness | 42 × 3 × 4 = 504 | 8.68 h |
| Seven-cell scale | 42 × 3 = 126 | 6.51 h |
| Four mechanism ablations | 42 × 4 = 168 | 2.89 h |
| Alternate LLM | 42 | 0.72 h |
| **Full planned matrix ceiling** | **7,506** | **133.61 h** |

The 62/186-second estimates exclude LLM inference, feasibility, retries and any extra policy-tuning launches. The call budget follows from the planned treatment episodes (210 main + 126 stress + 42 scale + 168 ablations + 42 alternate = 588 LLM episodes). Each can make ≤4 calls, hence at most **2,352 calls**. Using an illustrative 4–7 s per request gives **2.61–4.57 hours** of aggregate inference wall time, or 5.23 h at the 8-second deadline on every call. This is a conservative call count, and network dataset-generation replays require zero LLM inference. One public RTX 4090 coding benchmark reports approximately 45 generated tokens/s for Qwen3.8-27B in its MTP-off profile. This is third-party context, and the local short-JSON workload requires its own latency measurement. [Benchmark](https://timharbakon.com/qwen3-8-27b-vs-gemma4-26b-rtx-4090-benchmark/)

Four 4–7 s calls add 16–28 s to an individual LLM episode (roughly 26–45% of its extrapolated 62 s CPU runtime) and around 2–3.4% to the full matrix's sequential network time. The simulated recovery response is more sensitive than total campaign runtime. A 4–7 s wait corresponds to 8–14 observation epochs and can cross the useful recovery window. Fallback, deferred application and revalidation are therefore essential. The measured inference time is itself part of the experiment.

Assuming additive inference time and perfectly parallel CPU work:

| CPU workers | Ideal network wall time | Plus 2.61–4.57 h GPU inference (conservative additive) |
|---:|---:|---:|
| 1 | 133.61 h | 136.22–138.18 h |
| 4 | 33.40 h | 36.01–37.97 h |
| 8 | 16.70 h | 19.31–21.27 h |

The single-GPU LLM worker itself has a serial network time floor of roughly 11.57 h (588×62 s plus the seven-cell cost increment for 42 LLM episodes), and its inference budget. Schedule that worker alongside CPU-only jobs. Initial planning allocation is **25–45 hours elapsed** for the full campaign on the RTX 4090/i9 workstation after successful feasibility, assuming 4–8 effective CPU workers and allowing for contention and modest retries. Reserve additional time for debugging, model selection, training, offline benchmark, artifact copying and any increase in sample size. The longer 40 s horizon supports realistic inference-aware control and the stronger study adds evaluation arms. Recalculate after measured 40-second scale/parallel pilot. Limit CPU concurrency to observed stable throughput and keep one model resident on GPU. Use one model at a time and no LLM in branch replays.

With proportional trace growth, 120 kB × 2 × (80/24) ≈ 800 kB/nominal run, with larger traces for seven-cell runs; rough raw trace storage ≈ 6.2 GB. Reserve initially 30–50 GB for run folders, logs, metrics and duplicated replay manifests plus 35–60 GB for model weights and runtime/cache depending on selected models. Measure actual disk and RAM including WSL2, Python worker aggregates and model process. Per-run manifest must include total wall time, peak simulator RSS, Python/worker memory, model-server VRAM/RAM (with source and sampling interval), trace bytes and artifact hashes.

## 8. Execution roadmap and exit gates

| Phase | Deliverables | Exit gate |
|---|---|---|
| 1 — Static design and literature | This protocol, competitor audit; obtain full texts for highest-overlap articles and revise precise claim/competitor ledger. | Design agreed, one manuscript folder, no simulations. |
| 2 — Replay and actuator engineering | Determinism fixes, physical recovery/reattachment validation, variable fault timing/geometry and fixed eligible cohorts; new latency/scale configuration; control state transaction changes. Add static/unit checks covering missing data, invalid IDs, bounds, ack, restore, timeouts, duplicate prompt/requests. | Build, test static checks. Authorization then F0/F1 network checks, including all supported actuators and successful repeated prefixes. |
| 3 — Offline LLM and numerical components | Pinned local runtime and model(s); structured prompt/state graph, mocked LLM integration, deferred-timing architecture; offline inference benchmark and split manifest. | Valid schema, fallback, reproducible audit, measured peak VRAM, local p50/p95 deadlines and logged judged action quality; no network run without permission. |
| 4 — Development dataset and model fitting | After authorization, matched replay dataset, grouped train/validation, calibration, nonlinear-vs-linear diagnostics, strong R implementation and selection. | Label prefix validity/coverage, held-out development metrics, thresholds, useful candidate coverage, no leakage. |
| 5 — Feasibility policy evaluation and freeze | Authorized small paired matrix on independent development seeds, including P/B2, clean, complex conditions and forced/modeled adversarial failures. Measure runtime, variance, solve sample size, settle actions and latency. | Freeze code/config/hash, scenario/seed lists, inference model/prompt, timing, statistical scripts, thresholds and target journal claim test map. Document deviations. |
| 6 — Main and diagnostic evaluations | Run only after explicit campaign authorization. Immutable nominal and stress/scale folders and twin diagnostic runs; compare full arm sets, track failures. | Valid matched manifests, complete or documented incomplete sets and same frozen models. |
| 7 — Analysis and paper | Versioned scripts/tables/figures, sensitivity and negative results, full evidence registry, revised IEEE Transactions manuscript, compiled PDF and reproducibility instructions. | Every numerical claim and comparative conclusion traces to configuration and measured artifact; final journal scope/requirements checked. |

Suggested implementation boundaries in the existing `study/` folder: extend `scenario.py`, `telemetry.py`, `models.py`, `controller.py`, `run.py` and `analyze.py`. Isolate local inference/typed planner and LangGraph orchestration in one module, with JSON-schema and prompt assets adjacent to the configuration. Retain the pinned build and original pilot/evidence. Extend `check.py` with synthetic structured-output, defer/revalidate, timeout, stale state, action budget, rollback and split cases, plus a campaign manifest/batch driver for explicitly authorized run matrices. Static checks and builds can precede authorization. Use the existing [runbook](../../study/README.md) for execution, extend exact commands after the new implementation exists. Use unique run directories; retain raw telemetry, decision and inference events, seed/configuration, binary/git/model/prompt hashes, stdout/stderr, status and resource logs. Never overwrite the original pilot artifacts.

## 9. Planned manuscript figures, tables and evidence

| Deliverable | Evidence |
|---|---|
| Fig. 1 | Network-under-test/twin/agent architecture with fast and deferred paths. |
| Fig. 2 | Example actual timeline showing fault, telemetry, LLM request, delayed application, verification and reversal. Annotate verified versus merely requested changes. |
| Table I | 10–12 closest peer-reviewed studies from the [review](llm-related-work.md), compared by task, approach, evaluation and relation. |
| Table II | Simulator, scenario, model, inference runtime and controller settings with configuration hashes. |
| Fig. 3 | Forecast calibration/lead time and action-conditioned twin delta error, interval coverage and risk–coverage curve. |
| Fig. 4 | Held-out paired critical-service deficit by arm and family, with intervals, recovery curve and ordinary-service margin. |
| Fig. 5 | Service-time traces and quantitative effect of screening/rollback. Include adverse actions and failure cases. |
| Table III | Full eight arms and per-family recovery/availability/collateral-loss results, intervals, completion rates. |
| Fig. 6/Table IV | Telemetry/forecast/model-latency stress, clean false actions, unseen compound and larger network transfer. |
| Fig. 7/Table V | LLM vs robust controller decisions, ablations, alternative model, inference timing/token/VRAM and total campaign cost. |

Maintain the existing IEEE Transactions LaTeX entry point [manuscript.tex](../manuscript.tex). The version through Methodology describes the original six-arm control implementation. Revise abstract, introduction, related work, methodology and comparison table after the new protocol is frozen. Keep measured Results and Discussion pending until evidence exists. Include the research artifact manifest (simulation build, patches, seed matrix, model/prompt/runtime hashes, branch labels, analysis scripts, regeneration commands) and distinguish packet-level simulated evidence, counterfactual label evidence, offline LLM benchmarks, and any external test validation. The novelty and comparative claim ledger will be updated using direct full-text support from the literature and frozen paired-run evidence. Q1 is the submission target contingent on the reproducible networking contribution and evidence.
