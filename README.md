<p align="center">
  <img src="assets/repo-logo.svg" alt="uatimer logo" width="100%">
</p>

# UATimer

Reference implementation and evaluation harness of **UATimer**, the break-even-bounded
adaptive idle-timeout policy described in *"UATimer: competitive regime boundaries, memory-bounded
regret and a 264-byte deterministic idle-timeout core for embedded hardware/software co-design"*
(manuscript in [`paper/`](paper/), prepared for Elsevier *Microprocessors and Microsystems* (MICPRO)
after the JSA desk reject `JSA-D-27-00011` and the IEEE IoT-J desk reject `IoT-81582-2026`; r3 adds
theorems, sanitizer fuzzing, public measured traces and a memory-regret Pareto study).

UATimer is a portable power-management **policy layer**. It keeps an
exponential-average estimate of recent idle intervals, scales that estimate per a
context-selected operating mode, clips it to a platform break-even floor and an
upper bound, and exposes an inhibit flag for latency-critical sessions. The four
shipped modes are duty-cycled sensing ($\rho_m=0$: suspend at the floor), energy-
conservative, balanced and latency-critical (inhibit); the duty-cycled mode is the
$\alpha\to1$ limit of the mode scale and is what the context rule table selects for
regular, long idle gaps such as periodic sensing. The policy core contains no
OS-specific code; a thin platform layer supplies event timestamps and performs the
actual low-power transition.

## What is, and is not, in this repository

| Item | Status |
|---|---|
| Portable policy core (Algorithm 1; Eqs. 3, 5, 6) | ✅ `src/uatimer.c`, `include/uatimer.h` |
| Linux `epoll`/`timerfd` backend | ✅ `src/platform_linux.c` |
| Lightweight linear-regression baseline (§IV-C) | ✅ `src/lr_baseline.c` |
| Trace-driven functional harness (policy counts) | ✅ `src/replay.c` |
| Policy-level ablation replay | ✅ `src/ablate.c` |
| **Energy/delay simulator behind the paper's tables** | ✅ `src/simulate.c` |
| **Clairvoyant bounds (oracle, oracle at the same delay)** | ✅ `src/simulate.c --only oracle\|oracle_dm`, Table III |
| **Hyperparameter sweep (λ, α) over the real policy core** | ✅ `tools/sim_campaign.py` → `results/sim_param_sweep.csv` |
| **Measured policy overhead (state, code size, ns per event)** | ✅ `tools/overhead.c`, `tools/elf_size.py`, `tools/measure_overhead.sh` → `paper/OVERHEAD.md` |
| **Delay/sleep-duration distributions (model level, §VI-A)** | ✅ `src/simulate.c` → `results/sim_tail_delay.csv`, checked by `tools/verify_tail_delay.py` |
| **Amortized-floor jitter robustness, 0–30 % (§VI-C)** | ✅ `tools/amort_jitter_sweep.py` → `results/sim_jitter_robustness.csv`, checked by `tools/verify_amort_jitter.py` |
| **Break-even misspecification, wake-latency, suspend-power ($P_s$) and modeled tail-energy sweeps (JSA revision)** | ✅ `tools/robustness_sweep.py` → `results/sim_breakeven_misspec.csv`, `results/sim_state_sensitivity.csv`; verified by `tools/verify_robustness.py` |
| **Fair baselines: re-armed LR, LR + $T_{be}$ floor, adaptive spin-down (and the earlier single-shot LR)** | ✅ `src/simulate.c` (`lr`, `lr_floor`, `spin`, `lr_oneshot`), `tools/sim_campaign.py` → `results/sim_runs.csv`, Table 5 |
| **Item-by-item delta to the preliminary letter [22]** | ✅ `paper/main.tex` §1, Table 1 (`tab:delta23`) |
| **Adversarial / regime-shift trace suite (7 families × 20 seeds)** | ✅ `tools/adversarial_sweep.py` → `traces/adversarial/`, `results/sim_adversarial*.csv`; verified by `tools/verify_adversarial.py` |
| **Compiler-flag sweep + loop-free static path verification** | ✅ `tools/core_analysis.py` → `results/core_flags.csv`, `results/core_static_paths.csv`, `results/core_static_functions.csv`; verified by `tools/verify_core_analysis.py` |
| **JSA tables (delta, misspecification, state, adversarial, flags, context)** | ✅ `tools/make_jsa_tables.py` → `paper/table_jsa_*.tex` |
| **Provenance check on a power log (synthetic vs measured)** | ✅ `tools/check_log_provenance.py` |
| **Real-time Linux OS testbed runner** (`timerfd`/`epoll`, `CLOCK_MONOTONIC`, `getrusage`, RAPL/cpuidle telemetry when present) | ✅ `src/realtime.c` → `build/uatimer_realtime` |
| **Measured Linux OS testbed campaign** (3 workloads × 3 traces × 6 policies, wake-up jitter/residence/CPU/RSS vs. simulator) | ✅ `tools/hw_bench/run_linux_os_testbed.py` → `results/linux_os_testbed.csv`, verified by `tools/hw_bench/verify_os_testbed.py` |
| **Hardware/OS experiment harness** (Linux cpuidle baseline, Android ADB replay, Monsoon/PPK2 scalar extraction, paper-table calibration diff) | ✅ `tools/hw_bench/` (`make hw-test`) |
| **PDF layout check (print area, page ceiling, column gutter)** | ✅ `tools/check_pdf_layout.py` (PyMuPDF; `--single-column` for the elsarticle preprint) |
| Unit tests for the paper's stated properties | ✅ `src/test_uatimer.c` |
| Synthetic (modeled) power profiles used by the simulator | ✅ `data/synthetic_profiles/` |
| Campaign driver → every table and figure of the paper | ✅ `tools/sim_campaign.py` |
| **Hardware power measurements (Monsoon HVPM, phone, MCU)** | ❌ not in this repo, and not in the paper (the Linux OS testbed measures OS timer behaviour, not mW/mJ) |

