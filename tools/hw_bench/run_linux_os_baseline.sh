#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# run_linux_os_baseline.sh - Linux PC / embedded-board OS baseline experiment.
#
# Runs the real-time C runner (build/uatimer_realtime: production policy core
# src/uatimer.c + LR baseline on real timerfd/epoll Linux timers) on the same
# trace for cpuidle governor(s) (e.g. teo, menu), fixed T_be ("fixed_tbe"),
# fixed 3 s / 5 s timeouts and UATimer, and stores the measured OS counters,
# wake-up jitter, active-wait vs sleep residence, CPU time and RSS in CSV.
#
# This is an OS-level experiment: it measures real Linux timer behaviour of
# the control logic, NOT device power (no mW/mJ).  RAPL (/sys/class/powercap)
# and cpuidle state counters (/sys/devices/system/cpu/cpuidle or cpu0/cpuidle)
# are captured automatically when the host exposes them; missing nodes or
# missing permissions are reported as a graceful fallback and the run continues.
#
# Governor switching needs root/write access to the cpuidle sysfs file; when
# it is not writable the script prints the exact command to run as root and
# measures the current governor instead (it never invokes sudo silently).
#
# Usage:
#   tools/hw_bench/run_linux_os_baseline.sh [options]
#     --trace PATH         trace file (default traces/campaign/sensing_r01.trace)
#     --config PATH        simulator config (default config/sim_sensing.cfg)
#     --time-scale S       wall s per trace s (default 0.05 = 20x faster)
#     --max-events N       replay only first N events (default all)
#     --governors LIST     comma list to compare (default "teo,menu")
#     --outdir DIR         output directory (default results/hw_linux_<utc>)
#     --no-governor-switch do not attempt to change governor; run current once
#     --help
#
# Outputs in OUTDIR:
#   env.txt                          host / sysfs environment snapshot
#   events_<governor>.csv            per-event rows (all policies)
#   summary_<governor>.csv           per-policy summary (policy,key,value)
#   linux_os_baseline_summary.csv    combined comparison table (one row/policy)

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$ROOT" || exit 1

TRACE="${TRACE:-traces/campaign/sensing_r01.trace}"
CONFIG="${CONFIG:-config/sim_sensing.cfg}"
TIME_SCALE="${TIME_SCALE:-0.05}"
MAX_EVENTS="${MAX_EVENTS:-0}"
GOVERNORS="${GOVERNORS:-teo,menu}"
OUTDIR="${OUTDIR:-}"
SWITCH_GOV=1

usage() {
    sed -n '3,40p' "$0" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --trace) [ $# -ge 2 ] || { echo "error: --trace needs a path" >&2; exit 2; }; TRACE="$2"; shift 2 ;;
        --config) [ $# -ge 2 ] || { echo "error: --config needs a path" >&2; exit 2; }; CONFIG="$2"; shift 2 ;;
        --time-scale) [ $# -ge 2 ] || { echo "error: --time-scale needs a value" >&2; exit 2; }; TIME_SCALE="$2"; shift 2 ;;
        --max-events) [ $# -ge 2 ] || { echo "error: --max-events needs a value" >&2; exit 2; }; MAX_EVENTS="$2"; shift 2 ;;
        --governors) [ $# -ge 2 ] || { echo "error: --governors needs a list" >&2; exit 2; }; GOVERNORS="$2"; shift 2 ;;
        --outdir) [ $# -ge 2 ] || { echo "error: --outdir needs a path" >&2; exit 2; }; OUTDIR="$2"; shift 2 ;;
        --no-governor-switch) SWITCH_GOV=0; shift ;;
        --help|-h) usage; exit 0 ;;
        *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
done

if [ -z "$OUTDIR" ]; then
    OUTDIR="$ROOT/results/hw_linux_$(date -u +%Y%m%d_%H%M%S)"
fi
mkdir -p "$OUTDIR" || { echo "error: cannot create outdir $OUTDIR" >&2; exit 1; }

RUNNER="${RUNNER:-$ROOT/build/uatimer_realtime}"

# ---------------------------------------------------------------------------
# Preflight
# ---------------------------------------------------------------------------
if [ "$(uname -s)" != "Linux" ]; then
    echo "[preflight] ERROR: this experiment needs a Linux host (found $(uname -s))." >&2
    exit 1
