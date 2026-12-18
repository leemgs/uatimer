# UATimer Hardware & OS Experiment Harness (`tools/hw_bench/`)

**한국어 요약 (빠른 시작)**

- **컨테이너/PC에서 지금 바로**: `make hw-test` — 실시간 C 러너 빌드·짧은 벽시계 재생, `tools/hw_bench/` 단위·통합 테스트, `results/linux_os_testbed.csv` 검증, 기존 C 테스트 15/15, 논문 PDF 8쪽 레이아웃 검사를 한 번에 실행합니다.
- **실제 Linux OS 타이머 테스트베드 재실행**: `make os-testbed` → `results/linux_os_testbed.csv` 재생성, `make verify-os-testbed`로 검증. 이 값은 **실제 커널 타이머(timerfd/epoll) 위에서 측정한 OS 지표**(기상 횟수, active-wait vs sleep 체류, 기상 지터, CPU/RSS)이며 **전력계(mW/mJ) 실측이 아닙니다**.
- **Linux PC/보드에서 cpuidle governor·고정 `T_be`·UATimer 비교**:
  `tools/hw_bench/run_linux_os_baseline.sh --trace traces/campaign/sensing_r01.trace --config config/sim_sensing.cfg --time-scale 0.05 --governors teo,menu`
- **Android 폰(ADB)에서 트레이스 재생 + Doze/배터리/cpuidle 기록**:
  `tools/hw_bench/run_android_adb.sh --trace traces/campaign/web_r01.trace --action tap --tap-x 540 --tap-y 1200`
  (adb 미설치/미연결/unauthorized 이면 명확한 사전 점검 메시지를 출력하고 종료합니다.)
- **Monsoon HVPM / Nordic PPK2 1 kHz CSV → 실측 스칼라·설정 생성**:
  `python3 tools/hw_bench/extract_scalars.py my_log.csv --device pixel8_monsoon --workload web`
  → `config/hw_pixel8_monsoon.cfg` (합성 서명 로그는 `tools/check_log_provenance.py`가 탐지해 **거부**)
- **논문 Table `tab:params`와 비교 + 시뮬레이터 재실행**:
  `python3 tools/hw_bench/calibrate_and_verify.py config/hw_pixel8_monsoon.cfg`

> **연구윤리 원칙**: 이 저장소/컨테이너에는 물리적 Monsoon HVPM, Nordic PPK2, 스마트폰, Cortex-M4 보드가 없습니다. 여기서 만든 어떤 로그·수치도 실측 전력(mW/mJ)으로 쓰지 마세요. `extract_scalars.py`는 제공된 로그에서 계산할 뿐 그 로그를 "실측"으로 인증하지 않으며, 합성 서명 로그는 거부합니다. 시뮬레이터 재실행 결과는 여전히 **모델링된 투영**입니다.

---

## What this harness is (and is not)

| Component | Measures | Does **not** measure |
|---|---|---|
| `src/realtime.c` → `build/uatimer_realtime` | Wall-clock Linux OS testbed: kernel timer wake-ups (`timerfd` expirations via `epoll`), active-wait vs policy-sleep residence, kernel wake-up jitter (event + policy timer) p50/p95/p99/max, process CPU time/context switches/max RSS (`getrusage`), VmRSS/VmHWM (`/proc/self/status`), optional RAPL (`/sys/class/powercap`) and cpuidle (`/sys/devices/system/cpu/cpuidle` or `cpu0/cpuidle`) counters when the host exposes them | Device power (mW/mJ), hardware suspend/resume latency τ_tr, radio/display states |
| `tools/hw_bench/run_linux_os_testbed.py` | Orchestrates the full 3 workloads × 3 traces × 6 policies run and writes `results/linux_os_testbed.csv`, pairing each measured row with the simulator's modeled suspends / sleep fraction (clearly labelled `sim_*`) | Nothing extra; simulator columns are model outputs |
| `tools/hw_bench/verify_os_testbed.py` | Verifies schema, counter identities, quantile ordering, baseline/inhibit sanity, and agreement with the simulator (exits 1 on failure) | — |
| `tools/hw_bench/run_linux_os_baseline.sh` | Linux PC/board baseline: cpuidle governor(s) (`teo`/`menu`), fixed `T_be`, fixed 3 s/5 s, LR and UATimer on the same trace, writing CSVs | Device power |
| `tools/hw_bench/run_android_adb.sh` | Android phone via `adb`: `dumpsys deviceidle` (Doze), `dumpsys power`, `dumpsys battery`, cpuidle counters, host-measured input-injection timing while replaying a trace | Phone power (use Monsoon HVPM for that) |
| `tools/hw_bench/extract_scalars.py` | Derives `P_idle`, `P_sleep`, `E_tr`, `tau_tr`, `T_be` from a real 1 kHz Monsoon HVPM / Nordic PPK2 CSV, runs `tools/check_log_provenance.py` automatically (refuses `SYNTHETIC_SUSPECTED`), writes `config/hw_<device>.cfg` | Does not certify the log as measured; a synthetic-looking log is rejected |
| `tools/hw_bench/calibrate_and_verify.py` | Diffs `config/hw_*.cfg` against the paper's parameter table (`\label{tab:params}` in `paper/main.tex`) and re-runs `build/uatimer_simulate` on the workload traces, showing the modeled energy/delay shift | Device energy (still the modeled simulator) |

