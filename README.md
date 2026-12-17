# UATimer

Reference implementation and evaluation harness of **UATimer**, the bounded
adaptive idle-timeout policy described in *"UATimer: A Bounded Adaptive
Idle-Timeout Policy for Energy–Latency Trade-offs on Mobile and IoT Devices"*
(manuscript in [`paper/`](paper/)).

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
| Unit tests for the paper's stated properties | ✅ `src/test_uatimer.c` |
| Synthetic (modeled) power profiles used by the simulator | ✅ `data/synthetic_profiles/` |
| Campaign driver → every table and figure of the paper | ✅ `tools/sim_campaign.py` |
| **Hardware measurements (Monsoon HVPM, phone, MCU)** | ❌ not in this repo, and not in the paper |

> **Every number in the paper is a simulation output.** The traces are synthetic
> (`tools/gen_trace.py`, seeded), the power profiles are synthetic and modeled to
> hit target energies (`data/synthetic_profiles/README.md`), and the low-power-state
> constants are modeled platform assumptions (`paper/PLATFORM_SPECS.md`). No
> device was measured. The previous version of this project reported per-run
> "measurements"; that dataset was found not to be measurement data, has been
> moved to `data/deprecated/`, and none of its numbers appear in the manuscript
> any more (`paper/DATA_PROVENANCE_REVIEW.md`).

## Build and run

`cc` (or any C11 compiler; `python3 -m ziglang cc` works where no system compiler
is installed):

```sh
make all        # core, unit tests, policy replay, ablation replay, simulator
make test       # unit tests (EWMA convergence, mode order, floor, inhibit, rho_m = 0 duty mode)
```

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
| 4 | `tools/sim_campaign.py --runs 20` | `results/sim_runs.csv`, `sim_summary.csv`, `sim_ablation.csv`, `sim_sensitivity.csv`, `sim_param_sweep.csv`, `sim_sensing_comparison.csv`, `sim_mislabelled_context.csv`, `results/table_*.tex`, `results/fig_tradeoff.tex` (copied into `paper/`) |

Policy overhead is measured separately, because it needs no trace and no campaign:

```sh
tools/measure_overhead.sh     # -> results/overhead.csv, results/overhead_env.txt
```

Rebuild the PDF afterwards:

```sh
cd paper && pdflatex main.tex && pdflatex main.tex
```

## Using the policy in an application

```c
#include "uatimer.h"

ua_config_t cfg;
ua_config_default(&cfg);          /* Table I weights + placeholder timing */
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
- **Table I** operating modes and weights → `ua_config_default()`
- **Table III** clairvoyant bounds → `run_oracle()` / `run_oracle_dm()` in `src/simulate.c`
- **Eq. (7)** energy accounting → `account()` in `src/simulate.c`
- **Algorithm 1** event-driven control → `ua_on_event`/`ua_set_mode`/`ua_on_expiry`
- **Proposition 1** mode ordering → checked in `src/test_uatimer.c`
- **Tables I–IV, Fig. 2** → `results/` and `paper/` (generated)

## Repository layout

```
config/            sim_*.cfg (generated), legacy example configs
data/              synthetic_profiles/ (modeled), deprecated/ (withdrawn table)
include/ src/      policy core, Linux layer, replay, ablation, simulator, tests
notebooks/         legacy analysis notebooks (withdrawn pipeline)
paper/             main.tex, generated tables/figures, provenance and review docs
results/           simulation outputs that the paper reads
tools/             profile verification, config builder, trace generator, campaign,
                   overhead measurement (overhead.c, elf_size.py, measure_overhead.sh)
tools/legacy/      withdrawn hardware-pipeline tools (see its README)
```

## Running the older demos

`make demo` regenerates four illustrative traces and replays them through
`build/uatimer_replay` (policy counts only, no energy). `make ablate` runs the
policy-level ablation replay used by `paper/ABLATION_PROTOCOL.md`. Neither writes
any number that the paper reports.

## License

Apache-2.0. See [`LICENSE`](LICENSE).
