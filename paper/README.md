# UATimer - IEEE Internet of Things Journal submission package (2026-12-18)

Primary manuscript: `main.tex` / `main.pdf`

Title: **UATimer: A Break-Even-Bounded Adaptive Idle-Timeout Policy With a 264-Byte C Core for Mobile and IoT Devices**

Current state (2026-12-18, eighth pass): 8 pages, 0 overfull, 0 undefined references, 29 references
in first-citation order, abstract 236 words, 0 `\authorcheck` markers; every reported energy/delay
number is a modeled simulation output. Recent passes added the clairvoyant bounds, the overlap-free
ablation, the sensitivity sweeps, the measured policy overhead, the model-level delay/sleep-duration
distributions (`results/sim_tail_delay.csv`), the measured Linux OS timer testbed
(`results/linux_os_testbed.csv`), the 0–30 % amortized-floor jitter sweep
(`results/sim_jitter_robustness.csv`) and the IoT-J framing; see `REVISION_NOTES.md`. The
measured numbers of the pre-2026-12-17 draft were withdrawn (they were not measurements) and nothing
in the current manuscript depends on them.

The v6 notes below (2026-12-17) record the title change and the review-facing argument of that pass;

- **Title.** The old title claimed "Lightweight Context-Aware Power Management for Heterogeneous IoT
  Systems". "Power management" overstated the mechanism (an idle-timeout policy, not DVFS or radio
  power control) and "heterogeneous IoT systems" promised breadth that the evaluation does not have
  (one smartphone, one Cortex-M4 node, no network experiments). The new title names the mechanism
  (bounded, context-aware adaptive timeout), the objective (energy--latency trade-off) and the two
  device classes actually evaluated. Rationale: `REVIEWER_ACCEPT_TODO.md` D2.
- **Differentiation from OS mechanisms is now explicit** (Section II-B): the Linux `cpuidle` `menu`
  governor already couples a predicted idle duration with a residency constraint, and Android's
  wake locks / Doze / App Standby are binary or time-bounded vetoes. The paper now states what it
  adds on top of each instead of leaving the comparison to the reviewer.
- **Statistics interpretation** (Section V-C): the table intervals are marginal per-policy intervals,
  not multiplicity-corrected ones; the significance statements rest on the paired tests.
- **Threats to validity** (Section VII-C) now include conclusion (statistical) validity, and the
  follow-up list (Section VII-D) is ordered by what each measurement would establish.
- **Space recovered without touching a measured value**: the qualitative-comparison table and the
  derived-reduction table were folded into prose, the architecture figure and Fig. 2 were set
  tighter, so the manuscript is again **8 pages** with 0 overfull boxes.
- **Submission gate found in this pass**: `paper/DATA_PROVENANCE_REVIEW.md`. The per-run file behind
  the results table has cell means that equal the round target values exactly, which measurement does
  not produce. The file and the table were left unchanged; Section V-A carries a red `\authorcheck`
  marker until the author resolves it.

Before submission read, in this order: `DATA_PROVENANCE_REVIEW.md` (data), `SUBMISSION_CHECKLIST.md`
and `COMPLIANCE_REPORT.md` (format/portal), `REVIEWER_ACCEPT_TODO.md` (P0/P1/P2 scientific gaps and
§13), `PLATFORM_SPECS.md` (the hardware-campaign sheet; no `\authorcheck` markers remain).

Build:

```sh
cd paper
pdflatex -interaction=nonstopmode main.tex   # run twice; the list uses a manual thebibliography
```

The manuscript compiles to 8 pages with no undefined references and no overfull boxes, and page 8 is
completely full: any addition needs a cut, and `SUBMISSION_CHECKLIST.md` lists where to cut first. The
IEEE IoT-J bills USD 175 per published page beyond the first eight, so re-check pagination after the
placeholders are filled and at final production.
