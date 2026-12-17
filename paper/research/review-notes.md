# Literature and scope review

Reviewed on 2026-12-04. The project was at proposal stage. The workspace contained the study plan, short proposal, diagrams, and source prose. The literature and methods draft describes a proposed implementation and prospective evaluation.

## Search and selection

Searches used the following topic clusters and exact-title follow-ups.

- Cellular disaster resilience, cell outage detection and compensation, national roaming, and aerial support
- Radio access network digital twins, preverification, O-RAN applications, and closed-loop outage recovery
- Short-horizon cellular traffic forecasting, mobility, and missing observations
- 5G-LENA calibration, simulator-control interfaces, common random inputs, and time-dependent restoration metrics

The published versions were selected from IEEE, ACM, Elsevier, Springer Nature, ASCE, INFORMS, MDPI, and IFIP sources. Publisher or institutional material supports the specific claims recorded in the ledger. Some records were accessible at abstract level. Statements drawn from those sources were limited to the reported method or scope. The ten-paper comparison omits cross-paper numerical rankings because the test conditions and metrics differ.

## Closest overlaps

- [Othman et al.](https://doi.org/10.1109/LCOMM.2026.3669035) combine a digital twin, outage detection, and availability-oriented UAV-assisted uplink power control. This is close prior work. The manuscript's comparison focuses on alternative terrestrial recovery actions, action-level monitoring, and rollback ablation.
- [Raza et al.](https://doi.org/10.1016/j.comcom.2025.108129) integrate detection and learned power/tilt compensation and account for neighboring users. Their work motivates a separate unaffected-user endpoint and a credible load-aware comparator.
- [Huang et al.](https://doi.org/10.1109/MNET.2025.3565716) present RAN digital-twin optimization with field trials. [Kim et al.](https://doi.org/10.1186/s13638-026-02601-0) validate a closed-loop energy-saving rApp. These works establish relevant precedents for field trials or functional validation.
- An [industry white paper](https://www.amdocs.com/sites/default/files/2024-03/Machine-Learning-Based-Near-Real-Time-Cell-Outage-Compensation-03-21-2024.pdf) describes a near-real-time cell-outage compensation xApp trained using a digital twin. It informed the novelty search and is outside the DOI-linked peer-reviewed bibliography. The overlap makes a broad first-of-its-kind claim inappropriate.

The search also surfaced an unverified publication version of a 2026 joint outage detection and compensation preprint. It was excluded pending a verified peer-reviewed version. Pre-2020 compensation work was outside the requested date range. The search provides a basis for positioning the study. Submission preparation should revisit claim-specific full text and the latest close competitors.

## Reference and build checks

- The bibliography contains 50 distinct publications, comprising 44 journal articles and 6 conference papers from 2020–2026. Each work has a DOI and an in-text citation. Crossref supplied title and publication metadata, with publisher or institutional metadata used to resolve version and venue details where needed.
- The Crossref records were screened on 2026-12-04 for correction, withdrawal, and retraction information. None of the 50 returned a notice in the checked fields. That check is limited to the registry's coverage.
- A clean copy built successfully with pdfLaTeX and BibTeX. The seven rendered pages were inspected, and the PDF contains all 50 distinct DOI hyperlink targets.

## Source and study decisions

- The latest IEEE proposal determines the primary arms where the earlier plan lists overlapping screening ablations. The manuscript includes no recovery, reactive rules, the full method, and independent removals of forecasting, twin screening, and rollback.
- The network under test is distinct from the predictive surrogate. Matched training replays, group-level splits, and the requirement for timely telemetry help prevent leakage and give action scoring a defined interpretation.
- The study's primary endpoint is capped time to sustained critical-service recovery. The unaffected-user service margin remains a separate condition of success. The claim register documents the evidence to collect before the manuscript can report findings.
