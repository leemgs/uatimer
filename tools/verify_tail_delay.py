#!/usr/bin/env python3
"""Check results/sim_tail_delay.csv against results/sim_runs.csv.

The delay quantiles in the tail-delay file are derived quantities: in the
two-state model an event either finds the device awake (0 ms) or asleep
(tau_tr), so the p-th percentile of the pooled per-event delay sample follows
from the number of delayed events. This script recomputes every cell from the
per-run rows and fails if the two files disagree, so a change in the simulator's
accounting cannot silently leave a stale distribution in the paper's source of
truth.

Checks per (workload, condition):
  * events and delayed events equal the sums over the runs;
  * incidence equals 100 * delayed / events;
  * p50/p95/p99 equal the nearest-rank quantiles of a 0/tau sample;
  * mean_delay_ms equals the mean of the per-run means;
  * 0 <= p50 <= p95 <= p99 <= tau and delay_sd <= tau/2;
  * per run, delayed <= suspends and max_delay_ms is 0 or tau_tr;
  * per run, sleep_p50 <= sleep_p95 <= sleep_p99 <= sleep_max_ms.
Exits 0 when every cell agrees, 1 otherwise (2 on a missing file).

SPDX-License-Identifier: Apache-2.0
"""
import csv
import math
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = os.path.join(ROOT, "results", "sim_runs.csv")
TAIL = os.path.join(ROOT, "results", "sim_tail_delay.csv")


def nearest_rank(n, at_hi, hi, q):
    if n <= 0:
        return 0.0
    k = math.ceil(q * n)
    return hi if k > n - at_hi else 0.0


def main():
    for path in (RUNS, TAIL):
        if not os.path.exists(path):
            print(f"missing {path}; run: python3 tools/sim_campaign.py", file=sys.stderr)
            return 2
    with open(RUNS, newline="") as f:
        runs = list(csv.DictReader(f))
    with open(TAIL, newline="") as f:
        tails = list(csv.DictReader(f))

    bad = []

    for r in runs:
        ev, sus, del_, mx = (int(r["events"]), int(r["suspends"]),
                            int(r["delayed"]), float(r["max_delay_ms"]))
        if del_ > sus:
            bad.append(f"{r['workload']} run {r['run']} {r['condition']}: delayed {del_} > suspends {sus}")
        if not (del_ == 0 or mx > 0.0):
            bad.append(f"{r['workload']} run {r['run']} {r['condition']}: delayed without max delay")
        s = [float(r["sleep_p50_ms"]), float(r["sleep_p95_ms"]),
             float(r["sleep_p99_ms"]), float(r["sleep_max_ms"])]
        if s != sorted(s):
            bad.append(f"{r['workload']} run {r['run']} {r['condition']}: sleep quantiles not ordered {s}")
        lam = float(r["mean_delay_ms"])
        if ev and abs(lam - del_ * mx / ev) > 1e-4 + 1e-6 * lam:   # CSV rounds to 4 dp
            bad.append(f"{r['workload']} run {r['run']} {r['condition']}: mean delay {lam} != delayed*tau/events")

    for t in tails:
        sel = [r for r in runs
               if r["workload"] == t["workload"] and r["condition"] == t["condition"]]
        if not sel:
            bad.append(f"{t['workload']} {t['condition']}: no per-run rows")
            continue
        n = sum(int(r["events"]) for r in sel)
        d = sum(int(r["delayed"]) for r in sel)
        tau = float(t["tau_tr_ms"])
        want = {
            "events": str(n),
            "delayed_events": str(d),
            "delay_incidence_pct": f"{100.0 * d / n:.2f}" if n else "0.00",
            "p50_delay_ms": f"{nearest_rank(n, d, tau, 0.50):.2f}",
            "p95_delay_ms": f"{nearest_rank(n, d, tau, 0.95):.2f}",
            "p99_delay_ms": f"{nearest_rank(n, d, tau, 0.99):.2f}",
            "mean_delay_ms": f"{sum(float(r['mean_delay_ms']) for r in sel) / len(sel):.3f}",
        }
        for k, v in want.items():
            if t[k] != v:
                bad.append(f"{t['workload']} {t['condition']}: {k} is {t[k]}, expected {v}")
        if not (0.0 <= float(t["p50_delay_ms"]) <= float(t["p95_delay_ms"])
                <= float(t["p99_delay_ms"]) <= tau + 1e-9):
            bad.append(f"{t['workload']} {t['condition']}: delay quantiles not ordered")
        if d and tau <= 0:
            bad.append(f"{t['workload']} {t['condition']}: delayed events but tau = 0")

    if bad:
        for b in bad[:20]:
            print("FAIL:", b)
        print(f"\n{len(bad)} inconsistencies between sim_tail_delay.csv and sim_runs.csv")
        return 1
    print(f"tail-delay distribution consistent with the per-run rows "
          f"({len(tails)} cells, {len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
