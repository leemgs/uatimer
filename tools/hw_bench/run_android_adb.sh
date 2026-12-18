#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#
# run_android_adb.sh - One-click Android ADB experiment script.
#
# On a USB-connected (or Wi-Fi adb) Android phone this script:
#   1. preflights adb and the device list (clear error message when adb is
#      missing, no device is connected, the device is unauthorized or offline);
#   2. snapshots device properties, battery state, Doze state
#      (`dumpsys deviceidle`), power/wakefulness (`dumpsys power`) and cpuidle
#      state counters (readable without root on some devices; reported as
#      unavailable otherwise);
#   3. replays a workload trace (`traces/campaign/*.trace`, idle_ms [mode]) by
#      injecting one input event per trace event (`input tap X Y` or
#      `input keyevent CODE`) on a wall-clock schedule scaled by --time-scale,
#      and samples battery/wakefulness/Doze at start, midpoint and end;
#   4. writes per-event timing/jitter CSV, a device-state timeline CSV, before/
#      after dumpsys snapshots and a summary to OUTDIR.
#
# This script records host-measured send timing and device state strings from
# adb.  It does NOT read the phone's power meter: energy (mJ) must come from a
# Monsoon HVPM / PPK2 capture analysed with tools/hw_bench/extract_scalars.py.
#
# Usage:
#   tools/hw_bench/run_android_adb.sh [options]
#     --trace PATH       trace file (default traces/campaign/web_r01.trace)
#     --time-scale S     wall s per trace s (default 1.0 = real time)
#     --max-events N     replay only first N events (default all)
#     --serial ID        adb serial (default first device in state 'device')
#     --outdir DIR       output directory (default results/hw_android_<utc>)
#     --action tap|keyevent  input injection method (default tap)
#     --tap-x N --tap-y N    tap coordinates (default 540 1200)
#     --keycode CODE     keycode for --action keyevent (default KEYCODE_WAKEUP)
#     --help
#
# Tips:
#   * `adb shell input` itself takes tens to hundreds of ms; for sub-second
#     trace gaps use --time-scale > 1 (e.g. 2-5) or the periodic sensing trace.
#   * Screen-off / Doze experiments: turn the screen off, unplug the phone and
#     optionally run `adb shell dumpsys deviceidle force-idle` yourself; this
#     script never changes device settings.
#   * Android usually restricts /sys/devices/system/cpu/cpu0/cpuidle to root;
#     the script reports "cpuidle unavailable" instead of failing.
#
# Exit status: 0 ok, 2 adb/trace preflight error, 3 no usable device,
#              4 input injection failed for every event.

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$ROOT" || exit 1

ADB_BIN="${ADB:-adb}"
TRACE="${TRACE:-traces/campaign/web_r01.trace}"
TIME_SCALE="${TIME_SCALE:-1.0}"
MAX_EVENTS="${MAX_EVENTS:-0}"
SERIAL="${SERIAL:-}"
OUTDIR="${OUTDIR:-}"
ACTION="${ACTION:-tap}"
TAP_X="${TAP_X:-540}"
TAP_Y="${TAP_Y:-1200}"
KEYCODE="${KEYCODE:-KEYCODE_WAKEUP}"

