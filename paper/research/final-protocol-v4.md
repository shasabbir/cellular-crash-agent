# Final protocol v4 for 5G disaster recovery

This specification supersedes the earlier main lock for prospective execution. It keeps the earlier primary question, a second matched comparison and the secondary planner study. The [independent validation](independent-matched.md) informed the design. No held-out performance was used for selection. The lock does not authorize execution.

## Confirmatory design

The independent unit is a scenario seed. Use 50 seeds in each of cell outage, cascade, backhaul, surge, backup power, unseen compound disruption and clean control. This pre-outcome amendment preserves the [v3 assignments](../../runs/final-protocol/manifest.json) including all 210 nominal seeds and all supplementary stages. It adds 20 nominal and matching companion seeds per family from a separate cursor starting at 510000, in family order, accepting test splits only. Pair three controllers within every episode. Use the same 80 epochs, 500 ms per epoch, 3 sites, 24 users and complete, timely telemetry as in the last independent validation. All primary arms share exogenous demand, geometry, mobility and fault timing. Branch a comparator at the first different command from P, or retain its decisions over the shared physical trajectory if commands never differ. Check each pair's telemetry through its first differing command and its earlier acknowledgements. Archive incomplete attempts and retry the entire affected seed. No replacements, outcome-based exclusions or interim efficacy testing.

| ID | Intervention |
|---|---|
| P | Corrected calibrated twin. After base screening, a qualifying single-site overload can trigger one rotating priority action. Retain the validated bounded radio response. |
| B2 | Original forecast heuristic with handover, strict priority and power. No twin or rotating service. |
| B2M | Scheduler-matched forecast heuristic. Use B2 ranking on multiple sites. At a sole site reserve the remaining budget for the first qualifying rotating action. Same radio response as P, without twin estimates or screening. |

[Policy implementation](../../study/final/policies.py) · [Controller correction](../../study/repair/rescue.py) · [Late-action estimation](late-cascade.md)

The rotating scheduler gives a rotating third of ordinary flows first access up to 15 admissions per epoch, then favors critical users below 22 admissions and uses remaining capacity for pending traffic. Admission does not guarantee delivery. Following the four-epoch decision window, four consecutive connected ordinary misses can trigger a feasible 3 dB step. The intervention must pass a three-epoch health and service check with recovery of at least one affected user. Retain the common four-attempt limit, two-epoch cooldown, battery checks and 30 dBm ceiling. The calibrated gate covers four-epoch outcomes on eligible development histories. Subsequent radio interventions are heuristic. Do not infer individual service guarantees or calibration under compound faults.

### Offline-cell restoration

Use only received observations. Check the actual restoration destination, including the prior serving cell for handovers. If that site is offline, suppress the command, record the target and saved setting, retain the original cooldown and count an unresolved restoration. A newly observed outage after acknowledgement terminates pending verification as unresolved even if telemetry still echoes the desired setting. No false confirmation, substitute destination, silent retry or budget reset. Report unavailable targets, rejected commands, infeasible actions, missing confirmation and pending actions at termination separately. Include all five in total failures. This is a prospective change. Historical logs retain their original rejected requests.

## Outcomes and analysis

Use the first 48 complete epochs after shock onset. Critical deficit in seconds sums one minus the critical fraction attaining service, multiplied by 0.5 s. Protected attainment averages ordinary fractions across those epochs. The thresholds are 300 and 200 kbps respectively, with mean delay no greater than 100 ms. Use the generator's pseudo-onset in clean controls. Clean outcomes are descriptive and excluded from the disruption estimand.

1. Compare P with B2, preserving the original primary contrast.
2. Compare P with B2M for incremental selection benefit, confirmatory only after the first joint success. Always publish both estimates and intervals, labeling the second exploratory if the first fails.

Weight the six disruption families equally. Within each family resample complete paired seeds with replacement for 10,000 draws using seed 18753. For each contrast require both one-sided 95% percentile upper bounds to be strictly below the null thresholds. The P minus control critical deficit must be below zero seconds. Control minus P protected attainment must be below five percentage points. Treat numerical ties within 1e-12 as failures. This intersection test and fixed sequence avoid choosing the more favorable comparator after inspection. Report two-sided 95% percentile intervals, family estimates, each leave-one-family-out estimate, and clean-control action counts. No individual family superiority claim is powered. The earlier development deficit advantage reversed on removing backhaul. Report that sensitivity regardless of direction.

