# 02 · Offline evidence checkpoint

Exploratory follow-up of v4 only. Run `python results/reanalyze.py` and `python extension/v5/offline.py` from a fully restored checkout. The latter also accepts the reference root as argument. The first reproduced all prespecified estimates and decisions. See [the original report](../../../results/nominal-report.md) and [excluded attempts](../../../results/amendment.md). The new [audit](audit.json) uses a paired, family-stratified seed bootstrap. [ECDF columns](ecdf.csv) are sorted independently. [Decision records](gate.csv) carry the episode, measured time relative to onset, support, forecast risk and action. Time relative to onset is for analysis only.

- P had a smaller disrupted worst-decile mean than B2M (11.753 vs 12.475 s). This suggested the new hypothesis after inspecting the old test data. These records cannot test it.
- The diagnostic menu had 14 true passes, 12 false passes, 13 misses and 441 true negatives. Few profitable actions and limited support make conditional rates unstable. Four-epoch labels cannot rule out later deterioration. Calibration on no-action histories need not hold after a prior intervention. Preserve whole menus within a seed, refresh histories and use separate calibration, validation and test cohorts.
- Backhaul produced 167 P handover attempts vs 96 for each heuristic. With backhaul excluded the original P minus B2M mean deficit was +0.467 s. A handover may bypass a bottleneck. Counts alone cannot isolate that effect. Inspect paired branches against local admission and no-op.
- In 44/50 P, 30/50 B2 and 43/50 B2M cascades there was a run of three attained epochs followed by a miss in the first 48 intervals. This unconditional event includes the second shock and requires an opportunity to recover. Pair this with recovery incidence. In compound failures P had 1,192 zero-service late intervals out of 1,200. Verify achievable demand before attributing a miss to ranking.

## Overlap and limits

| Related study | Problem and method | Comparison needed here |
|---|---|---|
| [Raza et al.](https://doi.org/10.1016/j.comcom.2025.108129) | Dense radio outage detection and learned compensation with fairness rewards | Compare under a shared mask and measure prolonged deprivation |
| [Othman et al.](https://doi.org/10.1109/TNSM.2026.3714917) | Disaster twin synchronization, association and uplink power | Vary information age and verify reversals |
| [Sheng et al.](https://doi.org/10.1109/TWC.2025.3546675) | Disaster resilience using spatial throughput scalability | Distinguish packet admission cuts from spatial capacity |
| [MITO](https://doi.org/10.1109/TNSM.2026.3741431) | Gated multi-domain orchestration | Attribute incremental effects of calibration and rollback |
| [Conformal risk control](https://proceedings.iclr.cc/paper_files/paper/2024/hash/f3549ef9b5ff520a7e41ff3cc306ab2b-Abstract-Conference.html) | Error control with explicit assumptions | Measure seed-level false acceptance and coverage under shift |
| [PPO](https://arxiv.org/abs/1707.06347) | Clipped policy updates | State exactly which finite-horizon approximation is used |

See the [existing source audit](../../../paper/research/llm-related-work.md) for access limits. These are design comparisons, not reproduction claims. Recheck full-text overlap before publication. [Environment](../../../results/python-environment.txt) and [build pins](../../../study/build.sh) accompany the archive. The adapter retains its GPL-2.0-only header. Python 3.12, NumPy, SciPy and scikit-learn are external dependencies under their respective PSF and BSD-family licenses. Preserve upstream license files in the build. Model weights and third-party traces are not redistributed. Profile six uses a labeled synthetic schedule pending an independently licensed trace.
