# JSA r2 revision summary — `leemgs/uatimer` (2027-01-02)

> **What this page gives you:** what the JSA **r2** revision (2027-01-02) changed in response to the $0 review — prior-publication delta table, honest browsing attribution, fairer LR / spin-down baselines, a $P_s$ sweep, eight traceability fixes, 31 live-verified references — and the full build/test/verifier results.

## At a glance

| Item | r1 → r2 | Source (this page) |
|---|---|---|
| Pages (elsarticle preprint) | 34 → **38** | header · §4 |
| Abstract | 242 → **240** words (≤250) | header |
| References | 29 → **31** | header · Part B |
| Simulation campaign | 780 runs / 13 conditions → **960 runs / 16 conditions** | W3 |
| Holm contrast family | 48 → **72** contrasts (12 pairs) | W3 · W5 #6 |
| Review items addressed | [23]→[22] delta, W1–W5 (W5 = 8 fixes) | §1 |
| Build · tests · verifiers | **13 / 13 OK** `██████████` (산출: §2 table rows) | §2 |

> [!IMPORTANT]
> No device power, suspend current or radio-tail measurement was added or implied. All energy/delay values below are **modeled** simulator outputs (§4).

### Browsing energy by policy after the baseline fix (W3, Table 5, modeled)

![Horizontal bars: LR single-shot 10,013.5, LR + floor 4,020.2, LR re-arming 3,076.0, spin-down 2,834.3, UATimer 2,674.2 mJ](figures/r2_browsing.svg)

<sub>Modeled simulator output, table below.</sub>


<details><summary>Same chart as Mermaid</summary>

```mermaid
xychart-beta
  title "Browsing energy, mJ (lower is better)"
  x-axis [ "LR single-shot", "LR + floor", "LR re-arming", "Spin-down", "UATimer" ]
  y-axis "mJ" 0 --> 10500
  bar [10013.5, 4020.2, 3076.0, 2834.3, 2674.2]
```

</details>

| Policy (browsing) | Energy (mJ) | Delay (ms) | UATimer vs this policy |
|---|---:|---:|---:|
| LR single-shot (old baseline) | 10,013.5 | 92.2 | — |
| LR + $T_{be}$ floor | 4,020.2 | 21.8 | −33.5 % |
| LR re-arming | 3,076.0 | 106.3 | −13.1 % |
| Adaptive spin-down | 2,834.3 | 58.7 | −5.6 % |
| **UATimer** | **2,674.2** | **24.5** | — |

All three UATimer contrasts: $p_{\mathrm{Holm}}=1.4\times10^{-4}$ (W3).

> [!NOTE]
> W2 makes the attribution explicit: on browsing, EWMA-only A0 (2,671.7 mJ) and full UATimer (2,674.2 mJ) differ by 0.09 %, so the 76.7 % browsing reduction comes from the Hwang & Wu predictor [4]; UATimer's new components pay off on periodic sensing, latency-critical inhibit and misconfiguration.

### How the r2 pass is organised

```mermaid
flowchart LR
  B["Base commit dacc395<br/>JSA r1"] --> A["Part A · review weaknesses"]
  A --> A0["[23]→[22] delta Table 1"]
  A --> A2["W2 browsing attribution"]
  A --> A3["W3 fair baselines<br/>960 runs"]
  A --> A4["W4 P_s sweep + Eq. 8"]
  A --> A5["W5 eight traceability fixes"]
  A --> A1["W1 wording honesty §7.3"]
  B --> PB["Part B · 31 refs live-verified"]
  A0 & A2 & A3 & A4 & A5 & A1 & PB --> V["§2 build · tests · verifiers<br/>13/13 OK"]
  V --> R2["r2 manuscript<br/>38 pages"]
```

---


