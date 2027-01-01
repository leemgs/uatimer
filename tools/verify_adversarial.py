#!/usr/bin/env python3
"""Verify the adversarial / multi-seed trace sweep.

Checks
  1. Regenerating the traces (tools/adversarial_sweep.py --traces-dir tmp
     --out-dir tmp) reproduces the committed traces and both result CSVs byte
     for byte (seeded, deterministic MODELED outputs).
  2. Invariants on results/sim_adversarial.csv:
       * mean wake-up delay is between 0 and tau_tr of the workload config;
       * the clairvoyant bound (oracle) is no higher in energy than every
         causal policy on the same trace;
       * the latency-critical stream and the short-constant stream never
         suspend under UATimer (inhibit / floor), so energy equals baseline;
       * on the periodic stream with a violating interval, UATimer lies
         between the clairvoyant bound and the fixed T_be policy
         (oracle <= uatimer <= fixed_tbe), i.e. the revocation only ever
         restores the floor and never exceeds the unconditional-floor policy.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
SWEEP = os.path.join(ROOT, "tools", "adversarial_sweep.py")
TAU = {"burst_pause_jitter": 120.0, "bimodal_mix": 120.0, "phase_shift": 120.0,
       "very_long_idle": 120.0, "period_break": 2.0, "latency_stream": 120.0,
       "short_constant": 120.0}


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    problems = []
    rows = read(os.path.join(RES, "sim_adversarial.csv"))
    with tempfile.TemporaryDirectory() as tmp:
        tdir = os.path.join(tmp, "traces")
        odir = os.path.join(tmp, "results")
        subprocess.run([sys.executable, SWEEP, "--out-dir", odir,
                        "--traces-dir", tdir], check=True, capture_output=True)
        # compare the generated traces and index with the committed copies
        orig = os.path.join(ROOT, "traces", "adversarial")
        for name in sorted(os.listdir(orig)):
            a = open(os.path.join(orig, name), "rb").read()
            b = open(os.path.join(tdir, name), "rb").read()
            if a != b:
                problems.append(f"regenerated trace differs: {name}")
        for name in ("sim_adversarial.csv", "sim_adversarial_summary.csv"):
            a = open(os.path.join(RES, name), "rb").read()
            b = open(os.path.join(odir, name), "rb").read()
            if a != b:
                problems.append(f"re-run differs from committed {name}")

    cell = {}
    for r in rows:
        cell.setdefault((r["family"], r["seed"]), {})[r["condition"]] = r
    for (fam, seed), g in cell.items():
        tau = TAU[fam]
        for c in ("baseline", "fixed", "lr", "uatimer", "fixed_tbe", "oracle", "oracle_dm"):
            d = float(g[c]["mean_delay_ms"])
            if d < -1e-9 or d > tau + 1e-6:
                problems.append(f"{fam}/{seed}/{c}: delay {d} outside [0,{tau}]")
        eo = float(g["oracle"]["energy_mj"])
        for c in ("baseline", "fixed", "lr", "uatimer", "fixed_tbe", "oracle_dm"):
            if float(g[c]["energy_mj"]) + 1e-6 < eo:
                problems.append(f"{fam}/{seed}/{c}: energy below clairvoyant bound")
        if fam in ("latency_stream", "short_constant"):
            u = g["uatimer"]
            if float(u["suspends"]) != 0.0:
                problems.append(f"{fam}/{seed}: UATimer suspended ({u['suspends']})")
            if abs(float(u["energy_mj"]) - float(g["baseline"]["energy_mj"])) > 1e-6:
                problems.append(f"{fam}/{seed}: UATimer energy != baseline")
        if fam == "period_break":
            eu, ef = float(g["uatimer"]["energy_mj"]), float(g["fixed_tbe"]["energy_mj"])
            if eu > ef + 1e-6:
                problems.append(f"{fam}/{seed}: uatimer {eu} > fixed_tbe {ef}")

    if problems:
        for p in problems[:20]:
            print("FAIL:", p)
        print(f"\n{len(problems)} adversarial problems")
        return 1
    print(f"adversarial sweep verified: {len(rows)} run rows over {len(cell)} traces; "
          f"regenerated traces and CSVs match; invariants hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