usage() {
    sed -n '3,45p' "$0" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --trace) [ $# -ge 2 ] || { echo "error: --trace needs a path" >&2; exit 2; }; TRACE="$2"; shift 2 ;;
        --time-scale) [ $# -ge 2 ] || { echo "error: --time-scale needs a value" >&2; exit 2; }; TIME_SCALE="$2"; shift 2 ;;
        --max-events) [ $# -ge 2 ] || { echo "error: --max-events needs a value" >&2; exit 2; }; MAX_EVENTS="$2"; shift 2 ;;
        --serial) [ $# -ge 2 ] || { echo "error: --serial needs a value" >&2; exit 2; }; SERIAL="$2"; shift 2 ;;
        --outdir) [ $# -ge 2 ] || { echo "error: --outdir needs a path" >&2; exit 2; }; OUTDIR="$2"; shift 2 ;;
        --action) [ $# -ge 2 ] || { echo "error: --action needs tap|keyevent" >&2; exit 2; }; ACTION="$2"; shift 2 ;;
        --tap-x) [ $# -ge 2 ] || { echo "error: --tap-x needs a number" >&2; exit 2; }; TAP_X="$2"; shift 2 ;;
        --tap-y) [ $# -ge 2 ] || { echo "error: --tap-y needs a number" >&2; exit 2; }; TAP_Y="$2"; shift 2 ;;
        --keycode) [ $# -ge 2 ] || { echo "error: --keycode needs a value" >&2; exit 2; }; KEYCODE="$2"; shift 2 ;;
        --help|-h) usage; exit 0 ;;
        *) echo "error: unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
done