- **Base commit:** `dacc395f8ee1ed88295e8bdcbee9593e4ed3ddbe` (JSA retarget after IoT-J desk reject, `review_jsa_v1_20270102.md`)
- **This revision:** the commit that adds this file to `origin/main`
- **Deliverables (downloads/uatimer-jsa-20270102-r2/):** `uatimer_jsa_manuscript_r2_20270102.pdf`,
  `ref_audit_uatimer_20270102.md`, `revision_summary_r2_20270102.md` (= this file)
- **Manuscript state:** 38 pages (elsarticle preprint, single column, 12 pt), 0 overfull hboxes, 0 undefined
  references/citations; abstract 240 words (≤ 250); 6 keywords; 5 highlights ≤ 85 chars (73/75/70/63/73);
  31 references; SKKU-only author block (`Samsung` 0, `gmail` 0 in the PDF text).
- **PDF SHA-256:** `3cd1680f3d23fee868e81409045e328d531aa525a92e9d3c8b6c79f7362aa7e3` (504,941 bytes)

## 1. Part A — $0 review weaknesses (item by item)

### [23] → [22] prior-publication disclosure inside the manuscript (§1, Table 1 `tab:delta23`)

- **Before:** the manuscript only had the sentence "A preliminary letter [23] introduced the timer; this article
  contributes:" and three contribution bullets; the item-by-item extension list existed only in the cover letter.
- **After:** a new paragraph "Relation to the preliminary letter" and **Table 1** inside §1 list 11 additions beyond
  the preliminary letter with the section/table that carries each (bounded-threshold formulation; mode scale and
  duty-cycled limit; period-amortized floor; ablation incl. browsing; clairvoyant bounds; power-state sweeps incl.
  $P_s$; gate-level/compiler static verification etc. — as listed in the table), state that **no text, figure or
  table of the letter is reused**, and that the letter is not under consideration elsewhere.
- The preliminary letter now prints as [22] in the bibliography (first-citation order changed when the reference
  list grew from 29 to 31 and `lin2017survey` moved from §1 to §2.2); the manuscript uses `\cite{lim2025uatimer}`
  everywhere, never a hard-coded number. The cover letter was updated to match ("Table 1 in Section 1").

### W2 — novelty attribution on browsing (abstract, §6.1, §6.2, Table 7, conclusion)

- **Before:** Table 6 (ablation) omitted browsing with the note "A0–A3 lie within 0.1% of one another"; the
  abstract/conclusion read as if the 76.7% browsing reduction were the full policy's achievement.
- **After:** browsing rows are in the ablation table (now **Table 7**) and the text reports them:
  A0 (EWMA only) **2,671.7 ± 77.7 mJ** vs UATimer **2,674.2 ± 77.3 mJ** (difference +2.46 mJ, 0.09%,
  Wilcoxon $p=0.033$ unadjusted; A1−A0); A2−A1 = A3−A2 = 0. §6.2 states "the 76.7% browsing reduction is produced
  by the predictor of [4] (Hwang & Wu), which UATimer carries as its adaptive centre; the new components are
  exercised on the other workloads and in the safety rules." The abstract now says the same and relocates the
  added value to periodic sensing (4.9 vs 6.0 mJ at the floor; 1.6% above the delay-matched bound) and the
  latency-critical inhibit. The novelty claim is re-anchored on the periodic/duty path and the fail-safe
  revocation (unchanged numbers: A3 4.9 mJ vs A3−duty 3,986.9 mJ; A3−amort. 6.0 mJ; AR/VR inhibit 4,168.7 mJ = 122.7% of A2).

### W3 — LR baseline fairness: re-arming LR, LR + $T_{be}$ floor, adaptive spin-down

- **Before:** `run_lr()` suspended once for min(gap, pred) and never re-armed. Browsing: LR 10,013.5 mJ / 92.2 ms /
  24.5% asleep / 50 of 131 transitions unprofitable; sensing: 47.3 mJ.
