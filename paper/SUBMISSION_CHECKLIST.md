# IEEE Internet of Things Journal submission checklist

> **Status banner (2026-12-18, seventh pass).** The manuscript is now **8 pages, 0 overfull boxes,
> 0 undefined references, 0 `\authorcheck` markers, 29 references, abstract 242 words,
> C unit tests 20/20, hw_bench tests 16/16**. Energy/delay numbers remain modeled simulation
> outputs; Section VI-D adds a **measured Linux OS wall-clock testbed** (real timerfd/epoll
> timers: 54 runs of 3 workloads × 3 traces × 6 policies in `results/linux_os_testbed.csv`,
> verified by `tools/hw_bench/verify_os_testbed.py`) — measured OS wake-ups, sleep residence,
> jitter, CPU and RSS, explicitly **not** device power (mW/mJ). Items below that
> mention 15 `\authorcheck` placeholders, Table III/IV numbering, or a 244-word abstract predate the
> 2026-12-17/18 passes and are kept only as history; the live list is
> `REVIEWER_ACCEPT_TODO.md` §10.2 (H1–H8) and §12 (sixth pass); the author's step-by-step action plan
> lives outside this repository (a Korean .docx prepared for the author on 2026-12-18). Model-level delay/sleep-duration distributions
> are in `results/sim_tail_delay.csv` (checked by `tools/verify_tail_delay.py`), and
> `tools/check_pdf_layout.py` checks the page limit, print area and column gutter.

This checklist separates manuscript items already addressed from items that require the author's
action. Read `DATA_PROVENANCE_REVIEW.md` first: it gates everything below.

## Blocking item from the v6 pass — resolved by withdrawal (2026-12-17 second pass)

- [x] **Per-run data provenance.** The 400-row `raw_runs.csv` whose 48 cell means were exact at one
      decimal place is not measurement data. It was moved to
      `data/deprecated/raw_runs_superseded.csv`, and **every number derived from it was removed from the
      manuscript**: Table IV, Fig. 2, the abstract percentages, the Wilcoxon statements, and the
      frame-drop/jitter claims. The paper now reports a trace-driven simulation over synthetic traces and
      modeled power profiles (Section V, `results/sim_*.csv`, `tools/sim_campaign.py`), with no
      `\authorcheck` marker anywhere (0 remaining).
- [ ] **Hardware validation (future work, Section VII-D).** No measured energy, delay, or QoE number
      exists yet. `paper/PLATFORM_SPECS.md` §2 lists exactly which facts a hardware campaign must supply.

## Manuscript compliance already addressed

- [x] IEEE two-column journal class (`IEEEtran`, journal mode); compiles with pdfLaTeX.
- [x] **Title (v7).** `UATimer: A Bounded Adaptive Idle-Timeout Policy for Energy--Latency
      Trade-offs on Mobile and IoT Devices` ("Context-Aware" dropped: no ablation isolates the context modes yet). The previous title claimed "Power Management" (broader
      mechanism) and "Heterogeneous IoT Systems" (breadth the evaluation does not have). See
      `REVIEWER_ACCEPT_TODO.md` D2.
- [x] Abstract: one paragraph, 244 words, no citations, no displayed equations (IoT-J: 150-250).
- [x] Keywords include IoT and constrained-device/power-management terminology.
- [x] PDF compiles to **8 pages**, no undefined references, no overfull boxes. Page 8 is now
      completely full (both columns reach the last baseline), so **any addition needs a cut**; if the
      page count grows to 9 (USD 175), cut in this order: Fig. 2 (its content is in the results
      table), the Section VII-C paragraph, the `tab:params` table, then re-tighten the architecture
      figure.
- [x] No human-subject data are reported; the removed MOS/QoE subsection is not restored.
- [x] AI-use Acknowledgment names OpenAI ChatGPT and Anthropic Claude, the affected sections, and
      states that no experimental result was generated or altered by AI.
- [x] **All 28 references verified** (`REFERENCE_VERIFICATION.md`): 24 resolved by DOI through
      Crossref, 4 checked on the publisher page; one wrong DOI fixed, 13 DOIs added.
