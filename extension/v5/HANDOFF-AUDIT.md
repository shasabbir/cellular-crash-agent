# Checkpoint 03a · Offline handoff audit

Start with [NEW-PC.md](NEW-PC.md). The next step is to restore, compile and verify on the i9. No simulation was launched. The design remains provisional. A successful offline check does not qualify a pilot or authorize the study.

## Evidence recovered

A separate GitHub checkout at 39a63ee passed the Git integrity check and restored all 15 archive groups from 18 parts. The archive covers 124,524 files and 5,657,663,699 uncompressed bytes under runs and .work. Every one of the 119,049 restored files under runs matched the source PC by SHA-256. The historical verifier checked 994 jobs and 4,596 records and reproduced all five verification outputs byte for byte. The paired estimates, bounds and decisions reproduced. The historical manuscript and delivery hashes matched.

The two local v5 scratch preparations contained zero trajectories. The complete 03 registry is [matrix.json.gz](matrix.json.gz). The [previous local design](../checkpoints/implementation-03/offline-design.json) and [retired earlier draft](../checkpoints/implementation-03/retired-dry-prep.json.gz) are for provenance only. Never activate either on the new PC. Generate a machine-local seal against the rebuilt adapter. Empty leases, Python caches, temporary checkouts, local virtual environments, upstream source trees and installed binaries are unnecessary for the transfer. The historical LLM evaluation is archived. Its model weights are external and unused by v5.

## Corrections

- The original nominal test went through the native B2M factory. Forcing the previous transfer implementation through the archived observations found command mismatches in 80 of 350 trajectories. They included 45 cascades, 29 compound cases, three backhaul, two cell-outage and one backup episode. The port changed the timing of rescue decisions and rejected some native reversal attempts. The timely transfer path now uses the native scheduler, rescue and verification logic. All 28,000 commands and their decision reasons matched on the same 350 histories. Delayed telemetry and actuation remain adaptations requiring independent qualification.
- The diagnostic used an uncalibrated proxy to select the action used for regret. The diagnostic and deployable selector now share the scoring function, including the tuned tail weight and rotation floor. See [METHODS.md](METHODS.md) for the remaining conditional scope.
- The pilot now requires observed attachment or an echoed setting within the verification window. A scheduled handover alone cannot pass. Full trajectories and bundle anchors check the actual exogenous event log against the planned schedule. Endpoints now expose floor frequencies, four-epoch shortfall, six-epoch gaps, deadline overruns and observed changes for aggregation.
- A clean Python 3.12 environment installed the seven CPU packages in [requirements.txt](requirements.txt). All 14 offline tests passed with simulation entry points disabled. Checks include rebuilding the full seed registry, corrupted-file rejection, archive export and extraction, controller decisions on saved inputs, small capacity fixtures, model fixtures and held-out release guards. Stage launches preserve progress snapshots at 10% intervals. Use the deep verification command after a restart.

## Remaining gates against PLAN.md

| Work package | Offline status | Required before claiming completion |
|---|---|---|
| E0 | Original evidence reproduced and exploratory audit saved | Update the closest-work and trace-license review before freeze |
| E1 | Admission proof and small exact fixtures, ranking and rollback code | Measure errors against delivery, unmet ordinary floors and reversal failures. Debt scheduling is heuristic and does not certify global max-min fairness |
| E2 | Adapter build recorded at 03, source unchanged, port checked offline | Fresh host build, live deterministic duplicates, interrupted prefix, actuation, transport and resource qualification on all scales |
| E3 | 3,778-job registry, grouped fits, sampling, calibration and diagnostics implemented | Check label support, rejected actions, drift, continuity and closed-loop coverage on new data |
| E4 | Nine nominal arms, eight ablations, validation and ordered tests implemented | Review the contextual PPO and restricted MPC comparisons, bootstrap error, joint power and margins before independent freeze |
| E5 | Seven evaluation blocks, evidence checks and reporting code staged | Recheck frozen tests, attribution and subgroup reporting before release. Audit actual results and retries after execution |
| E6 | Original paper and evidence retained | Write the new paper only after measured evidence |

These checks support migration and first-pilot preparation. The experiment has no v5 results or target-host measurements yet.
