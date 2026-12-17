# Policy overhead: what was measured, on what, and how to reproduce it

Everything here is produced by the released sources on a **host machine**. No MCU was run, no
power meter was attached, and no firmware image was measured. The point of the numbers is to
replace the adjective "lightweight" in the manuscript with quantities a reviewer can check.

- Numbers: `results/overhead.csv`
- Environment (compiler, target, CPU, kernel, exact commands, per-object sizes): `results/overhead_env.txt`
- Harnesses: `tools/overhead.c`, `tools/elf_size.py`, `tools/measure_overhead.sh`
- Manuscript: Section IV-A (state size, code size, per-event cost, and the limits of the claim)

## Reproduce

```sh
git clone https://github.com/leemgs/uatimer.git && cd uatimer
tools/measure_overhead.sh                      # uses cc if present, else python3 -m ziglang cc
tools/measure_overhead.sh "cc -m32"            # any other compiler/target string
```

The script compiles and runs `tools/overhead.c` (state sizes and timing), compiles the policy
core to objects for the host and for a Cortex-M4 (`-target thumb-freestanding-eabi`,
`-mcpu=cortex_m4`), and reads the ELF section headers with `tools/elf_size.py` — `size` and
`readelf` are not installed in every build environment, including the one used here.

## Result on the recording host (2026-12-17)

Host: Linux x86_64, AMD EPYC 9R45 (2.6 GHz nominal), 4 vCPU, `clang 22.1.8` through
`python3 -m ziglang cc`, `-std=c11 -O2`.

| Quantity | Value |
|---|---|
| `sizeof(ua_timer_t)` (full policy state, incl. configuration) | **232 B**, of which 64 B is mutable |
| `sizeof(ua_config_t)` (four-mode configuration) | 168 B |
| `sizeof(ua_mode_cfg_t)` (one mode) | 32 B |
| `sizeof(lr_predictor_t)` (LR baseline state) | 56 B |
| Per event, UATimer (`ua_on_event` + `ua_effective_threshold`) | **3.73 ns** median (3.65 ns best; 9 rounds × 2,000,000 events) |
| Per event, LR baseline (`lr_predict` + `lr_observe`) | 4.25 ns median (4.20 ns best) |
| Per context change (`ua_set_mode`) | 1.80 ns |
| Empty benchmark loop (to be subtracted) | 0.12 ns |
| Policy core object, Cortex-M4, `-O2` | **1,288 B** `.text`, 0 B data |
| Policy core object, Cortex-M4, `-Os` | **880 B** `.text`, 0 B data |
| Policy core object, x86-64, `-O2` | 1,239 B `.text` + 48 B `.rodata` |
| LR baseline object, x86-64, `-O2` | 1,327 B `.text` + 24 B `.rodata` (includes the offline OLS fitter, which does not run on the device) |

At the host's 2.6 GHz nominal clock, 3.73 ns is fewer than ten cycles per event; this conversion
is a reading aid, not a measurement claim for any particular core.

## What these numbers do and do not support

- **Do** support: constant, small work per event; a policy state that fits a few hundred bytes of
  RAM next to application buffers; a code size in the low kilobytes of flash, i.e. below 1 KB with
  `-Os` on a Cortex-M4.
- **Do not** support: a cycle count for a specific MCU (no MCU was run), the cost of the actual
  suspend/resume path (callbacks are disabled in the timing loop by design — that cost belongs to
  the platform, not to the policy), or the cost of the context rule table (it lives in the caller,
  see the header comment in `include/uatimer.h`).
- The timing is a host CPU with a large out-of-order window and 3.7 ns is at the level where
  branch prediction dominates; treat the value as "a few nanoseconds on a modern application
  processor", which is what Section IV-A says.
