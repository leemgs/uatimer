#!/usr/bin/env python3
"""Verify the JSA-revision robustness sweeps (results/sim_breakeven_misspec.csv
and results/sim_state_sensitivity.csv).

Checks
  1. Re-running tools/robustness_sweep.py into a temporary directory reproduces
     both committed CSVs byte for byte (deterministic MODELED outputs).
  2. The unity rows (misspecification factor 1, tau x1, e_tail x0) reproduce the
     committed campaign means of results/sim_runs.csv for every shared
     (workload, condition) cell.
  3. Internal checks: unprofitable transitions are zero at factor >= 2 on web
     (floor above the true break-even), AR/VR makes no UATimer transitions in
     every setting (inhibit), and the sweep never reports a delay above tau_tr.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import os
import statistics as st
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
SWEEP = os.path.join(ROOT, "tools", "robustness_sweep.py")


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def campaign_means():
    rows = read(os.path.join(RES, "sim_runs.csv"))
    cell = {}
    for r in rows:
        cell.setdefault((r["workload"], r["condition"]), []).append(float(r["energy_mj"]))
    return {k: st.mean(v) for k, v in cell.items()}


def main():
    problems = []
    miss = read(os.path.join(RES, "sim_breakeven_misspec.csv"))
    state = read(os.path.join(RES, "sim_state_sensitivity.csv"))

    # 1. deterministic re-run
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, SWEEP, "--out-dir", tmp],
                       check=True, capture_output=True)
        for name in ("sim_breakeven_misspec.csv", "sim_state_sensitivity.csv"):
            a = open(os.path.join(RES, name), "rb").read()
            b = open(os.path.join(tmp, name), "rb").read()
            if a != b:
                problems.append(f"re-run differs from committed {name}")

    # 2. unity rows reproduce the campaign means
    camp = campaign_means()
    for r in miss:
        if r["factor"] == "1" and r["condition"] in ("baseline", "fixed", "uatimer", "fixed_tbe"):
            ref = camp[(r["workload"], r["condition"])]
            if abs(float(r["energy_mj"]) - ref) > 0.01:
                problems.append(f"misspec unity row {r['workload']}/{r['condition']} "
                                f"{r['energy_mj']} != campaign {ref:.4f}")
    for r in state:
        unity = (r["sweep"] == "tau_tr" and r["level"] == "x1") or \
                (r["sweep"] == "e_tail" and r["level"] == "x0")
        if unity and r["condition"] in ("baseline", "uatimer", "fixed_tbe"):
            ref = camp[(r["workload"], r["condition"])]
            if abs(float(r["energy_mj"]) - ref) > 0.01:
                problems.append(f"state unity row {r['sweep']} {r['workload']}/{r['condition']} "
                                f"{r['energy_mj']} != campaign {ref:.4f}")

    # 3. internal invariants
    for r in miss:
        if r["workload"] == "arvr" and r["condition"] == "uatimer":
            if float(r["suspends"]) != 0.0 or float(r["mean_delay_ms"]) != 0.0:
                problems.append(f"AR/VR inhibit violated at factor {r['factor']}")
        if r["workload"] == "web" and r["condition"] == "uatimer" and float(r["factor"]) >= 2:
            if float(r["unprofitable"]) != 0.0:
                problems.append(f"web unprofitable != 0 at factor {r['factor']}")
    for r in state:
        if float(r["mean_delay_ms"]) > float(r["tau_tr_ms"]) + 1e-6:
            problems.append(f"delay above tau_tr in {r['sweep']} {r['level']} {r['workload']}")
    for r in state:
        if r["workload"] == "arvr" and r["condition"] == "uatimer":
            if float(r["suspends"]) != 0.0:
                problems.append(f"AR/VR inhibit violated in {r['sweep']} {r['level']}")
    for r in state:
        if r["condition"] == "oracle":
            pass  # oracle rows are bounds only

    if problems:
        for p in problems[:20]:
            print("FAIL:", p)
        print(f"\n{len(problems)} robustness problems")
        return 1
    print(f"robustness sweeps verified: {len(miss)} misspecification rows, "
          f"{len(state)} state-sensitivity rows; deterministic re-run matches; "
          f"unity rows match results/sim_runs.csv; invariants hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