fi
if [ ! -f "$TRACE" ]; then
    echo "[preflight] ERROR: trace not found: $TRACE" >&2
    exit 1
fi
if [ ! -f "$CONFIG" ]; then
    echo "[preflight] ERROR: config not found: $CONFIG" >&2
    exit 1
fi

if [ ! -x "$RUNNER" ]; then
    echo "[preflight] build/uatimer_realtime not found; building it..."
    if ! mkdir -p "$ROOT/build"; then
        echo "[preflight] ERROR: cannot create build/ directory" >&2
        exit 1
    fi
    if command -v cc >/dev/null 2>&1; then
        CC_CMD=(cc)
    elif command -v gcc >/dev/null 2>&1; then
        CC_CMD=(gcc)
    elif command -v clang >/dev/null 2>&1; then
        CC_CMD=(clang)
    elif python3 -c "import ziglang" >/dev/null 2>&1; then
        CC_CMD=(python3 -m ziglang cc)
    else
        echo "[preflight] ERROR: no C compiler found (cc/gcc/clang or python3 -m ziglang)." >&2
        echo "  Install a C11 compiler or run: pip install ziglang" >&2
        exit 1
    fi
    "${CC_CMD[@]}" -std=c11 -O2 -Wall -Wextra -Iinclude -DUA_HAVE_LINUX \
        src/uatimer.c src/lr_baseline.c src/realtime.c \
        -o "$RUNNER" -lm || { echo "[preflight] ERROR: build failed" >&2; exit 1; }
fi

# ---------------------------------------------------------------------------
# Environment / cpuidle / RAPL discovery
# ---------------------------------------------------------------------------
GOV_READ=""
GOV_WRITE=""
for f in /sys/devices/system/cpu/cpuidle/current_governor \
         /sys/devices/system/cpu/cpuidle/current_governor_ro \
         /sys/devices/system/cpu/cpu0/cpuidle/governor; do
    if [ -r "$f" ]; then GOV_READ="$f"; break; fi
done
for f in /sys/devices/system/cpu/cpuidle/current_governor \
         /sys/devices/system/cpu/cpu0/cpuidle/governor; do
    if [ -e "$f" ]; then GOV_WRITE="$f"; break; fi
done

read_gov() {
    if [ -n "$GOV_READ" ] && [ -r "$GOV_READ" ]; then
        cat "$GOV_READ" 2>/dev/null | tr -d '\r\n'
    else
        echo "unavailable"
    fi
}

CUR_GOV="$(read_gov)"
[ -n "$CUR_GOV" ] || CUR_GOV="unavailable"

{
    echo "date_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "uname: $(uname -a)"
    echo "cpu_model: $(grep -m1 'model name' /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed 's/^ //')"
    echo "nproc: $(nproc 2>/dev/null || echo '?')"
    echo "trace: $TRACE"
    echo "config: $CONFIG"
    echo "time_scale: $TIME_SCALE"
    echo "max_events: $MAX_EVENTS"
    echo "cpuidle_governor_file_readable: ${GOV_READ:-none}"
    echo "cpuidle_governor_file_writable: ${GOV_WRITE:-none}"
    echo "cpuidle_governor_at_start: $CUR_GOV"
    if [ -r /sys/devices/system/cpu/cpuidle/current_driver ]; then
        echo "cpuidle_driver: $(cat /sys/devices/system/cpu/cpuidle/current_driver 2>/dev/null)"
    fi
    if ls /sys/devices/system/cpu/cpuidle/state* >/dev/null 2>&1; then
        echo "cpuidle_state_path: /sys/devices/system/cpu/cpuidle"
    elif ls /sys/devices/system/cpu/cpu0/cpuidle/state* >/dev/null 2>&1; then
        echo "cpuidle_state_path: /sys/devices/system/cpu/cpu0/cpuidle"
    else
        echo "cpuidle_state_path: none (cpuidle sysfs not exposed on this host)"
    fi
    if ls -d /sys/class/powercap/intel-rapl* >/dev/null 2>&1; then
        echo "rapl_path: /sys/class/powercap (zones: $(ls -d /sys/class/powercap/intel-rapl* 2>/dev/null | wc -l))"
    else
        echo "rapl_path: none (/sys/class/powercap not exposed on this host)"
    fi
} > "$OUTDIR/env.txt"