---

## 1. Linux OS wall-clock testbed (real kernel timers, measured)

`build/uatimer_realtime` links the **unmodified policy core** `src/uatimer.c` and
`src/lr_baseline.c` to real Linux timers:

* `CLOCK_MONOTONIC` (`clock_gettime`) wall-clock timestamps;
* one-shot `timerfd` deadlines driven through `epoll` for trace event arrival and
  policy threshold / LR prediction deadlines;
* `getrusage(RUSAGE_SELF)` CPU time, context switches, `ru_maxrss`, plus
  `/proc/self/status` `VmRSS`/`VmHWM`;
* optional RAPL (`/sys/class/powercap/intel-rapl*`) and cpuidle
  (`/sys/devices/system/cpu/cpuidle` or `/sys/devices/system/cpu/cpu0/cpuidle`)
  counter snapshots before/after each policy run. If the nodes are absent or
  `energy_uj` is not readable (permission), the runner records
  `rapl_available=0` / `cpuidle_available=0` with a `*_note` and continues.

Time scaling: `--time-scale S` means **wall seconds per trace second**
(`0.01` = 100× faster). The policy core still sees millisecond timestamps:
`virtual_ms = wall_elapsed_ns / (S·10⁶)`. The scale is recorded in every CSV
row. Because OS jitter is *not* scaled, a larger speed-up amplifies jitter
relative to gap times; choose the slowest scale your patience allows for a real
experiment.

Policies (`--policy`): `baseline` (never suspends), `fixed3`, `fixed5`, `fixed`
(config `fixed_ms` or `--fixed-ms`), `fixed_tbe` (immediate-sleep reference,
timeout = `t_be`), `lr` (offline OLS fit as in `src/simulate.c`, suspend at
interval start when prediction ≥ `T_be`, wake at `min(pred, gap)`), `uatimer`
(full core), or `all` (baseline, fixed3, fixed5, fixed_tbe, lr, uatimer).

```bash
# single short replay (smoke):
./build/uatimer_realtime traces/campaign/sensing_r01.trace config/sim_sensing.cfg \
    --policy all --time-scale 0.01 --max-events 6 \
    --out build/hw_smoke_events.csv --summary build/hw_smoke_summary.csv

# regenerate the committed measured OS testbed CSV (54 rows; ~3-4 minutes on 4 vCPU):
make os-testbed            # == python3 tools/hw_bench/run_linux_os_testbed.py --traces-per-workload 3
make verify-os-testbed     # == python3 tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv
```

Default scales in `run_linux_os_testbed.py`: web `0.01` (100×), arvr `0.05`
(20×), sensing `0.01` (100×). The generated `results/linux_os_testbed.csv`
has one row per (workload, trace, policy) with these measured columns:

`events`, `kernel_timer_wakeups`, `event_timer_wakeups`, `policy_timer_wakeups`,
`suspends`, `unprofitable`, `inhibited_events`, `wake_jitter_{mean,p50,p95,p99,max}_us`,
`timer_jitter_{samples,p50,p99,max}_us`, `awake_wall_ms`, `sleep_wall_ms`,
`wall_total_ms`, `active_wait_frac`, `sleep_state_frac`, `sleep_virtual_ms`,
`idle_virtual_ms`, `cpu_user_ms`, `cpu_sys_ms`, `cpu_total_ms`, `rss_kb`,
`rss_hwm_kb`, `maxrss_kb`, `voluntary_ctxt_switches`,
`involuntary_ctxt_switches`, `rapl_available`, `cpuidle_available`,
`cpuidle_governor`, `cpuidle_total_usage_delta`,
`cpuidle_total_time_us_delta` — plus clearly labelled model reference columns
`sim_suspends`, `sim_unprofitable`, `sim_sleep_frac`, `sim_mean_delay_ms`,
`suspends_abs_diff`, `sleep_frac_abs_diff`.

