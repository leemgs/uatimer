#!/usr/bin/env python3
"""Evaluate every simulator policy on the two public, non-synthetic trace sets.

  esp32      traces/public/esp32_ppk2_24h.trace  (real 24 h PPK2 wake gaps)
             with config/sim_public_esp32.cfg   (MEASURED platform scalars)
  lorawan50  the 50 traces/public/lorawan_*.trace sessions (real uplink gaps)
             with config/sim_sensing.cfg        (modeled IoT platform scalars)

Outputs
  results/sim_public_runs.csv     one row per (dataset, trace, condition)
  results/sim_public_traces.csv   aggregated per (dataset, condition)
  results/table_public_traces.tex table body for the manuscript

All energy/delay values are MODELED outputs of Eq. (7) accounting; only the
trace timings (and, for esp32, the platform scalars) are measured.
"""
import csv
import math
import os
import statistics as st
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
EXE = os.path.join(ROOT, "build", "uatimer_simulate")
PUB = os.path.join(ROOT, "traces", "public")

CONDS = ["baseline", "fixed", "fixed_tbe", "lr", "lr_oneshot", "lr_floor", "spin",
         "sliding", "uatimer", "A0_ewma", "A1_floor", "A2_mode", "duty_off", "no_amort",
         "oracle", "oracle_dm"]
LABEL = {
    "baseline": "Baseline (no suspend)", "fixed": "Fixed 5 s timeout",
    "fixed_tbe": r"Fixed $T_{be}$ (break-even)", "lr": "LR re-arming",
    "lr_oneshot": "LR single-shot", "lr_floor": r"LR + $T_{be}$ floor",
    "spin": "Adaptive spin-down", "sliding": "Sliding window (16)",
    "uatimer": "UATimer", "A0_ewma": "A0 EWMA only", "A1_floor": "A1 +floor",
    "A2_mode": "A2 +mode", "duty_off": r"A3 $-$ duty", "no_amort": r"A3 $-$ amort. floor",
    "oracle": "Clairvoyant", "oracle_dm": "Clairvoyant at same delay",
}


def run_one(trace, cfg):
    out = subprocess.run([EXE, trace, cfg], capture_output=True, text=True, check=True).stdout
    return list(csv.DictReader(out.strip().splitlines()))


def main():
    sets = {"esp32": [], "lorawan50": []}
    sets["esp32"].append((os.path.join(PUB, "esp32_ppk2_24h.trace"),
                          os.path.join(ROOT, "config", "sim_public_esp32.cfg")))
    idx = list(csv.DictReader(open(os.path.join(PUB, "index.csv"))))
    for row in idx:
        sets["lorawan50"].append((os.path.join(PUB, row["trace"]),
                                  os.path.join(ROOT, "config", "sim_sensing.cfg")))
    runs = []
    for ds, items in sets.items():
        for trace, cfg in items:
            for r in run_one(trace, cfg):
                r = dict(r)
                r["dataset"] = ds
                r["trace"] = os.path.basename(trace)
                runs.append(r)
    fields = ["dataset", "trace", "condition", "events", "suspends", "unprofitable",
              "inhibited", "sleep_ms", "idle_ms", "awake_ms", "energy_mj", "mean_delay_ms",
              "delayed", "p50_delay_ms", "p95_delay_ms", "p99_delay_ms", "max_delay_ms",
              "delay_std_ms", "sleep_p50_ms", "sleep_p95_ms", "sleep_p99_ms", "sleep_max_ms"]
    with open(os.path.join(RES, "sim_public_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(runs)

    agg = []
    for ds in sets:
        for cnd in CONDS:
            rs = [r for r in runs if r["dataset"] == ds and r["condition"] == cnd]
            if not rs:
                continue
            ev = sum(float(r["events"]) for r in rs)
            en = sum(float(r["energy_mj"]) for r in rs)
            de = sum(float(r["mean_delay_ms"]) * float(r["events"]) for r in rs) / ev
            sp = st.mean(float(r["suspends"]) for r in rs)
            up = st.mean(float(r["unprofitable"]) for r in rs)
            agg.append({"dataset": ds, "condition": cnd, "traces": len(rs), "events": f"{ev:.0f}",
                        "energy_mj": f"{en:.2f}", "mean_delay_ms": f"{de:.3f}",
                        "suspends_mean": f"{sp:.1f}", "unprofitable_mean": f"{up:.1f}"})
        base = sum(float(r["energy_mj"]) for r in runs if r["dataset"] == ds and r["condition"] == "baseline")
        ora = sum(float(r["energy_mj"]) for r in runs if r["dataset"] == ds and r["condition"] == "oracle")
        dm = sum(float(r["energy_mj"]) for r in runs if r["dataset"] == ds and r["condition"] == "oracle_dm")
        for a in agg:
            if a["dataset"] != ds:
                continue
            e = float(a["energy_mj"])
            a["pct_vs_baseline"] = f"{100 * (e - base) / base:+.2f}"
            a["pct_above_oracle"] = f"{100 * (e - ora) / ora:+.2f}"
            a["pct_above_oracle_dm"] = f"{100 * (e - dm) / dm:+.2f}"
    with open(os.path.join(RES, "sim_public_traces.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(agg[0].keys()))
        w.writeheader()
        w.writerows(agg)

    # table body shows the policy subset cited in the manuscript text; the
    # full set of conditions stays in results/sim_public_traces.csv and runs
    tex_conds = ["baseline", "fixed", "fixed_tbe", "lr", "lr_floor", "sliding",
                 "uatimer", "A0_ewma", "oracle"]
    lines = [
        "% auto-generated by tools/public_trace_eval.py -- MODELED Eq. (7) output on real public traces",
        "\\begin{tabular}{llrrrr}",
        "\\toprule",
        "Trace set & Policy & Energy (mJ) & Delay (ms) & Suspend & Unprof. \\\\",
        "\\midrule",
    ]
    for ds, name in (("esp32", "ESP32 PPK2 24 h"), ("lorawan50", "LoRaWAN 50 sessions")):
        first = True
        for cnd in tex_conds:
            a = next(x for x in agg if x["dataset"] == ds and x["condition"] == cnd)
            nm = name if first else ""
            lines.append(f"{nm} & {LABEL[cnd]} & {float(a['energy_mj']):,.1f} & "
                         f"{float(a['mean_delay_ms']):.2f} & {float(a['suspends_mean']):.0f} & "
                         f"{float(a['unprofitable_mean']):.0f} \\\\")
            first = False
        if ds == "esp32":
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_public_traces.tex"), "w").write("\n".join(lines))
    for ds in ("esp32", "lorawan50"):
        print("==", ds)
        for a in agg:
            if a["dataset"] == ds:
                print(f"  {a['condition']:10s} E={a['energy_mj']:>12s} mJ  delay={a['mean_delay_ms']:>7s} ms "
                      f"vsBase={a['pct_vs_baseline']:>8s}%  aboveOracle={a['pct_above_oracle']:>9s}%")


if __name__ == "__main__":
    main()
