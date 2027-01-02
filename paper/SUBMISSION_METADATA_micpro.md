# Submission metadata — Microprocessors and Microsystems (Elsevier, MICPRO) — r4

**Journal:** Microprocessors and Microsystems: Embedded Hardware Design (Elsevier), ISSN 0141-9331, SCIE Q2 (IF 2.5). Editor-in-Chief: Eugenio Villar.
**Publication route:** Subscription / traditional (no APC, ₩0) — confirm the option in the portal before submitting.
**Article type:** Original research article.
**Review model:** single-anonymized (author block visible).
**Revision:** r4, 2 January 2027 (corrected hazard-rate boundary corollary with counterexample, floor-alignment proposition and replay, mode-gated sliding-window hybrid, 24-build multi-target static analysis and stack budget, 35-reference live audit).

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

**Highlights (5 bullets, each ≤ 85 characters; see `highlights_micpro.txt`; lengths 72/63/64/69/67):**
- 264-byte loop-free C core: 1,256 B Cortex-M4 flash, 269-instr event path
- Fixed break-even timeout is optimal, worst-case ratio 2-P_s/P_i
- Hazard-rate floor rule and m-bit regret bound E_tr/(2048*4^m) mJ
- 112 B sliding-window hybrid: <=20.9% regret on all four memory suites
- Measured 24 h ESP32 trace, 43k LoRaWAN uplinks: 0.3-3.1% over bound

**Format check (elsarticle, built 2027-01-02):**
- `\documentclass[preprint,12pt]{elsarticle}`, `\journal{Microprocessors and Microsystems}`; pdflatex + bibtex + pdflatex ×2; 0 errors, 0 undefined refs/citations, 0 overfull hboxes.
- 60 pages; abstract 245 words (limit 250), no citations; keywords 5 (limit 1–7); highlights 5 bullets ≤85 chars; 35 numbered references in citation order (all 35 live-verified 2027-01-02: DOI/URL resolves, title matches, none retracted).
- Declarations present: CRediT, competing interests, funding, data availability, generative-AI declaration.
- Prior-version/decisions disclosure: IEEE ESL letter (G. Lim, IEEE ESL 18(6):646–649, 2026, doi:10.1109/LES.2025.3643620, cited as [22]) — delta is Table 1, Section 1; JSA-D-27-00011 decision of 2 Jan 2027 and IEEE IoT-J IoT-81582-2026 decision of 1 Jan 2027 are stated in the cover letter.

**New in r4 (key files):**
- Corrected Theorem 1(c) inequality direction and Corollary 1 hazard-rate condition; explicit two-point MRL counterexample (`tools/theory_verify.py`, 13/13 checks pass; `results/theory_verification.json`).
- Proposition 2 (floor–accounting alignment) and replay (`tools/floor_alignment.py`; `results/floor_alignment_summary.csv`): modeled UATimer energy changes +0.05% (web), 0.00% (AR/VR), +0.79% (sensing), +1.50% (LoRaWAN), −0.28% (ESP32) when the floor is aligned from T_be to ceil(b).
- Mode-gated sliding-window hybrid (112 B) (`src/memory_regret.c` policy `uatimer_sw`; `results/sim_memory_pareto.csv`): regret 20.89 / 18.64 / 3.10 / 0.29 % on burst20/drift20/lorawan50/esp32 (UATimer core: 22.34 / 346.94 / 3.10 / 0.29 %).
- Static verification over 24 builds (x86-64, Cortex-M4, Cortex-M3, Cortex-M0+) and static stack budget (`tools/core_analysis.py`, `tools/core_stack.py`; `results/core_flags.csv`, `results/core_stack_usage.csv`): event path ≤269 instr Cortex-M4/M3, 342–346 Cortex-M0+; core stack ≤92 B event / 16 B expiry Cortex-M4 at -Os.
- Reference live audit 35/35 verified (`tools/reference_live_audit.py`; `results/reference_live_audit_r4.json`; summary `docs/reference_audit_2027-01-02_r3.md`).
- Reproducibility manifest (`tools/build_manifest.py`; `results/reproducibility_manifest.json`).

**Portal fields to fill:**
- Abstract: the 245-word manuscript abstract (limit 250).
- Cover letter: `paper/cover_letter_micpro.md`.
- Highlights: `paper/highlights_micpro.txt`.
- Data availability: https://github.com/leemgs/uatimer (Apache-2.0) + Zenodo DOIs 10.5281/zenodo.25514918 and 10.5281/zenodo.25089841 (CC BY 4.0).
- Suggested reviewers: independent experts outside Sungkyunkwan University with no recent co-authorship or conflict.
- Do not click Transfer / Submit / Decline-all here; the user confirms the Elsevier transfer invitation and replaces the manuscript with this r4 PDF in their own session.
