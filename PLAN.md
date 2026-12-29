# Project continuation plan | Extended 5G recovery study (v5)

**Resume from [03a handoff audit](extension/checkpoints/03a-handoff.json), before the first v5 pilot.** The [transfer audit](extension/v5/HANDOFF-AUDIT.md) records corrections and remaining evidence gates. Checkpoint 03 is preserved. The proposed sample sizes and the existing results are unchanged.

**New PC setup** — Use the [new CPU workstation instructions](extension/v5/NEW-PC.md), [method details](extension/v5/METHODS.md), [E0 report](extension/v5/e0/README.md) and [current checkpoint](extension/checkpoints/current.json). E0 reproduced the archived analysis. The build, synthetic fixtures and offline preparation passed on the source host. No ns-3 run, live benchmark, v5 data fit, qualification or held-out evaluation has occurred. First complete the fresh Linux restore, CPU build and dry preparation. All live commands require separate authorization.

**Implementation record** — [Checkpoint 02](extension/checkpoints/02-offline.json) records the exploratory audit. [Checkpoint 03](extension/checkpoints/03-implementation.json) covers the build, control, learning, staged workflow, statistical gates and audits. The matrix is generated deterministically on the new host and bound to its binary. The previous 01-cpu handoff is preserved at tag `i9-cpu-handoff-01`. Use the new guide for execution. The post-measurement deliverables and empirical release decisions remain pending.

**Revised timing** — Use `python extension/v5/timing.py --workers 24` for v5 replay costs. Four checkpoints each fork no-op and up to five classes for eight or twelve epochs. The expected five-branch projection is 9.57 simulation days at 24 workers and 12.25 at 20 before CPU training. The 48 h training allowance and 19-site extrapolation remain unmeasured. Section 3 retains the earlier two-equivalent-run planning proxy. The measured stage forecast takes precedence.

**Implementation decisions for review** — Engineering pilots include an intentional interruption and fresh prefix verification. The unseen schedule is synthetic. The debt scheduler is a bounded heuristic with no absolute service guarantee. MPC enumerates one move then holds. PPO uses terminal action menus, and the ensemble tail is a ranking surrogate. Confirm the approximations against the independent diagnostics before making claims. See the [method notes](extension/v5/METHODS.md) for calibration assumptions and scope.

**Scope lock for the hardware change** — Retain the full E0–E6 design, 3,778 planned jobs, 140 provisional seeds per family, nine nominal policies, eight ablation arms, six stress profiles, longer runs, all three scales and the secondary v4r LLM evidence. Change concurrency or elapsed time if compute is scarce. Preserve the capacity proof, oracle menus, calibration, error checks, power reassessment, tuning budgets and fresh splits. The CPU profile adds no remote service, Colab usage, model server, new planner comparison or GPU dependency. A future fresh LLM comparison needs its own protocol, CPU latency measurements and budget.

