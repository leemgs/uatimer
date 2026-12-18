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
core to objects for the host and for a Cortex-M4 (`-target thumbv7em-none-eabi`,
`-mcpu=cortex_m4`), and reads the ELF section headers with `tools/elf_size.py` — `size` and
`readelf` are not installed in every build environment, including the one used here.

## Result on the recording host (2026-12-18, with the period-amortized floor)

Host: Linux x86_64, Intel Xeon (2.1 GHz nominal), 4 vCPU, `clang 18.1.3`, `-std=c11 -O2`. The
2026-12-17 numbers (232 B, 3.73 ns, 1,288 B / 880 B) came from another host and compiler
(AMD EPYC, `clang 22.1.8`) and are not comparable. On this host, before the amortized floor the
same benchmark gave 232 B, 4.10 ns per event and 1,302 B / 826 B of Thumb (`-O2` / `-Os`).

| Quantity | Value |
|---|---|
| `sizeof(ua_timer_t)` (full policy state, incl. configuration) | **264 B**, of which 80 B is mutable |
| `sizeof(ua_config_t)` (four-mode configuration) | 184 B |
| `sizeof(ua_mode_cfg_t)` (one mode) | 32 B |
| `sizeof(lr_predictor_t)` (LR baseline state) | 56 B |
| Per event, UATimer (`ua_on_event` + `ua_effective_threshold`) | **5.58 ns** median (4.68 ns best; 9 rounds × 2,000,000 events) |
| Per event, LR baseline (`lr_predict` + `lr_observe`) | 5.02 ns median (4.19 ns best) |
| Per context change (`ua_set_mode`) | 3.01 ns |
| Empty benchmark loop (to be subtracted) | 1.15 ns |
| Policy core object, Cortex-M4, `-O2` | **1,270 B** `.text`, 0 B data |
| Policy core object, Cortex-M4, `-Os` | **1,084 B** `.text`, 0 B data |
| Policy core object, x86-64, `-O2` | 1,222 B `.text` + 120 B `.rodata` |
| LR baseline object, x86-64, `-O2` | 1,456 B `.text` + 32 B `.rodata` (includes the offline OLS fitter, which does not run on the device) |

At the host's 2.1 GHz nominal clock, 5.58 ns is about twelve cycles per event; this conversion
is a reading aid, not a measurement claim for any particular core.

## What these numbers do and do not support

- **Do** support: constant, small work per event; a policy state that fits a few hundred bytes of
  RAM next to application buffers; a code size in the low kilobytes of flash, i.e. about 1 KB with
  `-Os` on a Cortex-M4.
- **Do not** support: a cycle count for a specific MCU (no MCU was run), the cost of the actual
  suspend/resume path (callbacks are disabled in the timing loop by design — that cost belongs to
  the platform, not to the policy), or the cost of the context rule table (it lives in the caller,
  see the header comment in `include/uatimer.h`).
- The timing is a host CPU with a large out-of-order window and 5.6 ns is at the level where
  branch prediction dominates; treat the value as "a few nanoseconds on a modern application
  processor", which is what Section IV-A says.