- **After (code, `src/simulate.c`):**
  - `lr` — predictive shutdown with **re-arm**: suspend for `min(remaining, pred)` when `pred ≥ T_be`; on waking at
    the predicted deadline without an event the predictor is asked again (unchanged history ⇒ unchanged
    prediction) and the device re-enters sleep while it still clears `T_be`; every re-entry pays $E_{tr}$ and
    $\tau_{tr}$ under Eq. (7). An interval $d>\text{pred}$ therefore pays $\lceil d/\text{pred}\rceil$ transitions.
  - `lr_oneshot` — the earlier single-shot variant, kept only to show how much of its weakness was asymmetry.
  - `lr_floor` — the same predictor as an adaptive timeout clamped to $[T_{be}, T_{max}]$ (LSQ + break-even floor).
  - `spin` — adaptive spin-down [5,6]: timeout starting at $T_{be}$, ×0.9 after an interval the timeout cut short,
    ×1.1 after a suspended interval that repaid, clamped to $[T_{be},T_{max}]$.
  All deterministic, in C, same accounting as every policy.
- **Re-run:** campaign **960 runs = 3 workloads × 20 traces × 16 conditions** (was 780 = 13 conditions). The 16
  conditions: baseline, fixed, fixed_tbe, lr, lr_oneshot, lr_floor, spin, uatimer, no_amort, duty_off, oracle,
  oracle_dm, A0_ewma, A1_floor, A2_mode + tuned static (`fixed_oracle`, in-sample fit as before).
- **Outcome on browsing (Table 5):** LR single-shot 10,013.5 mJ / 92.2 ms → **LR re-arming 3,076.0 mJ / 106.3 ms**
  (220 susp., 51 unprof.); LR + floor 4,020.2 mJ / 21.8 ms; spin-down 2,834.3 mJ / 58.7 ms. UATimer remains
  best on energy at 2,674.2 mJ / 24.5 ms: **−13.1% vs LR re-arming, −33.5% vs LR+floor, −5.6% vs spin-down**
  (all $p_{\mathrm{Holm}}=1.4\times10^{-4}$).
- **Sensing:** LR re-arming 5.4 mJ / 2.0 ms (91 transitions); LR+floor 5,811.1 mJ (prediction often exceeds the
  jittery period, so the timer never expires); spin-down 66.7 mJ. UATimer 4.9 mJ: −9.7% vs LR
  ($p_{\mathrm{Holm}}=0.0031$), −92.6% vs spin ($p_{\mathrm{Holm}}=0.0028$), ×1,181 below LR+floor (5,811.1 mJ / 4.92 mJ).
- **AR/VR:** UATimer keeps zero transitions and zero delay; LR re-arming stays at baseline energy (7,503.2 mJ,
  1.0 ms); LR+floor 3,273.8, spin 3,265.7, fixed $T_{be}$ 3,264.0 (all at 3.65 ms).
