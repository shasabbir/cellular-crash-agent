# Late cascade development and matched validation

## Scope

The [development matrix](../../runs/late-cascade/matrix.json) assigns 12 cascade training seeds to fitting, 19 disjoint training seeds to calibration and 32 fresh validation seeds to the comparison. Validation has 12 cascades plus four each for cell outage, backhaul, surge, backup and clean control. No test or compound scenarios run. The cascade sample was enlarged for diagnosis. Report family results and equal-family disruption means separately from pooled estimates. The held-out protocol remains closed.

The validation arms are original P from before the empirical exception, revised P with the calibrated rotating mode, and B2. The [comparison lock](../../runs/late-cascade/comparison-lock.json) binds the model, simulator, configuration matrix and code. The previously observed empirical exception is historical. The original two modes of packet admission are unchanged. All three policies share a new simulator executable. Revised P alone can request rotating priority. This comparison measures the joint effect of a changed decision rule and scheduler. Attributing the benefit exclusively to calibration would require a scheduler-matched control.

## Paired labels and calibration

At the first eligible observation on an unmodified trajectory, the simulator branches into strict and rotating priority from exactly the same state. The anchor supplies the no-action outcome. All three windows contain the next four epochs. The search stops four epochs before the anchor stops at fault plus 32. The [eligibility rule](../../study/overload.py) requires two consecutive observations with a sole active site, intact transport, at least 180% offered load, at least 95% admission utilization, full critical association, critical demand within capacity, critical attainment below 50% and ordinary attainment at or below 10%.

We fit separate mean outcomes by action for this regime. Calibrate the rotating action with the existing joint action slack rule. The calibration score is zero for a safe outcome. For an outcome with critical gain below 0.05 or ordinary loss above 0.10, use the positive part of the smaller predicted slack to those thresholds. Use order statistic 18 of 19 for a 90% target, with a numerical tie exclusion. The [calibration report](../../runs/late-cascade/calibration.json) records individual scores and an additional residual diagnostic. All 19 observed actions passed, giving zero score plus a tie exclusion of 1e-12. This is calibration of a binary intervention gate. It provides no interval for the numerical prediction and no conditional guarantee after earlier interventions. In particular, the joint effect residual at rank 18 is 0.3681. Calibration uses the first eligible state under a no-action history. Actual policy histories and state selection can differ.

| Four-epoch attainment | Fit critical | Fit ordinary | Calibration critical | Calibration ordinary |
|---|---:|---:|---:|---:|
| No action | 5.90% | 5.90% | 5.70% | 7.46% |
| Strict priority | 94.10% | 0.00% | 93.20% | 0.00% |
| Rotating priority | 88.54% | 32.75% | 83.11% | 31.94% |

## Service protection

The [scheduler](../../study/disaster-study.cc) rotates first access across three fixed groups of ordinary users each 500 ms. Members of the active group have first access until they have 15 admissions each, then critical users below 22 admissions take precedence, followed by remaining ordinary and critical demand. The thresholds allow headroom above the 13 and 19 delivered packets needed for 200 and 300 kbps with 1000-byte packets in half a second. The last tick can cross an admission threshold. This design is specific to the nominal study configuration. Capacity, disconnection, loss and delay still affect delivered service.

Revised P blocks new strict priority when only one site is active. If the base menu yields no acceptable action, the supported priority candidate can invoke the late gate once. Initial verification requires at least 10% ordinary attainment as well as the existing relative protection, critical gain and health checks. From six post-action observations onward, the controller requests restoration if the last three epochs average less than 10% ordinary attainment or any ordinary user with continuous connection and demand misses service for six consecutive epochs. The monitor uses delivered service. A restoration returns the saved scheduler configuration and cannot guarantee recovery of a failed radio link.

We measure critical deficit and protected attainment over the existing 48-epoch window from the first fully disrupted epoch. For a common late window use its final 24 epochs, irrespective of when each policy acts. Count a user as starved if they miss the throughput or delay requirement for six consecutive epochs with continuous demand and connectivity. Separately count epochs where no ordinary user attains service. Use the same late window for all policies. Within cascades the descriptive paired bootstrap resamples seeds 10,000 times with seed 14809. These development estimates serve diagnosis only.

## Reproducibility

Run the scripts under WSL from the repository root with the project Python environment. The separate build uses the installed pinned ns-3 and 5G-LENA compilation commands and keeps the prior executable intact. The recorded output root is `runs/late-cascade`. An existing matrix must be reused on resume. Completed jobs are checked by their manifests and trace digests. Incomplete attempts are renamed and retained. A job's three policies share physical frames until commands differ. The audit checks every pair's telemetry and acknowledgements through the common command history.

```bash
PY=.work/llm-env/bin/python
# Offline verification of the recorded comparison
$PY study/late/lock.py
$PY study/late/check_guard.py
$PY study/late/audit.py
```

The recorded stage order is `study/build_late.py`, `study/late/development.py prepare`, `study/late/development.py labels --execute 12`, `study/late/calibrate.py`, `study/late/check_guard.py`, `study/late/lock.py`, `study/late/development.py comparison --execute 12`, then `study/late/audit.py`. Only the two commands with the execution flag launch simulations. The original matrix and lock must remain intact. Resume an interrupted execution stage with its own command after checking that its process has stopped. Do not regenerate the model or matrix on resume.

