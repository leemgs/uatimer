# IEEE IoT-J desk-reject analysis → Elsevier JSA major revision

> **What this page gives you:** why the IEEE IoT-J submission `IoT-81582-2026` was desk-rejected, how each of the three decision-letter sentences was answered in the Elsevier *JSA* retarget (2027-01-02), which new **modeled** results were added, and what is still open.

## At a glance

| Item | Value | Source (this page) |
|---|---|---|
| Decision | ❌ Desk reject · 2027-01-02 00:14 KST | header |
| Retarget | Elsevier *Journal of Systems Architecture* · subscription route (₩0 APC, to be confirmed at submission) | header |
| Decision-letter sentences answered | **3 / 3** ✅ | §1 |
| New modeled experiments | **5** (misspecification · wake latency · tail energy · 140 adversarial traces · 12-build compiler/static analysis) | §2 |
| Still open | **3** — hardware power · radio/network capture · actual submission | §3 |
| Manuscript (this revision) | 34 pages · abstract 242 words (≤250) · 6 keywords · 5 highlights · 29 references | §4 |
| Tests | C 20/20 · Python 4/4 · hw_bench 16/16 · all verifiers pass | §1 row 2–3 |

> [!IMPORTANT]
> **Every energy/delay number here is a simulator output** over synthetic traces and modeled power profiles. The only measured values are host CPU/compiler footprint measurements and the Linux OS timer testbed (header, "Ethics rule").

> [!NOTE]
> This page is the **r1** JSA record. The later r2 pass ([`revision_summary_r2_20270102.md`](revision_summary_r2_20270102.md)) raised the manuscript to 38 pages, 240-word abstract and 31 references, and enlarged the campaign from 780 to 960 runs.

### From desk reject to JSA revision

```mermaid
flowchart LR
  S["IoT-J submission<br/>IoT-81582-2026"] --> D["Desk reject<br/>2027-01-02"]
  D --> F1["1 Scope: device-level,<br/>not IoT/network"]
  D --> F2["2 Synthetic workloads,<br/>no device power or radio"]
  D --> F3["3 No application-level<br/>contribution"]
  F1 --> C1["Reposition as embedded<br/>system software · new title · 6 keywords"]
  F2 --> C2["Label all numbers as modeled<br/>+ 4 robustness sweeps<br/>+ measurement protocol §7.4"]
  F3 --> C3["Integration contract Table 2<br/>OS/RTOS mapping Table 3<br/>loop-free proof Table 10"]
  C1 & C2 & C3 --> J["JSA manuscript r1<br/>34 pages · 29 refs"]
```

### Adversarial suite: where UATimer wins and where it loses (§2, 7 families × 20 seeds, modeled)

| Trace family | Modeled outcome | Verdict |
|---|---|---|
| Burst / pause + jitter | −77.4 % | ✅ |
| Period + violation | −99.90 %; oracle ≤ UATimer ≤ fixed $T_{be}$ on every seed | ✅ |
| Latency stream, short constant | 0 suspends | ✅ |
| Bimodal mixture | +5.0 % vs fixed $T_{be}$ | ❌ negative result |
| Phase shift | −4.9 % vs baseline, +66.6 % vs fixed $T_{be}$ | ❌ negative result |
| Very long idle | 78,111 mJ vs 19,636 mJ fixed $T_{be}$ (+297.8 %) | ❌ negative result |

The negative cases are reported in the paper and explained (mean-tracking label on constant/shifted streams; $T_{max}$ larger than the typical idle gap).

---


- **Original submission:** *UATimer: A Break-Even-Bounded Adaptive Idle-Timeout Policy With a 264-Byte C Core for Mobile and IoT Devices*, IEEE Internet of Things Journal, manuscript ID **IoT-81582-2026**
- **Decision:** **Desk Reject** (2027-01-02 00:14 KST), Associate Editor **Dr. Mohamed Abdalzaher**
- **Retarget:** Elsevier *Journal of Systems Architecture: Embedded Software Design* (**JSA**), ISSN 1383-7621, SCIE Q1, IF 5.3; **subscription (traditional) route = ₩0 APC / no page charge** (guideline context supplied by the user at briefing; to be confirmed in Editorial Manager at submission)
- **This revision:** 2027-01-02, repository `leemgs/uatimer`, branch `main`
- **Ethics rule applied throughout:** zero fabricated measurements, hardware logs, radio captures, citations or claims. Every energy/delay number is a **modeled** simulator output; the only measured values are the host CPU/compiler footprint measurements and the Linux OS timer testbed, both labelled as such.

