#!/usr/bin/env python3
"""Extract UATimer platform scalars from a real power log and write config/hw_<device>.cfg.

Input: a CSV exported from a power meter, e.g. Monsoon HVPM or Nordic PPK2.
Accepted column layouts (delimiter: comma, semicolon or tab; header names are
matched case-insensitively):

  * timestamp_ms or timestamp_s (or time_ms / time_s / time / timestamp)
  * power_mw directly, OR current_ma + optional voltage_v (or current_a /
    current_ua); when no voltage column exists --voltage (default 3.8 V) is used

What is extracted (all from the supplied log, never invented):

  P_idle    idle-wait power (mW): median of the upper (awake) state cluster
  P_sleep   low-power state power (mW): median of the lower (sleep) cluster
  E_tr      energy of one entry+exit transition (mJ): excess over P_sleep
            integrated over the measured entry and exit transition windows,
            averaged over complete suspend->resume cycles in the log
  tau_tr    duration of one entry+exit transition (ms): entry + exit window
            durations, averaged over the same cycles
  T_be      break-even time, Eq. (1) of the paper:
            T_be = max(tau_tr, (E_tr - P_sleep*tau_tr/1000) / (P_idle - P_sleep) * 1000)

The two power states are separated automatically with a robust two-cluster
threshold in log power (geometric midpoint of the cluster medians); they can be
overridden with --p-idle-mw / --p-sleep-mw when a log is known to be ambiguous.

Provenance gate: before a config is written, the normalized log is passed to
tools/check_log_provenance.py (the repository's synthetic-log detector). If the
log is classified SYNTHETIC_SUSPECTED the tool refuses to write a config
(exit status 3). INCONCLUSIVE prints a warning and continues (the checker is a
rejection test, not a measurement certificate). The provenance verdict is also
recorded in the generated config header together with the input SHA-256.

Research-integrity note: this tool computes scalars from the log you give it.
It does not make that log a genuine device measurement. Keep the original log
and the provenance report; never paste simulator output into a paper as a
physical measurement.

Usage:
  python3 tools/hw_bench/extract_scalars.py LOG.csv --device pixel8_monsoon \
      --workload web [--out config/hw_pixel8_monsoon.cfg] [--voltage 3.8] \
      [--template config/sim_web.cfg] [--json]

Exit status: 0 ok, 2 input/usage error, 3 provenance rejected, 4 no usable cycles.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKER = os.path.join(ROOT, "tools", "check_log_provenance.py")


# ---------------------------------------------------------------------------
# CSV loading
# ---------------------------------------------------------------------------
def _norm_header(h):
    return re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_")


def _pick_column(headers, kind):
    """Return (index, header) for a column kind, or (None, None)."""
    for idx, h in enumerate(headers):
        n = _norm_header(h)
        if kind == "timestamp":
            if (n.startswith("timestamp") or n.startswith("time")
                    or n in ("t", "sec", "seconds")):
                if "timeout" in n:
                    continue
                return idx, h
        elif kind == "power":
            if "power" in n:
                return idx, h
        elif kind == "current":
            if "current" in n or n in ("i", "amp", "amps"):
                return idx, h
        elif kind == "voltage":
            if "voltage" in n or n in ("v", "volt", "volts"):
                return idx, h
        elif kind == "state":
            if n in ("state", "sleep", "mode"):
                return idx, h
    return None, None


def _timestamp_scale(header):
    n = _norm_header(header)
    if "ms" in n or "milli" in n:
        return 1e-3
    if "us" in n or "micro" in n:
        return 1e-6
    if "ns" in n or "nano" in n:
        return 1e-9
    if n.endswith("_s") or "second" in n or n in ("time", "timestamp", "t", "sec"):
        return None  # infer from magnitude below
    return None


def _power_scale(header):
    n = _norm_header(header)
    if "mw" in n or "milliwatt" in n:
        return 1.0
    if "uw" in n or "micro" in n:
        return 1e-3
    if "w" in n.split("_") or n in ("power_w", "power_watt", "power_watts"):
        return 1000.0
    return 1.0


def _current_to_ma(header, value):
    n = _norm_header(header)
    if "ua" in n or "micro" in n:
        return value / 1000.0
    if n.endswith("_a") or n in ("current_a", "a", "amp", "amps"):
        return value * 1000.0
    return value  # mA


def load_power_log(path, voltage_default=3.8):
    """Read a power log CSV into (ts_s, power_mw, meta)."""
    with open(path, "r", newline="", errors="replace") as fh:
        sample = fh.readline()
        if not sample:
            raise ValueError("%s: empty file" % path)
        if "," in sample:
            delim = ","
        elif ";" in sample:
            delim = ";"
        elif "\t" in sample:
            delim = "\t"
        else:
            delim = None
        fh.seek(0)
        if delim is None:
            # whitespace-delimited export
            rows = [ln.split() for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
            if len(rows) < 2:
                raise ValueError("%s: need a header and at least 64 samples" % path)
            headers = rows[0]
            data_rows = rows[1:]
        else:
            rdr = csv.reader(fh, delimiter=delim)
            all_rows = [r for r in rdr if r and any(c.strip() for c in r)
                        and not r[0].lstrip().startswith("#")]
            if len(all_rows) < 2:
                raise ValueError("%s: need a header and at least 64 samples" % path)
            headers = all_rows[0]
            data_rows = all_rows[1:]

    ti, th = _pick_column(headers, "timestamp")
    if ti is None:
        raise ValueError("%s: no timestamp column found in header %r "
                         "(expected timestamp_ms or timestamp_s)" % (path, headers))
    pi, ph = _pick_column(headers, "power")
    ci, ch = _pick_column(headers, "current")
    vi, vh = _pick_column(headers, "voltage")
    if pi is None and ci is None:
        raise ValueError("%s: no power or current column found in header %r "
                         "(expected power_mw or current_ma,voltage_v)" % (path, headers))

    t_scale = _timestamp_scale(th)
    p_scale = _power_scale(ph) if pi is not None else 1.0

    ts_raw, t_vals, p_vals, v_vals = [], [], [], []
    skipped = 0
    for row in data_rows:
        try:
            t = float(row[ti].strip())
        except (ValueError, IndexError):
            skipped += 1
            continue
        try:
            if pi is not None:
                p = float(row[pi].strip()) * p_scale
            else:
                cur = _current_to_ma(ch, float(row[ci].strip()))
                if vi is not None:
                    vv = float(row[vi].strip())
                else:
                    vv = voltage_default
                p = cur * vv
        except (ValueError, IndexError):
            skipped += 1
            continue
        if not (math.isfinite(t) and math.isfinite(p)):
            skipped += 1
            continue
        ts_raw.append(t)
        p_vals.append(p)
        if vi is not None:
            try:
                v_vals.append(float(row[vi].strip()))
            except (ValueError, IndexError):
                pass
    if len(p_vals) < 64:
        raise ValueError("%s: only %d valid samples, need at least 64"
                         % (path, len(p_vals)))

    if t_scale is None:
        # generic 'time'/'timestamp' column: decide seconds vs ms by span
        span = max(ts_raw) - min(ts_raw)
        t_scale = 1e-3 if span > 1000.0 else 1.0
    t0 = ts_raw[0]
    ts = [(t - t0) * t_scale for t in ts_raw]

    # monotonic check (tiny floating noise tolerated by sorting check)
    nonmono = sum(1 for i in range(1, len(ts)) if ts[i] <= ts[i - 1])
    if nonmono > max(2, len(ts) // 1000):
        raise ValueError("%s: timestamps are not monotonically increasing (%d violations)"
                         % (path, nonmono))
    # drop duplicate timestamps if any (keep first)
    ts2, p2 = [], []
    for i in range(len(ts)):
        if ts2 and ts[i] - ts2[-1] <= 0:
            continue
        ts2.append(ts[i])
        p2.append(p_vals[i])
    ts, p = ts2, p2

    dts = [ts[i + 1] - ts[i] for i in range(len(ts) - 1)]
    dt = statistics.median(dts)
    if dt <= 0:
        raise ValueError("%s: cannot determine the sample interval" % path)
    fs = 1.0 / dt

    meta = {
        "path": path,
        "samples": len(p),
        "duration_s": ts[-1] - ts[0],
        "dt_nominal_s": dt,
        "fs_hz": fs,
        "timestamp_column": th,
        "timestamp_scale_to_s": t_scale,
        "power_column": ph if pi is not None else ch,
        "power_from": "power" if pi is not None else "current*voltage",
        "voltage_column": vh,
        "voltage_used_v": (sum(v_vals) / len(v_vals)) if v_vals else (
            None if pi is not None else voltage_default),
        "skipped_bad_rows": skipped,
    }
    return ts, p, meta


# ---------------------------------------------------------------------------
# Provenance check (tools/check_log_provenance.py)
# ---------------------------------------------------------------------------
def run_provenance_check(ts, power, checker=CHECKER):
    fd, tmp = tempfile.mkstemp(prefix="hw_bench_norm_", suffix=".csv")
    os.close(fd)
    try:
        with open(tmp, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["timestamp_s", "power_mw"])
            for t, p in zip(ts, power):
                w.writerow(["%.6f" % t, "%.6f" % p])
        proc = subprocess.run([sys.executable, checker, "--json", tmp],
                              capture_output=True, text=True)
        if not proc.stdout.strip():
            raise RuntimeError("provenance checker produced no JSON: %s"
                               % proc.stderr.strip()[:300])
        res = json.loads(proc.stdout)[0]
        return {
            "verdict": res["classification"]["verdict"],
            "flags": res["classification"]["flags"],
            "reasons": res["classification"]["reasons"],
            "fast_share": res["features"]["fast_share"],
            "acf1_diff": res["features"]["acf1_diff"],
            "uniform_grid": res["features"]["uniform_grid"],
            "fs_hz": res["features"]["fs_hz"],
            "checker_exit": proc.returncode,
        }
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# State clustering and scalar extraction
# ---------------------------------------------------------------------------
def _percentile(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    if q <= 0:
        return sorted_vals[0]
    if q >= 1:
        return sorted_vals[-1]
    pos = q * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def _mad(sorted_vals, center):
    if not sorted_vals:
        return 0.0
    dev = sorted(abs(v - center) for v in sorted_vals)
    return 1.4826 * statistics.median(dev)


def estimate_power_states(power, p_idle_override=None, p_sleep_override=None):
    """Two-cluster (awake/sleep) separation in log power space."""
    eps = 1e-6
    ps = [max(v, eps) for v in power]
    sp = sorted(ps)
    if p_idle_override is not None and p_sleep_override is not None:
        p_idle = float(p_idle_override)
        p_sleep = float(p_sleep_override)
        thresh = math.sqrt(p_idle * p_sleep)
        lo = [v for v in ps if v < thresh]
        hi = [v for v in ps if v >= thresh]
    else:
        thresh = math.sqrt(_percentile(sp, 0.10) * _percentile(sp, 0.90))
        p_idle = p_sleep = None
        for _ in range(200):
            lo = [v for v in ps if v < thresh]
            hi = [v for v in ps if v >= thresh]
            if len(lo) < max(8, len(ps) // 100) or len(hi) < max(8, len(ps) // 100):
                raise ValueError(
                    "could not separate idle and sleep power states "
                    "(cluster sizes lo=%d hi=%d of %d); supply --p-idle-mw and "
                    "--p-sleep-mw or record a log with clear suspend periods"
                    % (len(lo), len(hi), len(ps)))
            new_idle = statistics.median(hi)
            new_sleep = statistics.median(lo)
            if (p_idle is not None and abs(new_idle - p_idle) < 1e-9
                    and abs(new_sleep - p_sleep) < 1e-9):
                p_idle, p_sleep = new_idle, new_sleep
                break
            p_idle, p_sleep = new_idle, new_sleep
            thresh = math.sqrt(p_idle * p_sleep)
        if p_idle_override is not None:
            p_idle = float(p_idle_override)
            thresh = math.sqrt(p_idle * p_sleep)
        if p_sleep_override is not None:
            p_sleep = float(p_sleep_override)
            thresh = math.sqrt(p_idle * p_sleep)
        lo = [v for v in ps if v < thresh]
        hi = [v for v in ps if v >= thresh]

    if not (p_idle > p_sleep * 1.05):
        raise ValueError("estimated P_idle (%.4f mW) is not clearly above P_sleep (%.4f mW)"
                         % (p_idle, p_sleep))
    frac_sleep = len(lo) / float(len(ps))
    if frac_sleep < 0.02 or frac_sleep > 0.98:
        raise ValueError("unbalanced state occupancy (sleep fraction %.1f%%); "
                         "the log needs repeated awake and suspend segments"
                         % (100.0 * frac_sleep))
    return {
        "p_idle_mw": p_idle,
        "p_sleep_mw": p_sleep,
        "threshold_mw": thresh,
        "sleep_fraction": frac_sleep,
        "awake_fraction": 1.0 - frac_sleep,
        "sleep_cluster_mw": [min(lo), max(lo)],
        "awake_cluster_mw": [min(hi), max(hi)],
        "sigma_idle_mw": _mad(sorted(hi), p_idle),
        "sigma_sleep_mw": _mad(sorted(lo), p_sleep),
    }


def measure_transitions(ts, power, states, min_sleep_ms=50.0, max_transition_ms=500.0):
    """Measure complete suspend->resume transition cycles in the log."""
    p_idle = states["p_idle_mw"]
    p_sleep = states["p_sleep_mw"]
    delta = p_idle - p_sleep
    thresh = states["threshold_mw"]
    n = len(power)
    dt = statistics.median([ts[i + 1] - ts[i] for i in range(n - 1)])

    margin_idle = min(max(3.0 * states["sigma_idle_mw"], 0.02 * delta), 0.25 * delta)
    margin_sleep = min(max(3.0 * states["sigma_sleep_mw"], 0.02 * delta), 0.25 * delta)
    idle_band = p_idle - margin_idle     # at/above this = at the idle plateau
    sleep_band = p_sleep + margin_sleep  # at/below this = at the sleep plateau
    max_steps = max(1, int(round(max_transition_ms / 1000.0 / dt)))
    min_sleep_steps = max(1, int(round(min_sleep_ms / 1000.0 / dt)))

    # sleep runs: contiguous samples below the state threshold
    runs = []
    i = 0
    while i < n:
        if power[i] < thresh:
            j = i
            while j + 1 < n and power[j + 1] < thresh:
                j += 1
            if (j - i + 1) >= min_sleep_steps:
                runs.append((i, j))
            i = j + 1
        else:
            i += 1

    cycles = []
    for (s, e) in runs:
        # ---- entry: last idle-plateau sample before s -> first sleep-plateau sample
        k = s - 1
        steps = 0
        while k >= 0 and power[k] < idle_band and steps < max_steps:
            k -= 1
            steps += 1
        if k < 0 or power[k] < idle_band or steps >= max_steps:
            continue
        entry_start = k + 1
        m = entry_start
        steps = 0
        while m <= e and power[m] > sleep_band and steps < max_steps:
            m += 1
            steps += 1
        if m > e or power[m] > sleep_band:
            continue
        entry_end = m

        # ---- exit: first sample leaving the sleep plateau around e -> idle plateau
        k = e
        steps = 0
        while k >= s and power[k] > sleep_band and steps < max_steps:
            k -= 1
            steps += 1
        if k < s or power[k] > sleep_band or steps >= max_steps:
            continue
        exit_start = k + 1
        m = exit_start
        steps = 0
        while m < n and power[m] < idle_band and steps < max_steps:
            m += 1
            steps += 1
        if m >= n or power[m] < idle_band:
            continue
        exit_end = m

        if not (entry_start < entry_end <= exit_start < exit_end):
            continue
        tau_entry_ms = (ts[entry_end] - ts[entry_start]) * 1000.0
        tau_exit_ms = (ts[exit_end] - ts[exit_start]) * 1000.0
        if tau_entry_ms <= 0 or tau_exit_ms <= 0:
            continue
        if tau_entry_ms > max_transition_ms or tau_exit_ms > max_transition_ms:
            continue
        e_entry = sum(max(0.0, power[q] - p_sleep) for q in range(entry_start, entry_end + 1)) * dt
        e_exit = sum(max(0.0, power[q] - p_sleep) for q in range(exit_start, exit_end + 1)) * dt
        cycles.append({
            "tau_entry_ms": tau_entry_ms,
            "tau_exit_ms": tau_exit_ms,
            "tau_tr_ms": tau_entry_ms + tau_exit_ms,
            "e_entry_mj": e_entry,
            "e_exit_mj": e_exit,
            "e_tr_mj": e_entry + e_exit,
        })

    if not cycles:
        raise ValueError(
            "no complete suspend->resume transition cycles found; the log needs at "
            "least one awake segment, one suspend segment and a resume "
            "(--max-transition-ms currently %.0f ms)" % max_transition_ms)
    out = {
        "n_cycles": len(cycles),
        "tau_entry_ms": statistics.fmean(c["tau_entry_ms"] for c in cycles),
        "tau_exit_ms": statistics.fmean(c["tau_exit_ms"] for c in cycles),
        "tau_tr_ms": statistics.fmean(c["tau_tr_ms"] for c in cycles),
        "e_tr_mj": statistics.fmean(c["e_tr_mj"] for c in cycles),
        "tau_tr_std_ms": statistics.pstdev(c["tau_tr_ms"] for c in cycles) if len(cycles) > 1 else 0.0,
        "e_tr_std_mj": statistics.pstdev(c["e_tr_mj"] for c in cycles) if len(cycles) > 1 else 0.0,
        "bands": {"idle_band_mw": idle_band, "sleep_band_mw": sleep_band,
                  "margin_idle_mw": margin_idle, "margin_sleep_mw": margin_sleep},
        "cycles": cycles,
    }
    return out


def breakeven_ms(p_idle_mw, p_sleep_mw, e_tr_mj, tau_tr_ms):
    num = e_tr_mj - p_sleep_mw * tau_tr_ms / 1000.0    # mJ
    den = p_idle_mw - p_sleep_mw                       # mW
    t = num / den * 1000.0                              # ms
    return max(tau_tr_ms, t)


# ---------------------------------------------------------------------------
# Config file generation
# ---------------------------------------------------------------------------
def read_template(path):
    cfg = {}
    order = []
    with open(path, "r") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split()
            if len(parts) >= 2:
                cfg[parts[0]] = parts[1]
                order.append(parts[0])
    return cfg, order


def write_hw_config(out_path, template_path, device, input_path, sha256, meta,
                    states, trans, t_be_ms, t_be_floor, provenance):
    tmpl, order = read_template(template_path)
    cfg = dict(tmpl)
    cfg["p_idle_mw"] = "%.4f" % states["p_idle_mw"]
    cfg["p_sleep_mw"] = "%.6f" % states["p_sleep_mw"]
    cfg["e_tr_mj"] = "%.4f" % trans["e_tr_mj"]
    cfg["tau_tr_ms"] = "%.1f" % trans["tau_tr_ms"]
    cfg["t_be"] = "%d" % t_be_floor
    cfg["t_min_duty"] = "%d" % t_be_floor
    if meta.get("voltage_used_v"):
        cfg["v_nom"] = "%.4f" % meta["voltage_used_v"]

    keys = ["platform", "workload", "v_nom", "p_idle_mw", "p_sleep_mw",
            "e_tr_mj", "tau_tr_ms", "lambda", "alpha", "t_hat0", "t_be",
            "t_max", "t_min_energy", "t_min_balanced", "t_min_latency",
            "t_min_duty", "inhibit_latency", "fixed_ms", "trace_mode"]
    for k in order:
        if k not in keys:
            keys.append(k)

    flags = [k for k, v in provenance["flags"].items() if v]
    lines = [
        "# Hardware-calibrated simulator configuration for device '%s'." % device,
        "# Generated by tools/hw_bench/extract_scalars.py from an input power log.",
        "# Input log: %s" % os.path.basename(input_path),
        "#   sha256=%s" % sha256,
        "#   samples=%d duration=%.2f s fs=%.1f Hz  columns=%s -> %s"
        % (meta["samples"], meta["duration_s"], meta["fs_hz"],
           meta["timestamp_column"], meta["power_column"]),
        "#   state separation: P_idle=%.3f mW (%.1f%% awake) P_sleep=%.4f mW (%.1f%% sleep)"
        % (states["p_idle_mw"], 100 * states["awake_fraction"],
           states["p_sleep_mw"], 100 * states["sleep_fraction"]),
        "#   transitions: n=%d cycles  tau_entry=%.2f ms tau_exit=%.2f ms  tau_tr=%.2f ms"
        % (trans["n_cycles"], trans["tau_entry_ms"], trans["tau_exit_ms"], trans["tau_tr_ms"]),
        "#   E_tr=%.4f mJ  T_be=%.2f ms (Eq. 1) -> floor %d ms"
        % (trans["e_tr_mj"], t_be_ms, t_be_floor),
        "# Provenance check (tools/check_log_provenance.py): %s" % provenance["verdict"],
        "#   flags: %s" % (", ".join(flags) if flags else "none"),
        "#   fast_share=%.4f acf1_diff=%.3f uniform_grid=%s"
        % (provenance["fast_share"], provenance["acf1_diff"], provenance["uniform_grid"]),
        "# Template: %s (workload %s)."
        % (os.path.relpath(template_path, ROOT), tmpl.get("workload", "?")),
        "# NOTE: these scalars are only as trustworthy as the log. Keep the original",
        "# log and its provenance report; do not present simulator output as device data.",
    ]
    for k in keys:
        if k in cfg:
            lines.append("%s %s" % (k, cfg[k]))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return cfg


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="power log CSV (Monsoon HVPM / Nordic PPK2 export)")
    ap.add_argument("--device", required=True,
                    help="device tag for config/hw_<device>.cfg and comments")
    ap.add_argument("--workload", choices=["web", "arvr", "sensing"],
                    help="selects template config/sim_<workload>.cfg")
    ap.add_argument("--template", help="explicit template config (overrides --workload)")
    ap.add_argument("--out", help="output config path (default config/hw_<device>.cfg)")
    ap.add_argument("--voltage", type=float, default=3.8,
                    help="supply voltage when the log has current but no voltage column (V)")
    ap.add_argument("--p-idle-mw", type=float, default=None, help="override idle power (mW)")
    ap.add_argument("--p-sleep-mw", type=float, default=None, help="override sleep power (mW)")
    ap.add_argument("--min-sleep-ms", type=float, default=50.0,
                    help="ignore sleep runs shorter than this (ms, default 50)")
    ap.add_argument("--max-transition-ms", type=float, default=500.0,
                    help="maximum entry or exit transition window (ms, default 500)")
    ap.add_argument("--json", action="store_true", help="emit JSON summary")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.exists(args.log):
        print("error: log not found: %s" % args.log, file=sys.stderr)
        return 2
    template = args.template
    if template is None:
        if args.workload is None:
            print("error: give --workload web|arvr|sensing or --template PATH",
                  file=sys.stderr)
            return 2
        template = os.path.join(ROOT, "config", "sim_%s.cfg" % args.workload)
    if not os.path.exists(template):
        print("error: template config not found: %s" % template, file=sys.stderr)
        return 2
    out_path = args.out or os.path.join(ROOT, "config", "hw_%s.cfg" % args.device)

    try:
        ts, power, meta = load_power_log(args.log, voltage_default=args.voltage)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    with open(args.log, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()

    try:
        prov = run_provenance_check(ts, power)
    except Exception as exc:  # noqa: BLE001 - report any checker failure cleanly
        print("error: provenance check failed: %s" % exc, file=sys.stderr)
        return 2

    summary = {
        "input": os.path.abspath(args.log),
        "sha256": sha,
        "device": args.device,
        "template": os.path.relpath(template, ROOT),
        "meta": meta,
        "provenance": prov,
    }

    if prov["verdict"] == "SYNTHETIC_SUSPECTED":
        summary["status"] = "REJECTED"
        summary["reason"] = ("provenance check classified the log as SYNTHETIC_SUSPECTED; "
                             "no hardware config was written")
        if args.json:
            print(json.dumps(summary, indent=2, default=str))
        else:
            print("REJECTED: %s carries the synthetic-profile signature." % args.log)
            print("  verdict: %s  flags: %s"
                  % (prov["verdict"], ", ".join(k for k, v in prov["flags"].items() if v)))
            for r in prov["reasons"]:
                print("    - %s" % r)
            print("  no config file was written (use a genuine measured log instead).")
        return 3
    if prov["verdict"] == "INCONCLUSIVE":
        print("WARNING: provenance check returned INCONCLUSIVE; continuing, but "
              "verify the log's origin before reporting any number.", file=sys.stderr)

    try:
        states = estimate_power_states(power, args.p_idle_mw, args.p_sleep_mw)
        trans = measure_transitions(ts, power, states,
                                    min_sleep_ms=args.min_sleep_ms,
                                    max_transition_ms=args.max_transition_ms)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 4

    t_be = breakeven_ms(states["p_idle_mw"], states["p_sleep_mw"],
                        trans["e_tr_mj"], trans["tau_tr_ms"])
    t_be_floor = max(1, int(math.floor(t_be)))
    cfg = write_hw_config(out_path, template, args.device, args.log, sha, meta,
                          states, trans, t_be, t_be_floor, prov)

    summary.update({
        "status": "OK",
        "output_config": os.path.abspath(out_path),
        "config_values": cfg,
        "states": {k: v for k, v in states.items() if k not in ("cycles",)},
        "transitions": {k: v for k, v in trans.items() if k != "cycles"},
        "T_be_ms": t_be,
        "T_be_floor_ms": t_be_floor,
    })

    if args.json:
        print(json.dumps(summary, indent=2, default=str))
        return 0
    if args.quiet:
        return 0

    print("== %s" % args.log)
    print("   device=%s  samples=%d  duration=%.2f s  fs=%.1f Hz"
          % (args.device, meta["samples"], meta["duration_s"], meta["fs_hz"]))
    print("   columns: %s (timestamp) / %s (%s)"
          % (meta["timestamp_column"], meta["power_column"], meta["power_from"]))
    print("   provenance: %s  flags: %s"
          % (prov["verdict"], ", ".join(k for k, v in prov["flags"].items() if v) or "none"))
    print("   P_idle=%.3f mW (%.1f%% awake)  P_sleep=%.4f mW (%.1f%% sleep)  threshold=%.3f mW"
          % (states["p_idle_mw"], 100 * states["awake_fraction"],
             states["p_sleep_mw"], 100 * states["sleep_fraction"], states["threshold_mw"]))
    print("   cycles=%d  tau_entry=%.2f ms  tau_exit=%.2f ms  tau_tr=%.2f +/- %.2f ms"
          % (trans["n_cycles"], trans["tau_entry_ms"], trans["tau_exit_ms"],
             trans["tau_tr_ms"], trans["tau_tr_std_ms"]))
    print("   E_tr=%.4f +/- %.4f mJ  ->  T_be=%.2f ms (floor %d ms)"
          % (trans["e_tr_mj"], trans["e_tr_std_mj"], t_be, t_be_floor))
    print("   wrote %s" % os.path.relpath(out_path, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
