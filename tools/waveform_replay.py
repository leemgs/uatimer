#!/usr/bin/env python3
"""Offline replay of every policy over the MEASURED ESP32 PPK2 current waveform.

Inputs
  * the archived 24 h Nordic PPK2 10 ms current samples of a power-gated ESP32
    sensing node (Zenodo 25514918, CC BY 4.0), preloaded as arrays
    t [ms], c [uA], rises[], falls[] in an .npz file (default path below);
  * the per-interval threshold decisions of the shipped C policies, dumped by
    build/waveform_decisions (tools/waveform_decisions.c) on
    traces/public/esp32_ppk2_24h.trace with config/sim_public_esp32.cfg.

What is measured and what is modelled (honest split)
  * ACTIVE window energy of each wake cycle: integrated directly from the
    measured 10 ms samples (includes the measured wake ramp).
  * SLEEP energy of every suspension: integrated directly from the measured
    samples over the slept sub-intervals.
  * The counterfactual "awake wait" T after the active window ends (the device
    has no measured awake-idle state: in the measured trace it sleeps there):
    charged at the measured awake-window mean power P_awake = 51.404 mW
    (results/public_esp32_scalars.json) times T.  This is the only
    counterfactual quantity and it is labelled as such; it covers at most
    5 s / 298 s = 1.7 % of each inter-wake gap for the largest waited
    threshold and ~0 ms for UATimer after period verification.
  * Extra re-entries of the LR re-arming baseline inside one gap are charged
    the measured ramp energy E_tr = 0.00172 mJ each.

Outputs
  results/waveform_replay_esp32.csv   per-policy replay table
  results/waveform_replay_esp32.json  provenance + scalars + summary
  results/table_waveform_replay.tex   table body for the manuscript

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import json
import os
import subprocess

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACE = os.path.join(ROOT, "traces", "public", "esp32_ppk2_24h.trace")
CFG = os.path.join(ROOT, "config", "sim_public_esp32.cfg")
DEC = os.path.join(ROOT, "build", "waveform_decisions")
NPZ_DEFAULT = "/workspace/tmp/uatimer-r3/milliwatt_trace.npz"

CONDS = ["baseline", "fixed", "fixed_tbe", "lr", "lr_floor", "spin", "sliding",
         "uatimer", "A0_ewma", "oracle", "oracle_dm"]
LABEL = {
    "baseline": "Baseline (no suspend)",
    "fixed": "Fixed 5 s timeout",
    "fixed_tbe": r"Fixed $T_{be}$ (30 ms)",
    "lr": "LR re-arming",
    "lr_floor": r"LR + $T_{be}$ floor",
    "spin": "Adaptive spin-down",
    "sliding": "Sliding window (16)",
    "uatimer": "UATimer (duty label)",
    "A0_ewma": "A0 EWMA only",
    "oracle": "Clairvoyant",
    "oracle_dm": "Clairvoyant at same delay",
}


def load_scalars():
    s = json.load(open(os.path.join(RES, "public_esp32_scalars.json")))
    return s


def cumulative_integrator(t_ms, p_mw):
    """Return I(x) = integral_0^x p(t) dt in mJ (p in mW, t in ms), piecewise
    linear between samples.  t_ms must be uniform 10 ms starting at 0."""
    dt = float(t_ms[1] - t_ms[0])
    seg = 0.5 * (p_mw[1:] + p_mw[:-1]) * dt / 1000.0      # mJ per 10 ms segment
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    t0 = float(t_ms[0])

    def integ(a, b):
        if b <= a:
            return 0.0
        total = 0.0
        for x, sign in ((a, -1.0), (b, 1.0)):
            u = (x - t0) / dt
            i = int(np.floor(u))
            if i >= len(p_mw) - 1:
                val = cum[-1]
            else:
                f = u - i
                p_end = p_mw[i] + (p_mw[i + 1] - p_mw[i]) * f
                val = cum[i] + 0.5 * (p_mw[i] + p_end) * (f * dt) / 1000.0
            total += sign * val
        return total
    return integ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", default=NPZ_DEFAULT)
    ap.add_argument("--decisions", default=None,
                    help="pre-dumped decisions CSV (default: run build/waveform_decisions)")
    a = ap.parse_args()

    z = np.load(a.npz)
    t = z["t"].astype(np.float64)
    c = z["c"].astype(np.float64)
    rises = z["rises"]
    falls = z["falls"]
    # rail voltage and activity threshold are the dataset's own conventions
    V = 3.3
    p = c * V / 1000.0                                    # uA * V -> mW
    integ = cumulative_integrator(t, p)

    scal = load_scalars()
    P_awake = scal["P_awake_mW"]                          # measured active-window mean
    E_tr = scal["E_tr_mJ_mean"]                           # measured wake ramp
    ncyc = len(rises)
    n = ncyc - 1                                          # 283 inter-wake intervals

    # measured active-window energy per wake cycle (from the 10 ms samples)
    active = np.array([integ(t[rises[i]], t[falls[i]]) for i in range(n)])
    # measured gap from end of active window i to the next wake
    gaps = np.array([t[rises[i + 1]] - t[falls[i]] for i in range(n)])
    total_measured = float(integ(t[0], t[-1]))

    if a.decisions:
        dec_txt = open(a.decisions).read()
    else:
        dec_txt = subprocess.run([DEC, TRACE, CFG], capture_output=True, text=True,
                                 check=True).stdout
    dec = {}
    for row in csv.DictReader(dec_txt.strip().splitlines()):
        dec.setdefault(row["condition"], []).append(row)

    per_cond = {}
    sleep_mean_mw = scal["P_sleep_uW"] / 1000.0
    for cond in CONDS:
        rows = dec[cond]
        assert len(rows) == n, (cond, len(rows), n)
        wait_mj = 0.0
        sleep_mj = 0.0
        extra_mj = 0.0
        two_state = 0.0
        suspends = 0
        for i in range(n):
            g = float(gaps[i])
            kind = rows[i]["kind"]
            param = float(rows[i]["param_ms"])
            if kind == "N":
                wait_mj += P_awake * g / 1000.0
                two_state += P_awake * g / 1000.0
            elif kind == "T":
                T = min(max(param, 0.0), g)
                wait_mj += P_awake * T / 1000.0
                two_state += P_awake * T / 1000.0
                if param < g:
                    sleep_mj += integ(t[falls[i]] + T, t[rises[i + 1]])
                    suspends += 1
                    two_state += E_tr + sleep_mean_mw * (g - T) / 1000.0
            elif kind == "R":
                sleep_mj += integ(t[falls[i]], t[rises[i + 1]])
                chunks = int(np.ceil(g / param)) if param > 0 else n
                suspends += chunks
                extra_mj += max(0, chunks - 1) * E_tr
                two_state += chunks * E_tr + sleep_mean_mw * g / 1000.0
            else:
                raise ValueError(kind)
        active_mj = float(active.sum())
        e_gap = wait_mj + sleep_mj + extra_mj          # policy-comparable idle-state energy
        per_cond[cond] = {
            "condition": cond,
            "energy_gap_waveform_mj": e_gap,
            "two_state_gap_mj": two_state,
            "waveform_minus_model_pct": 100.0 * (e_gap - two_state) / two_state if two_state else 0.0,
            "wait_mj": wait_mj,
            "sleep_measured_mj": sleep_mj,
            "extra_reentry_mj": extra_mj,
            "active_measured_mj": active_mj,
            "whole_device_mj": active_mj + e_gap,
            "suspends": suspends,
            "mean_delay_ms": 30.0 * suspends / n,
            "total_measured_24h_mj": total_measured,
        }

    base = per_cond["baseline"]["energy_gap_waveform_mj"]
    ora = per_cond["oracle"]["energy_gap_waveform_mj"]
    for k, v in per_cond.items():
        v["pct_vs_baseline"] = 100.0 * (v["energy_gap_waveform_mj"] - base) / base
        v["pct_above_oracle"] = 100.0 * (v["energy_gap_waveform_mj"] - ora) / ora

    fields = ["condition", "energy_gap_waveform_mj", "two_state_gap_mj",
              "waveform_minus_model_pct", "wait_mj", "sleep_measured_mj",
              "extra_reentry_mj", "active_measured_mj", "whole_device_mj",
              "suspends", "mean_delay_ms", "pct_vs_baseline", "pct_above_oracle",
              "total_measured_24h_mj"]
    with open(os.path.join(RES, "waveform_replay_esp32.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for cond in CONDS:
            r = {k: (f"{per_cond[cond][k]:.4f}" if isinstance(per_cond[cond][k], float)
                     else per_cond[cond][k]) for k in fields}
            w.writerow(r)

    out = {
        "source": "Zenodo 25514918 (doi:10.5281/zenodo.25514918), CC BY 4.0; measured 10 ms PPK2 current trace",
        "npz": a.npz,
        "samples": int(len(t)),
        "wake_cycles": int(ncyc),
        "intervals": int(n),
        "active_windows": int(n),
        "active_window_ms_min": int((t[falls] - t[rises]).min()),
        "active_window_ms_max": int((t[falls] - t[rises]).max()),
        "gap_ms_median": float(np.median(gaps)),
        "P_awake_mW_measured": P_awake,
        "P_sleep_uW_measured": scal["P_sleep_uW"],
        "E_tr_mJ_measured": E_tr,
        "total_measured_24h_mJ": total_measured,
        "active_measured_total_mJ": float(active.sum()),
        "policies": per_cond,
    }
    out["label"] = ("energy_gap_waveform_mj is the policy-comparable idle-gap energy: measured active-window "
                    "energy is excluded (constant across policies, reported as active_measured_mj); sleep is "
                    "integrated from the measured 10 ms samples; the counterfactual awake wait uses the measured "
                    "awake-window mean power P_awake; active windows and the last unmeasured tail are outside the gap sum")
    out["two_state_gap_label"] = "two-state Eq. (12) applied to the same measured gaps with the measured scalars"
    json.dump(out, open(os.path.join(RES, "waveform_replay_esp32.json"), "w"), indent=2)

    lines = [
        "% auto-generated by tools/waveform_replay.py -- MEASURED-CURRENT WAVEFORM REPLAY",
        "\\begin{tabular}{lrrrrr}",
        "\\toprule",
        "Policy & Energy (mJ) & vs.\\ base & vs.\\ oracle & Suspend & Waveform$-$model \\\\",
        "\\midrule",
    ]
    for cond in CONDS:
        v = per_cond[cond]
        lines.append(f"{LABEL[cond]} & {v['energy_gap_waveform_mj']:,.1f} & "
                     f"{v['pct_vs_baseline']:+.2f}\\% & {v['pct_above_oracle']:+.2f}\\% & "
                     f"{v['suspends']} & {v['waveform_minus_model_pct']:+.3f}\\% \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_waveform_replay.tex"), "w").write("\n".join(lines))

    for cond in CONDS:
        v = per_cond[cond]
        print(f"{cond:10s} E_gap={v['energy_gap_waveform_mj']:12.2f} mJ  "
              f"2state={v['two_state_gap_mj']:12.2f}  diff={v['waveform_minus_model_pct']:+.3f}%  "
              f"vsBase={v['pct_vs_baseline']:+8.2f}%  aboveOra={v['pct_above_oracle']:+8.2f}%  "
              f"susp={v['suspends']}")
    print("total measured 24 h:", round(total_measured, 2), "mJ; active windows:",
          round(float(active.sum()), 2), "mJ")


if __name__ == "__main__":
    main()
