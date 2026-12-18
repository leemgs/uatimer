# Hardware Replay & Calibration Guide for Follow-up Researchers

This guide explains how to replace the synthetic platform scalars in `config/sim_*.cfg`
with real hardware measurements (Monsoon HVPM for smartphones, Nordic PPK2 / oscilloscope
for MCUs) without modifying the UATimer C policy core (`src/uatimer.c`).

The automation for every step below lives in [`tools/hw_bench/`](../tools/hw_bench/README.md):
`extract_scalars.py`, `calibrate_and_verify.py`, `run_linux_os_baseline.sh`,
`run_android_adb.sh`, and the real-time Linux OS testbed (`src/realtime.c`,
`results/linux_os_testbed.csv`).

## 1. Measure the Four Platform Scalars

On your target device under test (DUT), measure:
1. `P_idle` (mW): steady-state idle-wait power while awake between events.
2. `P_sleep` (mW): low-power suspend/sleep power.
3. `E_tr` (mJ): net entry + exit transition energy over one suspend/resume cycle.
4. `tau_tr` (ms): entry + exit transition duration (wake-up latency).

Compute the break-even time:
`T_be = max(tau_tr, 1000 * (E_tr - P_sleep * tau_tr / 1000) / (P_idle - P_sleep))`
(in ms, when `P_idle > P_sleep`; Eq. (1) of the manuscript).

Record a 1 kHz+ power log with repeated awake-idle and suspend/resume cycles and
extract these scalars automatically:

```bash
python3 tools/hw_bench/extract_scalars.py my_hvpm_log.csv \
    --device pixel8_monsoon --workload web
# -> config/hw_pixel8_monsoon.cfg (refuses SYNTHETIC_SUSPECTED logs)
```

`extract_scalars.py` calls `tools/check_log_provenance.py` automatically before
writing anything; keep the original log and the provenance verdict with the config.

## 2. Plug Measured Scalars into Config, Replay Seeded Traces, Verify

1. `config/hw_<device>.cfg` is generated from a template (`config/sim_web.cfg`,
   `sim_arvr.cfg` or `sim_sensing.cfg`) with `p_idle_mw`, `p_sleep_mw`, `e_tr_mj`,
   `tau_tr_ms`, `t_be` and `t_min_duty` replaced by the measured values.
2. Compare the hardware config with the paper's `tab:params` column and re-run the
   simulator on the exact seeded traces (`traces/campaign/<workload>_rNN.trace`):

   ```bash
   python3 tools/hw_bench/calibrate_and_verify.py config/hw_pixel8_monsoon.cfg --runs 20
   ```

   The simulator output is still a **modeled projection**; it is not a device
   measurement.
3. Replay the same traces on the physical DUT: on Linux use
   `build/uatimer_realtime` / `tools/hw_bench/run_linux_os_baseline.sh`; on Android
   use `tools/hw_bench/run_android_adb.sh`; on an MCU use your vendor timer HAL with
   the unmodified `src/uatimer.c` core.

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

## 4. What is measured vs. modeled

* `results/linux_os_testbed.csv` (from `make os-testbed`) contains **measured Linux
  OS timer testbed** values: kernel timer wake-ups, active-wait vs. policy-sleep
  residence, wake-up jitter quantiles, process CPU time and RSS. It is **not** a
  power measurement and does not replace Monsoon/PPK2 logs.
* The C simulator columns (`results/sim_*.csv`, `sim_*` columns in the OS testbed
  CSV, and `calibrate_and_verify.py` output) are **modeled**.
* Physical energy, suspend power and hardware resume latency require the Monsoon
  HVPM / Nordic PPK2 capture described in Sections 1–2 above.
