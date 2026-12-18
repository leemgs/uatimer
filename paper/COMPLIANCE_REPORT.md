# IoT-J desk-screening compliance report

> **Superseded in part (2026-12-17 second pass).** The findings below were written against the version
> of the manuscript that reported per-run hardware measurements. That dataset turned out not to be
> measurement data, has been moved to `data/deprecated/`, and the manuscript now reports a modeled
> trace-driven evaluation with zero `\authorcheck` markers. Items below about measured numbers, raw
> data, and ablations on hardware are therefore historical; see `DATA_PROVENANCE_REVIEW.md` §2 and
> `REVIEWER_ACCEPT_TODO.md` §9 for the current state. Items about format, references, and structure
> still apply.

Last checked: **2026-12-18** (eighth pass; previous checks: 2026-12-17, 2026-12-18 fifth–seventh passes)

## Official IoT-J/IEEE rules checked

Sources: <https://ieee-iotj.org/guidelines-for-authors/>,
<https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/>,
IEEE Editorial Style Manual for Authors (Acknowledgment and AI-content rules),
and <https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/>.

1. **Scope.** IoT architecture/enabling technologies/services/applications and IoT trials and
   experiments are in scope. The title, abstract, keywords, and framing foreground a constrained-device
   power-management policy with one mobile and one microcontroller platform, and the title no longer
   claims "heterogeneous IoT systems" breadth that the evaluation does not support. **Pass.**
2. **Original/substantial work.** Original work not under consideration elsewhere. Expanded
   archival versions of conference papers may be considered, but the prior work must be cited and
   the extension explained. **Author confirmation still required** (see below).
3. **Format.** IEEE double-column journal style (`IEEEtran`, journal mode). **Pass** (verified by
   compiling with pdfLaTeX on 2026-12-17).
4. **Abstract.** 150-250 words, one paragraph, no citations, no displayed equations.
   **236 words; pass** (best-paper pass, 2026-12-18: abstract re-framed around the single break-even bound and the 264-byte core; still one paragraph, no citations, no displayed equations).
5. **Page charges.** USD 175 per published page beyond the first eight. **Current compile (2026-12-18):
   8 pages, 0 pages over the free allowance, 0 overfull boxes, 0 undefined references; page 8 ends at
   y = 747.8 pt of 792, i.e. both columns reach the last baseline.** Any addition needs a cut; the
   checklist lists where to cut. `tools/check_pdf_layout.py` now checks the page limit, the print area
   and the column gutter in one run (`make layout`): 0 violations.
6. **ORCID.** Required for every author in the IEEE Author Portal. **Author action required.**
7. **Plagiarism/originality screening.** All submissions are screened. The manuscript carries no
   meta-drafting text, and every reference was re-verified on 2026-12-17 (the 29th entry, the author's
   preliminary IEEE ESL letter, was verified through Crossref on 2026-12-18 and the list re-sorted
   into first-citation order; `REFERENCE_VERIFICATION.md`).
8. **Human-subject research.** Requires an IRB/ethics statement plus consent statement when human
   subjects are reported. This version reports **no human-subject data** (the earlier 10-person
   QoE/MOS subsection was removed), and the methodology section says so explicitly.
9. **AI-generated content.** IEEE requires disclosure in the Acknowledgment, naming the system, the
   affected sections, and the level of use. The Acknowledgment (rewritten 2026-12-18) names OpenAI
   ChatGPT and Anthropic Claude, says what they were used for (manuscript text, evaluation tooling),
   how extensively (extensive for wording and code scaffolding, not at all for the choice of claims,
   parameters or experiments), that the author verified every generated passage against the released
   pipeline, and that no reported number came from a model. **Pass.**
10. **Graphical abstract.** Optional; if submitted it is peer reviewed. Not included.

## What changed in the 2026-12-18 Best-Paper pass

- **Title → `UATimer: A Break-Even-Bounded Adaptive Idle-Timeout Policy With a 264-Byte C Core for
  Mobile and IoT Devices`**, placing the two claims the evaluation sustains (the break-even bound
  and the portable 264-byte core) in the title.
