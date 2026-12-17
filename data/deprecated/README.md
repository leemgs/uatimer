# Superseded per-run table (audit trail)

`raw_runs_superseded.csv` is the 400-row file (5 workloads × 4 policies × 20 runs,
maximum 4 metrics) that earlier versions of this project presented as per-run
hardware measurements and used for Table IV, Fig. 2, the abstract, and the
Wilcoxon statements of the manuscript.

It is **not measurement data**. The evidence, recorded in
`../../paper/DATA_PROVENANCE_REVIEW.md`:

- all 48 cell means (20 energy, 20 delay, 4 AR/VR frame drop, 4 AR/VR jitter) are
  exact at one decimal place while the within-cell SD is a plausible 2–5 %;
- the commit history shows the file being built from the pre-existing table
  ("Means are unchanged from the prior table; only dispersion was added"), then
  replaced by a "second dataset with n=20 … same means";
- `raw_runs_expected.csv`, which the repository itself labels as illustrative
  synthetic values, has the same layout.

The manuscript therefore reports no number from this file. The evaluation now in
`paper/main.tex` is a trace-driven simulation over synthetic traces with modeled
power profiles (`data/synthetic_profiles/`, `tools/sim_campaign.py`,
`results/sim_*.csv`), and its Section VI says so explicitly.

The file is retained only so that the claim "the old table was not measured" can
be re-checked. Do not cite it, plot it, or feed it to
`tools/legacy/analyze.py` as a source of results.