## 1. The decision letter, sentence by sentence

| # | Feedback sentence (verbatim) | Root cause | Change made in this revision | Where | Verification |
|---|---|---|---|---|---|
| 1 | "The submission is primarily focused on device-level power management applicable to general mobile and embedded systems." | Scope mismatch: the IoT-J framing (title, abstract, intro, keywords) claimed an IoT/network-level contribution that the evaluation does not support, while the real contribution is a device-OS/firmware policy core. | **Accepted and repositioned for JSA.** New title drops "Mobile and IoT Devices": *"UATimer: A break-even-bounded adaptive idle-timeout policy with a deterministic 264-byte C core for embedded and mobile systems."* Abstract, §1, §2.4 and keywords now frame the work as **embedded system software / OS idle-timeout control**. Explicit statement that we claim no network-level or radio-protocol contribution (§2.4); the duty-cycled mode is described as the device-layer counterpart of a protocol duty cycle. Keywords reduced to 6 embedded-systems terms. | `paper/main.tex` (frontmatter, §1, §2.4, keywords); `paper/highlights_jsa.txt`; `paper/cover_letter_jsa.md` | PDF built 2027-01-02: 0 undefined refs, 0 overfull hboxes, abstract 242 words (≤250), 6 keywords, 0 occurrences of "Internet of Things" in title/abstract/keywords |
| 2 | "Furthermore, the energy-efficiency results rely on synthetic workloads and modeled power profiles, without measurements of actual device power consumption or evaluation of radio and network behavior." | The paper reported model outputs without loud enough labelling and without robustness to the modeled assumptions; no hardware power or radio evaluation existed (and none can be produced at $0 here). | **Honest scientific strengthening, no fabricated measurements.** (a) Every headline statement (abstract, §1, §5.1, §7.3) now says explicitly that all energy/delay numbers are simulator outputs over synthetic traces and modeled profiles, and that no device power was measured. (b) Added deterministic **$0 modeled sweeps** on the existing codebase/traces, each with a byte-for-byte verifier: break-even parameter misspecification (×0.25–×4, with the device keeping its true $T_{be}$), wake-latency $\tau_{tr}$ sensitivity (×0.25–×4) and modeled per-transition **tail energy** $e_{tail}$ sweep (0–4×$E_{tr}$), a **7-family × 20-seed adversarial trace suite** (140 traces), and a **compiler-flag + static control-flow verification** of the C core (12 builds across x86-64 and Cortex-M4, `-O0`–`-Oz`). (c) Added a concrete **Physical measurement and radio evaluation protocol** (§7.4): rigs (Monsoon HVPM / Nordic PPK2 / Otii Arc / oscilloscope), extraction of $P_i$, $P_s$, $E_{tr}$, $\tau_{tr}$ replacing Table 1, cellular RRC-tail and Wi-Fi PSM/DTIM radio tests, statistics and acceptance/safety gates — explicitly marked as not yet executed. | New §5.6, §6.3 (Tables 7–8), §6.4 (Table 9), §6.6 (Table 10), §7.4; `tools/robustness_sweep.py`, `tools/adversarial_sweep.py`, `tools/core_analysis.py`, `tools/verify_*.py`; `results/sim_breakeven_misspec.csv`, `results/sim_state_sensitivity.csv`, `results/sim_adversarial*.csv`, `results/core_*.csv`, `traces/adversarial/` | All verifiers pass: `verify_robustness.py`, `verify_adversarial.py`, `verify_core_analysis.py` (deterministic re-run == committed CSVs); `make simulate` re-run reproduces the 780-run campaign byte for byte; `verify_profiles.py`, `verify_tail_delay.py`, `verify_amort_jitter.py`, hw_bench unittests 16/16, `verify_os_testbed.py` OK |
| 3 | "The manuscript does not sufficiently establish an application-level contribution." | The contribution was described as a policy/algorithm; deployability was asserted rather than specified (no API contract, no timer/OS mapping, no bounded-execution evidence, no failure analysis). | **Sharpened system-software and deployability contribution.** (a) New §4.1 + **Table 2** give the complete **integration contract**: five policy functions and three platform callbacks, exact semantics, 264 B state (80 B mutable, 184 B configuration), no allocation, no clock/random source, deterministic decisions, $O(1)$ per event. (b) New §4.2 + **Table 3** map the callbacks to a Linux `timerfd`/`epoll` daemon (measured in the OS testbed) and to RTOS tickless-idle paths (Zephyr `k_timer`/`pm_state_force`, FreeRTOS `portSUPPRESS_TICKS_AND_SLEEP`), with a minimal C integration snippet. (c) New **Table 10** proves the **loop-free control flow** (zero CFG cycles in every function at every tested optimization level) and gives the static instruction bound of the event path (94 instr. x86-64 `-O2`; 215 instr. + ≤23 soft-float helper calls Cortex-M4 `-Os`) alongside code-size across 12 builds. (d) New §7.2 **failure-mode analysis** from the adversarial traces gives explicit configuration rules ($T_{max}$, duty label, tail-cost routing). | §4.1–§4.2, §4.4, §6.6, §7.2; Tables 2, 3, 10; `src/uatimer.c` (unchanged core), `include/uatimer.h` | C unit tests 20/20 pass; python tests 4/4; `core_analysis.py` + verifier pass; PDF build clean |