# ---------------------------------------------------------------------------
# Preflight: adb, device, trace
# ---------------------------------------------------------------------------
if [[ "$ADB_BIN" == */* ]]; then
    if [ ! -x "$ADB_BIN" ]; then
        echo "[preflight] ERROR: adb binary is not executable: $ADB_BIN" >&2
        exit 2
    fi
else
    if ! command -v "$ADB_BIN" >/dev/null 2>&1; then
        echo "[preflight] ERROR: 'adb' was not found on PATH." >&2
        echo "  Install Android platform-tools (https://developer.android.com/tools/releases/platform-tools)," >&2
        echo "  put adb on PATH (or pass ADB=/path/to/adb), enable Developer options -> USB debugging" >&2
        echo "  on the phone, connect it by USB and accept the 'Allow USB debugging' prompt." >&2
        exit 2
    fi
fi

if [ ! -f "$TRACE" ]; then
    echo "[preflight] ERROR: trace not found: $TRACE" >&2
    exit 2
fi
if [ "$ACTION" != "tap" ] && [ "$ACTION" != "keyevent" ]; then
    echo "[preflight] ERROR: --action must be 'tap' or 'keyevent' (got '$ACTION')" >&2
    exit 2
fi

"$ADB_BIN" start-server >/dev/null 2>&1 || true
DEV_OUT="$("$ADB_BIN" devices 2>/dev/null || true)"

DEV_SERIAL=""
DEV_STATE=""
UNAUTH_LIST=""
OFFLINE_LIST=""
while read -r ser state _; do
    [ -n "${ser:-}" ] || continue
    [ "$ser" = "List" ] && continue
    if [ -n "$SERIAL" ]; then
        if [ "$ser" = "$SERIAL" ]; then DEV_SERIAL="$ser"; DEV_STATE="$state"; fi
        continue
    fi
    case "$state" in
        device) if [ -z "$DEV_SERIAL" ]; then DEV_SERIAL="$ser"; DEV_STATE="$state"; fi ;;
        unauthorized) UNAUTH_LIST="$UNAUTH_LIST $ser" ;;
        offline) OFFLINE_LIST="$OFFLINE_LIST $ser" ;;
    esac
done <<< "$(printf '%s\n' "$DEV_OUT" | awk 'NR>1 && NF>=2 {print $1, $2}')"

if [ -n "$SERIAL" ] && [ -z "$DEV_SERIAL" ]; then
    echo "[preflight] ERROR: device '$SERIAL' is not in state 'device'." >&2
    printf '%s\n' "$DEV_OUT" | sed 's/^/  adb devices: /' >&2
    if [[ "$DEV_OUT" == *unauthorized* ]]; then
        echo "  -> Unlock the phone and accept the 'Allow USB debugging' RSA prompt, then re-run." >&2
    fi
    exit 3
fi
if [ -z "$DEV_SERIAL" ]; then
    echo "[preflight] ERROR: no Android device is connected in state 'device'." >&2
    printf '%s\n' "$DEV_OUT" | sed 's/^/  adb devices: /' >&2
    if [ -n "$UNAUTH_LIST" ]; then
        echo "  -> Found unauthorized device(s):$UNAUTH_LIST" >&2
        echo "     Unlock the phone and accept the 'Allow USB debugging' RSA prompt, then re-run." >&2
    elif [ -n "$OFFLINE_LIST" ]; then
        echo "  -> Found offline device(s):$OFFLINE_LIST (reconnect USB / 'adb kill-server && adb devices')." >&2
    else
        echo "  -> Connect the phone by USB with USB debugging enabled, or connect over Wi-Fi adb and re-run" >&2
        echo "     (check: adb devices)." >&2
    fi
    exit 3
fi
if [ -z "$OUTDIR" ]; then
    OUTDIR="$ROOT/results/hw_android_$(date -u +%Y%m%d_%H%M%S)"
fi
mkdir -p "$OUTDIR" || { echo "error: cannot create outdir $OUTDIR" >&2; exit 2; }

SER="$DEV_SERIAL"
echo "[preflight] adb device: $SER (state=$DEV_STATE)"
echo "[preflight] trace=$TRACE time_scale=$TIME_SCALE action=$ACTION outdir=$OUTDIR"

adb_sh() { "$ADB_BIN" -s "$SER" shell "$@" 2>/dev/null; }

START_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

# ---------------------------------------------------------------------------
# Before snapshots
# ---------------------------------------------------------------------------
{
    echo "start_utc: $START_UTC"
    echo "serial: $SER"
    echo "adb: $ADB_BIN"
    echo "trace: $TRACE"
    echo "time_scale: $TIME_SCALE"
    echo "action: $ACTION"
    echo "model: $(adb_sh getprop ro.product.model)"
    echo "manufacturer: $(adb_sh getprop ro.product.manufacturer)"
    echo "android_release: $(adb_sh getprop ro.build.version.release)"
    echo "sdk: $(adb_sh getprop ro.build.version.sdk)"
    echo "build: $(adb_sh getprop ro.build.display.id)"
    echo "kernel: $(adb_sh uname -a)"
} > "$OUTDIR/device_info.txt"
adb_sh dumpsys deviceidle > "$OUTDIR/dumpsys_deviceidle_before.txt" 2>/dev/null || true
adb_sh dumpsys power > "$OUTDIR/dumpsys_power_before.txt" 2>/dev/null || true
adb_sh dumpsys battery > "$OUTDIR/dumpsys_battery_before.txt" 2>/dev/null || true
adb_sh 'for s in /sys/devices/system/cpu/cpu0/cpuidle/state*; do for f in name usage time; do echo "$s/$f=$(cat "$s/$f" 2>/dev/null)"; done; done' \
    > "$OUTDIR/cpuidle_before.txt" 2>/dev/null || true
adb_sh 'cat /sys/class/power_supply/battery/current_now 2>/dev/null; cat /sys/class/power_supply/battery/voltage_now 2>/dev/null' \
    > "$OUTDIR/battery_sysfs_before.txt" 2>/dev/null || true

# ---------------------------------------------------------------------------
# Replay trace on the phone's wall clock (embedded Python, stdlib only)
# ---------------------------------------------------------------------------
python3 - "$ADB_BIN" "$SER" "$TRACE" "$TIME_SCALE" "$MAX_EVENTS" "$OUTDIR" \
          "$ACTION" "$TAP_X" "$TAP_Y" "$KEYCODE" "$START_UTC" <<'PY'
import csv
import math
import os
import re
import statistics
import subprocess
import sys
import time

(adb_bin, serial, trace_path, time_scale_s, max_events_s, outdir,
 action, tap_x, tap_y, keycode, start_utc) = sys.argv[1:12]
time_scale = float(time_scale_s)
max_events = int(max_events_s)

# --- load trace -----------------------------------------------------------
idle, mode = [], []
with open(trace_path) as fh:
    for line in fh:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        idle.append(max(0, int(float(parts[0]))))
        mode.append(int(parts[1]) if len(parts) > 1 else -1)
if max_events > 0:
    idle, mode = idle[:max_events], mode[:max_events]
n = len(idle)
if n == 0:
    print("error: empty trace after filtering", file=sys.stderr)
    sys.exit(2)

def adb_shell(args, timeout=15):
    cmd = [adb_bin, "-s", serial, "shell"] + args
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return 124, ""

def sample_device_state():
    st = {"battery_level": "", "wakefulness": "", "doze_state": "",
          "current_now": "", "voltage_now": ""}
    rc, out = adb_shell(["dumpsys", "battery"])
    m = re.search(r"^\s*level:\s*(\d+)", out, re.M)
    if m:
        st["battery_level"] = m.group(1)
    rc, out = adb_shell(["dumpsys", "power"])
    m = re.search(r"mWakefulness=(\w+)", out)
    if not m:
        m = re.search(r"Display Power:\s*state=(\w+)", out)
    if m:
        st["wakefulness"] = m.group(1)
    rc, out = adb_shell(["dumpsys", "deviceidle"])
    m = re.search(r"mState=([A-Z_]+)", out)
    if not m:
        m = re.search(r"State:\s*(\w+)", out)
    if m:
        st["doze_state"] = m.group(1)
    rc, out = adb_shell(["cat", "/sys/class/power_supply/battery/current_now"])
    st["current_now"] = out.strip().splitlines()[0].strip() if out.strip() else ""
    rc, out = adb_shell(["cat", "/sys/class/power_supply/battery/voltage_now"])
    st["voltage_now"] = out.strip().splitlines()[0].strip() if out.strip() else ""
    return st

events_csv = os.path.join(outdir, "android_events.csv")
timeline_csv = os.path.join(outdir, "device_state_timeline.csv")
with open(timeline_csv, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["wall_ns", "event_idx", "battery_level", "wakefulness",
                "doze_state", "current_now", "voltage_now"])

sample_idx = {0, n // 2, n - 1}
timeline_file = open(timeline_csv, "a", newline="")
timeline_writer = csv.writer(timeline_file)
last_state = {"battery_level": "", "wakefulness": "", "doze_state": ""}

def do_sample(idx):
    st = sample_device_state()
    last_state.update(st)
    timeline_writer.writerow([time.monotonic_ns(), idx, st["battery_level"],
                              st["wakefulness"], st["doze_state"],
                              st["current_now"], st["voltage_now"]])
    timeline_file.flush()
    print(f"[android] state sample @event {idx}: battery={st['battery_level']} "
          f"wakefulness={st['wakefulness']} doze={st['doze_state']}")

t0 = time.monotonic_ns()
cum_ms = 0
sends, failures = 0, 0
jitters_us, latencies_ms = [], []

with open(events_csv, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["event_idx", "scheduled_trace_ms", "idle_ms", "mode",
                "target_wall_ns", "send_start_wall_ns", "send_jitter_us",
                "adb_latency_ms", "battery_level", "wakefulness", "doze_state"])
    for i in range(n):
        cum_ms += idle[i]
        target = t0 + int(round(cum_ms * time_scale * 1e6))
        # sleep until 2 ms before the target, then spin briefly
        while True:
            now = time.monotonic_ns()
            rem = target - now
            if rem <= 0:
                break
            if rem > 2_000_000:
                time.sleep((rem - 2_000_000) / 1e9)
            elif rem > 200_000:
                time.sleep(0.0001)
            else:
                pass  # busy-wait the last ~200 us for a tight send start

        if i in sample_idx:
            do_sample(i)

        start_ns = time.monotonic_ns()
        if action == "tap":
            rc, _ = adb_shell(["input", "tap", str(tap_x), str(tap_y)])
        else:
            rc, _ = adb_shell(["input", "keyevent", keycode])
        end_ns = time.monotonic_ns()
        lat_ms = (end_ns - start_ns) / 1e6
        jit_us = (start_ns - target) / 1000.0
        sends += 1
        if rc != 0:
            failures += 1
        jitters_us.append(jit_us)
        latencies_ms.append(lat_ms)
        w.writerow([i, cum_ms, idle[i], mode[i], target, start_ns,
                    f"{jit_us:.1f}", f"{lat_ms:.2f}",
                    last_state["battery_level"], last_state["wakefulness"],
                    last_state["doze_state"]])
        if i == 0 or (i + 1) % 25 == 0 or i == n - 1:
            print(f"[android] event {i + 1}/{n} jitter={jit_us:.0f}us "
                  f"adb_latency={lat_ms:.1f}ms", flush=True)

timeline_file.close()

def pctl(vals, q):
    if not vals:
        return float("nan")
    s = sorted(vals)
    k = max(1, min(len(s), math.ceil(q * len(s))))
    return s[k - 1]

summary_path = os.path.join(outdir, "android_replay_summary.txt")
with open(summary_path, "w") as fh:
    fh.write(f"start_utc: {start_utc}\n")
    fh.write(f"serial: {serial}\n")
    fh.write(f"trace: {trace_path}\n")
    fh.write(f"time_scale: {time_scale}\n")
    fh.write(f"events: {n}\n")
    fh.write(f"sends_ok: {sends - failures}\n")
    fh.write(f"sends_failed: {failures}\n")
    fh.write(f"send_jitter_us: p50={pctl(jitters_us, .50):.1f} p95={pctl(jitters_us, .95):.1f} "
             f"p99={pctl(jitters_us, .99):.1f} max={max(jitters_us):.1f}\n")
    fh.write(f"adb_latency_ms: mean={statistics.fmean(latencies_ms):.1f} "
             f"p95={pctl(latencies_ms, .95):.1f} max={max(latencies_ms):.1f}\n")
    fh.write(f"last_battery_level: {last_state['battery_level']}\n")
    fh.write(f"last_wakefulness: {last_state['wakefulness']}\n")
    fh.write(f"last_doze_state: {last_state['doze_state']}\n")
    fh.write("note: host-measured adb send timing and device state strings only; "
             "no device power (mW/mJ) was measured.\n")

print(f"[android] wrote {events_csv}")
print(f"[android] wrote {timeline_csv}")
print(f"[android] wrote {summary_path}")
print(f"[android] sends={sends} failed={failures} "
      f"jitter_p50={pctl(jitters_us, .50):.0f}us p99={pctl(jitters_us, .99):.0f}us "
      f"adb_latency_mean={statistics.fmean(latencies_ms):.1f}ms")
if failures >= sends and sends > 0:
    sys.exit(4)
sys.exit(0)
PY
RC=$?
if [ $RC -ne 0 ]; then
    echo "[run] ERROR: trace replay failed (exit $RC)" >&2
fi

# ---------------------------------------------------------------------------
# After snapshots
# ---------------------------------------------------------------------------
adb_sh dumpsys deviceidle > "$OUTDIR/dumpsys_deviceidle_after.txt" 2>/dev/null || true
adb_sh dumpsys power > "$OUTDIR/dumpsys_power_after.txt" 2>/dev/null || true
adb_sh dumpsys battery > "$OUTDIR/dumpsys_battery_after.txt" 2>/dev/null || true
adb_sh 'for s in /sys/devices/system/cpu/cpu0/cpuidle/state*; do for f in name usage time; do echo "$s/$f=$(cat $s/$f 2>/dev/null)"; done; done' \
    > "$OUTDIR/cpuidle_after.txt" 2>/dev/null || true
adb_sh 'cat /sys/class/power_supply/battery/current_now 2>/dev/null; cat /sys/class/power_supply/battery/voltage_now 2>/dev/null' \
    > "$OUTDIR/battery_sysfs_after.txt" 2>/dev/null || true

echo "done: outputs in $OUTDIR"
exit $RC
