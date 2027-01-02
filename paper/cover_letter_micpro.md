# Cover letter — Microprocessors and Microsystems (Elsevier, MICPRO), r4 (2027-01-02)

Dear Professor Eugenio Villar, Editor-in-Chief,

Please consider our manuscript **“UATimer: competitive regime boundaries, memory-bounded regret and a 264-byte deterministic idle-timeout core for embedded hardware/software co-design”** (Geunsik Lim, Sungkyunkwan University, `leemgs@g.skku.edu`) for publication in *Microprocessors and Microsystems* (ISSN 0141-9331) as an original research article on the **subscription route (no APC, ₩0)**.

## Fit with MICPRO's scope: a hardware artifact as well as a policy

This revision answers that scope question with hardware design work, not only with firmware analysis. The idle-timeout policy is now also a **fixed-point RTL core** (`rtl/uatimer_core.v`: Q20.12 data path, Q0.16 coefficients, one shared sequential 32×17-bit multiplier, no data-dependent loops) that sits beside the hardware timer and PMU. Its event path completes in a **fixed 79 cycles** (mode change ≤22), it is **bit-identical to its C twin over 10,897 test commands** (Icarus Verilog 12.0), it matches the double-precision C core exactly on **99.9929% of 70,671 trace events** (the five remaining differ by 1 ms, all in the inhibited AR/VR latency mode, with 0.000000% energy difference), and yosys 0.52 logic synthesis maps it to **920 LUT4, 504 flip-flops and 417 carry cells on iCE40** (17.4% of an iCE40 UP5K) and **766 LUTs, 505 flip-flops and 102 CARRY4 on Xilinx xc7**. These are open-source logic-synthesis cell counts; no vendor tool, place-and-route, timing, Fmax or silicon power is claimed. The firmware side is retained: 264 B state (80 B mutable), 269 Cortex-M4 Thumb instructions on the event path at `-Os`, 1,256 B flash, zero loops across 12 builds, and a host-tested tickless-idle plus radio-tail wrapper.

## What is new in this revision (r4)

1. **Corrected theory (machine-checked).** The regime-boundary condition now reads in its true direction: raising the floor from `f` to `T` lowers expected energy iff `∫_f^T S(x) dx < b (F(T)−F(f))` (as `T→∞`, mean residual life below `b`). Corollary 1 is restated with the **inverse-hazard rate** `r(T)=S(T)/f_T(T)`: interior optimum `r(T*)=b`, sufficient condition `r(T)≥b` for all `T≥f`. Two counterexamples (Pareto α=2 at f=b; a two-point law with MRL 0.909b) refute the earlier MRL statement. `tools/theory_verify.py` now runs 12 checks (all pass), including the direction check and a 400,000-sample Monte-Carlo regret check.
2. **Tighter Theorem 2.** A complete proof (clipping outputs at 2b, boundary case, S+1 spaced environments) raises the memory–regret constant 16-fold to `E_tr/(128·4^m)` mJ per interval, with its scope stated honestly (non-vacuous for m≤13 bits at E_tr=8 mJ; a resolution statement, not a practical energy promise).
3. **Measured-current waveform replay.** Every policy's threshold decisions from the shipped C core are replayed over the archived 10 ms ESP32 PPK2 current trace (Zenodo 10.5281/zenodo.25514918, 8,640,001 samples, 283 idle gaps). Active windows (76.39 J) and sleep sub-intervals are integrated from measured current; only the counterfactual awake wait uses the measured awake-window mean power (51.404 mW). UATimer uses 2,129.7 mJ, **+0.29% above the waveform oracle**; the waveform-vs-two-state difference is at most +1.33%.
4. **Numerical corrections.** LoRaWAN “below fixed-Tbe/sliding” corrected to 4.93% (10,680.65→10,153.96 mJ); LoRaWAN interval statistics re-derived to median 30.12 s, p90 58.50 s, max 1,597.06 s (10.5% >45 s); the Tbe−b gap separated (configured floors 14.42/0.07 ms vs Eq. (1) term 13.70/0.00124 ms); 2.453 vs 2.46 mJ, 87.8% vs 0.8830, 284 wake cycles/283 intervals, `P > T_be + b`, and the Abstract's verification wording all corrected.
5. **Layout and length.** All 18 tables now sit next to the text that cites them (previously after the references), Fig. 1 is redrawn without label overlap, the abstract is 199 words and ends on page 1, highlights are 5 bullets ≤85 characters, and the manuscript is **37 pages** (r3: 56 pages), with 36 references.

## Honest boundaries (unchanged)

No device power of our own was measured. All simulator energies are labelled modeled; the ESP32 trace supplies measured timings and scalars, and the waveform replay integrates measured current with the awake wait as the one counterfactual; LoRaWAN nodes' power was not measured; the RTOS port and radio-tail wrapper are compiled and host-tested, not run on a Zephyr/FreeRTOS board; no place-and-route, timing or silicon power is claimed for the RTL. The measurement protocol that would replace the modeled scalars is specified in the manuscript.

## Prior publication and declarations

An earlier version was desk-rejected by the *Journal of Systems Architecture* (`JSA-D-27-00011`) and before that by the *IEEE Internet of Things Journal* (`IoT-81582-2026`); this work is a substantial extension of the preliminary letter (G. Lim, *IEEE Embedded Systems Letters* 18(6):646–649, 2026, doi:10.1109/LES.2025.3643620). No text, figure or table of the letter is reused; Table 1 lists the additions item by item; neither the letter nor this manuscript is under consideration elsewhere. The author declares no competing interests and no specific funding. Code, RTL, testbench, traces, scripts, verifiers and all result CSV/JSON files are at https://github.com/leemgs/uatimer (Apache-2.0); the two public datasets are cited with their Zenodo DOIs (10.5281/zenodo.25514918, 10.5281/zenodo.25089841, CC BY 4.0). Generative-AI use (drafting/editing and code scaffolding) is disclosed in the manuscript; all numbers are regenerated by the released scripts.

Thank you for your consideration.

Sincerely,
Geunsik Lim
Department of Electrical and Computer Engineering, Sungkyunkwan University, 2066 Seobu-ro, Jangan-gu, Suwon 16419, Republic of Korea
leemgs@g.skku.edu — ORCID 0000-0003-1845-7132
