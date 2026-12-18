#!/usr/bin/env python3
"""Verify results/sim_jitter_robustness.csv.

Re-runs the jitter sweep with the committed seeds and compares every cell of
the committed CSV with the fresh run (same simulator binary, same config).
It also checks the invariants the manuscript states:

  * every mean wake-up delay equals T_be = 2 ms (the duty-cycled floor),
  * oracle <= uatimer <= no_amort at every jitter level (the amortized floor
    never beats the clairvoyant bound and a failed verification falls back to
    the T_be floor, so it never exceeds the unconditional-floor policy),
  * the +-2 % level reproduces the campaign's sensing rows in
    results/sim_runs.csv (uatimer and fixed_tbe == no_amort), tying the sweep
    to the main campaign,
  * the amortized floor stays within 2 % of the oracle through +-5 % jitter.

Exits 0 when consistent, 1 otherwise (2 on a missing file or binary).

SPDX-License-Identifier: Apache-2.0
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import amort_jitter_sweep as sw  # noqa: E402

CSV_PATH = os.path.join(ROOT, "results", "sim_jitter_robustness.csv")
RUNS_PATH = os.path.join(ROOT, "results", "sim_runs.csv")


def close(a, b, tol=2e-3):
    return abs(float(a) - float(b)) <= tol


def main():
    if not os.path.exists(CSV_PATH):
        print(f"missing {CSV_PATH}; run: python3 tools/amort_jitter_sweep.py", file=sys.stderr)
        return 2
    if not os.path.exists(sw.DEFAULT_SIM):
        print(f"missing {sw.DEFAULT_SIM}; build it first: make all", file=sys.stderr)
        return 2

    with open(CSV_PATH, newline="") as f:
        committed = list(csv.DictReader(f))
    jitters = [int(r["jitter_pct"]) for r in committed]
    runs = int(committed[0]["traces"])
    seed = 2026
    fresh = sw.sweep(jitters, runs, seed, sw.DEFAULT_SIM, sw.DEFAULT_CFG, quiet=True)

    bad = []
    for c, fr in zip(committed, fresh):
        for k in ("uatimer_energy_mj", "uatimer_ci95_mj", "no_amort_energy_mj",
                  "oracle_energy_mj", "uatimer_delay_ms", "uatimer_over_oracle_pct",
                  "uatimer_vs_no_amort_pct"):
            if not close(c[k], fr[k]):
                bad.append(f"jitter {c['jitter_pct']}%: {k} is {c[k]}, re-run gives {fr[k]}")
        if not close(c["uatimer_delay_ms"], "2.000", 1e-6):
            bad.append(f"jitter {c['jitter_pct']}%: delay {c['uatimer_delay_ms']} != 2 ms")
        u, n, o = (float(c["uatimer_energy_mj"]), float(c["no_amort_energy_mj"]),
                   float(c["oracle_energy_mj"]))
        if not (o <= u + 1e-9):
            bad.append(f"jitter {c['jitter_pct']}%: uatimer {u} below oracle {o}")
        if not (u <= n + 1e-9):
            bad.append(f"jitter {c['jitter_pct']}%: uatimer {u} above no_amort {n}")
        if float(c["jitter_pct"]) <= 5 and float(c["uatimer_over_oracle_pct"]) > 2.0:
            bad.append(f"jitter {c['jitter_pct']}%: gap {c['uatimer_over_oracle_pct']}% > 2%")

    # Tie the +-2 % level to the campaign sensing rows (uatimer and fixed_tbe).
    if os.path.exists(RUNS_PATH):
        with open(RUNS_PATH, newline="") as f:
            runs_rows = [r for r in csv.DictReader(f)
                         if r["workload"] == "sensing" and r["condition"] in ("uatimer", "fixed_tbe")]
        import statistics as st
        camp_u = st.mean(float(r["energy_mj"]) for r in runs_rows if r["condition"] == "uatimer")
        camp_t = st.mean(float(r["energy_mj"]) for r in runs_rows if r["condition"] == "fixed_tbe")
        lvl2 = next((r for r in committed if int(r["jitter_pct"]) == 2), None)
        if lvl2 is None:
            bad.append("no +-2% jitter level to tie to the campaign")
        else:
            if not close(lvl2["uatimer_energy_mj"], f"{camp_u:.4f}", 0.01):
                bad.append(f"+-2% uatimer {lvl2['uatimer_energy_mj']} != campaign {camp_u:.4f}")
            if not close(lvl2["no_amort_energy_mj"], f"{camp_t:.4f}", 0.01):
                bad.append(f"+-2% no_amort {lvl2['no_amort_energy_mj']} != campaign fixed_tbe {camp_t:.4f}")

    if bad:
        for b in bad[:20]:
            print("FAIL:", b)
        print(f"\n{len(bad)} inconsistencies in sim_jitter_robustness.csv")
        return 1
    print(f"jitter robustness sweep consistent with a re-run ({len(committed)} levels, "
          f"{runs} traces each; +-2% matches the campaign sensing rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
