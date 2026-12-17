# Hardware Replay & Calibration Guide for Follow-up Researchers

This guide explains how to replace the synthetic platform scalars in `config/sim_*.cfg`
with real hardware measurements (Monsoon HVPM for smartphones, Nordic PPK2 / oscilloscope
for MCUs) without modifying the UATimer C policy core (`src/uatimer.c`).

## 1. Measure the Four Platform Scalars

On your target device under test (DUT), measure:
1. `P_idle` (mW): steady-state idle-wait power while awake between events.
2. `P_sleep` (mW): low-power suspend/sleep power.
3. `E_tr` (mJ): net entry + exit transition energy over one suspend/resume cycle.
4. `tau_tr` (ms): entry + exit transition duration (wake-up latency).

Compute the break-even time:
`T_be = ceil(1000 * E_tr / (P_idle - P_sleep))` (in ms, when `P_idle > P_sleep`).

## 2. Plug Measured Scalars into Config & Replay Seeded Traces

1. Copy `config/sim_sensing.cfg` (or `sim_web.cfg` / `sim_arvr.cfg`) to a new hardware config.
2. Replace `p_idle_mw`, `p_sleep_mw`, `e_tr_mj`, `tau_tr_ms`, and `t_be`.
3. Replay the exact seeded inter-event traces (`traces/campaign/*.csv`) through `build/uatimer_simulate`
   or on the physical DUT via `src/platform_linux.c` / your MCU timer HAL.

## 3. Provenance & Integrity Verification

Before submitting hardware logs, run the provenance checker to ensure no synthetic
artifacts or downsampled generator signatures remain:
```bash
python3 tools/check_log_provenance.py path/to/measured_1khz_power.csv
```
And recompute CR2032 idle-budget projections with:
```bash
python3 tools/battery_projection.py
```
