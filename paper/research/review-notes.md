# Literature and scope review

Updated 2026-12-17. The continuation reviewed the two proposal versions and audited the existing IEEE draft before adding sources. The manuscript now covers the abstract through Methodology. The experiment and claim register remain prospective.

## Search and selection

The earlier review searched cellular disaster resilience, roaming, outage compensation, aerial recovery, network digital twins, O-RAN control, traffic forecasting, and simulation evaluation. The current review checked the existing ledger and ran a new registry audit. Targeted searches covered digital-twin outage compensation, KPI-triggered rollback, and pre- and post-action conflict mitigation. Two peer-reviewed additions are directly relevant to screening and verification. [PACIFISTA](https://ieeexplore.ieee.org/document/11007770/) uses sandbox profiles and statistical conflict scoring in Colosseum and OpenRAN Gym. [Almeida et al.](https://ieeexplore.ieee.org/abstract/document/11644696) discuss pre- and post-action mitigation in Open RAN. Publisher abstracts support the claims made here.

The search also surfaced an [industry demonstration](https://www.amdocs.com/sites/default/files/2024-03/Machine-Learning-Based-Near-Real-Time-Cell-Outage-Compensation-03-21-2024.pdf) of twin-trained outage compensation and a [TechRxiv preprint](https://doi.org/10.36227/techrxiv.176523396.62683707/v1) describing KPI-triggered rollback for RAN control applications. Both informed the overlap assessment and remain outside the peer-reviewed bibliography. The search supports a comparison of mechanisms, scenarios, and outcomes. It does not establish exhaustive novelty.

## Closest comparisons

- [Othman et al.](https://doi.org/10.1109/LCOMM.2026.3669035) combine a digital twin, outage detection, and UAV-assisted uplink power allocation. The planned experiment compares alternative terrestrial actions and ablates per-action rollback.
- [Raza et al.](https://doi.org/10.1016/j.comcom.2025.108129) integrate detection and learned power/tilt compensation with fairness considerations for users of compensating cells. Their study motivates the unaffected-user endpoint and load-aware comparator.
- [Huang et al.](https://doi.org/10.1109/MNET.2025.3565716) report field testing for closed-loop energy and rate optimization. [Kim et al.](https://doi.org/10.1186/s13638-026-02601-0) demonstrate functional validation of an energy-saving rApp. These establish related precedents for live-network or emulator-based validation.
- [PACIFISTA](https://doi.org/10.1109/TMC.2025.3570632) relates most directly to pre-action screening and acceptable degradation. Its sandbox evaluates application conflicts. Our paired branches vary individual decisions during outages.
- [Chen et al.](https://doi.org/10.1016/j.dcan.2025.04.003) evaluate distributed prediction with irregular cellular traffic measurements using real-world data. This motivates missingness stress and a distinct forecast evaluation.

The table compares eleven works using the question, method, evaluation setting, and relation to our design. It does not compare published KPI magnitudes across incompatible settings. The reference ledger identifies support scope, including publisher abstracts where detailed methods did not need to be asserted.

## Audit and compilation

- The related work and table cite 43 unique works, including 40 journal articles and three conference papers. The full bibliography contains 50 peer-reviewed works, including 46 journal articles and four conference papers from 2020–2026.
- The initial audit found venue abbreviation differences and author or title metadata differences. The bibliography now uses the published venue names and reconciled author forms. The older ns3-ai entry was removed because the registry supplies an abbreviated title and the exact publisher record was unavailable in the follow-up audit. The Pijnappel paper's title and authors agree with the university record, while the deposited DOI lacks author and venue metadata and an accessible publisher DOI link. The existing publication was left out under the verified-DOI criterion. [University record](https://research.tue.nl/en/publications/joint-use-of-drone-mounted-base-stations-and-cell-outage-compensa/)
- The final automated audit records 49 passes and one formatting flag. The Zafar et al. venue in the Crossref record double-escapes its ampersand. The IEEE record gives the same venue with the ordinary ampersand rendered in the bibliography. Title, authors, date, DOI, and venue were reconciled. [IEEE record](https://xplorestaging.ieee.org/document/11036878)
- Retrieval found no correction, withdrawal, or retraction notices in the registry fields checked for the retained records. This is limited to registry coverage. Claim support rests on the publisher and institutional sources in the ledger.
- pdfLaTeX and BibTeX compiled the seven-page letter-size journal PDF. The table, diagrams, and references were rendered for review. All 50 unique DOI targets were present in the extracted text and matched the PDF hyperlinks.

## Evidence still pending

The LLM-enhanced revision added eight peer-reviewed comparisons after checking DOI metadata and primary publisher or author-institution descriptions. The revised PDF compiles to eight IEEE Transactions pages. Related Work cites 51 works, including 46 journal articles and five proceedings papers, and compares 12 studies. All 58 DOI destinations were checked in the rendered PDF. The only automated metadata flag remains the escaped `oransim` venue string documented above. See the [updated comparison and journal assessment](llm-related-work.md), [audit](reference-audit.md), and [authorized feasibility evidence](feasibility-evidence.md) for the current status. Results and Discussion remain pending scientific evidence.

The study executable links against ns-3.49 and 5G-LENA v5.3. Authorized engineering runs verified the three actuators, native reassociation and common-prefix replay. Further authorized development and evaluation runs are needed for training-label quality, model calibration, candidate ranking and paired policy effects.
