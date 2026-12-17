# IEEE Internet of Things Journal submission checklist (re-checked 2026-12-17)

This checklist separates manuscript items already addressed from items that require the author's
action in the IEEE Author Portal.

## Manuscript compliance already addressed

- [x] IEEE two-column journal class (`IEEEtran`, journal mode); compiles with pdfLaTeX.
- [x] Title foregrounds heterogeneous IoT systems.
- [x] Abstract: one paragraph, 245 words, no citations, no displayed equations (IoT-J: 150-250).
- [x] Keywords include IoT and constrained-device/power-management terminology.
- [x] PDF compiles to **8 pages** (page 8 is nearly full). IoT-J bills USD 175 per published page
      beyond the first eight, so re-check after the author fills the placeholders below; if it goes
      to 9 pages, cut in this order: Table IV (qualitative comparison, duplicated in the text),
      the figure height of Fig. 2, and the Section VII-C paragraph.
- [x] No human-subject data are reported; the removed MOS/QoE subsection is not restored.
- [x] AI-use Acknowledgment names OpenAI ChatGPT and Anthropic Claude, the affected sections, and
      states that no experimental result was generated or altered by AI.
- [x] **All 28 references verified** (`paper/REFERENCE_VERIFICATION.md`): 24 resolved by DOI through
      Crossref, 4 checked on the publisher page; one wrong DOI fixed, 13 DOIs added.
- [x] Reference list has 28 entries, ordered by first citation, every entry cited in the text.
- [x] `references.bib` regenerated to match `main.tex`; a `bibtex` run over all entries is clean.
- [x] Statistical claims match the archived raw data: `python tools/analyze.py data/raw_runs.csv`
      reproduces Tables V/VI exactly (means, 95% CIs, propagated reductions, Bonferroni-corrected
      Wilcoxon results). No measured value was changed by the editing pass.
- [x] Code/docs consistency: the equation numbers used in `README.md`, `include/uatimer.h`,
      `src/test_uatimer.c`, and the notebooks match the compiled manuscript; policy and LR state
      sizes in the text (200 B, 56 B) match the compiled structs.
- [x] Unit tests pass (`./build/uatimer_test` -> `ALL TESTS PASSED`); the replay harness runs on the
      generated example traces.

## Must be confirmed by the author before submission

- [ ] **Resolve every red `\authorcheck{...}` marker in `main.tex`** (14 items). Fill
      `paper/PLATFORM_SPECS.md` and run `python tools/fill_specs.py`, which replaces them and deletes
      the macro so a leftover marker fails the build. Items: context rule table, parameter values
      used, MCU RTOS/sleep mode/wake sources, what ran on the RISC-V board, LR training data,
      phone and tablet SoC/OS/kernel, MCU model and radio, meter model and sampling rate,
      measurement window, device per workload, managed low-power state, baseline definition,
      event-trace archive.
- [ ] **Device coverage.** The draft abstract and Section I say "smartphone, a tablet, and an IoT
      sensor node", while `data/raw_runs.csv` contains only `phone` and `iot_node` and Section V-B
      assigns all four mobile workloads to the smartphone. Confirm which devices actually produced
      the Table V numbers and align the abstract, Section I, Table V, and Section V-A.
- [ ] **Algorithm 1 must match the evaluated code.** The text formalizes context as fixed per-mode
      weights and the scale in Eqs. (5)-(6), with a break-even floor and an inhibit flag. If the code
      that produced Table V behaves differently, change the text to describe that code.
- [ ] **Prior publication / extension disclosure.** Confirm whether the 4-page source paper has been
      published, accepted, or is under review anywhere. Do not submit concurrently.
- [ ] **ORCID** for every author in the IEEE Author Portal.
- [ ] **Author list/affiliation** and the Sungkyunkwan University e-mail address.
- [ ] **Human-subject data**: if any participant-generated traces or user-study results are restored,
      add the IRB/ethics statement and the consent statement.
- [ ] **Portal classification** (e.g., "Constrained Devices"), funding, conflicts, and reviewer
      suggestions without conflicts of interest.
- [ ] **Originality** statement that the manuscript is not under consideration elsewhere.
- [ ] **AI-use disclosure wording.** The Acknowledgment names OpenAI ChatGPT and Anthropic Claude. The
      text was also edited by the author's Pickle assistant in the 2026-12-17 pass; if you count that
      as AI assistance, name the system and the sections there too (IEEE requires the system, the
      affected sections, and the level of use). Experimental data and results were not AI-generated.
- [ ] **Final checks**: IEEE LaTeX Analyzer, IEEE Reference Preparation Assistant, IEEE PDF Checker.
- [ ] **Publication model**: Traditional publication if no OA APC is intended.
- [ ] **Graphical abstract**: optional; if submitted it is peer reviewed.

## Desk-reject risks that are not solved by formatting

The submission is compliant in format, references, and disclosure. Editor screening can still reject
for scientific reasons: one principal IoT platform with quantitative results, a lightweight
linear-regression baseline (now labelled as such and not claimed as a state-of-the-art comparison),
no radio-protocol experiments, and no policy-overhead measurement. Those are addressed only by the
follow-up experiments listed in Section VII-D of the manuscript.