> **Every energy/delay number in the paper is a simulation output; the OS testbed numbers are measured-but-not-power metrics.** The traces are synthetic
> (`tools/gen_trace.py`, seeded), the power profiles are synthetic and modeled to
> hit target energies (`data/synthetic_profiles/README.md`), and the low-power-state
> constants are modeled platform assumptions (`paper/PLATFORM_SPECS.md`). No
> device power (mW/mJ) was measured. Section VI-D additionally reports measured
> Linux OS wall-clock testbed values (timerfd wake-up jitter, active-wait vs.
> sleep residence, CPU time, RSS; `results/linux_os_testbed.csv`) — those are
> real host-OS measurements of the control logic, not hardware power or hardware
> suspend latency. The previous version of this project reported per-run
> "measurements"; that dataset was found not to be measurement data, has been
> moved to `data/deprecated/`, and none of its numbers appear in the manuscript
> any more (`paper/DATA_PROVENANCE_REVIEW.md`).

## Requirements

- A C11 compiler (`cc`; `python3 -m ziglang cc` works where no system compiler is
  installed) and `make`. The Linux `epoll`/`timerfd` backend is enabled
  automatically on Linux (`-DUA_HAVE_LINUX`).
- Python 3 (standard library) for the tools. `tools/sim_campaign.py` (step 4 of
  `make simulate`) needs **SciPy** for the Wilcoxon tests; `tools/run_ablation.py`
  needs NumPy and SciPy; `tools/check_pdf_layout.py` (`make layout`, last step of
  `make hw-test`) needs **PyMuPDF**.
- `pdflatex` to rebuild the manuscript.

A Korean copy-paste run guide is in [`RUN_GUIDE.md`](RUN_GUIDE.md).

## Build and run

