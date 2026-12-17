#!/usr/bin/env python3
"""Re-verify the synthetic (modeled) power profiles in data/synthetic_profiles/.

For every workload CSV this script recomputes, from the samples themselves:

  * the sample count and the sample interval,
  * the integrated energy  sum(power_mw) * dt  (mJ),
  * the average power (mW) and the average current (mA, power / voltage),
  * the mean and standard deviation of the recorded voltage,
  * percentile power levels used by tools/build_sim_configs.py,

and compares the first four against data/synthetic_profiles/validation_summary.csv.
It writes results/synthetic_profile_validation.csv and exits non-zero if any
quantity in validation_summary.csv is not reproduced.

IMPORTANT: these profiles are SYNTHETIC / MODELED. They were generated so that
the integrated energy hits a target value (1800 / 750 / 290 mJ). Nothing here
is a measurement of a real device, and no Monsoon HVPM or MCU analyzer was used.
See data/synthetic_profiles/README.md.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PROF = os.path.join(ROOT, "data", "synthetic_profiles")
OUT = os.path.join(ROOT, "results", "synthetic_profile_validation.csv")

# tolerance for reproducing validation_summary.csv
TOL_ENERGY_MJ = 0.5
TOL_POWER_MW = 0.01
TOL_CURRENT_MA = 0.01


def read_profile(path):
    ts, v, i, p = [], [], [], []
    with open(path) as f:
        for row in csv.DictReader(f):
            ts.append(float(row["timestamp_s"]))
            v.append(float(row["voltage_v"]))
            i.append(float(row["current_ma"]))
            p.append(float(row["power_mw"]))
    return ts, v, i, p


def percentile(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    k = q * (len(sorted_vals) - 1)
    lo, hi = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def stats(path):
    ts, v, i, p = read_profile(path)
    n = len(p)
    dt = (ts[-1] - ts[0]) / (n - 1) if n > 1 else 0.0
    energy = sum(p) * dt
    sp = sorted(p)
    return {
        "samples": n,
        "duration_s": ts[-1] + dt,
        "dt_s": dt,
        "energy_mj": energy,
        "power_mean_mw": sum(p) / n,
        "current_mean_ma": sum(pi / vi for pi, vi in zip(p, v)) / n,
        "voltage_mean_v": sum(v) / n,
        "voltage_sd_v": (sum((x - sum(v) / n) ** 2 for x in v) / n) ** 0.5,
        "power_p10_mw": percentile(sp, 0.10),
        "power_p25_mw": percentile(sp, 0.25),
        "power_p50_mw": percentile(sp, 0.50),
        "power_p90_mw": percentile(sp, 0.90),
        "power_max_mw": sp[-1],
    }


def main():
    summary_path = os.path.join(PROF, "validation_summary.csv")
    declared = {r["csv_file"]: r for r in csv.DictReader(open(summary_path))}
    rows, bad = [], []
    for fname in sorted(declared):
        path = os.path.join(PROF, fname)
        if not os.path.exists(path):
            bad.append(f"{fname}: missing")
            continue
        s = stats(path)
        d = declared[fname]
        checks = [
            ("samples", s["samples"], int(d["samples"]), 0),
            ("energy_mj", s["energy_mj"], float(d["integrated_energy_mj"]), TOL_ENERGY_MJ),
            ("power_mean_mw", s["power_mean_mw"], float(d["average_power_mw"]), TOL_POWER_MW),
            ("current_mean_ma", s["current_mean_ma"], float(d["average_current_ma_approx"]), TOL_CURRENT_MA),
            ("duration_s", s["duration_s"], float(d["duration_s"]), 1e-3),
        ]
        status = []
        for name, got, want, tol in checks:
            ok = abs(got - want) <= tol if tol else got == want
            status.append(ok)
            if not ok:
                bad.append(f"{fname}: {name} recomputed {got} != declared {want} (tol {tol})")
        rows.append({
            "csv_file": fname,
            "workload": d["workload"],
            "mode": d["mode"],
            "samples": s["samples"],
            "duration_s": f"{s['duration_s']:.4f}",
            "dt_s": f"{s['dt_s']:.6f}",
            "energy_mj": f"{s['energy_mj']:.4f}",
            "target_energy_mj": d["target_energy_mj"],
            "power_mean_mw": f"{s['power_mean_mw']:.4f}",
            "current_mean_ma": f"{s['current_mean_ma']:.4f}",
            "voltage_mean_v": f"{s['voltage_mean_v']:.4f}",
            "voltage_sd_v": f"{s['voltage_sd_v']:.5f}",
            "power_p10_mw": f"{s['power_p10_mw']:.3f}",
            "power_p25_mw": f"{s['power_p25_mw']:.3f}",
            "power_p50_mw": f"{s['power_p50_mw']:.3f}",
            "power_p90_mw": f"{s['power_p90_mw']:.3f}",
            "power_max_mw": f"{s['power_max_mw']:.3f}",
            "declared_platform": d["platform"],
            "declared_instrument": d["instrument"],
            "reproduced": "yes" if all(status) else "NO",
        })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    hdr = f"{'file':18s} {'samples':>8s} {'dur(s)':>7s} {'E(mJ)':>9s} {'target':>7s} {'P(mW)':>7s} {'I(mA)':>7s} {'V(V)':>6s} {'p10':>7s}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{r['csv_file']:18s} {r['samples']:>8d} {r['duration_s']:>7s} {r['energy_mj']:>9s} "
              f"{r['target_energy_mj']:>7s} {r['power_mean_mw']:>7s} {r['current_mean_ma']:>7s} "
              f"{r['voltage_mean_v']:>6s} {r['power_p10_mw']:>7s}")
    print(f"\nwrote {os.path.relpath(OUT, ROOT)}")
    print("Provenance: SYNTHETIC/MODELED profiles (targets 1800/750/290 mJ), not device measurements.")
    if bad:
        print("\nFAILED checks:")
        for b in bad:
            print("  -", b)
        return 1
    print("All declared quantities reproduced from the samples.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
