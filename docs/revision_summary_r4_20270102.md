# UATimer r4 revision summary — MICPRO (2027-01-02)

This revision answers the r3 mock review (`review_micpro_r3_20270102.md`, Overall
2.0 Reject) item by item. All work is $0 and deterministic; no external state
other than this repository (and a local copy of the published Zenodo datasets)
was modified.

## 1. Blockers fixed

- **Eq. (10) / Corollary 1 direction and terminology (M1).**
  - The regime-boundary condition is now printed in its correct direction:
    raising the floor from `f` to `T` lowers expected energy iff
    `∫_f^T S(x) dx < b (F(T) − F(f))`; as `T → ∞` this is `MRL(f) < b`.
  - Corollary 1 is restated with the **inverse hazard rate** `r(T)=S(T)/f_T(T)`:
    interior optimum `r(T*)=b` (`1/h(T*)=b`); sufficient condition
    `r(T) ≥ b ∀ T ≥ f`. The old mean-residual-life optimality claim is refuted
    by two machine-checked counterexamples (Pareto α=2, f=b: MRL(b)=b yet
    C(2b)−C(b)=−qb/4; two-point law with MRL(f)=0.909b < b yet C falls from
    3.909 to 3.068 at f+1.5b and 3.019 at the atom).
  - `tools/theory_verify.py` extended (12 checks, all pass) and
    `results/theory_verification.json` regenerated.
- **§7.5 numeric errors (M5).**
  - "18.2% below the fixed-Tbe/sliding rows" → **4.93%**
    (10,680.65 → 10,153.96 mJ).
  - LoRaWAN distribution statistics corrected to the re-derived source values:
    median **30.12 s**, p90 **58.50 s**, max **1,597.06 s**, 10.5% > 45 s.
  - Tbe−b gap separated: configured-floor gap 14.42/0.07 ms vs Eq. (1) gap
    `P_s τ_tr/q` = 13.70/0.00124 ms.
  - 2.46 vs 2.453 mJ wording unified (identity check 2.453, campaign 2.46).
  - 87.8% (mean over 20 traces) vs 0.8830 (single OS-testbed trace) explained.
  - 284 wake cycles / 283 intervals unified; `P > T_be + b` (not `2T_be`);
    "bracket … 29 mW" → "exceed"; Abstract "verify both" split into SymPy
    (algebra) vs sanitizer fuzzing (implementation); "violates the lower bound"
    → "satisfies the bound".
- **Layout and length (m1, m8).**
  - All 18 tables are placed in the body with `[!htbp]` (previously all 16 were
    deferred after the references).
  - Fig. 1 redrawn (fixed-width boxes, wake-event arrow routed outside the
    boxes, label no longer overlaps).
  - Abstract trimmed to 199 words and completes on page 1; highlights and
    keywords updated.
  - **56 → 37 pages** (target 30–38), references at 8 pt with 36 entries.
  - Other minors: Table 2 prints exact `P_i` (37.0757, 125.0521, 9.6668,
    51.404) and notes the configured vs Eq. (1) floor; `public_esp32_scalars.json`
    now separates `b_accounting_ms` (0.0335) from `b_eq1_premax_ms` (0.019);
    Table 11 caption states "Unprof." belongs to the UATimer row; reference
    access dates unified.

## 2. New $0 research added

- **Tightened Theorem 2.** New proof (Lemma on expected regret, clipping at
  2b, Taylor/Taylor-at-b boundary case) gives
  `E[regret] ≥ q b/(128·S²) = E_tr/(128·4^m) mJ` per interval — 16× tighter
  than 1/2048. Honest scope: valid when `[b,2b] ⊆ [T_be,T_max]`; the bound
  exceeds 1 pJ only for `m ≤ 13` bits at `E_tr = 8 mJ`, so it is stated as an
  asymptotic/resolution statement, not a practical energy promise.
  `tools/theory_verify.py` adds curvature, spacing, clipped-output and
  Monte-Carlo regret checks.
- **Fixed-point RTL core (`rtl/uatimer_core.v`, `rtl/tb_uatimer_core.v`,
  `rtl/uatimer_fixed_ref.c`, `tools/rtl_verify.py`).**
  - Q20.12 data path, one shared sequential 32×17 multiplier, FSM with
    **79 cycles per event** (22 per mode change), no data-dependent loops.
  - Bit-exact against its C twin over **10,897 commands** (Icarus Verilog 12.0,
    zero mismatches).
  - Against the double-precision C core over 111 traces / **70,671 events**:
    99.9929% exact thresholds, max |ΔT| = 1 ms (5 events, all in the inhibited
    AR/VR latency mode), energy difference 0.000000%.
  - yosys 0.52 logic synthesis: **iCE40 920 LUT4 + 504 FF + 417 carry**
    (17.4% of iCE40 UP5K); **Xilinx xc7 766 LUT + 505 FF + 102 CARRY4**.
    No place-and-route, timing, Fmax or power is claimed.
- **Measured-current waveform replay (`tools/waveform_replay.py`,
  `tools/waveform_decisions.c`).**
  - Every policy's threshold decisions (same C core) replayed over the archived
    Zenodo 25514918 10 ms ESP32 PPK2 samples (8,640,001 samples, 283 gaps).
  - Active windows (76.39 J) and sleep sub-intervals are integrated from the
    measured current; only the counterfactual awake wait uses the measured
    awake-window mean power (51.404 mW).
  - UATimer 2,129.7 mJ, **+0.29% vs waveform oracle** (2,123.6 mJ); waveform
    vs two-state model on the same gaps differs by at most +1.33%.
- **Artifact completeness.** `results/sim_ablation.csv`, `sim_tail_delay.csv`,
  `linux_os_testbed.csv`, `sim_public_runs.csv`, `sim_memory_runs.csv` and all
  other cited CSVs are shipped in the r4 package (`downloads/uatimer-micpro-20270102-r4`).

## 3. Verification

- C core unit tests: ALL TESTS PASSED; python tests 5/5; hw_bench tests 16/16
  (one expectation updated for the exact Table 2 P_i).
- Artifact verifiers: profiles, tail delay, robustness, adversarial, core
  analysis, amortised jitter, OS testbed — all pass.
- `tools/theory_verify.py`: 12/12; `tools/rtl_verify.py`: bit-exact;
  `tools/waveform_replay.py`: ok.
- PDF gates: 37 pages, abstract 199 words, 5 highlights ≤ 85 chars, 0
  overfull, 0 undefined, `Samsung` 0, `gmail` 0, `Sungkyunkwan University`
  and `leemgs@g.skku.edu` present.
