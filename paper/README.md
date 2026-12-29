# Separating Action Selection from Traffic Admission in Digital-Twin Control for 5G Disaster Recovery

[Full IEEE Transactions PDF](manuscript.pdf) · [Source package](manuscript-source.zip) · [Evidence audit](research/final-review.md) · [Claim register](research/claim-evidence-register.csv)

The entry point is [manuscript.tex](manuscript.tex). Run these commands in this directory or in the extracted source package with IEEEtran, TikZ and standard LaTeX tools available.

```sh
pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
bibtex manuscript
pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error manuscript.tex
```

The three method diagrams are editable TikZ sources. The two results plots are vector PDFs. Recreate the plots with `python figures/plots.py` and matplotlib. The two source CSV files ship with the package. From the repository root, after restoring the evidence, `python results/additional.py` reconstructs those inputs.

The [v4 design](research/final-protocol-v4.md) governs nominal and diagnostic data. The [scheduler amendment](../results/amendment.md) governs the five exploratory planner stages. The v3 and v4 source bundles are earlier through-methodology drafts. Use the unnumbered ZIP for the completed paper. [Literature comparison](research/llm-related-work.md) · [DOI ledger](research/reference-ledger.csv) · [Original development validation](research/independent-matched.md).
