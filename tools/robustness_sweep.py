#!/usr/bin/env python3
"""MODELED robustness sweeps added for the Journal of Systems Architecture revision.

Two deterministic sweeps over the existing seeded campaign traces (20 traces per
workload), run through the production simulator and policy core:

  1. results/sim_breakeven_misspec.csv
     Break-even parameter misspecification. The device keeps its modeled power
     parameters (so its TRUE break-even time is unchanged and used to count
     unprofitable transitions), while the platform's configured T_be -- and the
     per-mode floors derived from it -- is wrong by a factor
     s in {0.25, 0.5, 1, 2, 4}. Shows how much a wrong platform scalar costs.

  2. results/sim_state_sensitivity.csv
     Sensitivity to three modeled low-power parameters:
       * wake latency tau_tr  x {0.25, 0.5, 1, 2, 4}
       * modeled per-transition "tail" energy e_tail = {0, 0.25, 0.5, 1, 2, 4} x E_tr
         (the e_tail term stands for radio-tail / post-resume energy after each
         transition; it is a MODEL parameter, not a radio measurement)
       * suspend power P_s x {0.25, 0.5, 1, 2, 4}, the platform scalar on which
         the saving depends through (P_i - P_s) (Section VII-A of the paper
         gives the analytic sensitivity dE/dP_s = total slept time).
     In every sweep T_be is recomputed from Eq. (1) so the configuration stays
     self-consistent, and the duty floor follows T_be.

Every output is a MODELED simulation result: the traces are synthetic, the
power profiles are synthetic, and the low-power constants are modeled
assumptions. No device power, radio energy or hardware wake latency was
measured.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import os
import statistics as st
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACES = os.path.join(ROOT, "traces", "campaign")
EXE = os.path.join(ROOT, "build", "uatimer_simulate")
OUT_DIR = RES

WORKLOADS = ["web", "arvr", "sensing"]
RUNS = 20
MISS_FACTORS = [0.25, 0.5, 1.0, 2.0, 4.0]
TAU_FACTORS = [0.25, 0.5, 1.0, 2.0, 4.0]
TAIL_FACTORS = [0.0, 0.25, 0.5, 1.0, 2.0, 4.0]
PS_FACTORS = [0.25, 0.5, 1.0, 2.0, 4.0]
CONDS = ["baseline", "fixed", "uatimer", "fixed_tbe", "oracle"]


def read_cfg(wl):
    path = os.path.join(ROOT, "config", f"sim_{wl}.cfg")
    kv = {}
    for line in open(path):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            kv[parts[0]] = parts[1]
    return kv


def write_cfg(kv, path):
    with open(path, "w") as f:
        for k, v in kv.items():
            f.write(f"{k} {v}\n")


def t_be_eq1(kv):
    """Break-even time of Eq. (1) in ms, rounded down to an integer ms like the
    existing sim_campaign sensitivity sweep (never below 1 ms)."""
    p_i = float(kv["p_idle_mw"])
    p_s = float(kv["p_sleep_mw"])
    e_tr = float(kv["e_tr_mj"]) + float(kv.get("e_tail_mj", 0.0))
    tau = float(kv["tau_tr_ms"])
    val = max(tau, (e_tr - p_s * tau / 1000.0) / (p_i - p_s) * 1000.0)
    return max(1, int(round(val - 0.5)))


def run_all(trace, cfg):
    """One simulator call returns every default condition row."""
    out = subprocess.run([EXE, trace, cfg], capture_output=True, text=True,
                         check=True).stdout
    return {r["condition"]: r for r in csv.DictReader(out.strip().splitlines())}


def mean_of(rows, key):
    return st.mean(float(r[key]) for r in rows)


def breakeven_misspec(tmpdir):
    out_rows = []
    for wl in WORKLOADS:
        base = read_cfg(wl)
        true_t_be = int(base["t_be"])
        for s in MISS_FACTORS:
            kv = dict(base)
            kv["t_be"] = str(max(1, int(round(true_t_be * s))))
            for k in ("t_min_energy", "t_min_balanced", "t_min_latency", "t_min_duty"):
                kv[k] = str(max(1, int(round(int(base[k]) * s))))
            # the device itself still has the original (true) break-even time
            kv["t_be_true"] = str(true_t_be)
            path = os.path.join(tmpdir, f"miss_{wl}_{s}.cfg")
            write_cfg(kv, path)
            got = {c: [] for c in CONDS}
            for r in range(1, RUNS + 1):
                trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
                rows = run_all(trace, path)
                for c in CONDS:
                    got[c].append(rows[c])
            means = {c: {k: mean_of(got[c], k) for k in
                         ("energy_mj", "mean_delay_ms", "suspends", "unprofitable")}
                     for c in CONDS}
            b = means["baseline"]["energy_mj"]
            ft = means["fixed_tbe"]["energy_mj"]
            for c in CONDS:
                out_rows.append({
                    "workload": wl,
                    "factor": f"{s:g}",
                    "configured_t_be_ms": kv["t_be"],
                    "true_t_be_ms": true_t_be,
                    "condition": c,
                    "energy_mj": f"{means[c]['energy_mj']:.4f}",
                    "mean_delay_ms": f"{means[c]['mean_delay_ms']:.4f}",
                    "suspends": f"{means[c]['suspends']:.2f}",
                    "unprofitable": f"{means[c]['unprofitable']:.2f}",
                    "pct_vs_baseline": f"{100 * (means[c]['energy_mj'] - b) / b:+.2f}",
                    "pct_vs_fixed_tbe": f"{100 * (means[c]['energy_mj'] - ft) / ft:+.2f}",
                })
    path = os.path.join(OUT_DIR, "sim_breakeven_misspec.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print("wrote", os.path.relpath(path, ROOT), f"({len(out_rows)} rows)")
    return out_rows


def state_sensitivity(tmpdir):
    out_rows = []
    sweeps = []
    for f in TAU_FACTORS:
        sweeps.append(("tau_tr", f, {"tau_tr_ms": f}))
    for f in TAIL_FACTORS:
        sweeps.append(("e_tail", f, {"e_tail_factor": f}))
    for f in PS_FACTORS:
        sweeps.append(("p_sleep", f, {"p_sleep_factor": f}))
    for wl in WORKLOADS:
        base = read_cfg(wl)
        for sweep, level, over in sweeps:
            kv = dict(base)
            if sweep == "tau_tr":
                kv["tau_tr_ms"] = f"{float(base['tau_tr_ms']) * over['tau_tr_ms']:.4f}"
                label = f"x{level:g}"
            elif sweep == "e_tail":
                e_tail = float(base["e_tr_mj"]) * over["e_tail_factor"]
                kv["e_tail_mj"] = f"{e_tail:.6f}"
                label = f"x{level:g}"
            else:  # p_sleep
                kv["p_sleep_mw"] = f"{float(base['p_sleep_mw']) * over['p_sleep_factor']:.6f}"
                label = f"x{level:g}"
            # self-consistent break-even from Eq. (1); the duty floor follows T_be
            kv["t_be"] = str(t_be_eq1(kv))
            kv["t_min_duty"] = kv["t_be"]
            path = os.path.join(tmpdir, f"state_{wl}_{sweep}_{level}.cfg")
            write_cfg(kv, path)
            got = {c: [] for c in CONDS}
            for r in range(1, RUNS + 1):
                trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
                rows = run_all(trace, path)
                for c in CONDS:
                    got[c].append(rows[c])
            means = {c: {k: mean_of(got[c], k) for k in
                         ("energy_mj", "mean_delay_ms", "suspends", "unprofitable")}
                     for c in CONDS}
            b = means["baseline"]["energy_mj"]
            for c in CONDS:
                out_rows.append({
                    "sweep": sweep,
                    "level": label,
                    "workload": wl,
                    "condition": c,
                    "t_be_ms": kv["t_be"],
                    "e_tr_mj": base["e_tr_mj"],
                    "e_tail_mj": kv.get("e_tail_mj", "0"),
                    "tau_tr_ms": kv["tau_tr_ms"],
                    "energy_mj": f"{means[c]['energy_mj']:.4f}",
                    "mean_delay_ms": f"{means[c]['mean_delay_ms']:.4f}",
                    "suspends": f"{means[c]['suspends']:.2f}",
                    "unprofitable": f"{means[c]['unprofitable']:.2f}",
                    "pct_vs_baseline": f"{100 * (means[c]['energy_mj'] - b) / b:+.2f}",
                })
    path = os.path.join(OUT_DIR, "sim_state_sensitivity.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print("wrote", os.path.relpath(path, ROOT), f"({len(out_rows)} rows)")
    return out_rows


def main(argv=None):
    global OUT_DIR
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=RES, help="directory for the CSV outputs")
    a = ap.parse_args(argv)
    OUT_DIR = a.out_dir
    os.makedirs(OUT_DIR, exist_ok=True)
    if not os.path.exists(EXE):
        print(f"missing {EXE}: build the simulator first", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as tmpdir:
        breakeven_misspec(tmpdir)
        state_sensitivity(tmpdir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
