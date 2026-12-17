# Notebooks (legacy — withdrawn hardware pipeline)

Both notebooks belong to the earlier version of this project that analysed
per-run hardware measurements in `../data/raw_runs.csv`
(5 workloads × 4 policies × 20 runs). That dataset is **not** measurement data,
was moved to `../data/deprecated/raw_runs_superseded.csv`, and none of its
numbers appear in the manuscript. The notebooks are kept for the future hardware
campaign described in `../paper/REVIEWER_ACCEPT_TODO.md` §9.

**The paper's numbers do not come from here.** They come from
`../tools/sim_campaign.py` (see `../README.md` and `../RUN_GUIDE.md`).

- `uatimer_analysis.ipynb` — CSV → means, 95 % CI, Wilcoxon, figures, LaTeX.
  Ships with `USE_SYNTHETIC_DEMO = True`; with the flag on its numbers are random
  illustration, with it off it fabricates nothing but needs real per-run data.
- `uatimer_kaggle.ipynb` — self-contained variant (pure-Python port of the policy,
  LR baseline, and trace replay) that runs on Kaggle without a compiler.

```sh
pip install nbformat pandas numpy scipy matplotlib jupyter
jupyter notebook notebooks/uatimer_analysis.ipynb
```