## 2. New modeled results introduced by this revision (all $0, deterministic)

| Experiment | File(s) | Headline (modeled) | Honest caveat |
|---|---|---|---|
| Break-even misspecification (configured $T_{be}$ and floors ×0.25–×4 vs true $T_{be}$) | `results/sim_breakeven_misspec.csv`, Table 8 | UATimer energy stays within 8.2 % on browsing (2,671.6–2,893.2 mJ), 5.6 % on sensing (4.88–5.15 mJ), 0 % on AR/VR; overestimating $T_{be}$ ≥2× removes unprofitable transitions (13.4→0) and halves browsing delay (24.5→13.7 ms); the fixed-$T_{be}$ reference's delay degrades 73.3→120 ms at ×0.25 | Modeled; true $T_{be}$ is still the modeled platform value |
| Wake-latency $\tau_{tr}$ sweep ×0.25–×4 (with $T_{be}$ recomputed) | `results/sim_state_sensitivity.csv`, Table 7 | Energy essentially invariant (browsing 2,674–2,684 mJ; sensing 4.92–5.15 mJ; AR/VR baseline 0 delay); delay scales with $\tau_{tr}$ (6.1–54.9 ms browsing; 0.5–8.0 ms sensing) | Modeled; $\tau_{tr}$ enters $T_{be}$ via Eq. (1) |
| Modeled per-transition tail energy $e_{tail}$ = 0–4×$E_{tr}$ (with $T_{be}$ recomputed) | `results/sim_state_sensitivity.csv`, Table 7 | Browsing 2,674→3,579 mJ (still −68.9 % vs baseline); sensing 4.92→10.07 mJ (still −99.8 %); at $e_{tail}=1\times E_{tr}$ fixed $T_{be}$ becomes 1.7 % cheaper than UATimer on browsing | A modeled term standing in for radio tail, **not** a radio measurement |
| 7-family adversarial traces × 20 seeds (140 traces) | `traces/adversarial/`, `results/sim_adversarial.csv`, `results/sim_adversarial_summary.csv`, Table 9 | Burst/pause+jitter −77.4 %; period+violation −99.90 % (revocation works: oracle ≤ UATimer ≤ fixed $T_{be}$ on every seed); latency stream & short constant: 0 suspends. **Negative results:** bimodal mixture +5.0 % vs fixed $T_{be}$; phase shift only −4.9 % vs baseline (+66.6 % vs fixed $T_{be}$); very long idle 78,111 mJ vs 19,636 mJ fixed $T_{be}$ (+297.8 %) | Modeled; negative cases are reported and explained (mean-tracking label on constant/shifted streams; $T_{max}$ > typical idle) |
| Compiler-flag sweep & static path analysis (2 targets × 6 opt levels) | `results/core_flags.csv`, `results/core_static_paths.csv`, `results/core_static_functions.csv`, Table 10 | Optimized flash 1,048–1,383 B (x86-64), 1,120–1,286 B (Cortex-M4); **0 cycles** in every function at every level; event-path bound 94/106 instr. (x86-64 −O2/−Os), 231/215 instr. + ≤23 helper calls (Cortex-M4) | Static instruction counts, **not** MCU cycle measurements; clang 22.1.8 (reference host used clang 18.1.3: 1,084 B −Os / 1,270 B −O2) |

