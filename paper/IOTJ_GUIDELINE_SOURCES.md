# IEEE Internet of Things Journal submission sources checked

Checked: 2026-09-24, re-checked: **2026-12-17**, re-checked after the fifth pass: **2026-12-18**

1. IEEE Internet of Things Journal - Guidelines for Authors
   <https://ieee-iotj.org/guidelines-for-authors/>
   - Original/substantial work; no concurrent review elsewhere
   - IEEE double-column journal format
   - Abstract: 150-250 words, one paragraph, no citations or displayed equations
   - ORCID required for all authors
   - Author-selected journal keywords/classification
   - Graphical abstract optional; if submitted, it is peer reviewed
   - USD 175 mandatory charge for each published page beyond the first eight
   - Hybrid journal: Traditional publication has no OA APC; OA option has an APC (USD 2695 as
     listed on the author page on 2026-12-17)

2. IEEE Author Center - Submission and Peer Review Policies
   <https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/>
   - Prior/similar publications and submissions must be disclosed and cited
   - Significant extension from prior publication must be clearly stated
   - Human-subject work requires an IRB/ethics oversight statement or explanation, plus a consent
     statement or explanation
   - AI-generated content must be disclosed in the Acknowledgment, identifying the AI system, the
     affected sections, and the level of use

3. IEEE Editorial Style Manual for Authors (updated 29 July 2024)
   <http://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/IEEE-Editorial-Style-Manual-for-Authors.pdf>
   - Acknowledgment placement (after the final text, before the references), singular spelling, and
     third-person wording
   - Example wording for an AI-content disclosure in the Acknowledgment

4. IEEE Open - Author Guidelines for Artificial Intelligence (AI)-Generated Text
   <https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/>
   - AI systems used for editing and grammar enhancement are generally outside the intent of the
     policy; disclosure is nevertheless recommended. The manuscript discloses both systems it used.

5. IEEE Author Center - The IEEE Article Submission Process and Tools for IEEE Authors
   <https://journals.ieeeauthorcenter.ieee.org/submit-your-article-for-peer-review/the-ieee-article-submission-process/>
   <https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/authoring-tools-and-templates/tools-for-ieee-authors/>
   - LaTeX Analyzer, Reference Preparation Assistant, PDF Checker (run these before upload)

6. Cross-document check performed for this submission (2026-12-17, third pass; re-run after the
   fifth and eighth passes on 2026-12-18)
   - Compiled `paper/main.tex` with pdfLaTeX (TinyTeX, TeX Live 2026, two to three passes): **8 pages**,
     i.e. no page charge; **0 overfull boxes**, **0 undefined references or citations**; abstract
     **236 words**, one paragraph, no citations and no displayed equations.
   - Resolved every DOI in the reference list through Crossref (`REFERENCE_VERIFICATION.md`, 29
     entries; the preliminary IEEE ESL letter was verified at doi:10.1109/LES.2025.3643620).
   - Acknowledgment names both AI systems, the sections involved and the level of use (item 2/3),
     and states that no reported number was produced by a model.
   - Page budget held while adding evidence (clairvoyant bounds, hyperparameter sweep, measured
     overhead, fifth-pass IoT-J framing); see `COMPLIANCE_REPORT.md` and `REVISION_NOTES.md`.
   - Scope statement: abstract, §I, §II-D and §VII now frame the contribution as a system-layer
     idle-timeout policy for heterogeneous IoT/mobile endpoints with one 264 B state machine; the
     evaluation scope (three modeled workloads, no device measured) is stated in §V and §VII-C.
   - Not yet closed, and not a format matter: prior-publication disclosure (item 2) and ORCID
     (item 1) need the author; see `REVIEWER_ACCEPT_TODO.md` §10.2.
