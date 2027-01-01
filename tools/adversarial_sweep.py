#!/usr/bin/env python3
"""Adversarial / multi-seed trace sweep added for the JSA revision.

Seven synthetic trace families (20 seeds each, seeds 3000-3019), generated from
documented shapes that stress the policy where the campaign workloads do not:
abrupt regime changes, mixtures of two timescales, intervals longer than T_max,
a periodic stream with a violating interval, a latency-critical stream and very
short constant intervals. Every trace carries the context label the shipped rule
table would supply (0=energy, 1=balanced, 2=latency, 3=duty-cycled).

Outputs
  traces/adversarial/<family>_rNN.trace   the generated traces (synthetic)
  traces/adversarial/index.csv            one row per trace (seed, config, events)
  results/sim_adversarial.csv             one row per (family, seed, condition)
  results/sim_adversarial_summary.csv     means per (family, condition)

All numbers are MODELED simulation outputs from the production simulator; the
traces are synthetic and no device was measured.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import os
import random
import statistics as st
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACES = os.path.join(ROOT, "traces", "adversarial")
EXE = os.path.join(ROOT, "build", "uatimer_simulate")
SEEDS = list(range(3000, 3020))
CONDS = ["baseline", "fixed", "lr", "uatimer", "fixed_tbe", "oracle", "oracle_dm"]


def gen_burst_pause_jitter(rng):
    rows, t = [], 0
    while t < 300_000:
        for _ in range(rng.randint(3, 12)):
            d = int(round(rng.randint(80, 400) * rng.uniform(0.9, 1.1)))
            rows.append((d, 1)); t += d
            if t >= 300_000:
                break
        d = int(round(rng.randint(4000, 30000) * rng.uniform(0.9, 1.1)))
        rows.append((d, 1)); t += d
    return rows


def gen_bimodal_mix(rng):
    rows, t = [], 0
    while t < 300_000:
        d = rng.randint(150, 250) if rng.random() < 0.85 else rng.randint(1500, 3000)
        rows.append((d, 1)); t += d
    return rows


def gen_phase_shift(rng):
    rows, t = [], 0
    while t < 300_000:
        d = rng.randint(90, 110) if t < 150_000 else rng.randint(7000, 9000)
        rows.append((d, 1)); t += d
    return rows


def gen_very_long_idle(rng):
    return [(rng.randint(45_000, 120_000), 1) for _ in range(60)]


def gen_period_break(rng):
    rows, t = [], 0
    while t < 600_000:
        for _ in range(6):
            d = 10_000 + rng.randint(-200, 200)
            rows.append((d, 3)); t += d
        d = rng.randint(500, 1500)          # early wake: violates periodicity
        rows.append((d, 3)); t += d
    return rows


def gen_latency_stream(rng):
    rows, t = [], 0
    while t < 60_000:
        d = rng.randint(400, 5000) if rng.random() < 0.08 else rng.randint(16, 17)
        rows.append((d, 2)); t += d
    return rows


def gen_short_constant(rng):
    return [(rng.randint(5, 6), 1) for _ in range(1000)]


FAMILIES = {
    "burst_pause_jitter": (gen_burst_pause_jitter, "sim_web.cfg",
                           "3-12 event bursts (80-400 ms) and 4-30 s pauses, both +/-10% jitter"),
    "bimodal_mix": (gen_bimodal_mix, "sim_web.cfg",
                    "i.i.d. mixture: 85% 150-250 ms, 15% 1.5-3 s"),
    "phase_shift": (gen_phase_shift, "sim_web.cfg",
                    "abrupt regime change: 100 ms stream for 150 s, then 8 s intervals"),
    "very_long_idle": (gen_very_long_idle, "sim_web.cfg",
                       "60 intervals of 45-120 s, all longer than T_max = 30 s"),
    "period_break": (gen_period_break, "sim_sensing.cfg",
                     "10 s periodic sensing (+/-200 ms) with a 0.5-1.5 s violating interval every 7th"),
    "latency_stream": (gen_latency_stream, "sim_arvr.cfg",
                       "60 Hz frames with 8% gaps of 0.4-5 s (latency-critical label)"),
    "short_constant": (gen_short_constant, "sim_web.cfg",
                       "1000 constant 5-6 ms intervals, below the 226 ms break-even floor"),
}


def write_traces():
    os.makedirs(TRACES, exist_ok=True)
    index = []
    for fam, (fn, cfg, desc) in FAMILIES.items():
        for seed in SEEDS:
            rng = random.Random(seed)
            rows = fn(rng)
            path = os.path.join(TRACES, f"{fam}_r{seed - 2999:02d}.trace")
            with open(path, "w") as f:
                f.write(f"# synthetic adversarial trace: {fam}, seed {seed} (generated, not measured)\n")
                f.write(f"# {desc}\n")
                for d, m in rows:
                    f.write(f"{d} {m}\n")
            index.append({
                "family": fam, "seed": seed, "trace": os.path.relpath(path, TRACES),
                "config": cfg, "mode": rows[0][1], "events": len(rows),
                "window_ms": sum(d for d, _ in rows), "description": desc,
            })
    with open(os.path.join(TRACES, "index.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(index[0].keys()))
        w.writeheader()
        w.writerows(index)
    return index


def run_sim(trace, cfg):
    out = subprocess.run([EXE, trace, cfg], capture_output=True, text=True,
                         check=True).stdout
    return {r["condition"]: r for r in csv.DictReader(out.strip().splitlines())}


def main():
    global TRACES
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=RES)
    ap.add_argument("--traces-dir", default=TRACES)
    a = ap.parse_args()
    out_dir = a.out_dir
    TRACES = a.traces_dir
    os.makedirs(out_dir, exist_ok=True)
    if not os.path.exists(EXE):
        print(f"missing {EXE}: build the simulator first", file=sys.stderr)
        return 1

    index = write_traces()
    rows, per = [], {}
    for rec in index:
        fam, seed = rec["family"], rec["seed"]
        trace = os.path.join(TRACES, rec["trace"])
        cfg = os.path.join(ROOT, "config", rec["config"])
        got = run_sim(trace, cfg)
        for c in CONDS:
            r = got[c]
            row = {
                "family": fam, "seed": seed, "condition": c,
                "events": r["events"], "suspends": r["suspends"],
                "unprofitable": r["unprofitable"], "inhibited": r["inhibited"],
                "energy_mj": r["energy_mj"], "mean_delay_ms": r["mean_delay_ms"],
            }
            rows.append(row)
            per.setdefault((fam, c), []).append(row)

    path = os.path.join(out_dir, "sim_adversarial.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summ = []
    for fam in FAMILIES:
        base_e = st.mean(float(r["energy_mj"]) for r in per[(fam, "baseline")])
        ft_e = st.mean(float(r["energy_mj"]) for r in per[(fam, "fixed_tbe")])
        for c in CONDS:
            g = per[(fam, c)]
            e = st.mean(float(r["energy_mj"]) for r in g)
            d = st.mean(float(r["mean_delay_ms"]) for r in g)
            s = st.mean(float(r["suspends"]) for r in g)
            u = st.mean(float(r["unprofitable"]) for r in g)
            summ.append({
                "family": fam, "condition": c, "seeds": len(g),
                "energy_mj": f"{e:.4f}", "mean_delay_ms": f"{d:.4f}",
                "suspends": f"{s:.2f}", "unprofitable": f"{u:.2f}",
                "pct_vs_baseline": f"{100 * (e - base_e) / base_e:+.2f}",
                "pct_vs_fixed_tbe": f"{100 * (e - ft_e) / ft_e:+.2f}",
            })
    path = os.path.join(out_dir, "sim_adversarial_summary.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summ[0].keys()))
        w.writeheader()
        w.writerows(summ)
    print(f"wrote {os.path.relpath(path, ROOT)} ({len(summ)} rows); "
          f"{len(index)} traces, {len(rows)} run rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