- **Abstract (236 words), §I, Fig. 1 + §III-A, §IV-A, §VI-A and §VIII** were rewritten around one
  thread: one break-even-bounded principle across the IoT spectrum → one allocation-free,
  deterministic C core (264 B state, 80 B mutable, 1,084 B Cortex-M4 Thumb at -Os, 5.58 ns/event,
  2.0–2.2 MB Linux RSS) → cross-validated evidence (780-run model campaign with two clairvoyant
  bounds, sweeps and jitter robustness; 54-run Linux timer testbed; provenance screen). The
  modeled status of the energy/latency numbers is stated throughout; no hardware power was invented.
- `paper/BEST_PAPER_ANALYSIS.md` records the recent IoT-J Best Paper / ComSoc Outstanding Paper
  benchmarks and their common traits; `REVIEWER_ACCEPT_TODO.md` §14 maps the remaining Best-Paper
  gap (hardware power replay H1, OS baseline H3, recorded traces H4, platform diversity H6,
  hardware tail latency H7).
- Final build: **8 pages, 0 overfull, 0 undefined, layout clean, abstract 236 words** (pdfLaTeX ×2).

## What changed in the 2026-12-18 eighth pass (final IoT-J Accept audit)

- **Reference defect fixed.** The preliminary IEEE ESL letter added in the morning pass carried the
  placeholder DOI `10.1109/LES.2025.1234567`. Crossref resolves it at `10.1109/LES.2025.3643620`
  (IEEE Embedded Systems Letters, vol. 18, no. 6, pp. 646–649, Dec. 2026; early access
  2025-12-12); `main.tex`, `references.bib`, the cover letter and `REFERENCE_VERIFICATION.md` were
  corrected, and all 29 entries were re-sorted into first-citation order.
- **Consistency fixes without changing any result:** tuned-static/break-even comparison directions
  (11.7 % below UATimer; UATimer 6.6 % below the break-even timeout), the §V-A sweep statement,
  the sensitivity range basis (0.5–19.0 % cheaper than UATimer; UATimer 0.5–23.4 % above it),
  Table IV caption, and the §VII-C scope sentence.
- **New verified model result:** a 0–30 % jitter-robustness sweep of the amortized floor
  (`tools/amort_jitter_sweep.py`, `tools/verify_amort_jitter.py`,
  `results/sim_jitter_robustness.csv`); the manuscript stays at **8 pages, 0 overfull, 0 undefined,
  247-word abstract** and the layout gate passes.
- **Stale CSV corrected:** `results/battery_projection.csv` regenerated (4.92 mJ, 8.20 µW,
  9.18 yr) and now tracked.

## What changed in the 2026-12-17 v7 pass (re-audit; title and verification)

- **Title** → `UATimer: A Bounded Adaptive Idle-Timeout Policy for Energy--Latency Trade-offs on Mobile
  and IoT Devices`. "Context-Aware" is dropped from the title because no ablation yet isolates the
  context modes (`REVIEWER_ACCEPT_TODO.md` M1/P0-4); the context mechanism stays described in the body
  and keywords. Restore it only after the ablation supports it.
- **Re-compiled** with pdfLaTeX (3 passes): 8 pages, 0 overfull boxes, no float-too-large warnings.
- **Width check.** Text, tables, TikZ figures, and plots were measured in the PDF (pdfplumber):
  every object lies within x = 49-563 pt on a 612 pt page, i.e. inside the IEEEtran margins.
- **References.** All 28 entries re-checked: 24 DOIs re-resolved against Crossref (title, year,
  volume, pages agree); 4 non-DOI entries unchanged from `REFERENCE_VERIFICATION.md`. No errors found.
- **Not changed (needs the author).** The data-provenance finding, all `\authorcheck` items, and the
  ablation are unresolved; no result, table value, or claim was altered or added. The manuscript is
  format-compliant but **not submittable** until those are closed.
- The venue is IEEE IoT-J; the ACL-style reviewer request was applied as a strict-reviewer stance, not
  ACL formatting.

