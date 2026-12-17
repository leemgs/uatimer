# Synthetic (modeled) power profiles

**These files are synthetic, modeled power profiles. They are not measurements
and they were not recorded with a Monsoon HVPM, a power analyzer, or any other
instrument.** No smartphone, MCU, or IoT node was measured to produce them.

The profiles were generated so that the integral of the power series over the
profile window equals a pre-set target energy per workload. They exist to give
the trace-driven simulator of this repository a documented set of power levels
(nominal voltage, idle-wait power, burst power) and to provide a worked example
of the energy-integration arithmetic. Any number derived from them inherits the
status *modeled*, never *measured*.

| File | Workload | Mode label | Window | Samples @ 5 kHz | Integrated energy | Mean power |
|---|---|---|---|---|---|---|
| `web_browsing.csv` | Web browsing (mobile) | adaptive | 12.5 s | 62,500 | 750.0 mJ | 60.0 mW |
| `ar_vr_gaming.csv` | AR/VR gaming, 60 Hz (mobile) | latency-critical | 12.0 s | 60,000 | 1800.0 mJ | 150.0 mW |
| `iot_sensing.csv` | Periodic sensing (IoT node) | energy-conservative | 10.0 s | 50,000 | 290.0 mJ | 29.0 mW |
| `validation_summary.csv` | declared quantities per file | | | | | |

Nominal voltages are 3.80 V for the two mobile profiles and 2.97 V for the IoT
profile; the sample interval is 0.2 ms in every file.

## Column layout

```
timestamp_s, voltage_v, current_ma, power_mw, workload, mode
```

`power_mw` is `voltage_v * current_ma` as recorded in the file; the energy
integral uses `sum(power_mw) * sample_interval_s`.

## What is modeled, what is assumed

- **Modeled:** the per-sample power series, i.e. the burst structure and the
  integrated energy. The series was constructed to hit the target energies above.
- **Assumed, not measured:** the nominal voltages, the 5 kHz sampling interval,
  and the `platform`/`instrument` strings that appear in `validation_summary.csv`.
  Those strings are provenance placeholders inherited from the package that was
  used to build the profiles; they do **not** record an actual instrument.
- **Not present:** the combined 10.9 MB `uatimer_raw_logs.csv` from that package
  is a concatenation of the three workload files and is not duplicated here.

## How the simulator uses them

`tools/build_sim_configs.py` derives, per workload, the *idle-wait power* as the
10th percentile of the power series (the level between activity bursts) and the
nominal voltage, and writes `config/sim_<workload>.cfg`. The low-power-state
parameters (sleep power, transition energy, transition time) are **not** taken
from these files, because the profiles contain no suspend intervals; they are
modeled platform constants documented in `paper/PLATFORM_SPECS.md` and in the
generated config files.

## Reproduce

```sh
python3 tools/verify_profiles.py     # recomputes samples, energy, P, I, V from the samples
```

The script writes `results/synthetic_profile_validation.csv`, prints the table
above, and exits non-zero if any quantity declared in `validation_summary.csv`
is not reproduced from the samples.