if [ "$CUR_GOV" = "unavailable" ]; then
    echo "[preflight] NOTE: cpuidle sysfs is not exposed on this host (common in containers/VMs)."
    echo "           The runner will still capture timer wake-ups, jitter, CPU and RSS;"
    echo "           RAPL/cpuidle columns will be reported as unavailable (0)."
else
    echo "[preflight] cpuidle governor: $CUR_GOV (sysfs: $GOV_READ)"
    if [ -z "$GOV_WRITE" ] || [ ! -w "$GOV_WRITE" ]; then
        echo "[preflight] NOTE: governor file is not writable by $(id -un)."
        echo "           To compare governors on this host run, for example:"
        echo "             echo teo | sudo tee ${GOV_WRITE:-/sys/devices/system/cpu/cpuidle/current_governor}"
        echo "           and re-run this script (or check available governors with 'cpupower idle-info')."
    fi
fi

# Decide which governor states we can actually run.
declare -a RUN_GOVS=()
sanitize_gov() { printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '_'; }
add_gov() {
    local g="$1" x
    [ -n "$g" ] || return 0
    for x in "${RUN_GOVS[@]:-}"; do [ "$x" = "$g" ] && return 0; done
    RUN_GOVS+=("$g")
}

if [ "$SWITCH_GOV" -eq 0 ] || [ "$CUR_GOV" = "unavailable" ] || [ -z "$GOV_WRITE" ]; then
    add_gov "$CUR_GOV"
else
    IFS=',' read -ra REQ_GOVS <<< "$GOVERNORS"
    for g in "${REQ_GOVS[@]}"; do
        g="$(echo "$g" | tr -d '[:space:]')"
        [ -n "$g" ] || continue
        cur="$(read_gov)"
        if [ "$g" = "$cur" ]; then
            add_gov "$g"
            continue
        fi
        if [ -w "$GOV_WRITE" ]; then
            if printf '%s\n' "$g" > "$GOV_WRITE" 2>/dev/null; then
                now="$(read_gov)"
                if [ "$now" = "$g" ]; then
                    echo "[preflight] switched cpuidle governor: $cur -> $g"
                    add_gov "$g"
                else
                    echo "[preflight] NOTE: could not switch governor to '$g' (still '$now'); continuing with '$now'."
                fi
            else
                echo "[preflight] NOTE: writing '$g' to $GOV_WRITE failed; continuing with '$cur'."
            fi
        else
            echo "[preflight] NOTE: cannot switch governor to '$g' without root:"
            echo "             echo $g | sudo tee $GOV_WRITE"
        fi
    done
    add_gov "$(read_gov)"
fi

echo "[preflight] governor states to measure: ${RUN_GOVS[*]}"
echo "[preflight] trace=$TRACE config=$CONFIG time_scale=$TIME_SCALE outdir=$OUTDIR"

# ---------------------------------------------------------------------------
# Run the real-time runner for each governor state (one fresh process each)
# ---------------------------------------------------------------------------
declare -a SUMMARY_FILES=()
for gov in "${RUN_GOVS[@]}"; do
    gfile="$(sanitize_gov "$gov")"
    ev="$OUTDIR/events_${gfile}.csv"
    sm="$OUTDIR/summary_${gfile}.csv"
    echo "[run] governor=$gov policy=all (baseline,fixed3,fixed5,fixed_tbe,lr,uatimer)"
    extra=()
    if [ "${MAX_EVENTS:-0}" -gt 0 ] 2>/dev/null; then
        extra+=(--max-events "$MAX_EVENTS")
    fi
    if ! "$RUNNER" "$TRACE" "$CONFIG" --policy all --time-scale "$TIME_SCALE" \
            --out "$ev" --summary "$sm" "${extra[@]}" --quiet; then
        echo "[run] ERROR: realtime runner failed for governor $gov" >&2
        exit 1
    fi
    SUMMARY_FILES+=("$sm|$gov")
done

# ---------------------------------------------------------------------------
# Combine and print comparison
# ---------------------------------------------------------------------------
python3 - "$OUTDIR" "${SUMMARY_FILES[@]}" <<'PY'
import csv, os, sys

outdir = sys.argv[1]
entries = [ang.split("|", 1) for ang in sys.argv[2:]]