## What changed in the 2026-12-17 v6 pass (title and reviewer-facing argument)

- **Title.** `UATimer: A Bounded Context-Aware Adaptive Timeout Policy for Energy--Latency Trade-offs
  in Mobile and IoT Devices`, replacing "Lightweight Context-Aware Power Management for Heterogeneous
  IoT Systems". Reasons: the mechanism is an idle-timeout policy rather than power management in
  general (no DVFS, no radio control), and "heterogeneous IoT systems" promised a breadth that one
  smartphone plus one Cortex-M4 node cannot support (scope risk 1 above). No measured value changed.
- **Differentiation from OS mechanisms** (Section II-B): the `cpuidle` `menu` governor's
  predicted-idle-plus-residency logic and Android's wake locks / Doze / App Standby are now named and
  contrasted, so the novelty claim is stated against the mechanism a reviewer will compare with.
- **Statistics interpretation** (Section V-C) and **conclusion validity** (Section VII-C): marginal
  intervals are distinguished from the paired tests, and the sample-size limit is stated where the
  no-advantage-over-LR claim is made.
- **Follow-up measurements** (Section VII-D) are ordered by what each would establish: ablation first,
  then stronger baselines, then constrained platforms with radios, then tail latency/overhead.
- **Page budget kept at 8** without touching a value: the qualitative-comparison table and the
  derived-reduction table became prose, the architecture node spacing and Fig. 2 height were reduced,
  `\balance` was removed. Table numbering is now I-IV.
- **New blocking item (data provenance).** `data/raw_runs.csv` has cell means that equal the round
  target values exactly; see `DATA_PROVENANCE_REVIEW.md`. A red `\authorcheck` marker in Section V-A
  states this until the author resolves it. Format compliance does not help if the data are not
  measurements, so this now ranks above every other action item.

## What changed in the 2026-12-17 v5 pass

- **Page budget restored.** The manuscript again compiles to **8 pages** after nine verified
  references were added: float spacing, figure sizes, and repetitive passages were tightened, and
  no measured value, table entry, or claim was altered. (A first build with the enlarged reference
  list ran to 9 pages, i.e. a USD 175 overlength charge.)
- **References: 19 -> 28, all verified.** Every DOI was resolved through Crossref; the four items
  without a DOI were checked against the publisher page. One wrong DOI was found and fixed
  (`simunic2001event`), 13 missing DOIs were added, and venue/pages were completed for five entries.
  Full record: `REFERENCE_VERIFICATION.md`. `references.bib` was regenerated to match and passes a
  `bibtex` run with no warnings. Thirty entries were verified; two tangential mobile-measurement
  studies were dropped afterwards so that the list and the 8-page budget both hold.
- **Hallucinated/derived content removed.** An earlier automated pass had "filled" placeholders from
  repository artifacts (context-rule mapping, baseline definition, managed low-power state, LR
  training set, device per workload, parameter values). Those were inferences from the archived code
  and CSV layout, not measured facts, and were restored to explicit `\authorcheck{}` items for the
  author. The archived `config/*.cfg` files describe themselves as illustrative placeholders, so
  Table III is now labelled as the *archived reference configuration*, not as the values used in the
  hardware experiments.
- **Two factual inconsistencies in the draft were corrected** instead of being left in the
  submission text: (i) the paper claimed measurements on a **tablet** while the archived per-run
  data contain only `phone` and `iot_node`, and Section V-B sent all four mobile workloads to the
  smartphone; both statements are now flagged for author confirmation; (ii) the code and the
  manuscript use *different* linear-regression inputs (the reference `lr_baseline.c` predicts from
  three idle intervals: 56 B of state; the draft said "< 64 B" and the qualitative-comparison table
  said "4 coeff."), and
  the state sizes now match the compiled struct (`ua_timer_t` = 200 B; `lr_predictor_t` = 56 B).
