#!/usr/bin/env python3
"""Compute CR2032 coin-cell idle-state lifetime projections from results/sim_runs.csv.

Strictly models idle-state power only (excludes active sensing and radio TX).
"""
import csv
import os
import statistics

CR2032_MAH = 220.0
CR2032_V = 3.0
CR2032_J = CR2032_MAH * 1e-3 * 3600.0 * CR2032_V  # 2376.0 J
WINDOW_S = 600.0

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
runs_path = os.path.join(root, "results", "sim_runs.csv")
out_path = os.path.join(root, "results", "battery_projection.csv")

with open(runs_path, newline="") as f:
    rows = [r for r in csv.DictReader(f) if r["workload"] == "sensing"]

out_rows = []
for cond in ["baseline", "fixed", "lr", "uatimer"]:
    c_rows = [r for r in rows if r["condition"] == cond]
    mean_e_mj = statistics.mean(float(r["energy_mj"]) for r in c_rows)
    mean_p_uw = (mean_e_mj / WINDOW_S) * 1000.0
    mean_p_w = mean_p_uw * 1e-6
    days = (CR2032_J / mean_p_w) / 86400.0
    years = days / 365.25
    out_rows.append({
        "condition": cond,
        "window_s": int(WINDOW_S),
        "mean_idle_energy_mj": f"{mean_e_mj:.2f}",
        "mean_idle_power_uw": f"{mean_p_uw:.2f}",
        "cr2032_idle_days": f"{days:.1f}",
        "cr2032_idle_years": f"{years:.2f}",
    })

with open(out_path, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
    writer.writeheader()
    writer.writerows(out_rows)

for r in out_rows:
    print(r)