Summarize energy, action counts, verification, restoration status, and the final 24 epochs of the fixed window. Report zero ordinary-attainment epochs, maximum consecutive misses and users with at least six consecutive misses under continuous demand and connectivity. Never interpret a clean late window as proof of an absolute guarantee. Check service and failure counts alongside the statistical test.

## Updated sample sizing

Use paired development variances from the independent matched validation for B2M. For B2 use the earlier late-cascade comparison, substituting corrected radio follow-up outcomes on those 12 cascade seeds. The other four disruption families retain the unchanged revised policy outcomes. Each variance set contains 12 cascades and four observations per other family. The B2 cascade evidence is exploratory. These small samples are uncertain. No held-out compound outcomes enter planning.

For each endpoint use the maximum observed family variance as a compound proxy and double it for the conservative allocation. Divide the sum of the five observed variances plus the proxy by 36, multiply by the square of the sum of the one-sided 95% normal quantile and the 95% power quantile, divide by the squared planning distance and round up. Plan for half a second of improvement and zero expected ordinary harm against the five-point margin. With four marginal tests at 95% power, the union bound gives at least 80% joint power under this approximation and those alternatives. This does not establish power for a smaller true effect.

| Comparator | Single proxy, 0.5 s | Double proxy, 0.5 s (selected) | Double proxy, 1 s |
|---|---:|---:|---:|
| B2 | 38 / 4 | 50 / 6 | 13 / 6 |
| B2M | 33 / 3 | 47 / 4 | 12 / 4 |

Each cell gives required seeds per family for deficit / ordinary protection. We adopted the earlier half-second sensitivity to plan for smaller incremental gains over the matched scheduler. The superiority boundary remains zero. The largest requirement sets the allocation of 50 per family, giving 300 disrupted episodes and 50 clean controls, or 1,050 nominal policy records. This calculation targets the pooled disruption contrasts. Family-specific estimates remain descriptive. [Sizing data](../../runs/final-protocol-v4/sizing.json)

## Secondary work and operations

The companion stage runs B0, B1, B3, B4, R and A on the same 350 nominal seed identities, separate from the core runner. The A versus R contrast is exploratory. Qwen remains the primary planner and Gemma the alternate. Their artifact identities are pinned in the lock. The nominal core needs no LLM server. Verify the local inference environment separately before any authorized planner stage. Do not compare companion trajectories as if they shared the nominal live checkpoint.

Retain 42 diagnostic episodes, 126 robustness profiles, 42 ablation sets, 42 alternate-model sets and 42 scale cases. Delayed, shifted and seven-site sensitivity arms labeled P in the legacy runner use the base twin and carry the legacy sensitivity tag. They cannot establish transfer of the corrected three-site controller. All secondary analyses are exploratory. Each stage requires its own authorization.

[Sealed inputs](../../runs/final-protocol-v4/lock.json) · [Matrix](../../runs/final-protocol-v4/manifest.json) · [Development replay checks](../../runs/final-protocol-v4/offline.json) · [Offline test record](../../runs/final-protocol-v4/tests.json)

From the project root in WSL, these commands perform verification and status checks only.

```bash
.work/llm-env/bin/python study/final/protocol.py verify
.work/llm-env/bin/python study/final/check.py
.work/llm-env/bin/python study/final/launch.py nominal
```

Only after explicit authorization, the nominal command is `.work/llm-env/bin/python study/final/launch.py nominal --execute --workers 12`. Repeating that command resumes the verified stage. Use `.work/llm-env/bin/python study/final/analysis.py nominal` only after completion. Outputs are under `runs/final-campaign/<stage>`. Keep their checkpoint, log, timing, manifest, metrics, raw telemetry and decision files. Use the v4 entry points for this protocol. The historical campaign launcher does not select these policies.
