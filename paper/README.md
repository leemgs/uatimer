# UATimer - IEEE Internet of Things Journal submission package (v5)

Primary manuscript: `main.tex` / `main.pdf`

Title: **UATimer: Lightweight Context-Aware Power Management for Heterogeneous IoT Systems**

v5 (2026-12-17) is a check-and-repair pass on the v4 package (`REVIEW_IOTJ.md` mock review and
`REVISION_NOTES.md`): the reference list grew from 19 to 28 entries and every entry was verified
against Crossref or the publisher page (`REFERENCE_VERIFICATION.md`), the manuscript was brought back
to 8 pages after the larger reference list pushed it to 9, and placeholders that an earlier automated
pass had filled from repository artifacts were restored to `\authorcheck` markers for the author.

Before submission, read `SUBMISSION_CHECKLIST.md` and `COMPLIANCE_REPORT.md`. The two items that still
gate submission are (i) the 14 `\authorcheck` markers (hardware/measurement facts that only the author
knows; use `PLATFORM_SPECS.md` + `../tools/fill_specs.py`), and (ii) whether the original 4-page source
paper has been published, accepted, or is under review elsewhere.

Build:

```sh
cd paper
pdflatex -interaction=nonstopmode main.tex   # run twice; the list uses a manual thebibliography
```

The manuscript compiles to 8 pages with no undefined references. IEEE IoT-J bills mandatory page
charges beyond the first 8 published pages, so re-check pagination after the placeholders are filled
and at final-production stage.
