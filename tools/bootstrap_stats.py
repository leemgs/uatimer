#!/usr/bin/env python3
"""Paired bootstrap statistics on the per-run/per-session simulation results.

Reads results/sim_runs.csv (1,020-run synthetic campaign; 20 traces per
workload) and results/sim_public_runs.csv (ESP32 single trace; 50 LoRaWAN
sessions) and computes, with 10,000 paired bootstrap resamples (fixed seed):
  * UATimer's mean excess over the delay-matched clairvoyant bound (%),
  * paired energy difference UATimer - comparator in mJ and in % of the
    comparator mean, with 95% percentile intervals,
  * the bootstrap probability that UATimer uses less energy on a run.

Outputs
  results/bootstrap_stats.json
  results/table_bootstrap.tex

SPDX-License-Identifier: Apache-2.0
"""
import csv
import json
import os
import random

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
B = 10000
RNG = random.Random(20270102)
COMPARATORS = ["fixed_tbe", "lr", "sliding", "fixed", "spin", "lr_floor"]


def percentile(xs, p):
    ys = sorted(xs)
    k = (len(ys) - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, len(ys) - 1)
    return ys[lo] + (ys[hi] - ys[lo]) * (k - lo)


def bootstrap_paired(a, b):
    """Mean of a-b (a=uatimer, b=comparator) with 95% percentile CI."""
    n = len(a)
    diffs = [x - y for x, y in zip(a, b)]
    mean = sum(diffs) / n
    boot = []
    for _ in range(B):
        s = 0.0
        for _ in range(n):
            s += diffs[RNG.randrange(n)]
        boot.append(s / n)
    lo, hi = percentile(boot, 2.5), percentile(boot, 97.5)
    p_lower = sum(1 for v in boot if v < 0) / B
    return {"mean_diff_mJ": round(mean, 4), "ci95_mJ": [round(lo, 4), round(hi, 4)],
            "prob_uatimer_lower": round(p_lower, 4)}


def load_sim():
    rows = list(csv.DictReader(open(os.path.join(RES, "sim_runs.csv"))))
    by = {}
    for r in rows:
        by.setdefault((r["workload"], r["condition"]), {})[r["run"]] = r
    return by


def load_public():
    rows = list(csv.DictReader(open(os.path.join(RES, "sim_public_runs.csv"))))
    by = {}
    for r in rows:
        by.setdefault((r["dataset"], r["condition"]), {})[r["trace"]] = r
    return by


def analyse(by, workload, keys):
    out = {"workload": workload, "n_units": len(keys), "comparators": {}}
    def energies(cond):
        return [float(by[(workload, cond)][k]["energy_mj"]) for k in keys]
    ua = energies("uatimer")
    orc = energies("oracle_dm")
    excess = [100.0 * (u - o) / o for u, o in zip(ua, orc)]
    boot = []
    n = len(excess)
    for _ in range(B):
        boot.append(sum(excess[RNG.randrange(n)] for _ in range(n)) / n)
    out["excess_over_oracle_dm_pct"] = {
        "mean": round(sum(excess) / n, 4),
        "ci95": [round(percentile(boot, 2.5), 4), round(percentile(boot, 97.5), 4)],
    }
    for c in COMPARATORS:
        if (workload, c) not in by:
            continue
        comp = energies(c)
        res = bootstrap_paired(ua, comp)
        comp_mean = sum(comp) / n
        res["pct_of_comparator"] = round(100.0 * res["mean_diff_mJ"] / comp_mean, 3) if comp_mean else None
        res["uatimer_mean_mJ"] = round(sum(ua) / n, 3)
        res["comparator_mean_mJ"] = round(comp_mean, 3)
        out["comparators"][c] = res
    return out


def main():
    sim = load_sim()
    runs = sorted({r["run"] for k, v in sim.items() for r in v.values()})
    out = {"method": ("paired bootstrap over traces/sessions (10,000 resamples, seed 20270102); "
                      "percentile 95% intervals; modeled Eq. (13) energies from results/sim_*.csv"),
           "B": B, "workloads": {}}
    for wl in ("web", "arvr", "sensing"):
        out["workloads"][wl] = analyse(sim, wl, runs)

    pub = load_public()
    for ds in ("esp32", "lorawan50"):
        keys = sorted({r["trace"] for k, v in pub.items() if k[0] == ds for r in v.values()})
        if len(keys) >= 2:
            out["workloads"][ds] = analyse(pub, ds, keys)
        else:
            # single trace: paired bootstrap is not defined; report the point values
            d = {"workload": ds, "n_units": len(keys), "note": "single trace: no resampling CI",
                 "comparators": {}}
            ua = float(pub[(ds, "uatimer")][keys[0]]["energy_mj"])
            orc = float(pub[(ds, "oracle_dm")][keys[0]]["energy_mj"])
            d["excess_over_oracle_dm_pct"] = {"mean": round(100.0 * (ua - orc) / orc, 4), "ci95": None}
            for c in COMPARATORS:
                if (ds, c) in pub:
                    comp = float(pub[(ds, c)][keys[0]]["energy_mj"])
                    d["comparators"][c] = {"mean_diff_mJ": round(ua - comp, 4), "ci95_mJ": None,
                                           "pct_of_comparator": round(100.0 * (ua - comp) / comp, 3),
                                           "uatimer_mean_mJ": round(ua, 3),
                                           "comparator_mean_mJ": round(comp, 3)}
            out["workloads"][ds] = d
    json.dump(out, open(os.path.join(RES, "bootstrap_stats.json"), "w"), indent=2)

    labels = {"web": "Web browsing", "arvr": "AR/VR", "sensing": "Sensing",
              "lorawan50": "LoRaWAN (50 sessions)", "esp32": "ESP32 (1 trace)"}
    lines = [
        "% auto-generated by tools/bootstrap_stats.py",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.17\\linewidth}>{\\raggedright\\arraybackslash}p{0.10\\linewidth}r>{\\raggedright\\arraybackslash}p{0.21\\linewidth}r>{\\raggedright\\arraybackslash}p{0.09\\linewidth}}",
        "\\toprule",
        "Workload & Comp. & $\\Delta$ mJ & 95\\% CI (mJ) & $\\Delta$\\% & $P(<)$ \\\\",
        "\\midrule",
    ]
    for wl in ("web", "arvr", "sensing", "lorawan50"):
        w = out["workloads"][wl]
        ex = w["excess_over_oracle_dm_pct"]
        ci = ex["ci95"]
        lines.append(f"\\multicolumn{{6}}{{l}}{{{labels[wl]}: UATimer excess over delay-matched oracle "
                     f"{ex['mean']:.2f}\\% (95\\% CI {ci[0]:.2f}--{ci[1]:.2f}\\%)}} \\\\")
        for c, r in w["comparators"].items():
            ci = r["ci95_mJ"]
            lines.append(f" & {c.replace('_', ' ')} & {r['mean_diff_mJ']:+.1f} & "
                         f"[{ci[0]:+.1f}, {ci[1]:+.1f}] & {r['pct_of_comparator']:+.1f}\\% & "
                         f"{r['prob_uatimer_lower']:.2f} \\\\")
        lines.append("\\midrule")
    lines[-1] = "\\bottomrule"
    lines += ["\\end{tabular}", ""]
    open(os.path.join(RES, "table_bootstrap.tex"), "w").write("\n".join(lines))
    print(json.dumps({k: v["excess_over_oracle_dm_pct"] for k, v in out["workloads"].items()}, indent=2))
    print("wrote results/bootstrap_stats.json")


if __name__ == "__main__":
    main()
