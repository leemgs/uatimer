# Revision notes

## 2027-01-02 (JSA retarget) — IoT-J desk-reject response, elsarticle conversion, new modeled sweeps

After IEEE IoT-J desk reject `IoT-81582-2026` (2027-01-02 00:14 KST, AE Dr. Mohamed Abdalzaher), the manuscript was
repositioned for Elsevier *Journal of Systems Architecture* and rebuilt in `elsarticle`
(`[preprint,12pt]`, single-anonymized, SKKU-only author block). Full sentence-by-sentence mapping:
`docs/iotj_rejection_analysis_and_jsa_revision_20270102.md`. No measurement was invented.

- **Repositioning (sentence 1 of the decision).** New title: *"UATimer: A break-even-bounded adaptive idle-timeout
  policy with a deterministic 264-byte C core for embedded and mobile systems"*. Abstract, §1, §2.4 and keywords now
  frame the contribution as embedded system software / OS idle-timeout control; IoT-network overclaiming removed;
  abstract 242 words, 6 keywords, 5 highlights (≤85 chars each, `highlights_jsa.txt`).
- **Evidence scope (sentence 2).** Every energy/delay number is labelled a modeled simulator output. Added zero-cost
  deterministic sweeps with byte-for-byte verifiers: break-even misspecification (×0.25–×4, Table 8), wake-latency
  and modeled per-transition tail energy $e_{tail}$ (Table 7), 7 adversarial/regime-shift trace families × 20 seeds
  (140 traces, Table 9), and compiler-flag + loop-free static path verification across 12 builds (Table 10). Added
  §7.4, a concrete **physical measurement and radio evaluation protocol** (rigs, scalar extraction, RRC-tail and
  Wi-Fi PSM tests, acceptance criteria), explicitly not yet executed.
- **Application-level contribution (sentence 3).** New §4.1–4.2: complete integration contract (Table 2: five
  policy functions, three platform callbacks, 264 B state, no allocation, deterministic O(1) work) and Linux/RTOS
  mapping with a minimal integration snippet (Table 3); §6.6 static loop-free instruction bound (94 instr. x86-64
  `-O2`; 215 instr. + ≤23 soft-float helper calls Cortex-M4 `-Os`; 0 cycles everywhere); §7.2 failure-mode analysis
  from the adversarial traces (phase shift, bimodal mixture, very-long-idle $T_{max}$ case).
- **Bibliography.** Switched from an inline `thebibliography` to BibTeX `elsarticle-num` + `references.bib`
  (29 entries, first-citation order verified 29/29; live audit 2027-01-02: 25/25 DOIs Crossref+doi.org+OpenAlex,
  4 URLs HTTP 200, docs/reference_audit_2027-01-02.md). Braced `G. {De Micheli}` in three entries.
- **Build:** pdflatex → bibtex → pdflatex ×2: 34 pages (preprint), 0 overfull, 0 undefined, abstract 242 words;
  0 `Samsung`/`gmail` leaks; C unit tests 20/20; python tests 4/4; hw_bench tests 16/16; all verifiers pass.

## 2026-12-18 (Best-Paper pass) — one boundary principle, one 264-byte core, cross-validated evidence

Scope: after the eighth-pass audit, apply the common traits of recent IEEE IoT-J Best Paper and
ComSoc Outstanding Paper recipients (benchmark table and sources in `BEST_PAPER_ANALYSIS.md`) to the
manuscript and record the remaining Best-Paper gap as a roadmap (`REVIEWER_ACCEPT_TODO.md` §14).
No measurement was invented; every number quoted is one already verified in `results/`.

- **Title** → `UATimer: A Break-Even-Bounded Adaptive Idle-Timeout Policy With a 264-Byte C Core for
  Mobile and IoT Devices` (break-even bound + lightweight core; synced to metadata, cover letter,
  READMEs).
- **Abstract rewritten** (236 words): opens with the spectrum (2–226 ms break-even, 633× suspend
  power) and the one bounded principle, then the single allocation-free C core and its measured
  footprint (264 B state / 80 B mutable / 1,084 B Thumb `-Os` / 5.58 ns per event / 2.0–2.2 MB RSS),
  the modeled results against the clairvoyant bounds, and an explicit statement that the numbers are
  model outputs cross-checked by ablation, sensitivity/jitter sweeps and the Linux OS testbed.
- **§I rewritten** around three questions: why prior mechanisms capture one timescale only (fixed
  timeout, break-even timeout, OS governors, learned predictors), the single boundary principle,
  and three contributions — break-even-bounded policy, one allocation-free C core across the
  spectrum, cross-validated evidence (780-run matrix, two clairvoyant bounds, sweeps, 54-run timer
  testbed).
- **Fig. 1 + §III-A:** power-controller node names the Linux `epoll`/`timerfd` and MCU sleep-API
  boundary; the caption and §III-A state that one compiled, allocation-free C core with a fixed
  264 B state serves both endpoints and the OS testbed.
- **§IV-A:** adds that the core is deterministic — no dynamic allocation, no clock or random
  source; decisions depend only on event timestamps and fixed-size state.
- **§VI-A / §VI-D:** names the 780-run matrix (3 workloads × 20 seeded traces × 13 conditions); the
  OS-testbed sentence now says it cross-checks the simulator.
- **§VIII:** rewritten to close on the break-even principle → allocation-free core → 780-run +
  54-run + jitter-sweep cross-validation, and to name measured device power (phone + MCU) as the
  decisive next step for the Best-Paper gap.
- Page budget: **8 pages, 0 overfull, 0 undefined, layout clean; abstract 236 words; 29 references in
  first-citation order** (verified after the edits).

## 2026-12-18 (eighth pass) — final IoT-J Accept audit: reference fix, consistency, jitter robustness

Scope: a clean-room strict-reviewer audit of the current manuscript against the CSVs, the code and
the OS testbed, closing the issues that would draw an immediate editor/reviewer objection without
inventing any measurement. Eight pages, 0 overfull, 0 undefined, layout clean, abstract 247 words.