keep = [
    ("events", "events"),
    ("suspends", "suspends"),
    ("unprofitable", "unprofitable"),
    ("kernel_timer_wakeups", "kernel_timer_wakeups"),
    ("policy_timer_wakeups", "policy_timer_wakeups"),
    ("event_jitter_p50_ns", "wake_jitter_p50_us"),
    ("event_jitter_p95_ns", "wake_jitter_p95_us"),
    ("event_jitter_p99_ns", "wake_jitter_p99_us"),
    ("event_jitter_max_ns", "wake_jitter_max_us"),
    ("timer_jitter_p99_ns", "timer_jitter_p99_us"),
    ("sleep_state_frac", "sleep_state_frac"),
    ("active_wait_frac", "active_wait_frac"),
    ("wall_total_ns", "wall_total_ms"),
    ("cpu_user_ms", "cpu_user_ms"),
    ("cpu_sys_ms", "cpu_sys_ms"),
    ("cpu_total_ms", "cpu_total_ms"),
    ("rss_kb", "rss_kb"),
    ("rss_hwm_kb", "rss_hwm_kb"),
    ("rapl_available", "rapl_available"),
    ("rapl_avg_power_mw", "rapl_avg_power_mw"),
    ("cpuidle_available", "cpuidle_available"),
    ("cpuidle_governor", "cpuidle_governor"),
    ("cpuidle_total_usage_delta", "cpuidle_total_usage_delta"),
    ("cpuidle_total_time_us_delta", "cpuidle_total_time_us_delta"),
]

out_cols = ["governor", "policy"] + [dst for _, dst in keep if not dst.endswith("_us") and dst != "wall_total_ms"]
# keep a clean fixed column order for the combined CSV
out_cols = ["governor", "policy", "events", "suspends", "unprofitable",
            "kernel_timer_wakeups", "policy_timer_wakeups",
            "wake_jitter_p50_us", "wake_jitter_p95_us", "wake_jitter_p99_us",
            "wake_jitter_max_us", "timer_jitter_p99_us",
            "sleep_state_frac", "active_wait_frac", "wall_total_ms",
            "cpu_user_ms", "cpu_sys_ms", "cpu_total_ms",
            "rss_kb", "rss_hwm_kb",
            "rapl_available", "rapl_avg_power_mw",
            "cpuidle_available", "cpuidle_governor",
            "cpuidle_total_usage_delta", "cpuidle_total_time_us_delta"]

rows = []
for sm, gov in entries:
    per_policy = {}
    with open(sm, newline="") as fh:
        for r in csv.DictReader(fh):
            per_policy.setdefault(r["policy"], {})[r["key"]] = r["value"]
    for pol, kv in per_policy.items():
        row = {"governor": gov, "policy": pol}
        for src, dst in keep:
            v = kv.get(src, "")
            if dst.endswith("_us") and src != "cpu_user_ms" and src != "cpu_sys_ms":
                try:
                    v = f"{float(v) / 1000.0:.3f}"
                except (TypeError, ValueError):
                    v = ""
            elif dst == "wall_total_ms":
                try:
                    v = f"{float(v) / 1e6:.3f}"
                except (TypeError, ValueError):
                    v = ""
            row[dst] = v
        rows.append(row)

out_path = os.path.join(outdir, "linux_os_baseline_summary.csv")
with open(out_path, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=out_cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in out_cols})

print()
hdr = f"{'governor':12s} {'policy':10s} {'susp':>5s} {'sleep_fr':>8s} {'wake_p50us':>10s} {'p99us':>8s} {'cpu_ms':>7s} {'rss_kB':>7s} {'rapl':>4s} {'idle':>4s}"
print(hdr)
print("-" * len(hdr))
for r in rows:
    print(f"{r['governor']:12s} {r['policy']:10s} {r['suspends']:>5s} "
          f"{float(r['sleep_state_frac'] or 0):8.4f} {float(r['wake_jitter_p50_us'] or 0):10.1f} "
          f"{float(r['wake_jitter_p99_us'] or 0):8.1f} {float(r['cpu_total_ms'] or 0):7.2f} "
          f"{int(float(r['rss_kb'] or 0)):7d} {r['rapl_available']:>4s} {r['cpuidle_available']:>4s}")
print()
print(f"wrote {out_path}")
PY

echo "done: outputs in $OUTDIR"