Per-event details (decision, threshold, t_hat, per-event jitter, sleep/awake wall
time) are written to `results/linux_os_testbed_raw/` (git-ignored, regenerable).

**What the committed run measured (host: Linux 6.12.118, x86-64 4 vCPU,
AMD EPYC 9R14, container without RAPL/cpuidle sysfs):** 54 replays
(3 workloads × 3 traces × 6 policies, using the current policy core including
the amortized duty floor). Measured suspensions matched the C simulator exactly
in 49/54 rows (max difference 2 transitions out of up to 1196 events per
trace, and 9/9 exact for baseline, fixed3, fixed5 and lr); sleep-state fraction
matched the modeled sleep fraction within 0.0013; wake-up jitter was 28.5 µs
median p50 (per-run 20–118 µs) and 115 µs median p99, with occasional
host-scheduling outliers up to 9.4 ms; process CPU time was 3.1–25.8 ms per
replay and RSS 2.0–2.2 MB. These are OS timer metrics, **not** power or
hardware suspend latency.

---

## 2. Linux PC / embedded board baseline (`run_linux_os_baseline.sh`)

```bash
tools/hw_bench/run_linux_os_baseline.sh \
    --trace traces/campaign/sensing_r01.trace \
    --config config/sim_sensing.cfg \
    --time-scale 0.05 --governors teo,menu
```

* Captures host/CPU/cpuidle/RAPL environment in `OUTDIR/env.txt`.
* Attempts to switch cpuidle governor between `teo`/`menu` if the sysfs file is
  writable; otherwise prints the exact root command
  (`echo teo | sudo tee /sys/devices/system/cpu/cpuidle/current_governor`) and
  measures the current governor once (never calls `sudo` silently).
* Runs `build/uatimer_realtime --policy all` (baseline, fixed 3 s, fixed 5 s,
  fixed `T_be`, LR, UATimer) on the same trace for each governor state and
  writes `events_<gov>.csv`, `summary_<gov>.csv`, and the combined
  `linux_os_baseline_summary.csv`.
* Graceful when `cpuidle`/`powercap` sysfs is absent (containers/VMs): records
  `cpuidle_available=0`/`rapl_available=0` and continues.

On a desktop/server, run with a real `--time-scale 1.0` for real-time timing,
or a smaller value for a quick comparison; state the scale in any report.

---

## 3. Android phone via ADB (`run_android_adb.sh`)

Prerequisites: `adb` (Android platform-tools) on `PATH` (or `ADB=/path/to/adb`),
phone with *Developer options → USB debugging* enabled, cable connected, and
the *Allow USB debugging* prompt accepted (`adb devices` shows `device`).

```bash
# quick check (clear preflight message if adb/device is missing):
tools/hw_bench/run_android_adb.sh --trace traces/campaign/web_r01.trace --max-events 5
# full replay (real time; use --time-scale 2..5 if adb input latency is too large for sub-second gaps):
tools/hw_bench/run_android_adb.sh --trace traces/campaign/sensing_r01.trace \
    --time-scale 1.0 --action tap --tap-x 540 --tap-y 1200
```

What it records in `OUTDIR`:

* `device_info.txt` (model, Android release, build, kernel);
* `dumpsys_deviceidle_{before,after}.txt` (Doze state), `dumpsys_power_*`,
  `dumpsys_battery_*`, `cpuidle_{before,after}.txt`,
  `battery_sysfs_{before,after}.txt`;
* `android_events.csv` — one row per injected event: trace schedule, target
  wall time, send start, send jitter (µs), adb input latency (ms), and the last
  sampled battery level / wakefulness / Doze state;
* `device_state_timeline.csv` — battery/wakefulness/Doze samples at start,
  midpoint and end of the replay;
* `android_replay_summary.txt` — counts, jitter quantiles, adb latency.

Notes: `adb shell input` itself takes tens–hundreds of ms, so trace gaps
shorter than ~200 ms cannot be reproduced faithfully (use `--time-scale > 1`
or the sensing trace). Most Android builds restrict
`/sys/devices/system/cpu/cpu0/cpuidle` to root; the script reports it as
unavailable instead of failing. For a screen-off/Doze experiment turn the
screen off, unplug the charger and optionally run
`adb shell dumpsys deviceidle force-idle`; the script does not change device
settings. **Power** must be measured separately with a Monsoon HVPM (see below).