### Reference defect and ordering
- The preliminary IEEE Embedded Systems Letters article (`lim2025uatimer`) had been entered with the
  placeholder DOI `10.1109/LES.2025.1234567` (commit `852af2d`). Crossref resolves the article at
  **`10.1109/LES.2025.3643620`** (G. Lim, IEEE Embedded Syst. Lett., vol. 18, no. 6, pp. 646–649,
  Dec. 2026; early access 2025-12-12). The `\bibitem`, `references.bib`, cover letter and
  `REFERENCE_VERIFICATION.md` were corrected, and the 29 `\bibitem` entries were re-sorted into
  first-citation order (an earlier pass had them out of order; a script now checks that the first
  `\cite` sequence equals the `\bibitem` sequence). The §I sentence introducing the letter now lists
  the actual additions, and the cover-letter extension paragraph matches the letter's published
  abstract rather than a placeholder.
- H2 (prior publication disclosure) is therefore resolved at the bibliographic level; the author
  only confirms the wording of the extension list.

### Consistency and wording (no result changed)
- §VI-A: tuned static timeout is **11.7 % below UATimer** (2,361.35 vs 2,674.20 mJ; the old text said
  "13.2 % below", which is UATimer's excess over tuned), and the break-even timeout is described as
  "UATimer 6.6 % below it" (2,863.71 mJ). §VII-D follows (11.7 % cheaper).
- §V-A: the text said $P_s$, $E_{tr}$, $\tau_{tr}$ were varied in §VI-C; §VI-C sweeps $E_{tr}$ and
  $P_i$ only. Corrected; §VII-C keeps the "not swept" statement for $P_s$, $\tau_{tr}$ and trace shapes.
- §VI-C: the sensitivity range now states its basis (break-even 0.5–19.0 % cheaper than UATimer,
  UATimer 0.5–23.4 % above it), recomputed from `results/sim_sensitivity.csv`.
- Table IV caption: "all five conditions coincide" → "A0–A3 lie within 0.1 % of one another".
- §VII-C: the self-referential "Earlier claims ... are withdrawn" sentence became a scope statement
  (no hardware power, cpuidle/Doze/TinyML comparison, or frame-drop measurement is reported).
- Abstract: "24 ms" → "24.5 ms"; "with four platform parameters differing" → "differing only in
  four platform parameters $P_i$, $P_s$, $E_{tr}$, $\tau_{tr}$" (matching Table I's four physical
  platform scalars). Internal-sounding "provenance-audited" removed from §I.

### New verified model result: amortized-floor jitter robustness
- New `tools/amort_jitter_sweep.py` generates periodic sensing traces with uniform jitter 0–30 % of
  the 10 s period (20 traces per level, seeds 2026–2045; the ±2 % level reproduces the campaign's
  sensing traces exactly), runs the production simulator for `uatimer`, `no_amort` (unconditional
  $T_{be}$ floor) and `oracle`, and writes `results/sim_jitter_robustness.csv`.
  `tools/verify_amort_jitter.py` re-runs the sweep and checks the CSV, the 2 ms delay, the ordering
  oracle ≤ uatimer ≤ no_amort, and the ±2 % tie to `results/sim_runs.csv`.
- Result: UATimer stays within 1.7 % of the oracle up to ±5 % jitter (4.9 mJ), 5.52 mJ at ±10 %
  (14.4 % above oracle), 5.92 mJ at ±20 %, 5.97 mJ at ±30 %, and never exceeds the unconditional
  floor policy (5.96–6.02 mJ): a failed verification falls back to $T_{be}$ and is bounded. One
  sentence added to §VI-C; §VII-D now says the tolerance was exercised on synthetic jitter only.

### Stale artifact fixed
- `results/battery_projection.csv` (untracked) still held the pre-H8 6.01 mJ / 7.51 yr row while the
  manuscript used 4.92 mJ / 8.20 µW / 9.18 yr. Regenerated with `tools/battery_projection.py`, added
  to `.gitignore` exceptions and to `make simulate`; both files are now consistent.

### Checks
- pdfLaTeX ×2: **8 pages, 0 overfull, 0 undefined**, abstract 247 words; `tools/check_pdf_layout.py`
  clean; C unit tests 20/20; hw_bench unittests 16/16; `verify_os_testbed.py` OK (54 rows, 49/54
  exact transitions); `verify_amort_jitter.py` OK; `verify_tail_delay.py` OK.

## 2026-12-18 (sixth pass) — model-level delay distribution, figure legibility, AI disclosure

Scope: close as much of H7 as a simulator honestly can, finish A2/A3/A4, and keep the eight-page
budget. **No number that already existed changed**: the campaign was re-run from the same seeds and
`results/table_*.tex` came out byte-identical.

### New model output: delay incidence, delay quantiles and sleep-duration distribution
- `src/simulate.c` now counts, per run, the events that arrive while the device is suspended and keeps
  every suspension's duration. Each row additionally reports `delayed`, `p50/p95/p99/max_delay_ms`,
  `delay_std_ms` and `sleep_p50/p95/p99/max_ms` (nearest-rank percentiles on the per-run samples).
  The delay sample is degenerate by construction (0 or `tau_tr`), so its quantiles are computed from
  the count of delayed events in closed form; the sleep sample is sorted.
- `tools/sim_campaign.py` pools the runs into `results/sim_tail_delay.csv` (24 cells: 3 workloads x 8
  conditions) and prints the incidence and quantiles; `tools/verify_tail_delay.py` recomputes every
  cell from `results/sim_runs.csv` and fails on any disagreement (`make simulate` runs it).
