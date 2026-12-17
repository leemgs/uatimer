# Data in this repository

Two things live under `data/`, and they have different status.

## 1. `synthetic_profiles/` — modeled power profiles (what the paper uses)

Synthetic, modeled per-sample power series for three workload classes (web
browsing, 60-Hz AR/VR gaming, periodic sensing), generated so that each integral
equals a pre-set target energy. **They are not measurements**: no Monsoon HVPM,
power analyzer, smartphone, or MCU was used to produce them. The simulator reads
their nominal voltage and idle-wait power; see `synthetic_profiles/README.md` for
the generation description and `tools/verify_profiles.py` for the re-derivation
of sample count, integrated energy, and average current.

```sh
python3 tools/verify_profiles.py     # -> results/synthetic_profile_validation.csv
```

## 2. `deprecated/raw_runs_superseded.csv` — withdrawn per-run table

This file held 400 rows (5 workloads × 4 policies × 20 runs) that earlier
versions of the manuscript presented as measurements. It is not measurement
data: all 48 cell means are exact at one decimal place and match the old target
table, which is what `paper/DATA_PROVENANCE_REVIEW.md` documents. It is kept only
as an audit trail and **must not be cited as data**. The manuscript no longer
reports any number derived from it.

## 3. Template for a future hardware campaign

If real per-run logs are ever produced, they go in `raw_runs.csv` (still
git-ignored, copy the header from `raw_runs_TEMPLATE.csv`):

`platform,workload,policy,run,energy_mj,delay_ms,frame_drop_pct,jitter_ms`

- `policy` ∈ {Baseline, Fixed, LR, UATimer}
- one row per run, every run recorded
- `frame_drop_pct` / `jitter_ms` only for AR/VR

`raw_runs_expected.csv` is a filled-in **example** of that layout whose numbers
are illustrative synthetic values, not measurements. The analysis path for such
data is `tools/legacy/analyze.py` (see `tools/legacy/README.md`), and the
comparison target is the modeled result set in `results/`.
