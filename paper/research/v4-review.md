# V4 manuscript and study review

This review covers the draft through Methodology. The [protocol](final-protocol-v4.md) and analysis order remain frozen. Results and Discussion await held-out evidence. The code and model identities verified against the v4 lock. No simulator was launched.

## Evidence behind the design

The [offline calculation](check_v4.py) recomputes paired differences from the independent development rows. The corrected policy reduced deficit by 0.892 s against the scheduler-matched heuristic with equal family weights. Omitting backhaul changes the estimate to an increase of 0.125 s. No other single family removal reverses its direction. In the 12 development cascades both policies began rotation at the same epoch on every seed. Both avoided six consecutive service misses in all 216 late ordinary-user windows. This supports evaluation of how the controller selects actions under different failure mechanisms. It gives little evidence of a unique cascade benefit from twin screening. See the [development audit](independent-matched.md).

The fitted branch uses constant conditional means and an eligibility check. Observing zero threshold violations in 19 calibration windows is compatible with a violation probability as high as 14.6% under the illustrative exact one-sided binomial bound. This bound assumes independent trials, a fixed policy and common risk. It cannot certify a distribution-free or per-user guarantee. The separate 90% gate target concerns sampled candidate sets. The three-epoch observed verification and six-epoch individual gap statistic answer different questions.

## Precision and scope

The frozen design assigns 50 episodes per family. Using its doubled variance proxy for the unseen compound family, estimated marginal power for the critical-deficit endpoint is as follows.

| Assumed mean improvement | B2 | Scheduler-matched B2M |
|---|---:|---:|
| 1.00 s | >99.99% | >99.99% |
| 0.50 s | 95.27% | 96.00% |
| 0.25 s | 50.52% | 52.10% |

These are normal planning approximations conditional on development variances. They do not give the probability of success of the two ordered joint tests. Both protected-service bounds and the first comparison constrain confirmatory interpretation. The design has limited precision for small incremental effects. Before any held-out launch we adopted the half-second planning alternative from [v3](final-protocol.md). Every original nominal seed remains assigned to its original family. The new 140 seeds bring the total to 350, including 50 clean controls excluded from pooled efficacy estimation. The strict superiority boundary, ordinary-service margin and comparison order remain unchanged.

## Audit record

| Location | Severity | Issue and consequence | Evidence | Repair and recheck |
|---|---|---|---|---|
| Abstract, introduction, Fig. 3 | Major | Old eight-arm framing obscured the attribution question | V4 manifest and comparator factory | Explicit nominal and secondary roles, inspected rendered pages 1 and 6 |
| Section III, action estimation | Major | Generic twin wording concealed a constant late-state estimate | Saved model, late calibration and branch rules | Added group counts, training histories, calibration limits and support check |
| Section III, restoration | Major | Rejected and infeasible restoration could be conflated | Offline replay on 7,680 archived decisions | Defined separate status categories and retained unresolved cases |
| Section III, inference | Major | Provisional sample size and margins conflicted with frozen analysis | Sizing, fixed sequence and validation audit | Included fixed endpoints, ordered testing, sensitivity and small-stratum limitations |
| Bibliography | Minor | Escaped ampersand triggered an earlier venue flag | BibTeX, local registry ledger and PDF links | Decoded venue equals saved registry venue. All 58 DOI targets agree. No new source-support review claimed |
| Held-out effects | Blocking for a completed paper | No confirmatory outcomes available | V4 status at review | Keep efficacy claims pending. No test launches authorized |

## Reproduction

From the project root, use `python paper/research/check_v4.py` with Poppler available. The [saved output](v4-checks.json) records the grouping, citation and power checks. The full WSL lock check remains `.work/llm-env/bin/python study/final/protocol.py verify`. The manuscript build uses the [existing IEEEtran workflow](../README.md). The local citation ledger records 51 distinct papers cited in Related Work including its table, comprising 46 journal and five proceedings entries. The table compares 12 works. Registry identity checks and DOI linkage are distinct from independent full-text claim verification. Confirm current venue instructions and author information before submission.