## 3. What could NOT be fixed within this task (and how the paper handles it)

1. **No hardware power measurement.** The author does not have a $0 hardware power rig (Monsoon HVPM / PPK2 / oscilloscope) available in this environment, and inventing numbers is not acceptable. The paper therefore (a) labels all energy/delay numbers as modeled everywhere, (b) adds the sweep/robustness evidence above, and (c) specifies the complete measurement and radio-evaluation protocol in §7.4 with rigs, procedures, statistics and acceptance gates. This gap remains open until a real measurement is run.
2. **No radio/network capture.** The tail-energy sweep is a modeled sensitivity only; §7.4 defines the RRC-tail and Wi-Fi PSM/DTIM measurements that would make it empirical.
3. **No submission performed.** The manuscript was not submitted to Editorial Manager and no email was sent; the cover letter and highlights are prepared in `paper/` for the author to submit.

## 4. Journal guideline compliance (Elsevier JSA)

- **Class/template:** `\documentclass[preprint,12pt]{elsarticle}` (single-column preprint; single-anonymized review with visible author).
- **Affiliation rule (user instruction 2026-12-31):** only `Geunsik Lim`, `Sungkyunkwan University` (Department of Electrical and Computer Engineering, Suwon 16419, Republic of Korea), `leemgs@g.skku.edu`, ORCID `0000-0003-1845-7132`. Verified: 0 occurrences of `Samsung`, `samsung.com`, `gmail.com` in `paper/main.tex` and in the built PDF.
- **Abstract:** 242 words (≤250), one paragraph, no citations, no displayed equations.
- **Keywords:** 6 (`dynamic power management`, `idle-timeout policy`, `embedded operating systems`, `microcontroller software`, `adaptive timer`, `trace-driven simulation`).
- **Highlights:** 5 bullets, each ≤85 characters: `paper/highlights_jsa.txt` / `paper/highlights.md` (73, 75, 70, 73, 73 chars).
- **References:** numbered in order of citation via `elsarticle-num` + `references.bib` (BibTeX); 29 references, all 25 DOIs verified live against Crossref + doi.org + OpenAlex on 2027-01-02, 4 non-DOI official URLs HTTP 200 (`docs/reference_audit_2027-01-02.md`); first-citation order equals `\bibitem` order (29/29).
- **Declarations present:** CRediT authorship contribution statement; Declaration of competing interest; Funding; Data availability; Declaration of generative AI and AI-assisted technologies in the writing process.
- **Cover letter:** `paper/cover_letter_jsa.md`.
- **PDF build:** `pdflatex` → `bibtex` → `pdflatex` ×2; 34 pages in preprint layout; 0 undefined citations/references; 0 overfull hboxes (4 underfull from the default emergency stretch); the only BibTeX warning is the empty-pages field of `kim2012diapause` (a workshop paper without page numbers).

## 5. Reproduce every check

```sh
# core + python tests
./build/uatimer_test                 # 20/20 checks
python3 -m unittest discover -s tests -v
# modeled campaign (reproduces results/sim_runs.csv, summaries and tables)
python3 tools/sim_campaign.py --runs 20
# new JSA-revision sweeps + verifiers
python3 tools/robustness_sweep.py  && python3 tools/verify_robustness.py
python3 tools/adversarial_sweep.py && python3 tools/verify_adversarial.py
python3 tools/core_analysis.py     && python3 tools/verify_core_analysis.py
python3 tools/make_jsa_tables.py
# existing verifiers
python3 tools/verify_profiles.py; python3 tools/verify_tail_delay.py
python3 tools/verify_amort_jitter.py; python3 tools/hw_bench/verify_os_testbed.py
python3 -m unittest discover -s tools/hw_bench/tests
# PDF
cd paper && pdflatex main && bibtex main && pdflatex main && pdflatex main
```

In this workspace the C compiler was `python3 -m ziglang cc` (clang 22.1.8) because no system `cc`/`make` is installed; the Makefile targets `test`, `simulate`, `robustness`, `adversarial`, `core-analysis`, `jsa-extras` remain the documented interface for an environment with `make`.
