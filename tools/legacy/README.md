# Legacy tools (withdrawn hardware pipeline)

These three scripts belong to the earlier version of this project that reported
per-run hardware measurements (5 workloads × 4 policies × 20 runs) taken from
`data/raw_runs.csv`. That dataset turned out not to be measurement data — all 48
cell means were exact at one decimal place and matched the target table — and it
has been moved to `data/deprecated/raw_runs_superseded.csv`. The manuscript no
longer contains those numbers.

| Script | What it did | Why it is here, not in `tools/` |
|---|---|---|
| `analyze.py` | raw per-run CSV → means, 95 % CI, Wilcoxon, figures, LaTeX | Its input (`raw_runs.csv`) is not measurement data; running it would put withdrawn numbers back into `results/`. |
| `update_paper_tables.py` | injected `results/table_results.tex` into `paper/main.tex` | It overwrites the table that `tools/sim_campaign.py` now generates. |
| `fill_specs.py` | filled `\authorcheck{...}` placeholders from `paper/PLATFORM_SPECS.md` | The manuscript has no `\authorcheck` placeholders any more. |

They are kept because they are the right starting point for the hardware
campaign described in `paper/REVIEWER_ACCEPT_TODO.md` and in Section VII-D of the
paper: once real per-run logs exist, `analyze.py` can read them, and the
five-workload table can be compared with the modeled results of
`tools/sim_campaign.py`.

Do not run them against the current manuscript.
