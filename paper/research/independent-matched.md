# Independent validation of calibrated recovery with a scheduler-matched control

## Scope and design

The [protocol](../../runs/independent-matched/protocol.json) fixed 32 development pairs before execution. Twelve fresh cascades provide a focused check of the radio correction. The other pairs cover four single-cell outages, four backhaul restrictions, four demand surges, four backup failures and four clean controls. The 32 seed groups are distinct from the 435 groups checked across base fitting, selection, calibration and previous development comparisons. The configuration uses three sites and 24 users. No compound or test jobs are included.

Both controllers use the same forecast and physical constraints, rotating priority on one overloaded site, radio response to four consecutive service misses, three-epoch verification, cooldown, four-action budget, 3 dB power step and rollback logic. The [corrected policy](../../study/repair/rescue.py) is the prior diagnostic implementation, frozen unchanged. The [matched control](../../study/matched/validate.py) receives only the forecast interface. With multiple sites it uses B2's heuristic ranking. With a sole site it reserves its remaining budget until observable rotation eligibility, then selects rotation once. It lacks the twin's candidate predictions, support check, estimated gain and loss thresholds, and predicted-gain ranking. The corrected policy can still admit another feasible action first. This comparison estimates the incremental value of the screening and selection policy as a whole. It cannot isolate the calibration step alone.

This baseline differs from the original strict-priority B2. The policy-specific directories and protocol distinguish their identities even though the development runner reuses P and B2 controller identifiers internally. Do not combine results from different comparators as if drawn from one intervention.

## Audit and estimands

A pair shares the physical trajectory to the first unequal command and then branches from that exact observation. If all commands are identical, both decision histories are retained with a shared physical trace. The [offline audit](../../study/matched/assess.py) checks source, build, model, input and trace identities, compares common observations and acknowledgements, reconstructs both decision histories from telemetry and recomputes both endpoints.

Critical deficit integrates one minus the fraction of critical users meeting the throughput and latency requirements over the first 48 post-shock epochs of 0.5 s. Protected attainment averages the ordinary fraction meeting its requirements over the same window. Report corrected minus matched, with lower deficit and higher attainment preferred. The protocol calls for a lower mean deficit and a protected difference above −5 percentage points. Equal weights across the five disruption families prevent cascade oversampling from changing the estimand. Clean controls are separate. Descriptive 95% percentile intervals resample matched seeds within each family 10,000 times with seed 14809. Four seeds in most strata limit precision. The leave-one-family-out check examines concentration of benefit.

For cascades, the final 24 epochs of that window give 288 episode-epochs and 216 user windows per policy. An individual gap requires six successive failed service epochs with continuous demand and connectivity. Zero group attainment means no ordinary user met both requirements in that epoch. The gate's calibration applies to four-epoch no-action-history labels. This comparison measures realized service under actual histories and cannot establish a counterfactual calibration guarantee after earlier interventions.

## Reproduction and checkpoints

Run from the project root in WSL. The completed matrix must be reused. Running the offline command below only reads saved simulation data and writes the audit.

```bash
.work/llm-env/bin/python study/matched/assess.py
```

The original execution command was `.work/llm-env/bin/python study/matched/validate.py --execute`. The runner verifies the lock and completed pair hashes on resume. It saves incomplete attempts separately and only launches unfinished validation pairs. [Checkpoint](../../runs/independent-matched/checkpoint.json) · [Execution ledger](../../runs/independent-matched/execution.log) · [Timing](../../runs/independent-matched/time.txt)

## Findings and main-experiment assessment

The [audit](../../runs/independent-matched/audit.json) verified all 32 paired histories, all 5,120 recorded policy decisions and both recomputed endpoints. Commands differed on 27 pairs. Five pairs shared the entire physical trajectory. The 12-worker run took 11 min 18.09 s. Maximum individual simulator RSS was 99,324 KiB and stored traces including shared copies totaled 47,460,765 bytes. No held-out simulations ran.

| Family | Pairs | Corrected deficit (s) | Matched deficit (s) | Corrected ordinary (%) | Matched ordinary (%) |
|---|---:|---:|---:|---:|---:|
| Backhaul | 4 | 6.000 | 10.958 | 76.74 | 77.43 |
| Backup power | 4 | 3.417 | 3.521 | 92.80 | 85.45 |
| Cascade | 12 | 7.347 | 7.410 | 36.33 | 36.28 |
| Cell outage | 4 | 6.771 | 6.125 | 85.79 | 83.71 |
| Surge | 4 | 0.771 | 0.750 | 75.06 | 74.36 |
| Clean control | 4 | 0.396 | 0.583 | 98.99 | 98.32 |
| Equal-family disruptions | 28 | 4.861 | 5.753 | 73.34 | 71.44 |
| Episode-weighted disruptions | 28 | 5.571 | 6.226 | 62.77 | 61.40 |

The equal-family deficit difference was −0.892 s with a descriptive 95% paired bootstrap interval of [−1.501, −0.242]. The ordinary difference was +1.90 points [0.28, 3.85]. Both development criteria were met. Among 28 disruptions there were nine deficit wins, 13 ties and six losses. The benefit is concentrated in the four backhaul cases. Omitting that family reverses the deficit difference to +0.125 s. Corrected P used 12 handovers there and confirmed no reversals. The matched policy used six handovers and ten priority changes with seven confirmed reversals. The observed action mix suggests a mechanism worth testing. It does not establish which individual actions caused the difference.

In cascades both arms started rotation at identical epochs on every pair, passed 12 initial checks and passed 14 of 17 radio rescues. Neither showed any six-epoch gaps in 216 user windows or any group-wide misses in 288 late epochs. The longest individual gap was five epochs in each arm. Late ordinary attainment was 32.99% versus 32.95%. The cascade deficit difference was −0.063 s [−0.146, 0.007], with three wins, eight ties and one loss. The shared scheduler and radio correction account for the observed protection in both arms. The added cascade benefit of the twin remains uncertain. The experiment does not establish an absolute guarantee against starvation.

Two corrected and six matched restorations were rejected. All eight targeted sites already offline at the requested restore epoch. Retain these failures in the study and explicitly distinguish infeasible restoration from a failed change at a live site. The corrected cases occurred before rotation in cascades 410036 and 410056.

**Decision.** The implementation passed independent development validation on the nominal setup. The historical main protocol cannot be used unchanged. Before a main launch, bind the actual corrected and matched controllers and simulator to a new protocol with unambiguous policy identifiers. Preserve the original B2 comparison separately, the fixed margin and family weights. Prespecify family heterogeneity and backhaul sensitivity, revisit sizing with these paired variances and retain the unseen compound family for held-out evaluation. Limit the correction to complete, timely telemetry or validate delayed and missing observations separately because the active controller explicitly requires zero configured delay and drop. Preserve both offline-site failure counts and observed restoration checks. The data support an experiment on allocation and intervention selection, with no presumption of uniform superiority or unique cascade protection. No new main lock was created.