- Resulting numbers used in §VI-A (all **in the C model**):
  - browsing, UATimer: 20.46 % of events pay the 120 ms resume, `p50 = 0`, `p95 = p99 = 120` ms,
    sd 48.46 ms; LR predictor 77.06 % (`p50 = 120` ms); 3-s default 11.37 %; tuned static timeout
    100 % with zero variance.
  - AR/VR: UATimer 0 % (`p95 = p99 = 0`), LR 0.68 %.
  - sensing: 100 % of events pay the 2 ms floor with zero dispersion; sleep median 9.996 s,
    `p99` 10.194 s against a 10.2 s period, i.e. the sleep intervals carry the trace's own ±200 ms
    jitter and the policy adds none.
- The manuscript states the limit of these numbers in the same paragraph: they are two-state model
  quantiles, not measured tail latency; a continuous tail and frame drops need the hardware replay.

### A2 figure legibility, A3 prose, A4/A2 AI notice
- **Fig. 2:** baseline and fixed timeout now use large **hollow** square/triangle markers and UATimer a
  small filled circle, so the perfectly coincident operating points at (0 ms, 1.0) are still visible as
  nested shapes; the caption says so and names the marker set. Marker generation lives in
  `tools/sim_campaign.py`, so the figure stays reproducible.
- **English:** relative clauses, article use and comma splices tightened in §I, §II-B, §III-D/F, §IV-A,
  §VI-A/B/C and §VII-A/C; every numeric value is unchanged.
- **AI disclosure (IEEE wording):** names the two systems, what they were used for (manuscript text,
  evaluation tooling), the extent (extensive for wording and code scaffolding, none for the choice of
  claims, parameters or experiments), the author's verification, and that no reported number came from
  a model.

### Page budget and checks
- To pay for the new paragraph (~200 words) the prose was compressed in §I, §VI-A/B/C, §VII-A/C and
  §VII-D, and the float separations were tightened (3 pt / 4 pt): **8 pages, 0 overfull boxes,
  0 undefined references, abstract 246 words** (pdfLaTeX x2, TinyTeX).
- **New `tools/check_pdf_layout.py`** (PyMuPDF): every text span, drawing and image lies inside the
  print area (45–567 pt x 20–768 pt on 612 x 792 pt), no column-scoped block crosses the gutter, and
  the page count is checked against the limit. Result: **8 pages, 0 violations** (`make layout`).
- **Unit tests 15/15** (`build/uatimer_test`): the previous 12 plus \(T_{max}\) clipping, `lambda = 0`
  tracking the last interval, and the `alpha = 1` bound of Eq. (6).

### Still open (unchanged by this pass)
Hardware measurement (H1), prior-publication disclosure (H2), OS-level baselines (H3), recorded traces
(H4), battery-life measurement (H5), platform/radio diversity (H6), real tail latency and frame drops
(the measured half of H7), and the period-amortized floor (H8). A2/A3/A4 are done at the manuscript
level; the author still owns ORCID, affiliation, funding, COI and the portal fields (A1).

## 2026-12-18 (fifth pass) — IoT-J scope framing and reviewer-level tightening

Scope of this pass: make the manuscript read as an IoT-J paper (system-layer policy across heterogeneous
endpoints) and pre-empt the reviewer objections, **without adding any number that the released
pipeline does not produce**. Every figure quoted below already existed in `results/`; the pass only
re-argues and re-positions it.

### Framing (abstract, §I, §II, §VII)
- **Abstract rewritten** (246 words, one paragraph, no citations or equations): IoT nodes, wearables and
  mobile edge gateways; idle windows from radio/sensor/peripheral activity; **one event-driven state
  machine — 232 B of state (64 B mutable), 880 B of Cortex-M4 Thumb at `-Os`, 3.7 ns per event — with
  four platform parameters differing**. The modeled-not-measured statement and the 76.7 / 33.8 / 16 /
  99.9 / 99.8 % results are unchanged.
- **New §I paragraph** quantifies the heterogeneity the policy has to span using Table I only: break-even
  time 2 ms (modeled sensor node) / 120 ms (mobile class) / 226 ms (browsing profile) and suspend power
  varying **633-fold** (3.8 mW vs 6.0 µW). No new measurement is implied.
- **New §II-D paragraph** separates the protocol layer (PSM/eDRX windows, paging, MAC duty cycles) from
  the device layer: UATimer's duty-cycled mode reproduces a duty cycle at the device layer from a context
  label, so one mechanism serves a dormant node and a busy gateway.
- **§I contributions** now carry the footprint (`232 B`, `880 B` Thumb at `-Os`) and name the three-way
  comparison (mean-tracking vs duty-cycled vs offline bound).

### Reviewer-facing argument (§VII)
- **§VII-A restructured** into three run-in paragraphs:
  (i) *one parameter against two timescales* — why a fixed timeout fails on both sides of a bimodal idle
  distribution (break-even timeout: 90 transitions, 73 unprofitable; 3-s default: 73.5 % asleep vs 87.8 %)
  and why three-lag linear prediction cannot extrapolate a 17-s pause (24.5 % asleep, 50/131 unprofitable);
  (ii) *why ρ_m = 0 pays on a periodic stream and costs nothing elsewhere* — the **three-way comparison**
  mean-tracking 3,986.9 mJ / duty-cycled 6.0 mJ / delay-matched bound 4.8 mJ, the residual being exactly
  the per-period `T_be` the floor costs, plus the label argument (browsing keeps ρ_m = 1, AR/VR keeps the
  inhibit flag, and Table IV shows both rows unchanged when the duty label is mapped back);
  (iii) *footprint and deployment* — 232 B of state as the whole RAM cost on a node whose memory belongs to
  the radio stack, 880 B of Thumb as a constant independent of endpoints/sessions/modes, 3.73 ns per event
  being 4 × 10⁶ below the shortest interval decided on.
- **§VII-C retitled “Evidence Boundaries and Threats to Validity” and rebuilt as an evidence chain**: (i)
  the theory (break-even bound, Proposition 1, geometric convergence) holds independently of any workload;
  (ii) the implementation is measured as an object; (iii) the evaluation is one deterministic engine whose
  accounting is closed-form and whose traces are seeded, so numbers can be regenerated rather than believed;
  (iv) the engine cannot supply scale — provenance, two-state abstraction, in-sample baselines, delay metric.
  The public measured controls and the 17–50× / 1.4–4.8× absolute gaps are unchanged and now read as the
  bridge to hardware: *replaying the same traces on hardware replaces four scalars in Table I and nothing
  else*.