## Cascades and diagnostic correction

The locked comparison activated rotating priority in all 12 cascades at epochs 30–39. Six followed earlier policy actions. All 12 passed initial verification. In six cases the later guard restored the baseline scheduler after a connected ordinary user missed six epochs. The telemetry showed that some users had received reserved packet admissions but still missed the delivered throughput or latency requirement. Reverting to the original scheduler then exposed many more users to prolonged service gaps.

We developed a [separate radio correction](../../study/repair/rescue.py) after seeing these failures. It leaves rotation active when an individual link is weak, checks for four consecutive misses after activation, and allows a feasible 3 dB step within the original cooldown, four-attempt budget, battery constraints and 30 dBm ceiling. The next three epochs must satisfy critical and ordinary verification, including recovery of at least one affected user. Otherwise the power step is reversed when feasible. Low group attainment can still restore the scheduler. Because this correction starts after four epochs, it leaves the four-epoch paired calibration window unchanged. The power decision is a heuristic intervention outside that calibration.

The [follow-up](../../runs/late-cascade/rescue/report.json) reuses the 12 inspected seeds. Every corrected trace matched the three earlier policies until its commands differed. Results for this correction are exploratory and require fresh confirmation. The 12-seed follow-up is deliberately separate from the locked three-policy comparison. Its standalone development entry point is `study/repair/compare_rescue.py --execute`. The worker uses the existing simulator runner with the rescue controller in its own Python process. The [separate checkpoint](../../runs/late-cascade/rescue/checkpoint.json) records all 12 completions.

| Cascade measure | Original P | Revised P | B2 | Revised P with radio correction |
|---|---:|---:|---:|---:|
| Critical deficit over 48 epochs (s) | 20.76 | 10.60 | 4.65 | 7.31 |
| Ordinary attainment over 48 epochs (%) | 18.07 | 31.49 | 11.84 | 36.28 |
| Late critical attainment (%) | 6.13 | 61.69 | 98.67 | 88.25 |
| Late ordinary attainment (%) | 6.66 | 23.71 | 0.02 | 32.89 |
| Late epochs with no ordinary attainment out of 288 | 113 | 37 | 287 | 0 |
| User windows with six consecutive misses out of 216 | 213 | 97 | 215 | 2 |
| Mean simulated site energy per episode (J) | 805.45 | 805.45 | 834.12 | 836.16 |

The correction passed 15 of 19 power verifications. The two remaining gaps were seven and eight epochs on seeds 360007 and 360009. A prior strict priority rollback was rejected on seed 360038 at epoch 29 before the rotating intervention. B2 had four rollback failures in the 12 cascades. Ordinary admission is protected under rotation, while a per-user throughput and latency guarantee remains unproven. The comparison supports a trade-off between critical recovery and ordinary service. B2 achieved the lowest cascade deficit.


## Overall paired validation

All 32 comparison jobs passed all 96 pairwise prefix checks. Twenty-five of 96 policy traces reused a whole trajectory with identical commands. The follow-up passed 36 further pairwise prefix checks. No test episodes ran. [Job and resource audit](../../runs/late-cascade/analysis.json) · [Equal-family and per-user audit](../../runs/late-cascade/equal-family.json)

| Family | Seeds | Original P deficit (s) | Revised P deficit (s) | B2 deficit (s) |
|---|---:|---:|---:|---:|
| Cascade | 12 | 20.757 | 10.597 | 4.653 |
| Cell outage | 4 | 4.854 | 4.854 | 4.354 |
| Backhaul | 4 | 5.000 | 5.000 | 7.938 |
| Backup | 4 | 5.500 | 5.500 | 4.958 |
| Surge | 4 | 1.646 | 1.646 | 1.167 |
| Clean | 4 | 0.083 | 0.083 | 0.104 |
| Disruptions weighted equally by family | 28 | 7.551 | 5.519 | 4.614 |
| Disruptions weighted equally by episode | 28 | 11.324 | 6.970 | 4.625 |

In all 12 cascades revised P beat original P on deficit and lost to B2. Exploratory paired 95% bootstrap intervals for the mean difference in seconds were [−12.52, −7.57] versus original P and [3.83, 8.29] versus B2. The locked revision and original P issued identical commands outside cascades. Equal-family protected attainment was 69.67% for original P, 72.35% for revised P and 66.37% for B2. Substituting the exploratory correction for cascades yields 4.861 s and 73.31%. These adjusted results reuse the unaffected families and are not independent confirmation.

Across the 216 late ordinary user windows, 59 had no service attainment under original P, six under revised P and 215 under B2. With the correction all users attained service for at least three epochs. Two windows still violated the six-miss criterion. The next study decision is whether to assess the critical-service cost of protecting ordinary service with a scheduler-matched baseline and independent validation. Keep the existing endpoints and preserve the negative comparison against B2. No new main protocol is frozen.

Label generation took 4 min 48.67 s, the comparison 14 min 19.12 s, and the overlapping diagnostic run 5 min 34.19 s. The highest single simulator peak was 99,276 KiB. Stored trace files totaled 113,693,152 bytes including shared copies. Each job retains configuration, exogenous state, seeds, decisions, telemetry, simulator logs, resource counters and hashes. [Phase checkpoint](../../runs/late-cascade/checkpoint.json)
