# IoT-J desk-screening compliance report

Last checked: **2026-12-17** (previous check: 2026-09-24)

## Official IoT-J/IEEE rules checked

Sources: <https://ieee-iotj.org/guidelines-for-authors/>,
<https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/>,
IEEE Editorial Style Manual for Authors (Acknowledgment and AI-content rules),
and <https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/>.

1. **Scope.** IoT architecture/enabling technologies/services/applications and IoT trials and
   experiments are in scope. The title, abstract, keywords, and framing foreground heterogeneous
   IoT endpoints and constrained-device power management. **Pass.**
2. **Original/substantial work.** Original work not under consideration elsewhere. Expanded
   archival versions of conference papers may be considered, but the prior work must be cited and
   the extension explained. **Author confirmation still required** (see below).
3. **Format.** IEEE double-column journal style (`IEEEtran`, journal mode). **Pass** (verified by
   compiling with pdfLaTeX on 2026-12-17).
4. **Abstract.** 150-250 words, one paragraph, no citations, no displayed equations.
   **245 words; pass.**
5. **Page charges.** USD 175 per published page beyond the first eight. **Current compile:
   8 pages, 0 pages over the free allowance.** Final typesetting can still change pagination.
   Filling the remaining author placeholders (Section "Remaining author actions") may add a line
   or two, so re-check the page count after that edit; the checklist file lists where to cut.
6. **ORCID.** Required for every author in the IEEE Author Portal. **Author action required.**
7. **Plagiarism/originality screening.** All submissions are screened. The manuscript carries no
   meta-drafting text, and every reference was re-verified on 2026-12-17
   (`REFERENCE_VERIFICATION.md`).
8. **Human-subject research.** Requires an IRB/ethics statement plus consent statement when human
   subjects are reported. This version reports **no human-subject data** (the earlier 10-person
   QoE/MOS subsection was removed), and the methodology section says so explicitly.
9. **AI-generated content.** IEEE requires disclosure in the Acknowledgment, naming the system, the
   affected sections, and the level of use. The Acknowledgment names OpenAI ChatGPT and Anthropic
   Claude, the sections involved, and states that no experimental data or result was generated,
   altered, or fabricated by AI. **Pass.**
10. **Graphical abstract.** Optional; if submitted it is peer reviewed. Not included.

## What changed in the 2026-12-17 pass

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
  three idle intervals: 56 B of state; the draft said "< 64 B" and Table IV said "4 coeff."), and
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

1. Fill the 14 `\authorcheck{}` placeholders (`paper/PLATFORM_SPECS.md` -> `tools/fill_specs.py`):
   context rule table, parameter values actually used, RTOS/sleep mode/wake sources of the MCU,
   what was run on the RISC-V board, LR training data, phone/tablet SoC and OS versions, MCU model
   and radio, meter model and sampling rate, measurement window length, device per workload,
   managed low-power state, baseline definition, and the event-trace archive location.
2. Confirm prior-publication status of the 4-page source paper and disclose the extension.
3. ORCID, author list/affiliation, funding, conflicts, reviewer suggestions, and the portal
   classification ("Constrained Devices").
4. Decide whether to add the follow-up measurements (ablation, break-even-tuned and cpuidle
   baselines, additional MCUs with BLE/LoRa/NB-IoT, tail latency, overhead). These are the
   remaining *scientific* desk-reject risks; formatting is now compliant.