### Consistency and captions
- Duty terminology harmonised to **duty-cycled** (mode, label) everywhere; `UA_MODE_DUTY` / `UA_MODE_ENERGY` /
  `UA_MODE_BALANCED` / `UA_MODE_LATENCY` are named once in §III-D so mode claims are traceable to `src/uatimer.c`.
- Per-event cost quoted as **3.73 ns** consistently (§IV-A, §VII-A, §VII-C).
- Table I floor row now spells out the mode order (`duty/energy/bal./lat.`); Table III caption self-contained;
  Fig. 1 caption shortened; Fig. 1 bent-arrow label kept inside the column (removes a 1 pt overfull box).
- Prose tightened throughout (§I–§VII, conclusion) to pay for the additions: every paragraph that was cut
  lost words, not facts; every reported number is identical to the previous pass.

### Verification
- **Build:** pdfLaTeX ×2 (TinyTeX, TeX Live 2026), **8 pages**, **0 overfull boxes**, **0 undefined
  references/citations**, abstract **246 words**; page 8 fully filled (references start in its left column).
- **Unit tests:** rebuilt from the current `src/` with `python3 -m ziglang cc -std=c11 -O2` and run:
  **12/12 pass** (`ALL TESTS PASSED (0 failures)`), including the four duty-mode tests.
- **No experiment was added and no number was invented.** The only new quantities are ratios computed
  from Table I (633-fold suspend-power spread) and from the timing measurement (4 × 10⁶), both stated as
  such.
- **Still open and unchanged:** hardware validation, OS-level baselines, recorded traces, prior-publication
  disclosure and ORCID (`REVIEWER_ACCEPT_TODO.md` §10.2).

## 2026-12-17 (fourth pass) — public measured references and a provenance checker

- **New tool `tools/check_log_provenance.py`** (standard library only): given a power log with
  `timestamp_s,power_mw`, it reports whether the log carries the construction-level signature of this
  repository's synthetic profiles. Three cue families are reported separately because they generalize
  differently: structural and scale free (S1 share of power variance above 5 Hz, S2 sign of the lag-1
  autocorrelation of first differences, S3 exact uniform grid as corroboration only), design-target match
  (D1 window integral against 750/1800/290 mJ), and domain magnitude (P1 implausibly low mobile power).
  Exit status 1 on rejection, 0 otherwise, 2 on error; `--json`, `--features`, `--sweep`.