---

## 4. Monsoon HVPM / Nordic PPK2 → scalars → config → verification

### Recording protocol (to make `extract_scalars.py` work well)

Export a 1 kHz (or higher) CSV containing **repeated awake-idle and suspend/resume
cycles**:

1. 2+ s of awake idle (screen on / MCU active idle) at the target workload's idle
   state;
2. at least 3 suspend → resume cycles, each with a clear sleep segment
   (≥ 100 ms) and a clean wake (no workload burst during the transition windows);
3. export columns as `timestamp_ms,power_mw` or `timestamp_s,power_mw`, or
   `timestamp_ms,current_ma[,voltage_v]` (PPK2 current export works with
   `--voltage`, default 3.8 V).

The tool separates awake/sleep states by a robust two-cluster threshold in log
power (override with `--p-idle-mw`/`--p-sleep-mw` if needed) and computes:

* `P_idle` = median of the awake cluster; `P_sleep` = median of the sleep cluster;
* transition windows bounded by bands around each plateau (noise-adaptive
  `3σ` margin, clamped); `tau_entry`, `tau_exit`, `tau_tr = tau_entry + tau_exit`
  (ms) and `E_tr` = ∫(p − P_sleep)dt over entry + exit (mJ), averaged over
  complete cycles;
* `T_be = max(tau_tr, (E_tr − P_sleep·tau_tr/1000) / (P_idle − P_sleep) × 1000)` ms
  (paper Eq. 1), and integer floor `t_be_floor = max(1, floor(T_be))`.

### Commands

```bash
# 1) extract scalars; the provenance checker runs automatically and REJECTS
#    logs with the repository's synthetic signature (exit 3, no config written)
python3 tools/hw_bench/extract_scalars.py my_hvpm_log.csv \
    --device pixel8_monsoon --workload web
# optional overrides: --template config/sim_web.cfg --out config/hw_pixel8_monsoon.cfg
#                     --voltage 3.8 --p-idle-mw 120 --p-sleep-mw 4

# 2) compare with the paper parameter table and re-run the simulator
python3 tools/hw_bench/calibrate_and_verify.py config/hw_pixel8_monsoon.cfg --runs 20
```

`extract_scalars.py` writes the SHA-256, sampling rate, provenance verdict/flags,
cycle count and transition stats as comments in `config/hw_<device>.cfg`, and
prints a summary. If the log fails the provenance gate
(`SYNTHETIC_SUSPECTED`), no config is written — supply a genuine measured log.
An `INCONCLUSIVE` verdict prints a warning and continues (the checker is a
rejection test, not a measurement certificate).

`calibrate_and_verify.py` prints (a) a per-parameter diff between the paper's
`tab:params` column for the workload and the `hw_*.cfg`, and (b) the mean
`energy_mj`, `mean_delay_ms`, `suspends` and `unprofitable` over the workload
traces with the hardware config vs the modeled config. **Both are modeled
simulator outputs**; they show how measured scalars shift the projection, not a
device measurement. To make an energy claim you still have to replay the traces
on the physical DUT and analyze that measured log.

---

## 5. Container / CI tests (`make hw-test`)

```bash
make hw-test
```

runs, in order:

1. builds `build/uatimer_test`, `build/uatimer_realtime`, `build/uatimer_simulate`
   and performs a short wall-clock replay (`sensing_r01.trace`, 6 events, all
   policies);
2. `python3 -m unittest discover -s tools/hw_bench/tests -v` (16 tests:
   real-time runner decisions/jitter/telemetry, `extract_scalars.py` on a
   unit-test fixture plus rejection of `data/synthetic_profiles/`,
   `calibrate_and_verify.py` table parsing and simulator re-run,
   `run_linux_os_baseline.sh` graceful fallback, `run_android_adb.sh` preflight
   messages and a mock-device flow, and verification of
   `results/linux_os_testbed.csv`);
3. `tools/hw_bench/verify_os_testbed.py results/linux_os_testbed.csv`;
4. the existing C unit tests (15 checks) and
   `tools/check_pdf_layout.py paper/main.pdf` (8-page limit, print area, gutter).

No network access, phone, power meter or special privileges are needed for the
container test.