```sh
make all        # core, unit tests, policy replay, ablation replay, simulator, realtime runner
make test       # core unit tests + offline configuration-reader regression tests
make jsa-extras # JSA revision: robustness + adversarial + core-analysis sweeps and their verifiers
make hw-test    # hardware/OS harness: real-time smoke replay, hw_bench unittests, OS testbed check, C tests, PDF layout
make os-testbed # regenerate results/linux_os_testbed.csv (real Linux timerfd/epoll replays, ~3-4 min)
make verify-os-testbed  # re-check the committed results/linux_os_testbed.csv
make realtime   # wall-clock replay of one sensing trace through every policy -> results/rt_sensing_*.csv
make layout     # PDF layout gate on paper/main.pdf (PyMuPDF)
make clean      # remove build/
```

Replay, ablation and simulation configurations use one key/value pair per
line; blank lines and lines beginning with `#` are ignored. An explicitly
provided replay/ablation config file that cannot be opened is an error.

Binaries are written to `build/` (`uatimer_replay`, `uatimer_test`, `uatimer_ablate`,
`uatimer_simulate`, `uatimer_realtime`).

Reproduce the paper end to end:

```sh
make simulate   # profiles verification -> configs -> traces -> campaign -> tables/figures
```

`make simulate` runs, in order:

| Step | Script | Output |
|---|---|---|
| 1 | `tools/verify_profiles.py` | `results/synthetic_profile_validation.csv` |
| 2 | `tools/build_sim_configs.py` | `config/sim_{web,arvr,sensing}.cfg`, `results/sim_parameters.csv` |
| 3 | `tools/gen_trace.py --campaign --runs 20 --seed 2026` | `traces/campaign/*.trace`, `index.csv` |
| 4 | `tools/sim_campaign.py --runs 20` | `results/sim_runs.csv`, `sim_summary.csv`, `sim_ablation.csv`, `sim_sensitivity.csv`, `sim_param_sweep.csv`, `sim_tail_delay.csv`, `sim_sensing_comparison.csv`, `sim_mislabelled_context.csv`, `results/table_*.tex`, `results/fig_tradeoff.tex` (copied into `paper/`); `tools/verify_tail_delay.py` cross-checks the distribution file against the per-run rows |
| 5 | `tools/amort_jitter_sweep.py` + `tools/verify_amort_jitter.py` | `results/sim_jitter_robustness.csv` (0–30 % jitter, 20 traces per level) and its re-run check |
| 6 | `tools/battery_projection.py` | `results/battery_projection.csv` (CR2032 projection from the sensing runs) |

Policy overhead is measured separately, because it needs no trace and no campaign:

```sh
tools/measure_overhead.sh     # -> results/overhead.csv, results/overhead_env.txt
```

Rebuild the PDF afterwards (the manuscript is Elsevier `elsarticle` with a BibTeX bibliography in
`paper/references.bib`, style `elsarticle-num`):

```sh
cd paper && pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

The JSA revision adds:

```sh
make jsa-extras   # or individually: make robustness; make adversarial; make core-analysis
python3 tools/make_jsa_tables.py   # regenerates paper/table_jsa_*.tex from results/*.csv
```

## Checking the provenance of a power log

`tools/check_log_provenance.py` takes a CSV log with `timestamp_s` and `power_mw`
columns and reports whether it carries the construction-level signature of this
repository's synthetic profiles. It exists so that a modeled series cannot drift
back into a paper or a dataset as a measured one.

```sh
tools/check_log_provenance.py LOG.csv            # verdict, evidence, flags
tools/check_log_provenance.py --sweep LOG.csv    # how far each cue sits from its threshold
tools/check_log_provenance.py --json LOG.csv     # machine-readable
```

Exit status is 1 when a log is rejected, 0 when no synthetic evidence is found,
2 on error. The structural cues (share of power variance above 5 Hz; sign of the
lag-1 autocorrelation of first differences) use no metadata and no absolute power
level; the design-target cue compares the window integral with the documented
profile energies, and the mobile-power cue is reported on its own axis so that
the domain-size shortcut cannot be mistaken for a structural result. Section 7.3
of the manuscript reports the 12-case check this tool was evaluated on; the case
data itself is third-party measured data with unconfirmed licences and is not
redistributed here.

## Using the policy in an application

```c
#include "uatimer.h"