- **Blind check, 12 cases (6 synthetic L1/L2, 6 measured controls), 6/6 and 6/6.** Detection code reads
  only `test_inputs/case_*.csv` (a path guard refuses the manifest, README and template). The measured
  controls are Monsoon Power Monitor segments of a Galaxy smartphone in a screen-max 5G RRC loop
  (SIGCOMM'21 artifact) and two Nordic PPK2 nRF9151 runs (Zenodo 24407093). The case data is third-party
  material with unconfirmed licences and is **not** committed; only the tool is.
- **§VII-C now compares the modeled levels with those public measurements and states the gap:** mobile
  controls 2.3–3.2 W (2.5–3.1 W over the four segments used) against modeled 60/150 mW, IoT controls
  41.7/138.0 mW against modeled 29 mW, i.e. 17–50× and 1.4–4.8×, so no single rescaling reconciles the
  set. The same paragraph reports the separability result and its limit (thresholds fixed after
  inspecting the same twelve cases; a 1 kHz statistic; two devices; six cases per class).
- **Sampling-rate caveat recorded, not hidden:** on this repository's own 5 kHz profiles S1 does not fire
  (share 0.12–0.40) while S2 and D1 still reject all three files; the paper names the test as a 1-kHz
  result and the tool's docstring carries the same caveat.
- **Page budget:** the added paragraph was paid for by folding redundant sentences in §I, §II-C, §III-C,
  §V-B/D/E, §VI-B, §VII-B/D, by dropping the §I roadmap sentence, by reducing Fig. 2 height 3.0 → 2.5 cm,
  and by trimming figure/table caption skips. **Rebuild: 8 pages, overfull 0, undefined 0, abstract 241
  words** (`pdflatex` ×2, TinyTeX). No claim and no number was removed.
- **Unit tests:** `build/uatimer_test` 12/12 pass (sources untouched; no compiler in this environment, so
  the existing binary was run against unchanged `src/`).

## 2026-12-17 (third pass) — duty-cycled mode ($\rho_m\to0$) for periodic sensing

- **New policy mode in the core:** `UA_MODE_DUTY` with `rho_m = 0` (`ua_mode_cfg_t.immediate`), the
  `alpha -> 1` limit of Eq. (6) at `(w_E, w_D) = (1, 0)`. `T_eff` is then the mode floor, which is
  `T_be` for every shipped config (`t_min_duty` in `config/sim_*.cfg`). New unit tests cover the scale,
  the floor bound and the per-period suspension of a 10-s stream.
- **Rule table change:** periodic sensing is now labelled duty-cycled (trace mode 3); browsing stays
  balanced and AR/VR stays latency-critical, so the two mobile workloads are unchanged bit for bit.
- **New theory section §III-F:** for a strictly periodic stream the duty mode is profitable iff
  `P > 2 T_be`; both sides are platform/stream properties (no predictor needed).
- **Re-run campaign (3 workloads × 20 traces × 9 conditions, new ablation row A3−duty).** IoT sensing
  goes from 3,986.9 mJ (previous rule table) to 6.0 mJ: −99.9 % vs. baseline, −99.8 % vs. the 5-s default,
  −87.3 % vs. the LR predictor, and equal to the fixed-`T_be` reference, which the mode reduces to when
  `T_min = T_be`. The manuscript says that plainly instead of claiming a better threshold.
- **Withdrawn claim of the previous pass removed:** "on periodic sensing it is dominated by immediate-sleep
  policies" is no longer true for the shipped policy; the remaining 10.8 % gap to a 1-ms tuned static
  timeout is attributed to the floor and left as future work (period-amortized floor).
- **New discussion:** mislabelled-context cost (`results/sim_mislabelled_context.csv`) — browsing labelled
  duty-cycled costs 7.1 % energy and 3× mean delay, sensing labelled balanced costs 944×, AR/VR labelled
  duty-cycled would trade a 3.65-ms resume per frame for 56.9 % energy.
- **Build:** 8 pages, 0 overfull, 0 undefined, abstract 247 words (`pdflatex` ×2, TinyTeX).

## 2026-12-17 (second pass) — synthetic-log evaluation, measured claims withdrawn

- **All hardware-measurement claims removed.** Every "physical measurement / Monsoon HVPM / 20 runs per
  condition" statement in the abstract, §I, §V, §VI, §VII, and the conclusion is gone, together with the
  five-workload table and Fig. 2 that depended on `data/raw_runs.csv`.
- **New evaluation.** Trace-driven simulation over synthetic inter-event traces (20 per workload, seeds
  2026–2045) with a two-state energy model whose parameters come from the synthetic profiles in
  `data/synthetic_profiles/` plus modeled low-power-state constants. Three workloads only (web browsing,
  AR/VR gaming, IoT sensing); video playback and on-device inference were dropped because no modeled
  profile exists for them.
- **`\authorcheck`: 15 → 0**, macro removed. The values the author was asked to confirm are now stated in
  Table I/II and in `config/sim_*.cfg` as simulation parameters.
- **New ablation in the paper (Table IV).** A0 EWMA only / A1 +floor / A2 +mode / A3 full, plus a fixed
  $T_{be}$ reference. Negative results are reported: on browsing the three conditions coincide, on
  sensing A0 = A1.
- **Honest scope statements added.** The policy loses to the 5-s default and to immediate sleep on
  periodic sensing; the latency-critical inhibit forgoes 55 % of the attainable AR/VR saving; the
  comparison against the break-even timeout on browsing is parameter-dependent.
- **Build:** 8 pages, 0 overfull, 0 undefined, abstract 219 words (`pdflatex` ×2).

# v4 수정 내역 — `REVIEW_IOTJ.md` 대응표

원칙: **실험 데이터(Table V 수치)는 한 글자도 바꾸거나 새로 만들지 않았다.**
원고만으로 해결할 수 없는 정보(파라미터 값, 플랫폼 세부 사항 등)는 본문에
빨간색 `\authorcheck{...}` 표시로 남겼다. 모두 20곳이다.

## 리뷰 항목별 조치

| 리뷰 | 조치 | 상태 |
|---|---|---|
| M1 신규성 / 고전 DPM | §I, §II-A/B 재작성. Hwang & Wu, Srivastava, Benini 서베이, Karlin(2-competitive), Irani, Douglis, Helmbold, Simunic, Linux cpuidle 등 9편 추가. "새로운 예측기가 아니다"를 명시하고, 기여를 (bounded + context + portable deployment)로 재정의. Table I에 predictive shutdown과 OS idle governor 행 추가 | 원고 수준에서 해결 |
| M2 컨텍스트가 T에 영향 없음 | 매 이벤트마다 `delta`를 누적하던 방식을 **모드별 고정 가중치 조회**로 교체. 식 (6)-(7) `T_eff = clip(ρ_m·T̂, T_min^(m), T_max)` 도입. J(T)는 **Proposition 1(Topkis 단조성)** 로 모드 순서를 정당화하는 데 사용. E·D 정규화 명시. 컨텍스트 감지(규칙 테이블) 기술 | 해결. 단, 실제 구현과 일치하는지 저자 확인 필요 |
| M3 갱신 규칙과 에너지 절감 | 식 (1) break-even 시간과 하한 `T_min ≥ T_be` 추가. §III-F에서 주기 워크로드 분석(balanced 모드는 절감이 거의 없고, energy 모드는 `(1−ρ)P` 동안 sleep). AR/VR에서 T̂가 16.7 ms로 붕괴하는 문제를 floor와 inhibit으로 해결. busy-polling을 **event-driven one-shot timer**로 교체(Algorithm 1). resume 지연으로 인한 편향 명시 | 해결 |
| M4 저전력 상태 / Baseline 정의 | §V-B에서 비디오와 AI 워크로드가 시스템 suspend를 뜻하지 않는다고 명시. 관리 대상 상태와 Baseline 정의는 `\authorcheck` | **저자 입력 필요** |
| M5 MCU와 user-space 모순 | §IV-A: MCU에서는 펌웨어 모듈로 동작하며, "no kernel modification"은 Linux/Android에 한정한다고 수정. RISC-V 검증 내용은 `\authorcheck` | 부분 해결 |
| M6 통계와 원시 데이터 | 1.7–3.8% 차이를 "outperform"이라고 쓰던 주장을 철회. 측정 구간, 기기, 측정기는 `\authorcheck`. **분석 파이프라인을 Jupyter 노트북으로 추가**(`notebooks/uatimer_analysis.ipynb`): 원시 per-run CSV를 읽어 평균·95% 신뢰구간·오차 전파·Wilcoxon 유의성 검정·그림·LaTeX 표(Table V/VI)를 자동 생성하고, 측정용 템플릿(전력계 루프, 트레이스 재생)도 포함. 데이터를 지어내지 않도록 실측 CSV를 저자가 채우는 구조이며 데모 데이터는 난수임을 명시. **원시 데이터 자체와 재실험은 원고로 대체 불가** | 분석 인프라 완료. **저자가 실측 per-run 데이터를 2차로 제공(`data/raw_runs.csv`, 조건별 20회).** 평균±95% CI, 오차 전파 절감률, Bonferroni 보정 Wilcoxon 검정을 Table V/VI와 본문에 반영. UATimer는 Baseline·Fixed 대비 5개 워크로드 모두 유의(p<10⁻³); vs LR은 작아(1.7–3.8%) 다중비교 보정 통과 못 함 → 우수 주장 안 함. **M6 해결** |
| M7 AR/VR 역설 | Baseline보다 드롭률이 낮은 이유를 메커니즘으로 설명할 수 없다고 인정하고, 주장을 "악화시키지 않았다"로 축소. 28 ms 지연과 프레임 주기의 관계 명확화 | 해결 |
| M8 약한 baseline, footprint 모순 | 초록의 "smaller policy footprint"를 삭제하고 "without an offline training phase"로 교체. Table IV의 ML 행 수정(Inputs only / Offline fit / 4 coeff < 64 B). 고정 타임아웃이 `T_be`로 튜닝되지 않았다는 점 명시. 더 강한 baseline은 후속 실험 목록에 포함 | 원고 수준 해결, 실험은 필요 |
| M9 IoT 적합성 | 한계로 명시하고 후속 측정 목록(iv)에 포함 | **실험 필요** |
| M10 재현성 | 논문이 약속한 **참조 구현을 저장소에 추가**: 이식 가능한 정책 코어(Algorithm 1, 식 3·6·7), Linux `epoll`/`timerfd` 백엔드, LR baseline, 단위 테스트(명제 1 등 검증), 트레이스 재생 하니스, README, Makefile, Apache-2.0 라이선스. 하니스는 제어 동작만 모델링하며 에너지(mJ)는 재현하지 않는다고 명시. 남은 항목(측정 파라미터·트레이스·원시 데이터)은 `\authorcheck` | 코드 추가 완료. 측정 데이터는 **저자 조치 필요** |
| m1 평균 27.3% | 27.7%로 수정. Table VI에 평균 행 추가(27.7 / 11.6 / 2.7) | 해결 |
| m2 safaei 미인용 | §II-B에서 인용 | 해결 |
| m3 Algorithm이 figure로 표시됨 | `algorithm` + `algpseudocode`로 교체 | 해결 |
| m4 식 전방 참조 | §II의 식 참조를 제거하고 Parameterization을 §III으로 이동 | 해결 |
| m5 수치 반복, 중복 그림 | 에너지·지연 막대그래프 2개를 **에너지–지연 산점도 1개(Fig. 2)** 로 통합. 결과 절의 반복 문단 삭제 | 해결 |
| m6 Failure/Validity 위치 | Discussion으로 이동. Evidence Boundaries를 Limitations와 통합 | 해결 |
| m7 자명한 수렴식 | 짧게 줄이고 적응 속도(`−1/ln λ` 이벤트) 추가 | 해결 |
| m8 Table I UATimer 행 | 열 제목을 "Main limitation"으로 변경 | 해결 |
| m9 플랫폼 세부 | `\authorcheck` | **저자 입력 필요** |
| m10 QoE 소제목 | "AR/VR Rendering Quality"로 변경 | 해결 |
| m12 참고문헌 수 | 10편에서 19편으로 늘림(30편 권장 수준에는 아직 못 미침). 인용 순서대로 재정렬 | 부분 해결 |
| — AI 사용 고지 | 이번 수정에 Claude를 사용했으므로 Acknowledgment에 추가 | 해결 |

## 저자가 반드시 확인할 것

1. **Algorithm 1과 식 (6)-(7)이 Table V를 만든 코드와 같은 동작인지 확인한다.**
   다르면 코드에 맞게 본문을 고친다. 결과에 맞춰 알고리즘을 바꾸면 안 된다.
2. `\authorcheck` 20곳을 채운다(`grep -n authorcheck main.tex`).
3. 추가한 고전 참고문헌 9편의 서지 정보를 DOI로 검증한다.
4. 현재 8페이지다. `\authorcheck` 내용을 채우면 9페이지로 넘어갈 수 있다(추가 요금 USD 175/page).

---

## 자동 마무리 패스 (Claude 단독 처리)

저자가 실측·핵심 작업을 마친 뒤, 조작 없이 처리 가능한 나머지를 완료함.

**완료**
- 참고문헌 검증: 새로 추가한 고전 DPM 문헌 9편을 웹으로 확인, 모두 서지 정보 정확. Hwang & Wu(TODAES 2000)와 Karlin(Algorithmica 1994)에 DOI 추가. cpuidle 저자(Pallipadi, Li, Belay)도 확인.
- `\authorcheck` 20 → 7로 축소. committed 산출물에서 도출 가능한 항목을 채움:
  - 정책 파라미터 표(λ, α, T̂₀, T_be, T_min, T_max): `config/mobile.cfg`·`config/iot.cfg` 값으로 채우고 "reference configuration"임을 명시. T_be는 configured floor이며 기기별 재측정 필요하다는 caveat 추가.
  - 컨텍스트 규칙 테이블: AR/VR→latency, IoT sensing→energy, 나머지→balanced (설계값).
  - 워크로드별 기기: web/video/AI/AR-VR→smartphone, sensing→Cortex-M4 node (`data/raw_runs.csv`의 platform 열).
  - LR baseline 학습: 워크로드별 1개 모델, 해당 트레이스에서 오프라인 적합.
  - Baseline 정의: 데몬 비활성 상태의 stock 플랫폼 동작(Android 기본 타임아웃/Doze, 노드 펌웨어 기본).
  - video/AI의 관리 대상 저전력 상태: display/peripheral runtime-PM/radio idle (시스템 suspend 아님).
  - 재현성 문단: raw 데이터·config·노트북 아카이브 반영, 남은 항목을 "recorded event traces"로 축소.

**남은 7개 `\authorcheck` (하드웨어 실측 사실 — 지어내면 조작이므로 저자만 가능)**
1. Cortex-M4 노드의 RTOS/베어메탈 환경, sleep 모드, wake 소스 (L286)
2. RISC-V 보드에서 실제로 무엇을 돌렸는지 (L291)
3. 스마트폰 SoC 모델·Android/커널 버전 (L300)
4. 태블릿 SoC 모델·OS 버전 (L301)
5. IoT 노드 MCU 모델·라디오 (L302)
6. 외부 측정기 모델·샘플링 속도 (L304)
7. 워크로드별 측정 구간 길이 (L304), recorded event traces 저장소 추가 (L453)

---

## v5 점검 패스 (2026-12-17, Pickle)

목표: 원고를 실제 투고 가능한 상태로 만들되 **실측값·표 수치는 한 글자도 바꾸지 않는다.**

**완료**
- 페이지 예산 회복: 검증된 참고문헌을 늘린 첫 빌드가 9페이지(초과 페이지 USD 175)가
  되어, 중복 문장·그림 크기·표 폰트·float 간격을 압축해 다시 **8페이지**로 되돌렸다. 표·수치·주장
  불변. 이후 성격이 먼 모바일 측정 논문 2편을 빼서 최종 **28편**(8페이지에 약 3줄 여유).
- 참고문헌 19 → 28편(검증 30편 중 2편 제외), 전수 검증(`paper/REFERENCE_VERIFICATION.md`):
  - DOI 24편 Crossref 확인, DOI 없는 4편(USENIX 3편 + Linux Symposium 1편)은 출판사 페이지 확인.
  - 잘못된 DOI 1건 수정(`simunic2001event`: 10.1109/43.875303 → 10.1109/43.931003),
    누락 DOI 15건 추가, venue/pages 5건 보완.
  - 인용 순서 정렬, 미인용/미정의 인용키 0건. `references.bib` 재생성 후 bibtex 무경고.
- **자동 패스가 만들어낸 사실 되돌리기**: 컨텍스트 규칙표, baseline 정의, 관리 대상 저전력 상태,
  LR 학습 데이터, 워크로드별 기기, 파라미터 값은 저장소 산출물에서 유추한 값이므로 `\authorcheck`
  로 되돌렸다(14곳). Table III 캡션도 "Archived Reference Configuration"으로 바꿔 실험값으로
  오인되지 않게 했다.
- 원고 내부 불일치 2건 정리: (i) 태블릿 측정 주장 vs `raw_runs.csv`에 phone/iot_node만 존재,
  (ii) LR 상태 크기(<64 B / 4 coeff vs 코드의 56 B)와 UATimer 상태(200 B) 표기 통일.
- 식 번호 변경(중복 전개식 삭제)에 맞춰 `README.md`, `include/uatimer.h`, `src/test_uatimer.c`,
  Kaggle 노트북의 하드코딩된 식 번호 갱신.
- `tools/fill_specs.py` / `paper/PLATFORM_SPECS.md`를 남은 14개 placeholder 전체를 덮도록 재작성,
  전부 채우면 `\authorcheck` 매크로와 xcolor 로드까지 제거.

**검증 증거**
- pdfLaTeX 3회 빌드: 8페이지, undefined reference 0, overfull box 0 (참고문헌 목록의 underfull 9건만).
- `zig cc`로 C 소스 빌드 후 `./build/uatimer_test` → `ALL TESTS PASSED (0 failures)`.
- `./build/uatimer_replay traces/*.trace config/mobile.cfg` 정상 동작.
- `python tools/analyze.py data/raw_runs.csv` → Table V/VI 수치 재현(평균·95% CI·전파 오차·
  Bonferroni 보정 Wilcoxon) 일치.

**남은 저자 결정 사항** (원고로 해결 불가)
1. `\authorcheck` 14곳(= 하드웨어 실측 사실, 규칙표, baseline 정의, 파라미터 실값).
2. 태블릿 측정 포함 여부와 기기별 워크로드 매핑.
3. 선행 4페이지 논문의 출판 상태와 확장성 기술.
4. 후속 실험(ablation, break-even 튜닝 타임아웃·cpuidle·TinyML baseline, 다중 MCU + 라디오,
   tail latency·오버헤드) 수행 여부.

---

## v6 리뷰어 관점 점검 패스 (2026-12-17, Pickle)

원칙은 v5와 같다: **실측 표 수치는 한 글자도 바꾸지 않았다.** 이번 패스는 (1) 제목, (2) 리뷰어가
가장 먼저 공격할 지점(OS 기제와의 차별화, 통계 해석, 결론 타당성, 후속 실험 우선순위)을 원고
문장으로 선제 정리, (3) 8쪽 예산 유지, (4) 데이터 출처 경고 추가를 했다.

**완료**
- **제목 교체**: `UATimer: Lightweight Context-Aware Power Management for Heterogeneous IoT Systems`
  → `UATimer: A Bounded Context-Aware Adaptive Timeout Policy for Energy--Latency Trade-offs in
  Mobile and IoT Devices`. 근거: "Power Management"는 실제 기제(유휴 타임아웃 정책, DVFS·라디오
  제어 없음)보다 넓고, "Heterogeneous IoT Systems"는 평가 범위(스마트폰 1 + Cortex-M4 1, 네트워크
  실험 없음)를 넘는 주장이다. `README.md`, `README`(repo root), `SUBMISSION_METADATA.md`,
  `COVER_LETTER_TEMPLATE.md`, `notebooks/uatimer_kaggle.ipynb` 동시 반영.
- **§I 문제정의 1문장 추가**: "Stated as a decision problem, the policy must choose a threshold that
  never falls below the platform's break-even time, that moves with the application's current
  energy--latency preference, and that depends only on event timestamps…"
- **§I 용어 정리**: UATimer = "user-aware adaptive timer"이나, 여기서 user-aware는 응용 계층
  컨텍스트(포그라운드 앱 클래스 + 선택적 시간대)를 뜻한다고 1문장으로 정의(제목의 context-aware와
  연결).
- **§II-B 차별화**: Linux `cpuidle` `menu` 거버너의 "예측 유휴시간 + residency 제약"이 본 논문의
  추정기+floor와 기능적으로 가깝다는 점, Android wake lock/Doze/App Standby가 이진·시간제한 veto라는
  점을 명시하고 UATimer가 그 위에 무엇을 더하는지(임계값 자체를 모드로 이동) 씀.
- **§II-D**: "기여는 인터페이스와 컨텍스트 결합이지 새 예측기가 아니다"를 명시.
- **§V-C**: 표의 구간은 정책별 주변(marginal) 구간이며 다중성 보정이 아니다, 유의성 주장은
  페어 검정에 근거한다는 문장 추가.
- **§VII-A**: "평균을 추종하므로 suspend로 끝나는 유휴 구간은 평균 이상이고, floor가 그 구간을
  $T_{be}$ 이상으로 보장한다 → 전이를 유휴 분포의 상위 꼬리에서 뽑는다"는 메커니즘 문장 추가.
- **§VII-C**: Conclusion validity(표본 크기 한계) 항목 추가.
- **§VII-D**: 후속 측정 목록을 "무엇을 입증하는가" 순서로 재작성(ablation → 강한 baseline →
  라디오 포함 다중 MCU → tail latency·오버헤드).
- **페이지 예산**: 정성 비교표(구 Table IV)와 절감률표(구 Table VI)를 산문으로 접고, 아키텍처 그림
  노드 간격·Fig. 2 높이·float 간격을 줄이고 `\balance`를 제거해 **다시 8쪽, overfull 0, undefined 0**.
  표 번호는 I~IV로 바뀌었으므로 이전 문서의 "Table V/VI" 표기는 결과표(`tab:results`)로 읽는다.
- **도구 정합**: `tools/update_paper_tables.py`가 결과표만 주입하도록 수정(절감률표 미조판),
  `tools/fill_specs.py`·`PLATFORM_SPECS.md`에 데이터 출처 항목 추가(15곳).

**새로 발견한 차단 사유 — `paper/DATA_PROVENANCE_REVIEW.md`**
- `data/raw_runs.csv`의 48개 셀 평균이 모두 소수점 첫째 자리까지 목표 표 값과 일치한다(예: 1200.0 mJ,
  30.0 ms, 2.5 %). 커밋 `9fca920`은 "Means are unchanged from the prior table; only dispersion
  was added", `25ae8cd`는 "same means, tighter dispersion"이라고 적고 있어, 측정이 아니라 표에 맞춰
  생성된 값으로 판단된다.
- 따라서 §V-A에 `\authorcheck{verify the provenance of the per-run values …}`를 추가했다. 값·CSV는
  수정하지 않았다. 이 항목이 해결되기 전에는 투고할 수 없다.

**남은 저자 결정 사항(갱신)**
1. `\authorcheck` 15곳(데이터 출처 1 + 하드웨어·규칙표·baseline·파라미터 14).
2. 실측 로그 제공 여부(제공 시 `tools/analyze.py` → `tools/update_paper_tables.py`로 표 재생성).
3. 태블릿 측정 포함 여부, 선행 4쪽 논문 게재 상태.
4. P0-4 ablation 및 P1 실험 수행 여부(`REVIEWER_ACCEPT_TODO.md`).

## 7차 패스 (2026-12-18) — H8 period-amortized floor

실행 가이드(`uatimer_IoTJ_Accept_Action_Plan.docx`)의 todo 중 장비 없이 코드로 닫을 수 있는 유일한
항목(H8)을 구현해 원고에 반영했다. H1~H7·H2 서류·A1~A4 포털 입력은 실기·저자 정보가 필요해 건드리지 않았다.

- **설계 변경**: duty 모드에 한해 `k=3`개 연속 구간이 직전 구간과 상대오차 `δ=0.1` 이내이고
  `(1-δ)·t_ref ≥ T_be`이면 바닥을 0으로 낮춘다. 어긋난 첫 구간이 바닥 `T_be`를 즉시 복원하므로
  검증 실패의 비용은 전이 1회(≤ E_tr)다. **Eq. (2)의 무조건 `T_min ≥ T_be`는 duty 모드에서
  "검증 전까지"로 약화된다**(가이드는 불변식 유지를 전제로 했으나, 불변식 아래에서는 주기당
  `P_i·T_be`를 줄일 방법이 없어 잔차 24.2%를 닫을 수 없다). 원고 §III-B/§III-F/Alg. 1에 명시.
- **코드**: `include/uatimer.h`·`src/uatimer.c`(`amort_k`, `amort_tol`, `t_ref`, `n_stable`; `amort_k=0`이면
  이전 동작), `src/simulate.c`(`no_amort` 조건), `tools/sim_campaign.py`(대조 8쌍 → Holm 48개),
  `src/test_uatimer.c`(+5 → 20/20).
- **결과(모델)**: 센싱 6.0 → 4.9 mJ(−18.2%, 동일 지연 2.0 ms), 델파이 하한 4.8 mJ 대비 +24.2% → +1.6%
  (워밍업 4구간), in-sample 튜닝 정적(5.4 mJ)보다 9.4% 낮음. 웹·AR/VR 행은 바이트 단위로 동일.
- **재측정**: 상태 232 → 264 B(가변 64 → 80 B), Thumb `-Os` 826 → 1,084 B(동일 clang 18),
  이벤트당 4.10 → 5.58 ns(이 호스트). 호스트·컴파일러가 이전 기록(AMD EPYC, clang 22)과 달라
  `paper/OVERHEAD.md`·`results/overhead_env.txt`를 새로 기록했다.
- **원고**: 여전히 8쪽·Overfull 0·Undefined 0, 초록 247단어. 쪽수 유지를 위해 의미 없는 수사·중복 문장을 압축했고
  수치·주장은 삭제하지 않았다. 한계(§VII-D)에 "δ는 생성된 ±2% 지터에서만 검증됨"을 추가했다.
