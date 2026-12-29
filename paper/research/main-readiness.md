# Main-experiment readiness

Updated 2026-12-24. All 300 base episodes, 60 prior-action replays, and 24 independent policy-validation episodes have completed. The A-versus-R protocol failed the treatment-exposure gate and remains unfrozen. The holdout remains sealed. See the [current study checkpoint](../../runs/pre-main-readiness/study-checkpoint.json).

## Journal and contribution

IEEE Transactions on Network and Service Management covers service provisioning, reliability, management frameworks, and performance and scalability evaluation. It is Q1 in the 2025 SCImago Computer Networks and Communications category. The project targets a controlled networking contribution that measures recovery from compound disruptions and the protection of ordinary service. [IEEE scope](https://www.comsoc.org/publications/journals/ieee-transactions-on-network-and-service-management) · [SCImago](https://www.scimagojr.com/journalsearch.php?clean=0&q=7200153156&tip=sid)

| Close precedent | Comparison that the experiment can support |
|---|---|
| Othman et al. jointly optimize post-disaster twin synchronization, user association, and uplink power. | The project measures terrestrial recovery actions against a no-op from the same live packet-level simulator state. The outage mechanisms and baselines in the Othman full text remain open. [Institutional abstract](https://pure.etsmtl.ca/en/publications/joint-digital-twin-synchronization-scheduling-and-resource-alloca/) |
| Cakir et al. use a generative twin to validate proposed handovers at execution time. They generate per-UE/per-cell traces, replay handover policies, and separately evaluate signaling with OpenAirInterface. | The project actually applies alternative actions in live simulator branches, estimates their critical and protected service effects, and follows both cohorts through actuation and possible reversal. [Accepted manuscript, Sec. V](https://napier-repository.worktribe.com/file/5067990/1/Digital%20Twin-Assisted%20Handover%20Scheme%20for%20Mobile%20Networks%20Using%20Generative%20AI%20%28accepted%20version%29) |
| Fan et al. combine language-based intent, traffic prediction, twin validation, and radio energy optimization on a 5G testbed. | The primary isolation test uses the same numeric twin, feasible action menu, and reversal policy for A and R. The measured delay and language-model choice are the treatment. [Accepted manuscript](https://eprints.whiterose.ac.uk/id/eprint/242057/) |
| Métwalli et al. evaluate physics-gated multi-domain service assurance with trace perturbations, latency, and ablations. | The study can measure realized service, rejected and harmful actions, action opportunity coverage and protection in closed-loop cellular incident episodes. [IEEE abstract](https://ieeexplore.ieee.org/abstract/document/11723263) |

The study's strongest contribution is the combination of **matched live action-effect measurement, calibration and observed reversal**. The incremental LLM contribution remains a testable question. A language-model advantage requires a matched result over the robust deterministic controller with real inference delay and the ordinary-service noninferiority condition. Related-work claims are limited to methods and evaluations documented in accessible sources. See the [closest-competitor review](llm-related-work.md).

## Measured readiness evidence

- The [initial label audit](../../runs/campaign-v2/initial-label-coverage.json) verified 878 labels, 60 independent episodes, and 180 sampled decisions. The [replay audit](../../runs/campaign-v2/initial-replay-resource-audit.json) verified 700 exact common prefixes and complete branch horizons.
- The [action-opportunity audit](../../runs/pre-main-readiness/paired-effect-opportunities.json) found an observed action meeting both the benefit and protection thresholds in 22 of 180 sampled windows. Eighteen of those windows are from backhaul episodes. A window samples at most four candidate interventions, and the result applies to that sample.
- The [provisional paired-effect fit](../../runs/pre-main-readiness/paired-effect-provisional-model.json) selected a paired boosted-tree effect model for both twins on six selection groups. The forecast-conditioned model's mean group-weighted paired-effect absolute error was 0.00969, versus 0.01381 for the directly fitted ridge model. Those are selection metrics on the revised stratified split. The protection threshold and minimum gain stayed fixed.
- The same forecast-conditioned model had zero of 18 selection windows with two interventions passing even the point-estimate screen. The calibration partition has six independent groups and the implementation requires at least ten. Both twins remain uncalibrated and any labeled LLM comparison would lack current-policy evidence. The proficiency scores from the synthetic Gemma and Qwen benchmark apply to its fixtures.
- Surge drove traffic stress while leaving the critical threshold unbreached in all 30 sampled prediction windows. In the ten saved surge anchors, mean protected attainment over the scoring window ranged from about 72% to 78%. Treat critical resilience and ordinary-service pressure as separate outcomes. Keep the stress interpretation tied to the measured cohort endpoints.

## Gates before the main run

1. Complete the specifically authorized remainder of development and prior-action replay collection. Audit matched prefixes, label integrity, action and family coverage, and rejected requests. Fit using training groups, select using stratified selection groups, and calibrate using independent stratified calibration groups. Preserve the initial artifacts and record the revised software identity.
2. Verify both uncertainty bounds and check the candidate menus on development data. Report the fractions with a passing intervention and with two or more passing interventions, missed measured opportunities, and observed protection breaches. A labeled model benchmark must report the number of eligible menus and scores within that subset. If the gate offers no real choices, inspect target coverage and uncertainty before spending the independent policy-validation budget. A narrower mechanism test or a revised protocol would require a recorded pre-holdout decision.
3. Evaluate the chosen, calibrated policy on the separate 24 development episodes. Require clean provenance and exact pairing. Require accepted advice with altered executed action sequences in at least two disruption families to establish treatment exposure for a multi-family test. This gate concerns whether the intended comparison is exercised. Neither an efficacy result nor a favorable effect estimate is required on the validation seeds. If the LLM is rarely exercised, keep that limitation visible and hold the current primary design.
4. Use the independent paired variance for the six-disruption main contrast. Use a provisional 1 equivalent second improvement and a 5 percentage point protection margin over the 24-second scoring window. Five points correspond to 1.2 protected-cohort-equivalent seconds over that window. Size at 90% marginal power per co-primary endpoint for a conservative 80% joint-power planning approximation. Use the largest measured family variance as the unseen compound proxy and report sensitivity to doubling it. Keep at least the planned 30 per family. Preserve both margins and all eight arms in the freeze.
5. Freeze the model, prompt/runtime, simulator and study-source identities, finalized quota and seed matrix, validation readiness record, ordinary-service margin, and bootstrap seed. For an infrastructure interruption, preserve the failed attempt and rerun the entire matched episode with the same configuration and seed. Keep rejected actuations, inference timeouts, and verification breaches in their original episode. If the controller aborts an episode or an infrastructure interruption remains unresolved, report completeness and failure by arm. The current confirmatory analyzer requires the entire frozen matrix. Withhold the confirmatory claim for an incomplete matrix and mark any complete-set summary exploratory.

The 60-episode run used 10,755.82 CPU seconds and 45 min 50 s with four workers. Linear scaling gives about 3.05 elapsed hours for the 240 additional base episodes at the measured rate. Prefix replays, independent paired validation, fitting and local inference add time. Those costs are separate from the main campaign. [Batch timing](../../runs/campaign-v2/initial-batch-time.txt)

## Completed development and model selection

The remaining 240 base episodes took 78 min 48 s with 16 workers, including two recorded failed attempts. Both failed episode IDs subsequently completed using a separately built native PHY repair. The accepted base corpus and its 60 prior-action replays contain 4,956 verified labels and 3,945 exact replay matches. The [base audit](../../runs/pre-main-readiness/development-remaining-reconciled-audit.json) and [prefix audit](../../runs/pre-main-readiness/prefix-reconciled-audit.json) preserve file paths, trace digests, resources, recovery maps and initial failures.

Native PHY assertions occurred when stale or overlapping signals conflicted with active radio receive or transmit windows during recovery. The repair preserves active reception or transmission and records discarded conflicting signals or missed allocations. The first two repaired anchors match the original prefixes up to their aborts. All 18 previously completed branches on those seeds match exactly. A later prior-action replay required extending the same rule to data and CSI reference transmissions. Every accepted branch was checked for exact prefix and complete horizon on its own simulator build. These are local simulation-model changes with preserved build identities. They limit cross-build comparability to the documented matched checks. The final policy-validation and held-out studies use the final pinned patched build for every arm. [Repair evidence](../../runs/pre-main-readiness/native-repair-verification.json)

The joint effect-error calibration continued to block all sampled selection windows. The development-only alternative-gate audit checked 30 selection groups and 104 windows. Joint action-slack calibration produced eight windows with two passing actions and three groups with false acceptance in the exploratory cross-group check. Its separate calibration uses 30 independent groups, with frozen margins 0.0040278441 for the forecast-conditioned twin and 0.0006869610 for the telemetry-only twin. The open-loop menu probe found choices in backhaul, backup and cell-outage families. These margins apply to decision-threshold slack rather than predictive intervals. The critical gain threshold remains 0.05 and the maximum protected-service loss remains 0.10. [Gate selection](../../runs/pre-main-readiness/development-gate-selection.json) · [Diagnostic comparison](../../runs/pre-main-readiness/full-development-gate-alternatives.json)

| Checkpoint, same seven eligible menus | Valid replies | Mean measured utility regret | P95 operational seconds |
|---|---:|---:|---:|
| Qwen3.8-27B Q4_K_M | 7/7 | 0.01190 | 3.83 |
| Gemma 4 26B-A4B Q4_0 | 7/7 | 0.05952 | 1.29 |

Both checkpoints had zero selected options exceeding the measured protected-loss threshold on these seven menus. Qwen was selected by the recorded regret criterion, with Gemma retained for the alternate-model comparison. The sample is small and contains development-selection decisions. The independent 24-episode validation must measure treatment exposure and operational performance. [Warm Qwen](../../runs/pre-main-readiness/labeled-benchmark-qwen-warm/summary.json) · [Warm Gemma](../../runs/pre-main-readiness/labeled-benchmark-gemma-warm/summary.json)

## Independent validation decision

All 24 episodes and 112 arms completed. A clean-control seed encountered two native PPP assertions across attempts and passed on the third attempt. Resume reused the other 23 episodes and archived both failures. The initial validation pass and retries totaled 59 min 4 s of measured wall time. Completed arms recorded 86,593,017 trace bytes and peak simulator RSS of 99,488 KiB. [Execution ledger](../../runs/pre-main-validation/validation-execution.jsonl) · [Archived retries](../../runs/pre-main-validation/attempts/validation/clean-300089) · [Exposure and resources](../../runs/pre-main-readiness/validation-exposure-report.json)

The operational planner returned nine valid replies in nine requests, with a median latency of 4.04 s. Five responses passed revalidation and four became stale. No advice changed the executed action sequence in the 20 disruption episodes. Five A/R pairs showed outcome differences without LLM involvement, including one clean episode in which a later command diverged. The stronger offline check found 36 of 232 arm pairs across seven episodes diverged before the first different command. Exact equality through the starting checkpoint is therefore insufficient to establish matched continuation behavior. Diagnose the native PPP failure and continuation differences with duplicate command streams before a confirmatory run. [Readiness audit](../../runs/pre-main-readiness/independent-policy-readiness.json) · [Command-prefix audit](../../runs/pre-main-readiness/validation-command-prefix-audit.json)

The revised primary comparison is P versus B2. P uses calibrated twin predictions to screen and select actions. B2 uses a forecast-triggered heuristic with the same physical limits, verification and rollback. LLM timing, stale guidance and action changes are secondary. The earlier development signal was strongest for backhaul, where R reduced equivalent critical-service deficit by a mean 10.02 s versus no intervention across four episodes. That result motivates the stronger active comparator and does not provide an estimate for P versus B2.

The revised runner shares one physical trajectory for P and B2 while their commands agree. It forks B2 just before the first different command. If their commands agree throughout, they retain separate decision logs and use the shared simulation outcome. This design removes unrelated drift before the primary policies differ. It does not resolve the native PPP assertion or validate independent continuation after a fork. A seven-seed duplicate-command check and a fresh, separately seeded 24-episode P/B2 validation stage are prepared. Freeze requires matching duplicate continuations, no pre-command drift in P/B2, a measured intervention contrast, and an independent variance estimate. [Checkpoint and pending commands](../../runs/pre-main-readiness/study-checkpoint.json)

## Duplicate-command verification

The seven development seeds come from the earlier command-prefix audit. Each uses the recorded R command sequence, which contains only no-ops in these cases. At epoch six the paused simulator creates two children, then the original trajectory continues. The check compares all 80 telemetry frames and acknowledgements across the three paths. It tests repeatability for these command histories. The independent P/B2 stage tests actual policy exposure.

Four seeds passed the first build. Among clean controls, `clean-300087` diverged at epoch 14 and `clean-300089` at epoch seven. For `clean-300094`, two child traces diverged at epoch 65 and one child stopped on a PPP protocol assertion at 34.782009132 simulated seconds. The parent was still paused at epoch six. The first attempt took 11 min 8.74 s. [First report](../../runs/twin-replay-verification/duplicate-report.json) · [PPP failure](../../runs/twin-replay-verification/clean-300094/duplicate-c/simulator-stderr.log) · [Original build](../../runs/pre-main-readiness/duplicate-build-v1/simulator-build.txt)

The revised adapter reserves the command buffer before taking snapshots and parses branch paths into fixed storage. This removes temporary stream and string allocations from the paused simulator between sibling forks. The revised check also records per-arm trace and decision hashes. The model bundle still matches all 360 input label-file hashes. The seven-seed rerun uses the same configurations and command sequences with a new simulator binary and a separate checkpoint directory.

## Second build and decision

The second build completed all 21 continuations in 6 min 46.76 s. Peak measured simulator RSS was 99,176 KiB and the trace files totaled 15,749,196 bytes. All 1,680 acknowledgements matched across each seed's three paths. Four seeds passed the full telemetry comparison. The table lists each failing case and the earliest differing observation in each pair.

| Seed | A vs B | A vs C | B vs C |
|---|---:|---:|---:|
| backup-300075 | Match | 41 | 41 |
| clean-300089 | 38 | 38 | 66 |
| clean-300094 | 54 | 54 | Match |

The revised binary completed the seed that previously raised a PPP assertion. Its parent and children still differed at epoch 54. The two children also differed on two other seeds, so the branch-parsing change alone cannot establish repeatability. The offline audit verified the recorded trace hashes for both attempts. [Second report](../../runs/twin-replay-verification-v2/duplicate-report.json) · [All pairwise comparisons](../../runs/pre-main-readiness/twin-continuation-audit.json) · [Resource log](../../runs/pre-main-readiness/twin-duplicate-v2-time.txt)

An instrumented prefix of clean-300089 reached epoch eight, with input deliberately closed at that barrier. Memcheck reported zero access or uninitialized-value errors over that prefix. The trace after epoch six matched five of the six previous continuations through epoch eight. The diagnostic ends before the second build's epoch-38 divergence. The underlying cause remains unresolved. [Diagnostic configuration](../../runs/pre-main-readiness/native-diagnostics/clean-300089/diagnostic.json) · [Memcheck record](../../runs/pre-main-readiness/native-diagnostics/clean-300089/memcheck.log)

The primary validation gate remains closed. Zero of the 24 new P/B2 episodes have started. There is no frozen main protocol and no held-out simulation has run.

## Packet-level diagnosis on 2026-12-27

Millisecond traces on the three affected development seeds showed event-count changes around 20 ms traffic ticks before differences in the radio measurements. At the first differing event-count bin in the two clean cases, the recorded random draws still agreed. A separate probe captured the first 82 bytes of each simulated point-to-point transmission and reception. These diagnostics use additional instrumentation and truncated observation windows. Their divergence times can differ from the original full runs. [Event traces](../../runs/pre-main-readiness/trace-v3/trace-report.json) · [Packet comparison](../../runs/pre-main-readiness/trace-wire/first-differences.json)

| Seed | Compared paths | Simulated time (s) | Packet UID | Destination addresses |
|---|---|---:|---:|---|
| backup-300075 | A/B | 10.280000001 | 26899 | 7.0.0.20 and 7.0.20.20 |
| clean-300089 | B/C | 10.061013665 | 26147 | 10.0.9.9 and 10.0.0.9 |
| clean-300094 | A/B | 13.841013185 | 35566 | 14.0.6.6 and 14.0.0.6 |

In each listed pair the first different transmitted frame differed at zero-based byte 20 alone. The third octet of the destination copied the fourth octet in one path. For clean-300089, A received packet 15702 at 6.021012361 s but lacked the corresponding transmission seen in B and C. That earlier forwarding difference has no directly observed byte mismatch at receipt. In a separate instrumented run, a PPP protocol value of 0x2121 preceded the native assertion at 20.762014524 s. These observations localize discrepancies to simulated packet handling. They leave the underlying compiler or hardware mechanism undetermined.

The [ns-3 patch](../../study/patches/ns3-network-order-stores.patch) converts each 16- or 32-bit value to network byte order and copies the full field into its possibly unaligned destination. The adapter checks received PPP/IPv4 frames against configured addresses and stops on invalid unicast destinations or malformed framing. The duplicate gate requires complete matching telemetry, acknowledgements and positive equal transport counts. The same counter includes the inherited prefix in each branch. Prior development labels retain their original build identities. Matching their archived hashes establishes file integrity only. Their transfer to the repaired build requires independent evaluation.

## Repaired simulator and independent P/B2 validation

The third build passed all seven duplicate checks. Within each seed, all three 80-epoch paths produced byte-identical telemetry and matching acknowledgements and frame counts. The run took 7 min 12.15 s, with 99,168 KiB peak simulator RSS and 15,749,752 trace bytes. [Duplicate evidence](../../runs/twin-replay-verification-v3/duplicate-report.json) · [Timing](../../runs/pre-main-readiness/twin-duplicate-v3-time.txt)

All 24 validation episodes completed on the repaired build. Three pairs shared a trajectory for the whole episode. The remaining 21 pairs branched at their first different command. Zero pairs diverged beforehand. The intervention sequences differed in 17 of the 20 disruption episodes. Both calibrations passed the existing usability checks. Total validation wall time was 11 min 54.27 s. Peak per-simulator RSS reached 99,336 KiB. The 48 stored arm records contain 35,716,540 trace bytes including shared prefixes and duplicated shared outcomes. All telemetry and decision logs contained 80 epochs and their saved hashes matched. [Execution ledger](../../runs/twin-primary-validation/validation-execution.jsonl) · [Per-arm resources](../../runs/pre-main-readiness/twin-resource-audit.json) · [Readiness gates](../../runs/pre-main-readiness/twin-primary-readiness.json)

| Family, four seeds each | P deficit (s) | B2 deficit (s) | P ordinary attainment (%) | B2 ordinary attainment (%) | P / B2 applied or scheduled |
|---|---:|---:|---:|---:|---:|
| Cell outage | 5.208 | 5.250 | 89.84 | 89.58 | 5 / 16 |
| Cascade | 20.604 | 4.375 | 18.58 | 11.40 | 0 / 16 |
| Backhaul | 5.500 | 7.833 | 78.76 | 78.04 | 15 / 16 |
| Surge | 0.333 | 0.292 | 75.55 | 75.35 | 1 / 2 |
| Backup | 5.104 | 4.604 | 89.38 | 79.57 | 1 / 16 |
| Clean control | 0.375 | 0.417 | 98.29 | 97.86 | 1 / 8 |

Across the 20 disruptions, P averaged 7.350 s of critical deficit and B2 averaged 4.471 s. Protected attainment averaged 70.42% for P and 66.79% for B2. The observed critical deficit runs counter to the proposed benefit. In cascades all 458 screened candidate evaluations were in feature support, yet none passed both thresholds. These evaluations include repeated opportunities within episodes. P confirmed four rollbacks and B2 confirmed 34. One B2 priority restoration failed when cell 0 went offline at epoch 23 in cascade-310034. These are descriptive development observations.

The predeclared sizing calculation selected 30 episodes per family even with the doubled compound-variance proxy. The frozen primary pair is P/B2, with 180 disruption episodes and 30 clean controls. The protocol retains the five-point protection margin and 10,000 bootstrap draws. The readiness gates assess reproducibility and intervention exposure. The held-out comparison will test benefit. No held-out runs have started. [Verified protocol](../../runs/pre-main-readiness/frozen-main-protocol.json)

## Sustained overload development revision

The previous 24 validation pairs became development inputs after inspection. We preserved the source and verified the previous protocol against that snapshot. The validation rerun uses the same simulator binary and original base models. Its 24 new groups are from the validation split, with four per family and no compound or held-out cases.

### Why P abstained

In the first four cascade episodes P evaluated 458 candidates. The feature range check accepted all of them. Of those, 413 missed only the gain threshold, 28 missed both thresholds and 17 exceeded only the loss threshold. These repeated decisions share trajectories. They do not represent 458 independent trials.

At the last labeled epoch in each of 40 training cascades, enabling priority improved four-epoch critical attainment by 18.33 percentage points on average and cost 25.73 points of ordinary attainment. No action met both thresholds. None of these states met the sustained-overload condition below. After users reattached to the surviving site, the first qualifying no-action windows averaged 6.04% critical and 6.74% ordinary attainment. In seven of 40 windows, ordinary attainment exceeded 10% over the next four epochs. The original prediction of critical gain at the four archived intervention points ranged from −2.01 to 0 points. These observations suggest a gap in state coverage even when individual input features lie in range. [Offline diagnosis](../../runs/twin-overload/diagnosis.json)

### Candidate rule and limitations

The forecast-based twin screens the feasible menu first. When every action fails, the new branch can reconsider a supported priority action once per episode. Two consecutive observed epochs must show the same sole online site with full backhaul, offered traffic at least 180% of capacity and admissions at least 95% of capacity. All critical users must be attached to it and their offered demand must fit. Current critical attainment must be below 50% and ordinary attainment at most the loss limit. The rule uses no scenario name, seed, future traffic or simulator fault schedule. B2 is unchanged.

The [fit](../../runs/twin-overload/fit.json) takes the maximum per-episode mean for each outcome without priority and the minimum with priority over saturated periods of four archived P/B2 pairs. These descriptive estimates come from different policy histories and durations. They cannot identify the causal four-epoch action effect. The base model's buffers remain numerical cushions for the original five-point gain and ten-point loss checks. Its calibration does **not** transfer to this branch. We preserve the original prediction in each decision. Three-epoch verification and rollback remain active in P. Verification uses the observed pre-action baseline, which can hide foregone recovery or prolonged ordinary-service starvation. The five-point paired study margin is a separate endpoint.

Reproduce offline from the workspace root with the project WSL Python environment by running `runs/twin-overload/diagnose.py` and `runs/twin-overload/regression.py`. The original fit script `study/overload.py` requires a fresh output configuration directory to prevent overwriting the recorded matrix. [Checkpoint](../../runs/twin-overload/checkpoint.json)

### Fresh development validation

All 24 pairs completed with no group overlap with model development, no pre-command mismatch, and verified hashes for each 80-epoch record. Five pairs shared a physical trajectory. The [standard audit](../../runs/twin-overload/audit.json) checks the original calibrated predictors, simulator and intervention exposure. Its positive readiness flag does not cover the new empirical branch. This candidate remains in development.

| Family | P deficit (s) | B2 deficit (s) | P protected (%) | B2 protected (%) | P / B2 actions |
|---|---:|---:|---:|---:|---:|
| Backhaul | 3.250 | 9.354 | 78.47 | 77.43 | 16 / 16 |
| Backup | 5.917 | 6.313 | 90.36 | 82.67 | 0 / 16 |
| Cascade | 6.563 | 8.667 | 13.43 | 12.91 | 4 / 16 |
| Cell outage | 7.479 | 7.458 | 75.78 | 77.63 | 3 / 16 |
| Surge | 0.333 | 0.333 | 75.32 | 75.32 | 1 / 1 |
| Clean | 0.229 | 0.313 | 97.51 | 98.41 | 0 / 7 |
| Disruptions only | 4.708 | 6.425 | 66.67 | 65.19 | 24 / 65 |

P had lower deficit in 12 disruptions, tied in four and had higher deficit in four. The median difference was −0.50 s. Across disruptions P confirmed one rollback with no failures. B2 confirmed 33 with two failures. Backhaul accounts for 71% of the total observed deficit difference. The new branch activated only for cascades. Different seeds across validation rounds preclude attributing the round-to-round change to this branch alone.

In all four cascades, the original P controller abstained on offline replay through the revised decision. Revised P applied priority at epochs 35, 37, 37 and 38 and passed all four verification checks. P had lower deficit in three. Removing cascade-320020, where B2 reversed all four attempts, changes the mean P minus B2 difference from −2.104 s to +1.028 s. Mean attainment from the epoch after P acted through the fixed endpoint was 91.08% critical and 0.04% ordinary for P versus 72.03% and 1.30% for B2. Short-term relative protection can permit sustained ordinary starvation. [Paired analysis and sensitivity](../../runs/twin-overload/analysis.json)

Before proposing a new freeze, collect matched late-state priority and no-action branches on separate development groups, calibrate on independent groups, and evaluate a minimum ordinary-service allocation or a time-limited priority policy. Compare the original P, revised P and B2 on identical fresh development seeds. Keep these additional simulations pending authorization. The [recorded run](../../runs/twin-overload/time.txt) took 11 min 44.32 s, with [35,986,270 stored trace bytes and 98,884 KiB maximum individual simulator RSS](../../runs/twin-overload/resources.json). No held-out runs started.
