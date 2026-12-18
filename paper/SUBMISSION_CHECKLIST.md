# IEEE Internet of Things Journal submission checklist

> **Status banner (2026-12-18, eighth pass).** The manuscript is **8 pages, 0 overfull boxes,
> 0 undefined references, 0 `\authorcheck` markers, 29 references (all cited, first-citation order),
> abstract 247 words, C unit tests 20/20, hw_bench tests 16/16, `make layout` clean**. Energy/delay
> numbers remain modeled simulation outputs; Section VI-D adds a **measured Linux OS wall-clock
> testbed** (real timerfd/epoll timers: 54 runs of 3 workloads × 3 traces × 6 policies in
> `results/linux_os_testbed.csv`, verified by `tools/hw_bench/verify_os_testbed.py`) — measured OS
> wake-ups, sleep residence, jitter, CPU and RSS, explicitly **not** device power (mW/mJ). Section
> VI-C adds a verified 0–30 % jitter-robustness sweep of the amortized floor
> (`results/sim_jitter_robustness.csv`, checked by `tools/verify_amort_jitter.py`). Model-level
> delay/sleep distributions are in `results/sim_tail_delay.csv` (checked by
> `tools/verify_tail_delay.py`), and `tools/check_pdf_layout.py` checks the page limit, print area
> and column gutter. The live scientific gap list is `REVIEWER_ACCEPT_TODO.md` §10.2 (H1–H8) and
> §13 (eighth pass). Items below that mention 15 `\authorcheck` placeholders, 244-word abstract,
> 28 references or Table III/IV of the v6 numbering predate the 2026-12-17/18 passes and are kept
> only as history.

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
      Trade-offs on Mobile and IoT Devices` ("Context-Aware" dropped: the ablation now isolates the
      context modes, and the title stays descriptive of the bounded adaptive policy).
- [x] Abstract: one paragraph, **247 words**, no citations, no displayed equations (IoT-J: 150-250).
- [x] Keywords include IoT and constrained-device/power-management terminology.
- [x] PDF compiles to **8 pages**, no undefined references, no overfull boxes. Page 8 is full;
      any addition needs a cut. Cut order if the page count grows to 9 (USD 175): Fig. 2 (its content
      is in the results table), the Section VII-C paragraph, the `tab:params` table, then re-tighten
      the architecture figure.
- [x] No human-subject data are reported; the removed MOS/QoE subsection is not restored.
- [x] AI-use Acknowledgment names OpenAI ChatGPT and Anthropic Claude, the affected sections, and
      states that no experimental result was generated or altered by AI.
- [x] **All 29 references verified** (`REFERENCE_VERIFICATION.md`): 25 resolved by DOI through
      Crossref, 4 checked on the publisher page. On 2026-12-18 the author's preliminary IEEE Embedded
      Systems Letters article (`lim2025uatimer`, ref. 23) was added with the Crossref DOI
      `10.1109/LES.2025.3643620` (vol. 18, no. 6, pp. 646–649, Dec. 2026; early access Dec. 12,
      2025), replacing the placeholder DOI `10.1109/LES.2025.1234567` in `main.tex` and the cover
      letter; the list was re-sorted into first-citation order.
- [x] Reference list has 29 entries, ordered by first citation, every entry cited in the text.
- [x] `references.bib` regenerated to match `main.tex` in the same order with the new entry.
- [x] Statistical statements are generated from the archived CSV by `tools/sim_campaign.py`; no
      reported value was edited by hand.
- [x] Code/docs consistency: equation numbers in `README.md`, `include/uatimer.h`,
      `src/test_uatimer.c` match the compiled manuscript; state sizes (264 B UATimer, 56 B LR) match
      the compiled structs.
- [x] Unit tests pass (`./build/uatimer_test` -> `ALL TESTS PASSED`, 20/20); `tools/hw_bench` tests
      16/16; Linux OS testbed verified (`verify_os_testbed.py`); jitter sweep verified
      (`verify_amort_jitter.py`); PDF layout gate clean (`check_pdf_layout.py`).
- [x] Table numbering: Table I parameters, Table II results, Table III clairvoyant bounds, Table IV
      ablation; Fig. 1 architecture, Fig. 2 energy–delay trade-off.
- [x] Closed by the 2026-12-17/18 passes: `\authorcheck` placeholders (0), ablation (A0–A3,
      A3 − duty, A3 − amort.) and statistics design in §V-D/§V-E, measurement definitions as a
      two-state model (§IV-C/§V-A), policy overhead (§IV-A), clairvoyant bounds (Table III),
      sensitivity and jitter-robustness sweeps (§VI-C), model-level delay distributions (§VI-A),
      Linux OS timer testbed (§VI-D).

## Must be confirmed by the author before submission

- [ ] **Prior publication / extension disclosure.** The preliminary 4-page IEEE ESL letter is now
      cited as ref. 23 with verified Crossref metadata, and `COVER_LETTER_TEMPLATE.md` discloses the
      extension. The author should confirm that the extension list matches what the letter actually
      contained before submitting the cover letter, and that the letter is not under consideration
      elsewhere.
- [ ] **ORCID** for every author in the IEEE Author Portal.
- [ ] **Author list/affiliation** and the Sungkyunkwan University e-mail address.
- [ ] **Human-subject data**: if any participant-generated traces or user-study results are restored,
      add the IRB/ethics statement and the consent statement.
- [ ] **Portal classification** (e.g. "Constrained Devices"), funding, conflicts, and reviewer
      suggestions without conflicts of interest.
- [ ] **Originality** statement that the manuscript is not under consideration elsewhere.
- [ ] **AI-use disclosure wording.** The Acknowledgment names OpenAI ChatGPT and Anthropic Claude.
      Confirm the final wording in the portal.
- [ ] **Final checks**: IEEE LaTeX Analyzer, IEEE Reference Preparation Assistant, IEEE PDF Checker.
- [ ] **Publication model**: Traditional publication if no OA APC is intended.
- [ ] **Graphical abstract**: optional; if submitted it is peer reviewed.

## Desk-reject risks that are not solved by formatting

The submission is compliant in format, references, and disclosure. Editor screening can still reject
for scientific reasons: one principal IoT platform class with quantitative results that are modeled
rather than measured on hardware (the Linux OS testbed measures OS timer behaviour only), a
lightweight linear-regression baseline, no radio-protocol experiments, no hardware power measurement
and no measured `cpuidle`/Doze baseline. Ablation, overhead, clairvoyant bounds, sensitivity and
jitter sweeps are now in the manuscript. `REVIEWER_ACCEPT_TODO.md` §10.2 and §13 map each remaining
gap to a P0/P1/P2 action.
