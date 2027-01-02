# Submission metadata — Microprocessors and Microsystems (Elsevier, MICPRO), r5.1

**Journal:** Microprocessors and Microsystems: Embedded Hardware Design (Elsevier), ISSN 0141-9331, SCIE Q2 (IF 2.5). Editor-in-Chief: Eugenio Villar.
**Publication route:** Subscription / traditional (no APC, ₩0) — confirm the option in the portal before submitting.
**Article type:** Original research article.
**Review model:** single-anonymized (author block visible).

**Title:** UATimer: competitive regime boundaries, memory-bounded regret and a 264-byte deterministic idle-timeout core for embedded hardware/software co-design

**Author block:**
- Geunsik Lim (corresponding author), Department of Electrical and Computer Engineering, Sungkyunkwan University, Suwon 16419, Republic of Korea
- E-mail: leemgs@g.skku.edu — ORCID: 0000-0003-1845-7132
- `Samsung` and `gmail` appear 0 times in the PDF (checked).

**Keywords (3):** dynamic power management; idle-timeout policy; hardware/software co-design

**Highlights (5 bullets, each ≤85 characters; see `highlights_micpro.txt`; measured lengths 74/72/73/73/75):**
- Fixed-point RTL: 920 LUT4, 504 FF, 38.55-40.46 MHz timing, 79 cycles/event
- C core: 264 B state, 269 Cortex-M4 instructions, 1,256 B flash, no loops
- C core runs bit-identically on emulated Cortex-M4 (116 B stack watermark)
- Break-even timeout optimal (2-P_s/P_i); m-bit regret floor E_tr/(512*4^m)
- Measured ESP32 and LTE-M waveforms replayed; balanced label 198% over bound

**Format check (elsarticle, built 2027-01-02, r5.1):**
- `\documentclass[preprint,12pt]{elsarticle}`, `\journal{Microprocessors and Microsystems}`; pdflatex + bibtex + pdflatex ×2; 0 errors, 0 undefined refs/citations, 0 overfull hboxes.
- 40 pages; 21 tables placed in the body beside the citing text; 2 figures; 36 references.
- Abstract 210 words (limit 250), completes on page 1, no citations; keywords 3 (limit 1–7); highlights 5 bullets ≤85 chars. Theorem 2(a) is stated as E_tr/(512·4^m) mJ for T_be ≥ b with the exact curvature floor (5/16)·2^(−13/4) q/b = 0.03285 q/b.
- Declarations present: CRediT, competing interests, funding, data availability, generative-AI declaration.

**r5.1 portal notes:**
- PDF: `uatimer_micpro_manuscript_r5_1_20270102.pdf` (40 pages, SHA-256 in `SHA256SUMS.txt`).
- Cover letter: `uatimer_micpro_cover_letter_r5_1_20270102.md` (repository copy `paper/cover_letter_micpro.md`).
- Highlights: `uatimer_micpro_highlights_r5_1_20270102.txt`.
- Data availability: https://github.com/leemgs/uatimer (Apache-2.0) + Zenodo DOIs 10.5281/zenodo.25514918, 10.5281/zenodo.25089841, 10.5281/zenodo.24407093 (CC BY 4.0).
- Prior-publication disclosure: IEEE ESL letter (G. Lim, IEEE ESL 18(6):646–649, 2026, doi:10.1109/LES.2025.3643620) — delta is Table 1, Section 1.
- Prior desk decisions disclosed honestly: JSA-D-27-00011 and IoT-81582-2026.
- Suggested reviewers: independent experts outside Sungkyunkwan University with no recent co-authorship or conflict.
- No portal Transfer/Submit/Decline action was taken; no email was sent; no Dropbox change was made. The user confirms submission in their own session.
