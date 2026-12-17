# IEEE Transactions manuscript draft

The draft runs from the title and abstract through the introduction, related work, and methodology. It uses the IEEEtran journal class and an IEEEtran BibTeX bibliography. The evaluation protocol is part of the methodology.

## Files

- [Manuscript PDF](manuscript.pdf)
- [LaTeX entry point](manuscript.tex) and [bibliography](references.bib)
- [Vector diagram sources](figures/) and [comparison table source](tables/comparison.tex)
- [Reference and claim ledger](research/reference-ledger.csv)
- [Literature review and drafting decisions](research/review-notes.md)
- [Pending experiment evidence](research/claim-evidence-register.csv)

## Build

From this directory, run these commands with a LaTeX distribution containing IEEEtran, BibTeX, TikZ/PGF, booktabs, tabularx, AMS math, cite, hyperref, and T1 fonts.

    pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
    bibtex manuscript
    pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
    pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex

## Decisions to carry forward

The manuscript uses 5G in the title because the network under test is a proposed 5G NR simulation. Future 6G use remains context in the introduction. The six primary study arms follow the latest IEEE proposal, including a separate no-rollback arm. Aerial assets mentioned as possibilities in the earlier plan are outside the fixed-infrastructure primary comparison.

Milestone 0 and the one-action pilot are the implementation entry points. Use measured pilot behavior to freeze simulator and workload parameters, episode counts, action semantics, service thresholds, and the statistical decision margins. Update the methodology from the implementation before making empirical claims. Confirm author affiliations and the selected journal's requirements before submission.