- **Code/docs consistency.** The equation numbering changed when a redundant display equation was
  removed; hard-coded equation references in `README.md`, `include/uatimer.h`, `src/test_uatimer.c`
  and the Kaggle notebook were updated. `tools/fill_specs.py` and `paper/PLATFORM_SPECS.md` were
  rewritten to cover all 14 remaining placeholders and to delete the `\authorcheck` macro once none
  remain.
- **AI disclosure remains the author's wording decision.** The Acknowledgment names OpenAI ChatGPT and
  Anthropic Claude. This pass also edited the text through the author's assistant, so the author should
  decide whether to name that system too; the checklist carries the reminder.
- **Build and test evidence (2026-12-17).** pdfLaTeX build: 8 pages, no undefined references, no
  overfull boxes (only 9 harmless underfull-hbox notices inside the reference list). The C sources
  compile with `zig cc` (no gcc in the build environment) and `./build/uatimer_test` reports
  `ALL TESTS PASSED (0 failures)`; the replay harness runs on the generated example traces.

## Remaining author actions (not resolvable from the repository)

0. **Data provenance (blocking).** Replace `data/raw_runs.csv` with the measured per-run logs, or
   state that the results table is illustrative; see `DATA_PROVENANCE_REVIEW.md`.
1. Fill the 15 `\authorcheck{}` placeholders (`paper/PLATFORM_SPECS.md` -> `tools/fill_specs.py`):
   data provenance, context rule table, parameter values actually used, RTOS/sleep mode/wake sources
   of the MCU, what was run on the RISC-V board, LR training data, phone/tablet SoC and OS versions,
   MCU model and radio, meter model and sampling rate, measurement window length, device per
   workload, managed low-power state, baseline definition, and the event-trace archive location.
2. Confirm prior-publication status of the 4-page source paper and disclose the extension.
3. ORCID, author list/affiliation, funding, conflicts, reviewer suggestions, and the portal
   classification ("Constrained Devices").
4. Decide whether to add the follow-up measurements (ablation, break-even-tuned and cpuidle
   baselines, additional MCUs with BLE/LoRa/NB-IoT, tail latency, overhead). These are the
   remaining *scientific* desk-reject risks; formatting is now compliant.

## What changed in the 2026-12-17 third pass (evidence, not format)

The manuscript stayed at **8 pages, 0 overfull boxes, 0 undefined references, 245-word abstract** (246 words after the fifth pass)
while the following were added; the page budget was held by compressing prose, folding the
operating-mode table into the text, omitting the browsing rows of the ablation table (all five
conditions coincide there; the values remain in `results/sim_ablation.csv`) and shrinking Fig. 1.

- **Clairvoyant bounds** (M6/P1-1): two new conditions in `src/simulate.c` computed on the same
  traces with the same accounting function --- the unconstrained oracle and the oracle held to
  UATimer's mean wake-up delay. New Table III and two marker types in Fig. 2. UATimer is within
  **16.0 %** of the delay-matched bound on browsing and **24.2 %** on sensing; on AR/VR the
  delay-matched bound is the baseline itself, which the inhibited mode matches.
- **Hyperparameter sweep** (P1-5): `--lambda` / `--alpha` overrides and a nine-setting sweep of
  the real policy core over all 20 traces of all three workloads (`results/sim_param_sweep.csv`).
- **Policy overhead** (M7/P1-2): `tools/overhead.c`, `tools/elf_size.py`,
  `tools/measure_overhead.sh`; 264 B of state, 5.58 ns per event on the host, 1,270 B (1,084 B with
  `-Os`) of Thumb code. Environment recorded in `results/overhead_env.txt`; interpretation and
  limits in `paper/OVERHEAD.md`.
- **Claim hygiene**: "UATimer is on the Pareto front" is now qualified to the causal policies
  compared, because the clairvoyant rows are deliberately below it; the conclusion's repeated
  numbers were cut; three withdrawn claims of earlier versions remain stated in Section VII-C.

Everything not closable without a device is listed separately in `REVIEWER_ACCEPT_TODO.md` §10.2
(Monsoon/MCU calibration, OS-level baselines, real traces, battery life, platform diversity,
tail latency).