- **CR2032 projection (battery_projection.csv):** UATimer 8.20 µW → 9.18 yr; re-armed LR 9.08 µW → 8.29 yr
  (was the single-shot LR's 348.8 d; the single-shot number 349 d is now quoted only for that variant); 5-s
  default 5.6 d.
- **Pareto claim (§6.1)** rewritten for the enlarged policy set: UATimer is on the empirical energy–delay front in
  all three workloads, now named together with the other front members (browsing: baseline, fixed, LR+floor,
  tuned static; sensing: baseline, single-shot LR); "90% below LR" replaced by "9.7% below the re-armed LR".
- Gotcha corrected: the Holm family grew from 48 to 72 contrasts, so the smallest $p_{\mathrm{Holm}}$ is
  $1.4\times10^{-4}$ (not $<10^{-4}$); the text now quotes $p_{\mathrm{Holm}}=1.4\times10^{-4}$ explicitly.

### W4 — $P_s$ sweep, $(P_i-P_s)$ sensitivity, table caption, zero-cost trace protocol

- **New sweep:** `tools/robustness_sweep.py` now also scales the modeled suspend power $P_s$ by 0.25–4×
  (with $T_{be}$ recomputed from Eq. 1) → `results/sim_state_sensitivity.csv` (240 rows: 5 τ levels + 6 $e_{tail}$
  levels + 5 $P_s$ levels × 3 workloads × 5 conditions); **Table 8** now has panels (a) τ, (b) $e_{tail}$,
  (c) $P_s$; its caption no longer says "except $P_s$" — it states that all four platform scalars are covered.
- **Results (panel c, UATimer):** browsing 1,896.8 → 5,772.9 mJ as $P_s$ runs ×0.25 → ×4
  (83.5% → 49.8% below baseline; still 3.6–7.9% below fixed $T_{be}$; delays 24.5–22.7 ms);
  sensing 2.20 → 15.82 mJ (99.7–99.96% below baseline, below fixed $T_{be}$ 3.29 → 16.91 mJ at every level);
  AR/VR unchanged (inhibit).
- **New Eq. (8):** for a fixed decision sequence over a window, with total slept time $W$ and $N$ transitions,
  $\frac{E_0-E}{E_0}=\frac{(P_i-P_s)W}{P_iD}-\frac{N(E_{tr}+E_{tail})}{P_iD}$ and $\partial E/\partial P_s = W$ —
  the saving is linear in $(P_i-P_s)$.
- **No hardware power or radio measurement was added or implied**; the physical protocol (§7.4) stays marked as
  not executed, and a concise **zero-cost `adb` timestamp-trace collection protocol** (getevent -lt, dumpsys
  power/display, logcat, CLOCK_MONOTONIC alignment) was added at the end of §7.4, explicitly "not yet executed".

### W5 — eight consistency / traceability fixes

| # | Review item | Before | After |
|---|---|---|---|
| 1 | Table 1 (now Table 2) "Mode floors" vs Eq. (2) | 226/50/50/100 (web), 120/50/50/100, 2/20/20/100 printed as floors | row renamed **Effective mode floors $\max(t^{(m)}_{min}, T_{be})$**: 226/226/226/226, 120/120/120/120, 2/20/20/100; §3.7 explains the clamp and that pre-clamp values are 50/50/100 ms (mobile) and 20/20/100 ms (sensing). The hw_bench paper-table test was updated to expect effective floors. |
| 2 | §7.1 "1,152× on sensing" untraceable | value from `results/sim_mislabelled_context.csv` only | new **Table 12** (`table_jsa_context.tex`) generated from that CSV, with the UATimer reference (web +7.0%, 73.4 ms; AR/VR −56.9%, 3.65 ms; sensing ×1,152); CSV extended with `uatimer_energy_mj`, `uatimer_delay_ms`, ratio and % columns |
| 3 | Table 8 (misspec) lacked fixed-$T_{be}$ delay | column absent although §6.3 quotes 73.3/108.9/120 ms | column added (web: 120.0/108.9/73.3/13.7/13.7 ms); now Table 9 |
| 4 | Table 9 "6.414" vs "6,414" | cell printed `6.414` | **Checked against `results/sim_adversarial_summary.csv`: period_break/fixed_tbe = 6.4142 mJ, so `6.414` is correct and `6,414` would be 1000× wrong — the review note is a misreading. No value change; the number is verified.** (Table 10) |
| 5 | "1.6% of the bound" | abstract + conclusion | "1.6% above the delay-matched clairvoyant bound" (abstract, conclusion; §6.1 already said "above") |
| 6 | "eight policy pairs" undefined | 48 contrasts | **twelve pairs enumerated** in §5.5 (fixed−baseline, LR single-shot−baseline, LR−baseline, LR+floor−baseline, spin-down−baseline, UATimer−baseline, and UATimer vs fixed, LR single-shot, LR, LR+floor, spin-down, fixed $T_{be}$); 72 contrasts; ablation contrasts reported separately with unadjusted $p$ |
| 7 | SIGCOMM'21 / Zenodo without bibliography entries | prose only | added **[30]** Narayanan et al., *A variegated look at 5G in the wild: Performance, power, and QoE implications*, ACM SIGCOMM 2021, pp. 610–625, doi:10.1145/3452296.3472923 (artifact github.com/SIGCOMM21-5G/artifact, pinned commit 35aaf28…), and **[31]** R. Neves et al., *Energy measurements of three edge-to-gateway submission strategies for livestock IoT*, Zenodo dataset, doi:10.5281/zenodo.24407093 (published 20 Nov 2026). Both live-verified (see audit); §7.3 now cites them. |
| 8 | Table 6 AR/VR "A3 − duty" row label | row labelled "A3 − duty" was identical to A3 (the duty label never occurs on AR/VR) | ablation table now shows the **UATimer (A3)** row for every workload and prints "A3 − duty" / "A3 − amort." only for sensing, with a caption note. Artifact nits: `results/overhead_env.txt` temp shim path replaced by `clang` + note; `results/sim_summary.csv` duplicate row — **checked: dacc395 had 48 unique rows, 0 duplicates**; regenerated file has 72 unique rows, 0 duplicates. |

### W1 wording honesty and §7.3 comparison

- §5.1: "$P_i$ (10th percentile) … so $P_s, E_{tr}, \tau_{tr}$ are modeled assumptions" → **"All four platform
  scalars of Table 2 are therefore model constructs, not measurements: $P_i$ is the 10th percentile of that
  synthetic series, and $P_s$, $E_{tr}$ and $\tau_{tr}$ are modeled low-power-state assumptions, because a profile
  window contains no suspend interval."**
- §7.3: the "17–50 times optimistic for mobile and 1.4–4.8 for sensing" sentence was rewritten as a conditional,
  non-like-for-like order-of-magnitude check: the SIGCOMM measurement is an **active RRC-connected loop power**
  (2.3–3.2 W) while the modeled 60/150 mW are **window averages of a synthetic profile**, not idle-wait levels;
  the sensing runs (41.7, 138.0 mW) bracket the modeled 29 mW; a like-for-like comparison (screen-off idle
  current, PPK2 idle/suspend current) is explicitly deferred to the protocol in §7.4.
- §7.3 (iv): "$P_s$ … were not swept" removed (all four scalars are now swept; trace shapes beyond the adversarial
  families remain unswept).
- Small clarifications: Eq. (1) $T_{be}$ saturation at $\tau_{tr}$ (explains non-monotone sweep values);
  Eq. (6) $\rho_m$ is a linear scale heuristic implementing Prop. 1, not the minimizer of $J$;
  limitations now say the new components' value on browsing is zero and is confined to the periodic,
  latency-critical and misconfiguration regimes.

### Part B — live reference verification (details in `docs/reference_audit_2027-01-02_r2.md`)

- 31 entries: 26 Crossref DOIs matched live (title/year/authors/venue/volume/issue/pages), 1 DataCite/Zenodo DOI
  (`10.5281/zenodo.24407093`), 4 non-DOI official URLs HTTP 200; doi.org handles 27/27; OpenAlex retracted 0/26;
  0 hallucinated; 0 duplicates; cite↔bib sync 31/31. References added: 2 ([30], [31]). Access dates added to the
  4 URL-only entries and the two new URL-bearing entries. Bibliographic field changes needed: none.
- Claim alignment: 4 wording fixes (Safaei ELITE = routing not duty cycling; Carroll/Pathak "varies by usage" not
  "across deployments"; `lin2017survey` relocated from sleep policies to IoT context sources in §2.2;
  §7.3 now carries real citations and the like-for-like caveat).

## 2. Build, tests and verification

Toolchain note: `make` and a system C compiler are absent in this sandbox; the Makefile targets were run as their
underlying commands and the C targets were built with `python3 -m ziglang cc` using the same flags as the Makefile
(`-std=c11 -O2 -Wall -Wextra -Iinclude -DUA_HAVE_LINUX`). Simulation outputs are bit-identical to the committed
dacc395 values for the unchanged conditions/configs (verified on web_r01 before the re-run and by the unity-row
checks in `verify_robustness.py`).

| Check | Result |
|---|---|
| `pdflatex` ×2 + `bibtex` (elsarticle 12 pt) | 38 pages, 0 errors, 0 overfull hbox, 0 undefined refs/cites, 1 benign bibtex warning (kim2012diapause pages) |
| `tools/check_pdf_layout.py paper/main.pdf --single-column --max-pages 45` | layout ok (print area; single column) |
| Abstract / keywords / highlights / SKKU | 240 words / 6 / 5 bullets 73,75,70,63,73 chars / `Samsung`=0, `gmail`=0, `Sungkyunkwan`=1, `leemgs@g.skku.edu`=1 |
| `./build/uatimer_test` (C unit tests) | 20/20 ok (`ALL TESTS PASSED (0 failures)`) |
| `python3 -m unittest discover -s tests` | 4/4 OK |
| `python3 -m unittest discover -s tools/hw_bench/tests` | 16/16 OK (paper-table test updated to effective floors) |
| `tools/verify_profiles.py` | OK (all declared profile quantities reproduced) |
| `tools/verify_tail_delay.py` | OK (33 cells, 960 runs) |
| `tools/verify_amort_jitter.py` | OK (7 levels × 20 traces; ±2% matches campaign) |
| `tools/verify_robustness.py` | OK (75 misspecification rows, 240 state-sensitivity rows; deterministic re-run byte-identical; unity rows match campaign; invariants hold) |
| `tools/verify_adversarial.py` | OK (980 run rows, 140 traces; regenerated traces/CSVs byte-identical) |
| `tools/verify_core_analysis.py` | OK (12 builds, 97 function rows, 48 path rows; zero cycles everywhere) |
| `tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv` | OK |

## 3. Files changed

- `src/simulate.c` — re-arming `lr`, `lr_oneshot`, `lr_floor`, `spin` conditions.
- `tools/sim_campaign.py` — new condition labels, 7-row main table, 12-pair/72-contrast Holm family, ablation
  table with browsing, tail-delay/sensing lists, mislabelled CSV reference columns.
- `tools/robustness_sweep.py` — $P_s$ sweep; `tools/make_jsa_tables.py` — $P_s$ panel, fixed-$T_{be}$ delay
  column, new context table `paper/table_jsa_context.tex`.
- `tools/check_pdf_layout.py` (`--single-column`), `Makefile` (layout gate flags), `tools/hw_bench/calibrate_and_verify.py`
  and `tools/hw_bench/tests/test_hw_bench.py` (effective floors).
- `paper/main.tex`, `paper/references.bib`, `paper/main.pdf`, `paper/table_*.tex`, `paper/fig_tradeoff.tex`,
  `paper/highlights*.{txt,md}`, `paper/cover_letter_jsa.md`, `paper/README.md`, `paper/SUBMISSION_METADATA.md`,
  `README.md`, `docs/reference_audit_2027-01-02_r2.md`, `docs/revision_summary_r2_20270102.md`.
- `results/sim_*.csv`, `results/table_*.tex`, `results/fig_tradeoff.tex`, `results/battery_projection.csv`,
  `results/overhead_env.txt` (temp path cleaned).

## 4. Not done / remaining limits

- No device power, suspend current or radio-tail measurement was made (unchanged); §7.3–7.4 state this and give
  the executable protocol. No invented numbers.
- The r2 submission itself was not made to Editorial Manager; nothing was touched in Dropbox.
- Page count is 38 (was 34): the added delta table, context table, baselines and sensitivity text. No compression
  pass was attempted.
- `paper/REVISION_NOTES.md` and the historical IoT-J documents were not rewritten (they remain the r1 record).