**Preservation** — The completed study is [commit 50b3841](https://github.com/shasabbir/cellular-crash-agent/commit/50b3841223a3fec079b1ce4a93593b882c0e9d40). Its [original plan](extension/checkpoints/PLAN-v4.md), [baseline hashes](extension/checkpoints/00-baseline.json), [results](results/nominal-report.md), [delivery record](results/delivery.json), [archive](evidence/index.json), and [13-page paper](paper/manuscript.pdf) remain available. Use [the v5 state file](extension/checkpoints/current.json) for continuation. All instructions below the historical divider apply to earlier versions only.

## 1. Research question and decision rule

**Working title** — Capacity- and Risk-Aware Digital-Twin Control for Verified 5G Disaster Recovery.

Can an operator reduce the severity of the worst critical-service disruptions without unacceptable changes in mean critical deficit or ordinary service, given limited capacity, uncertain intervention effects and reversals that may become impossible? Target IEEE Transactions on Network and Service Management. Keep the LLM investigation secondary. Journal acceptance and novelty remain open questions.

### Why extend the study

- The v4 joint test passed against B2 and failed against scheduler-matched B2M. Excluding backhaul reversed the mean critical difference for both. P had lower, tied and higher deficit than B2 on 104, 47 and 149 of 300 disruptions. In cascades P won only 14 of 50, yet the large wins lowered its mean. Publish the distribution of harm as well as the mean.
- A post hoc calculation on the old 300 disruptions gives worst-decile mean deficits of 11.753 s for P, 12.475 s for B2M and 15.681 s for B2. This motivates a **new** tail hypothesis. The old test set has been examined. It can diagnose design failures and inform planning, and cannot confirm v5.
- The base gate admitted 26 of 480 diagnostic candidates, including 12 false passes. All 14 correct passes were handovers. Only 34/42 seed groups had no false pass. Corrected P missed recovery in 28/50 compound cases. Zero ordinary service occurred in 1,192/1,200 late compound intervals. Capacity and selection error need different treatments.
- The original three-site algorithm rejects delayed telemetry and larger networks. The seven-site and robustness results in v4r concern an earlier policy. Any claim about v5 requires directly running v5 under these conditions.
- Only 13/300 disrupted companion seeds changed command history under LLM advice. Keep this completed experiment as a separate timing and applicability result. No new model sweep is budgeted. A v5 planner claim would require a new, separately costed matched evaluation.

### Contribution and falsification map

| Candidate contribution | Required evidence | What would narrow or reject it |
|---|---|---|
| Admission feasibility bound and graceful degradation | Proposition, small exact enumeration, comparison with relaxed oracle and overload-only heuristic | Infeasibility label contradicts a valid allocation under the stated model, or allocation rule alone explains benefit |
| Action-specific calibrated prediction under limited support | Seed-group calibration, independent menu replay, precision, recall, false passes and coverage by action and mechanism | Abstention explains low error, thresholds fail on held-out groups, or a point predictor performs as well |
| Risk-sensitive verified selection | Paired CVaR, mean and protection tests against B2M, then optimization and learned controls, with common actuators | No credible gain beyond matched controls, or improved tail comes at excessive average harm |
| Reversibility and transfer | Matched removal of restoration-aware ranking, infeasible targets logged, corrected controller at 7 and 19 sites | Benefit limited to one geometry or dependent on an unrealistically fresh feed |
| Mechanism attribution | Same-state branches, scheduled admission alone, radio correction and learned selection toggled separately | A simpler component accounts for the apparent improvement. Report that simpler explanation |

Refresh the literature matrix before freezing. Start from the [closest-work review](paper/research/llm-related-work.md). Compare [Raza et al.](https://www.sciencedirect.com/science/article/abs/pii/S0140366425000866) for learned compensation and fairness, [post-disaster twin optimization](https://pure.etsmtl.ca/en/publications/joint-digital-twin-synchronization-scheduling-and-resource-alloca/), [Sheng et al.](https://doi.org/10.1109/TWC.2025.3546675) for capacity and [MITO](https://ieeexplore.ieee.org/abstract/document/11723263) for gated orchestration. Search constrained MPC, tail-risk control, risk calibration, selective prediction and restoration-aware self-healing. Verify publication, DOI and precise overlap from primary sources. Record differences in state, action, objective, evaluation and failure handling. Do not claim priority for combining familiar components.

## 2. Work packages and gates

### E0 — Reproduce and diagnose offline

1. Recheck hashes, reproduce v4 contrasts using `python results/reanalyze.py`, and audit paired data against [the seed ledger](results/nominal-endpoints.csv). Preserve original endpoints, CIs, unfavorable signs, amendments and excluded attempts.
2. Add ECDFs, medians, IQR, 90th and 95th percentiles, CVaR at 90% and 95%, worst observed service loss, paired wins/ties/losses, joint improvement and joint deterioration. Show clean controls separately. Use seed-level uncertainty for recovery, user gaps, energy, actions, breaches and restoration outcomes. Distinguish absolute counts, per-seed frequency and rates conditional on attempting an action.
3. Trace diagnostic false passes, misses, unsupported actions and abstentions by action, predicted risk, bottleneck, time since disruption and failure family. Identify label imbalance, missing candidate types, delayed effects, calibration reuse and mismatch between no-action, sampled-prefix and live policy histories. Add a paired backhaul transfer audit and a cascade recovery-versus-relapse analysis. Mark all new v4 findings exploratory.

**Exit** — Reproducible anomaly ledger, full scope of each claim, environment and license inventory, revised closest-work matrix. No changes to the published evidence.

### E1 — Capacity model and bounded controller

- Each epoch, infer radio loss, transport loss, post-attachment overload, surge, energy depletion and mixtures from received telemetry. Use admission utilization, offered demand, quality, attachment, delivery, battery slope and observation age. Compare a transparent rule with a calibrated probabilistic classifier and an unknown-state fallback. Permit multiple simultaneous causes. Exclude future events, fault labels, seeds, true future demand and unavailable telemetry from decisions.
- For a 500 ms interval let `d_u = ceil(required_bit_rate_u * 0.5 / packet_bits)` for a user with demand. At 1,000 bytes this is 19 critical and 13 ordinary packets. With all users demanding service the nominal requirement is 348 and one full site can admit at most 250. Define `rho = sum(C_b) / sum(d_u)` using available site admission budgets over the same interval. Handle empty demand separately. Under a closed interval with no prior in-flight credits, rho below one rules out full admission. The converse fails under local congestion. For delivered service include a conservative upper bound on queued/in-flight credits or restrict the theorem to admission. State all assumptions.
- Strengthen the bound with reachable user–site edges, residual energy and transport constraints. For any user subset U, total demand cannot exceed capacity in its reachable neighborhood plus valid credits. Use a maximum-flow relaxation to obtain a violated cut or a fractional allocation. Single attachment, handover interruption, radio reliability and latency can prevent realization even if that relaxation passes. Compare against exact integer enumeration on small graphs. Quantify false assurances and false infeasibility separately from realized delivery misses.
- Classify decisions as feasible under the model, uncertain, partially feasible or infeasible. Under scarcity, allocate attainable critical protection and bounded ordinary opportunities using service debt and max-min fairness. Attempt a declared absolute ordinary floor of 10% over the next four epochs when feasible, count slack and time below it, and track individual connected gaps of six epochs. Audit floors at 5%, 10% and 20% offline. Report unattainable service and escalation to additional infrastructure explicitly. Never credit hypothetical added sites.
- Use objective `E[D + lambdaU * ordinary_shortfall + lambdaA * attempts + lambdaR * unresolved_restores] + lambdaT * CVaR_0.90(D)`. Define D as the v4 24-second integrated critical deficit, normalize other costs to documented units, and compute CVaR as `min_z z + 10 E[(D-z)+]`. Use a receding horizon with forecast continuation and terminal cost, specify the relation of the short-horizon surrogate to episode D, and evaluate approximation error. Derive computational complexity in sites, users, candidates, rollouts and horizon. Record solver timeout, optimality gaps, inference latency and fallback decisions.
- Keep four attempts, two-epoch cooldown, bounded power, battery reserve, handover feasibility, three-epoch verification and target-aware rollback in the reference conditions. Predict destination survivability before acting. Revalidate every action and every reversal, log offline, rejected, infeasible, unconfirmed and pending states, and prevent repeated oscillation. Use no-op or the shared feasible fallback on abstention. The late guard must handle missing, stale and reordered reports without silently assuming instantaneous observations.

**Exit** — Mathematical statement and proof with counterexamples, deterministic toy tests, controller state machine and pseudocode, action record schema, and offline tests of empty demand, full outage, reachable-set cuts, battery exhaustion and disappearing rollback targets.

### E2 — Simulator and throughput qualification

- Create `extension/v5/` and `runs/v5/<protocol-id>/` for new work. Use a separate build directory. The original v4 verifier recursively hashes `study/`. Never edit it in place. Pin ns-3, 5G-LENA, compiler, patches and policy hashes. Keep the old build and runtime paths intact.
- Extend the 3–12 cell checks in both the Python generator and C++ adapter, plus topology, geometry, addressing, handover neighbors, cell indexing, per-user vectors and accounting. Test 3/24, 7/56 and 19/152 sites/users, using two rings for 19. Audit the 256-user ceiling, link mapping, radio streams, propagation, routing and measurement overhead. Make state representations independent of site count. Fix the three-site/timely-only guard by implementing observation-safe logic rather than deleting checks. Require equivalence under the original conditions before calling a port P4 or B2M.
- Add finite-rate transport queues with measurable drop, delay and outage, mixed periodic voice-like, bursty data and bidirectional flows, queue carry-over, reproducible spatially correlated loss and staged recovery. Keep v4 downlink UDP and the packet-admission abstraction as the primary reference. Record all new conditions separately. Seek an openly licensed traffic or outage trace, document coverage, provenance and mapping, and withhold trace periods or locations for independent checks. If unavailable, call the replacement synthetic. Cost a hardware testbed separately if one becomes accessible.
- After simulation approval, verify deterministic duplicates, crash/restart equivalence, first-divergence prefix matching, identical exogenous events, handover and priority outcomes, power restoration, rollback against a newly failed site, delivery conservation, and clean service before scale expansion. Reuse pilot workload slots for these checks. Include repeated configurations and deliberately interrupted attempts, kept out of estimation. Use short 19-site preflight before the full batch. Do not benchmark by inspecting held-out policy effects.

**Exit** — Explicit simulator compatibility report, measured concurrency curve, peak memory/disk limits, revised runtime budget and development-only release decision. Stop and repair nondeterminism or missing telemetry before generating labels.

### E3 — Data, uncertainty and policy development

- Use seven strata (the six v4 disruptions and clean controls). Draw new independent seed groups with a separate registry, exclude every v4 development, pilot and test group, compare physical scenario fingerprints, and lock group membership before labels. A seed's branches, observation variants, prior actions and replays stay together. V5 treats familiar compound failures as known. Reserve unseen orderings, severities and topologies for transfer. Produce a split-overlap report before each freeze.
- Initial label budget of 120 new seeds per stratum includes 70 fit, 20 selection and 30 untouched calibration seeds (490/140/210). Add 40 fresh development seeds per stratum for on-policy history refresh and six per stratum at seven sites for representation checks. Harvest no-action and alternative power, priority, handover, rotation and feasible degradation branches at early, late and pre-restoration states. Use bounded menus, randomized inclusion with logged probabilities, four-epoch windows and sampled longer follow-ups. Log rejected and ineffective attempts. Never infer an unobserved candidate effect from a missing branch.
- Train forecast and action effects with grouped out-of-fold predictions. Compare point prediction, v4 joint slack, action-specific margins, an ensemble or quantile model and heuristic screening. Include a feature-support check, drift flags and conservative fallback for rare actions. Record Brier score, reliability plots, ranking regret, MAE, precision, recall, false passes among admissions, seed-level false-pass risk, abstention and risk–coverage curves. Target at least 30 distinct qualifying development seeds per action class before making class-specific learning claims. If sparse, record an unmet target, pool conservatively or plan additional development labels before freeze.
- Select the model and score using development data only. Calibrate once on an independent cohort following the locked candidate-sampling policy. Use a joint maximum over action-specific standardized violation slack within each seed, or prespecify simultaneous per-class error allocation. Prove any bound conditional on exchangeability and policy scope. Test rolling closed-loop histories independently. Do not transfer an offline marginal guarantee to adaptively selected actions or unseen faults. Report a one-sided upper bound on seed-level false acceptance against the 10% target, alongside eligibility and coverage. If the bound misses, withdraw the risk-control claim.
- Use a common emulator for inexpensive training and search. Allocate up to 24 development configurations per adaptive method, five initialization seeds for stochastic finalists, common trajectories, and equal caps on simulator feedback. For PPO, budget up to one million emulator transitions per initialization for the selected setting. Log optimizer choices, training curves, compute, and model identity. Advance a prespecified shortlist to 12 simulator policy slots per tuning seed. Select by ordinary constraint feasibility, then tail cost and mean deficit. Lock a representative stochastic policy using development-only ranking. Report across-fit sensitivity. Any additional NR training beyond the table needs a separate budget.

### E4 — Controls, validation and statistical freeze

**Nine nominal arms** — V5, unchanged corrected P4, reactive B1, strict B2, scheduler-matched B2M, constrained MPC, a contextual bandit or direct learned ranker, constrained PPO, and a mechanism-aware greedy controller sharing the new allocator and safety layer. Give matched controls the same telemetry, budgets, feasible actions, execution constraints, deadlines and fallback logic. Preserve legacy arms as declared native comparisons. For MPC use a separately specified queue/radio model and common horizon. For PPO use constrained rewards and feasibility masks. Document all training data and runtime differences. Distinguish adaptations from reproductions of published algorithms.

**Eight ablation arms** — V5 reference, no capacity test, risk-neutral objective, no calibration buffer, pooled v4-style buffer, no restoration-risk term, matched selector with rotation without radio correction, and matched selector without rotation or radio correction. In the last two keep other selector inputs, available non-rotation actions and budgets fixed. Their differences estimate conditional increments. Compare V5 to shared greedy for the learned selector. Benchmark a short-horizon oracle using measured branches on independent diagnostic menus, including no action. Report regret relative to the sampled menu only.

**Freeze sequence**

1. Test the nine selected policies on 30 new validation seeds per stratum. Check action exposure, confirmation denominators, missed deadlines, structural feasibility, tail stability, false passes and adverse subgroup patterns. If redesigned, retire the validation set from independent status. Use fresh validation and recalibration where required.
2. Set policy costs, primary question, tuning budgets, standardization, handling of missingness, data splits, confidence procedure, event mix, multiplicity, sample size and reporting code before new test outcomes. Save machine-readable arm definitions, config matrix and hashes. Have the frozen script reject missing or duplicate seed-arm records. The old holdout and all v5 development data remain excluded.
3. Report V5 versus B2M first, then versus the shared greedy selector, MPC and P4, in that fixed order. Each step requires all three prespecified one-sided 95% upper bounds to be below their limits. Stop confirmatory interpretation at first failure and publish later estimates as descriptive. Report B1, B2, bandit and PPO regardless of ranking. A statement about outperforming all learned baselines needs its own multiplicity-controlled plan.
4. The proposed **new** joint criterion is a reduction in pooled worst-decile critical deficit (upper bound below 0 s), mean critical deficit noninferiority (upper bound below +0.25 s), and ordinary protection (control minus V5 below +5 pp). The new average margin is a proposed tradeoff worth half one epoch of total critical service over 24 s. Justify it operationally before freeze and report the stricter zero boundary as well. Retain the old dual superiority/protection result as a separate secondary analysis. No claim of mean superiority from noninferiority. If the margins cannot be justified, revise the design before freeze.
5. Use equal weight for six disrupted families. Estimate each policy's CVaR on the equal-weight mixture, with fractional upper-tail mass at ties, then subtract policy CVaRs. Never substitute the tail of paired differences. Exclude clean seeds from efficacy. Recompute the entire estimand in at least 10,000 matched stratified bootstrap draws, using common seed indices, and report two-sided 95% intervals too. Check empirical error rates under ties, rare events and paired nulls using validation data. Preselect an alternative such as subsampling if bootstrap coverage fails. Report all families, leave-one-family-out results, plausible event-mixture reweighting, severity interaction, and the prespecified no-backhaul sensitivity. Treat subgroup and scale claims as descriptive.
6. **Planning allocation** — 140 seeds per family gives 840 disruptions and 140 controls. For a rough sizing check, use within-family variances of the v4 P minus B2M proxy. Use differences of positive excesses over each arm's 90th percentile divided by 0.10 for the tail influence approximation. With one-sided alpha 0.05 and marginal power 0.95, use `ceil(1.5 * (2 z_0.95)^2 * sum(v_f) / (6 d)^2)`. Planning distances are 1 s tail improvement, 0.25 s mean tolerance and 5 pp ordinary tolerance assuming zero mean harm. The proxy gives 61, 133 and 3 seeds per disrupted family, rounded up to 140 common seeds. This is not evidence of v5 power. Confirm using fresh development distributions and at least 2,000 simulated statistical resamples per candidate n, targeting at least 80% joint power at the design alternative for the first comparison and checking later steps separately. Increase n if required before opening the test set. New runtime calculator accepts `--n`.

### E5 — Independent experiment matrix and evidence audit

Launch only under the applicable future authorization. Validation, calibration, diagnostics, nominal and scale sets have disjoint groups. Ablation and stress reuse a frozen balanced nominal subset to preserve pairing. Seeds with changed conditions are repeated measures. Each stress profile uses the same seeds across policies. Choose all subsets by a precommitted hash order.

| Block | Design | Jobs | Policy or replay scope |
|---|---|---:|---|
| Engineering pilots | 164 three-site, 88 seven-site, 2 short and 24 full nineteen-site | 278 | One run per slot, including repeats |
| Training and calibration | 7 x 120 | 840 | Grouped replay bundles |
| On-policy refresh | 7 x 40 | 280 | Prior-action and late-state replay bundles |
| Transfer development | 7 x 6 | 42 | Seven-site bundles |
| Simulator tuning | 7 x 12 | 84 | 12 shortlisted configurations per seed |
| Independent validation | 7 x 30 | 210 | Nine policies |
| Diagnostic test | 7 x 30 | 210 | Independent action and oracle branches |
| Nominal test | 7 x 140 | 980 | Nine policies, 8,820 records |
| Mechanism removal | 7 x 20 | 140 | Eight policies |
| Stress | 7 x 12 x 6 | 504 | Four policies |
| Longer recovery | 7 x 12 | 84 | Four policies at 120 s |
| Seven-site transfer | 7 x 12 | 84 | Four policies, 56 users |
| Nineteen-site transfer | 7 x 6 | 42 | Three policies, 152 users |
| **Budget** | **One job can contain several simulator branches** | **3,778** | **Provisional, before pilot resizing** |

Run V5, the validated B2M port, MPC and the shared greedy control in the four-arm blocks. Use V5, B2M port and MPC at 19 sites. For larger networks replace site-specific features with local summaries and test regional bottlenecks. Vary fault footprint so a single lost cell does not trivially dilute the effect over 19 sites. Report fixed-size and proportional faults in distinct strata. Validate the port against its original three-site decisions. Never label a modified policy as unchanged P4.

Six paired stress profiles are (i) two-epoch telemetry delay with 10% drop, (ii) biased or noisy measurements and forecast drift, (iii) delayed actuation plus destination loss, (iv) mixed uplink/downlink and finite transport queues, (v) correlated multi-site failures and energy depletion, (vi) unseen event order/severity with an independent trace-informed schedule where available. Freeze exact perturbation levels and sources before testing. Include unaffected controls without injected outages. The long block retains the original 24 s endpoint and separately scores relapse, restoration duration and gaps through a common 90 s after onset.

Verify per-arm configurations and exogenous draws, matching telemetry before each first divergent command, all decision logs, frame counts, action eligibility and acknowledgement, trace hashes, statistical contrasts, and resource accounts. No interim efficacy reads or substitutions. Report attempted jobs, retries, irrecoverable failures, unresolved actions and denominator changes. Keep the excluded historical planner attempts outside every v5 estimate.

### E6 — Manuscript, review and delivery

After measured evidence, revise only in a versioned paper worktree with `paper/manuscript.tex` as entry point. Preserve v4 at its parent commit. Give experimental design a dedicated section. Include equations, feasibility proof, uncertainty assumptions, pseudocode, complexity, tuning protocol, hardware, environmental fidelity and negative results. Plan editable figures for topology and fault propagation, controller flow, matched continuations, feasible allocation, risk–coverage, paired distributions, family trajectories, subgroup uncertainty and computational scaling. Include a concise secondary planner finding with its original timing amendment. Re-audit competing methods, sources, disclosure and author details, current venue requirements, compiled pages and clean ZIP. Tie each quantitative claim to a run and analysis hash. Reproduce from a fresh clone before submission.

## 3. Wall-time and parallelism budget

Use `python3 extension/cpu.py` for the [CPU-only forecast](extension/cpu-budget.json). Set `--workers 20` to cap **both** pilots and production, `--n 180` to resize or `--workers 20 --exponent 3.5 --slowdown 1.15` for an adverse scenario. The [original estimate](extension/runtime.json) keeps its old pilot caps. The new estimator adds any extra pilot waves while retaining every job. Both estimators use saved CSV records only.

**Target machine** — i9-14900KF, 24 physical cores, 32 hardware threads, 64 GB host RAM, no GPU. Prefer Ubuntu 24.04 x86-64 in Linux storage. Under WSL2 measure the processors, RAM and disk actually available. The original workstation had the same CPU model with a 4090, 24 WSL processors and 32 GB WSL memory. Its planner workers sometimes waited for inference. Previous worker counts do not qualify the new host. For headless operation confirm that unattended boot and remote recovery work before deployment.

**CPU training** — Train the forecaster, action twin, bandit or ranker, and masked constrained PPO locally. Specify CPU explicitly in learning code. Use serial or bounded parallel fits and separate simulation from offline learning and resampling. Preserve the E3 initialization counts, common emulator trajectories and selection criteria. Record threads, numerical libraries, seeds, environment, model, optimizer, RNG, sampler, validation scores and time per epoch. Resume a saved epoch in a new process and compare subsequent outputs on a deterministic fixture before fitting. MPC and all safety checks keep their original solver budgets. If a time limit binds, record the fallback. Do not silently simplify the policy or remove trials.

**Cost anchors** — The v4 nominal triplets took 3 h 37 min with 12 workers because branches could reuse prefixes. V4r took 14 h 49 min across its mixed workloads. Full-length trunk means excluding child wait were 233.76 s (350 three-site B0 records) and 3,152.71 s (42 seven-site P0 records). Their ratio is 13.49. The measurements differ in traffic, controllers, geometry and co-tenancy. Use them as budgeting proxies only. At constant eight users per site a two-point fit gives `T(c) = T(7) * (c/7)^3.071`. This projects **18.79 worker-hours per 40-second 19-site arm**, with no direct measurement yet. A three-arm seed could occupy one worker for 56 hours.

**Accounting** — Budget each policy as a full trajectory. No assumed prefix savings. A replay bundle costs two full runs (anchor plus short branches), compared with roughly 357 CPU seconds per v4 diagnostic job. A 120-second run costs three times a 40-second run. A special 10-second engineering preflight uses a shortened test fixture and no efficacy endpoints. Benchmark actual controller and solver overhead. The model totals 4,486 worker-hours. The ideal arithmetic floor at 24 busy slots is 187 hours, ignoring dependencies and stragglers. The planning reserve is 15% for validation I/O, startups, imbalance and retries. Estimates are scenarios, not confidence intervals.

| Phase | 24-worker CPU projection, including reserve |
|---|---:|
| Engineering and throughput pilots | 31.6 h |
| Label collection, refresh, transfer development | 11.0 h |
| Tuning and independent validation | 9.6 h |
| All post-freeze blocks in one balanced queue | 169.3 h |
| **Total** | **221.6 h / 9.23 days** |

Rounding affects subtotals. Separate sequential stage queues would cost about 240.4 hours. The 19-site tests alone require about 129.7 of those hours. Run the longest 19-site seeds immediately after freeze, then seven-site jobs and shorter work as slots free up. The pooled estimate uses deterministic longest-processing-time-first list scheduling, one matched seed bundle per slot, no simultaneous use of more than the global cap. Retain separate stage locks, completion hashes and output roots. Allocate slow jobs across workers using predicted cost from pilots, never by performance outcome.

| Sensitivity assumption | Pooled simulation time |
|---|---:|
| 24 workers, quadratic 7-to-19 scaling | 129 h / 5.4 d |
| 24 workers, central extrapolation | 222 h / 9.2 d |
| 24 workers, 15% longer runtimes in addition to reserve | 255 h / 10.6 d |
| 20 workers throughout, central extrapolation | 284 h / 11.8 d |
| 20 workers throughout, exponent 3.5 and 15% longer runtimes | 466 h / 19.4 d |
| 24 workers, quartic extrapolation | 436 h / 18.2 d |
| Hypothetical 32 production workers at unchanged per-worker speed | 178 h / 7.4 d |

The 32-worker line is an optimistic sensitivity test. Select concurrency using measured throughput. Until E2, plan **9.23–11.83 simulation days at 24–20 workers** with historical throughput. At 20 workers the 24 large pilots require a second wave. Reserving an additional **48 hours for CPU training** gives 11.23–13.83 days, with 21.42 days in the adverse 20-worker scenario. The allowance is an unmeasured planning assumption, not a guarantee of GPU parity. Update it after timing the first fit for each method. Extra time is preferable to dropping experiments. Exclude software development, sourcing traces, statistical resampling, failed-gate repairs and manuscript preparation from these totals.

### Throughput pilot and revision policy

1. For 3 sites measure two full waves at 16, 20, 22 and 24 workers on blocked, matched development fixtures. At 7 sites test 20 and 24. For 19 sites check initialization and per-process memory with two short fixtures, then use the 24 full development slots at the highest safe cap. If memory is uncertain, ramp active workers in that same batch. Do not oversubscribe worker processes or let solver/BLAS threads multiply the cap. Set CPU numerical libraries and per-worker solvers to one thread unless profiling favors another layout.
2. Select the maximum **verified completed jobs/hour** per topology under stable performance, zero mismatched prefixes, no swap or memory exhaustion, and enough storage for the next wave plus recovery. Measure p50/p95 wall time, simulated seconds/hour, CPU seconds, process-tree memory, Linux available memory, cgroup limits, trace bytes, I/O delay and solver time. Keep at least 20% measured memory headroom. Use a weighted slot limit for mixed jobs. When two settings are within 3% choose the lower concurrency. If more host threads are made available, compare 28 and 32 separately before relying on them.
3. Replace extrapolation with the measured 19-site cost and actual replay multipliers. Recompute the remaining queue by stage at the chosen cap and observed p90 cost. Publish a new checkpoint after pilots and every 10% completion. Flag any estimate drift above 20%. Do not silently reduce sample size, drop difficult families or exchange long jobs for additional small jobs.

## 4. Persistent checkpoint and recovery contract

**Always preserve completed work.** Before work or restart, read [current.json](extension/checkpoints/current.json) and run `python extension/check.py`. The check verifies the historical delivery, planning snapshots and pre-pilot implementation. It starts no simulations. The existing v4 and v4r runners are historical.

| Checkpoint | Required saved state | Resume condition |
|---|---|---|
| 00 baseline | Parent commit, original plan and hashes of delivered evidence | Complete |
| 01 design | Original design and timing model, preserved at tag `omen-v5-design-01` | Complete |
| 01 CPU handoff | [Linked checkpoint](extension/checkpoints/01-cpu.json), profile, CPU budget and restore tools | Preserved |
| 02 offline evidence | Reanalysis, subgroup diagnostics, novelty matrix, failure ledger | Verify old hashes and claims |
| 03 implementation | Source and build IDs, dependencies, deterministic tests, geometry, controller ports and solver | Tests pass before pilot |
| 03a handoff | Full archive restoration, B2M transfer check, sampled-menu scoring, receipt audit and isolated dependencies | Rebuild and prepare on the new PC |
| 04 pilots | Per-topology speed, memory, I/O, replay results, selected caps and forecast | Resolve divergence and resource issues |
| 05 data | Registry, partition checks, included and skipped branches, labels, telemetry and dataset hashes | Immutable split and cohort audit |
| 06 model and validation | Fit histories, optimizer/RNG states, thresholds, calibration, selected baselines, validation report and revised power | No parameter changes after freeze |
| 07 freeze | Versioned protocol, assumptions, code, seeds, matrices, binary/library hashes, analysis, environment and authorization | Explicit allowed scope recorded before execution |
| 08 execution | Per-block active lease, immutable per-job manifests and completion hashes, partial attempts, usage and timeline | Resume only unverified or incomplete jobs |
| 09 audit | Recomputed outcomes, locked inference, sensitivity, all exclusions and discrepancy log | Resolve mismatches without outcome-based exclusions |
| 10 delivery | Paper, sources, data, clean build, archive index, restore test, commit and remote verification | Preserve v4 and v5 independently |

For v5 implementation, write each checkpoint through a temporary file, flush, fsync, then atomically replace the pointer. Keep append-only generation records, a previous-good copy and content hashes. Save each completed seed immediately, heartbeat every 30 seconds, and snapshot training at least every epoch with optimizer, RNG and sampler state. Save fault schedule, exogenous identities, policy settings, simulator seed/run, model, commands, acknowledgements, observations, timing, wall/CPU time, peak RAM, VRAM marked inapplicable on CPU, exit status, logs and trace bytes. On reboot, validate the freeze and hashes, refuse duplicate live launches, keep failed attempts, and restart an interrupted matched seed from the same configuration. Quarantine a hash mismatch for investigation. Never infer completion from directory existence.

Keep the source and small state manifests versioned. Store compressed, checksummed snapshots of completed blocks outside the working disk when authorized. Test restoration from a fresh checkout and document third-party dependencies. Preserve the original repository's byte-sensitive evidence and source hashes. Never overwrite v4 analysis, change its lock, or mix its records with v5.

---

## Historical material — v4 and earlier, superseded for new execution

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