ua_config_t cfg;
ua_config_default(&cfg);          /* mode weights (Section III-D) + placeholder timing */
cfg.lambda = /* platform value */;
cfg.t_be   = /* break-even from Eq. (1) */;

ua_timer_t t;
ua_platform_t plat = { my_suspend, my_arm, my_cancel, my_ctx };
ua_init(&t, &cfg, now_ms());

/* on each user/sensor/network event: */
ua_on_event(&t, &plat, now_ms());

/* when the context changes (rule-table lookup lives in your code): */
ua_set_mode(&t, &plat, UA_MODE_LATENCY);
/* periodic sensing: suspend at the break-even floor, rho_m = 0 */
ua_set_mode(&t, &plat, UA_MODE_DUTY);

/* when the armed one-shot timer fires: */
ua_on_expiry(&t, &plat, now_ms(), /*has_pending=*/false);
```

On Linux, `ua_linux_run()` in `src/platform_linux.c` wires this up with `epoll`
and `timerfd`. On a microcontroller, provide the three `ua_platform_t` callbacks
over the vendor timer and sleep interfaces; the policy core compiles unchanged.

## Mapping to the manuscript

- **Eq. (3)** exponential-average update → `ua_on_event()`
- **Eqs. (5)–(6)** `T_eff = clip(rho_m * T_hat, T_min, T_max)`, `rho_m = 1 + alpha_m (w_D - w_E)`, with `rho_m = 0` for `UA_MODE_DUTY` → `ua_effective_threshold()`, `ua_mode_scale()`, `immediate` in `ua_mode_cfg_t`
- **Eq. (1)/(2)** break-even floor → enforced in `ua_effective_threshold()`
- **Section 3.4** operating modes and weights → `ua_config_default()`
- **Table 1** modeled platform parameters → `config/sim_*.cfg`
- **Table 5** clairvoyant bounds → `run_oracle()` / `run_oracle_dm()` in `src/simulate.c`
- **Eq. (7)** energy accounting → `account()` in `src/simulate.c`
- **Algorithm 1** event-driven control → `ua_on_event`/`ua_set_mode`/`ua_on_expiry`
- **Proposition 1** mode ordering → checked in `src/test_uatimer.c`
- **Tables 1, 4, 7–10, Fig. 1–2** → `results/` and `paper/` (generated)

## Repository layout

```
config/            sim_*.cfg (generated), legacy example configs (mobile.cfg, iot.cfg)
data/              synthetic_profiles/ (modeled), deprecated/ (withdrawn table),
                   raw_runs_TEMPLATE.csv for a future hardware campaign
include/ src/      policy core, Linux layer, replay, ablation, simulator, tests
notebooks/         legacy analysis notebooks (withdrawn pipeline)
paper/             main.tex, generated tables/figures, provenance and review docs
results/           simulation outputs that the paper reads
tools/             profile verification, config builder, trace generator, campaign,
                   overhead measurement (overhead.c, elf_size.py, measure_overhead.sh),
                   JSA sweeps (robustness_sweep.py, adversarial_sweep.py, core_analysis.py,
                   verify_*.py, make_jsa_tables.py)
tools/hw_bench/    Linux OS testbed orchestrator + verifier, Linux cpuidle baseline script,
                   Android ADB replay script, HVPM/PPK2 scalar extraction and calibration diff
                   (see tools/hw_bench/README.md)
tools/legacy/      withdrawn hardware-pipeline tools (see its README)
traces/campaign/   tracked campaign traces (seeds in index.csv); other traces/*.trace are ignored
```

`.env` and `data/raw_runs.csv` are git-ignored.

## Running the older demos

`make demo` regenerates four illustrative traces and replays them through
`build/uatimer_replay` (policy counts only, no energy). `make ablate` runs the
policy-level ablation replay used by `paper/ABLATION_PROTOCOL.md`. Neither writes
any number that the paper reports.

## License

Apache-2.0. See [`LICENSE`](LICENSE).