- [x] Reference list has 28 entries, ordered by first citation, every entry cited in the text.
- [x] `references.bib` regenerated to match `main.tex`; a `bibtex` run over all entries is clean.
- [x] Statistical statements are generated from the archived CSV by `tools/analyze.py`; no measured
      value was edited by hand. (Whether the CSV is measurement is the blocking item above.)
- [x] Code/docs consistency: equation numbers used in `README.md`, `include/uatimer.h`,
      `src/test_uatimer.c`, and the notebooks match the compiled manuscript; policy and LR state
      sizes in the text (200 B, 56 B) match the compiled structs.
- [x] Unit tests pass (`./build/uatimer_test` -> `ALL TESTS PASSED`); the replay harness runs on the
      generated example traces.
- [x] Table numbering after the v6 compaction: Table I positioning, Table II modes, Table III
      parameters, Table IV results. The former "qualitative characteristics" and "energy reduction"
      tables are now prose. Docs and tools refer to `tab:results`, not to an absolute number.

## Must be confirmed by the author before submission

- [ ] **Resolve every red `\authorcheck{...}` marker in `main.tex`** (15 items). Fill
      `paper/PLATFORM_SPECS.md` and run `python tools/fill_specs.py`, which replaces them and deletes
      the macro so a leftover marker fails the build. Items: data provenance, context rule table,
      parameter values used, MCU RTOS/sleep mode/wake sources, what ran on the RISC-V board, LR
      training data, phone and tablet SoC/OS/kernel, MCU model and radio, meter model and sampling
      rate, measurement window, device per workload, managed low-power state, baseline definition,
      event-trace archive.
- [ ] **Measurement definitions** (`REVIEWER_ACCEPT_TODO.md` P0-3): what low-power state is entered
      for the video/AI workloads, which events the reported delay refers to, and the length of the
      integration window per workload. Without these, the results table cannot be audited.
- [ ] **Algorithm 1 must match the evaluated code.** The text formalizes context as fixed per-mode
      weights and the scale in Eqs. (5)-(6), with a break-even floor and an inhibit flag. If the code
      that produced the table behaves differently, change the text to describe that code.
- [ ] **Ablation** (`REVIEWER_ACCEPT_TODO.md` P0-4): remove the exponential-average update, the mode
      scaling, the floor, and the inhibit flag in turn. This is the only experiment that supports the
      "context-aware" claim in the title.
- [ ] **Statistics design** (P0-6): state the run order (interleaved or randomized per repetition)
      and the pairing unit; the paired tests assume it.
- [ ] **Prior publication / extension disclosure.** Confirm whether the 4-page source paper has been
      published, accepted, or is under review anywhere. Do not submit concurrently.
- [ ] **ORCID** for every author in the IEEE Author Portal.
- [ ] **Author list/affiliation** and the Sungkyunkwan University e-mail address.
- [ ] **Human-subject data**: if any participant-generated traces or user-study results are restored,
      add the IRB/ethics statement and the consent statement.
- [ ] **Portal classification** (e.g. "Constrained Devices"), funding, conflicts, and reviewer
      suggestions without conflicts of interest.
- [ ] **Originality** statement that the manuscript is not under consideration elsewhere.
- [ ] **AI-use disclosure wording.** The Acknowledgment names OpenAI ChatGPT and Anthropic Claude.
      The text was also edited through the author's assistant in the 2026-12-17 passes; if you count
      that as AI assistance, name the system and the sections there too (IEEE requires the system,
      the affected sections, and the level of use). Experimental data and results were not
      AI-generated.
- [ ] **Final checks**: IEEE LaTeX Analyzer, IEEE Reference Preparation Assistant, IEEE PDF Checker.
- [ ] **Publication model**: Traditional publication if no OA APC is intended.
- [ ] **Graphical abstract**: optional; if submitted it is peer reviewed.

## Desk-reject risks that are not solved by formatting

The submission is compliant in format, references, and disclosure. Editor screening can still reject
for scientific reasons: one principal IoT platform with quantitative results, a lightweight
linear-regression baseline (labelled as such, not claimed as state of the art), no radio-protocol
experiments, no ablation, and no policy-overhead measurement. `REVIEWER_ACCEPT_TODO.md` maps each to
a P0/P1/P2 action.
