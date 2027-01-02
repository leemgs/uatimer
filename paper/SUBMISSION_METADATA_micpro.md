# Submission metadata — Microprocessors and Microsystems (Elsevier, MICPRO)

**Journal:** Microprocessors and Microsystems: Embedded Hardware Design (Elsevier), ISSN 0141-9331, SCIE Q2 (IF 2.5). Editor-in-Chief: Eugenio Villar.
**Publication route:** Subscription / traditional (no APC, ₩0) — confirm the option in the portal before submitting.
**Article type:** Original research article.
**Review model:** single-anonymized (author block visible).

**Title:** UATimer: competitive regime boundaries, memory-bounded regret and a 264-byte deterministic idle-timeout core for embedded hardware/software co-design

**Author block:**
- Geunsik Lim (corresponding author), Department of Electrical and Computer Engineering, Sungkyunkwan University, Suwon 16419, Republic of Korea
- E-mail: leemgs@g.skku.edu — ORCID: 0000-0003-1845-7132
- `Samsung` and `gmail` appear 0 times in the PDF (checked).

**Keywords (5):**
- dynamic power management
- idle-timeout policy
- embedded operating systems
- hardware/software co-design
- deterministic verification

**Highlights (5 bullets, each ≤ 85 characters; see `highlights_micpro.txt`; lengths 72/71/72/70/72):**
- 264-byte loop-free C core: 1,256 B Cortex-M4 flash, 269-instr event path
- Fixed break-even timeout is the optimal deterministic policy, 2-P_s/P_i
- Exact regime boundary and m-bit regret bound E_tr/(2048*4^m) mJ/interval
- Tickless-idle and radio-tail wrapper; 14M ASan/UBSan transitions clean
- Real 24 h ESP32 power trace and 43k LoRaWAN uplinks: 0.3-3.1% over bound

**Format check (elsarticle, built 2027-01-02):**
- `\documentclass[preprint,12pt]{elsarticle}`, `\journal{Microprocessors and Microsystems}`; pdflatex + bibtex + pdflatex ×2; 0 errors, 0 undefined refs/citations, 0 overfull hboxes.
- Abstract 240 words (limit 250), no citations; keywords 5 (limit 1–7); highlights 5 bullets ≤85 chars; numbered references in citation order (33 entries, 2 new live-verified Zenodo DOIs).
- Declarations present: CRediT, competing interests, funding, data availability, generative-AI declaration.

**Portal fields to fill:**
- Abstract for the portal: the 200-word compressed version in `MICPRO_SUBMISSION_CHECKLIST_20270102.md` (the manuscript abstract is 240 words).
- Cover letter: `paper/cover_letter_micpro.md`.
- Highlights: `paper/highlights_micpro.txt`.
- Data availability: https://github.com/leemgs/uatimer (Apache-2.0) + Zenodo DOIs 10.5281/zenodo.25514918 and 10.5281/zenodo.25089841 (CC BY 4.0).
- Prior-publication disclosure: IEEE ESL letter (G. Lim, IEEE ESL 18(6):646–649, 2026, doi:10.1109/LES.2025.3643620) — delta is Table 1, Section 1.
- Mention of prior desk decisions (honest): JSA-D-27-00011 (scope fit, insufficient novelty) and IoT-81582-2026 (modeled/synthetic evidence) — both addressed in the cover letter.
- Suggested reviewers: independent experts outside Sungkyunkwan University with no recent co-authorship or conflict.
- Do not click Transfer / Submit / Decline-all here; the user confirms the Elsevier transfer invitation and replaces the manuscript with this r3 PDF in their own session.
