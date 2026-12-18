#!/usr/bin/env python3
"""Jitter-robustness sweep for the period-amortized floor (Section VI-C).

The main campaign uses one jitter shape for periodic sensing (10 s +-200 ms,
2 %).  Section VII-D notes that the amortized floor's tolerance delta was only
exercised on that shape.  This script varies the jitter amplitude of synthetic
periodic sensing traces from 0 % to 30 % (uniform, +-j % of the 10 s period,
600 s window, the same 20 seeds as the campaign: seed 2026 + run index) and
runs the production simulator on each level for three conditions:

  uatimer   the full policy (duty-cycled label, amortized floor enabled)
  no_amort  the same policy with the floor held unconditionally at T_be
            (identical to fixed T_be on this trace; the 6.0 mJ value)
  oracle    the clairvoyant bound under the same accounting (Eq. 7)

The level jitter = 2 % uses the same seeds and generator as
tools/gen_trace.py's gen_sensing(), so it reproduces the campaign's sensing
rows.  Output: results/sim_jitter_robustness.csv (one row per jitter level).
The check that the file agrees with a re-run is in tools/verify_amort_jitter.py.

All numbers are MODELED simulation outputs (synthetic traces, modeled power
profile); no device is involved.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import math
import os
import random
import statistics as st
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(ROOT, "results", "sim_jitter_robustness.csv")
DEFAULT_SIM = os.path.join(ROOT, "build", "uatimer_simulate")
DEFAULT_CFG = os.path.join(ROOT, "config", "sim_sensing.cfg")

PERIOD_MS = 10_000
WINDOW_MS = 600_000
MODE_DUTY = 3
CONDITIONS = ("uatimer", "no_amort", "oracle")


def gen_sensing_jitter(jitter_pct, seed):
    """Same shape as tools/gen_trace.py:gen_sensing, with a variable jitter."""
    rng = random.Random(seed)
    amp = int(round(PERIOD_MS * jitter_pct / 100.0))
    rows, t = [], 0
    while t < WINDOW_MS:
        d = PERIOD_MS + rng.randint(-amp, amp)
        rows.append((d, MODE_DUTY))
        t += d
    return rows


def run_condition(sim, cfg, trace_path, condition):
    out = subprocess.run([sim, trace_path, cfg, "--only", condition],
                         capture_output=True, text=True, check=True).stdout
    row = list(csv.DictReader(out.strip().splitlines()))[0]
    return {
        "energy_mj": float(row["energy_mj"]),
        "mean_delay_ms": float(row["mean_delay_ms"]),
        "suspends": int(row["suspends"]),
        "events": int(row["events"]),
    }


def ci95(vals):
    n = len(vals)
    if n < 2:
        return 0.0
    sd = st.stdev(vals)
    # Student-t 95 % two-sided critical value, n = 20 (df = 19) -> 2.093.
    tcrit = 2.093 if n == 20 else 2.0
    return tcrit * sd / math.sqrt(n)


def sweep(jitters, runs, seed, sim, cfg, quiet=False):
    if not os.path.exists(sim):
        sys.exit(f"missing {sim}; build it first: make all")
    if not os.path.exists(cfg):
        sys.exit(f"missing {cfg}; run: python3 tools/build_sim_configs.py")
    rows = []
    for jit in jitters:
        vals = {c: {"energy": [], "delay": [], "suspends": [], "events": 0}
                for c in CONDITIONS}
        for r in range(runs):
            trace = gen_sensing_jitter(jit, seed + r)
            with tempfile.NamedTemporaryFile("w", suffix=".trace", delete=False) as f:
                f.write(f"# synthetic sensing jitter +-{jit}% run {r + 1}; "
                        f"seed={seed + r}; 10 s period, {WINDOW_MS / 1000:.0f} s window\n")
                for d, m in trace:
                    f.write(f"{d} {m}\n")
                path = f.name
            try:
                for c in CONDITIONS:
                    out = run_condition(sim, cfg, path, c)
                    vals[c]["energy"].append(out["energy_mj"])
                    vals[c]["delay"].append(out["mean_delay_ms"])
                    vals[c]["suspends"].append(out["suspends"])
                    vals[c]["events"] += out["events"]
            finally:
                os.unlink(path)
        u_e = st.mean(vals["uatimer"]["energy"])
        n_e = st.mean(vals["no_amort"]["energy"])
        o_e = st.mean(vals["oracle"]["energy"])
        row = {
            "jitter_pct": jit,
            "traces": runs,
            "events_total": vals["uatimer"]["events"],
            "uatimer_energy_mj": f"{u_e:.4f}",
            "uatimer_ci95_mj": f"{ci95(vals['uatimer']['energy']):.4f}",
            "no_amort_energy_mj": f"{n_e:.4f}",
            "oracle_energy_mj": f"{o_e:.4f}",
            "uatimer_delay_ms": f"{st.mean(vals['uatimer']['delay']):.3f}",
            "uatimer_suspends": f"{st.mean(vals['uatimer']['suspends']):.2f}",
            "uatimer_over_oracle_pct": f"{100.0 * (u_e / o_e - 1.0):.2f}",
            "uatimer_vs_no_amort_pct": f"{100.0 * (u_e / n_e - 1.0):.2f}",
        }
        rows.append(row)
        if not quiet:
            print(f"  jitter +-{jit:2d}%: uatimer {u_e:.4f} mJ  "
                  f"(oracle {o_e:.4f}, no_amort {n_e:.4f})  "
                  f"delay {row['uatimer_delay_ms']} ms  "
                  f"gap to oracle {row['uatimer_over_oracle_pct']}%")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jitter", default="0,1,2,5,10,20,30",
                    help="comma-separated jitter amplitudes in percent")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--sim", default=DEFAULT_SIM)
    ap.add_argument("--config", default=DEFAULT_CFG)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    jitters = [int(x) if float(x).is_integer() else float(x) for x in a.jitter.split(",")]
    rows = sweep(jitters, a.runs, a.seed, a.sim, a.config, a.quiet)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {a.out} ({len(rows)} jitter levels, {a.runs} traces each)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
