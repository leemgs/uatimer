#!/usr/bin/env python3
"""Offline replay of every policy over the MEASURED nRF9151 (LTE-M) PPK2
current waveform of the CoAP Block1 sweeps.

Inputs
  * per-sweep 1 ms whole-device current arrays and gap/transfer bounds produced
    by tools/extract_public_waveform_nrf9151.py from the archived Zenodo
    24407093 archive CoAP_Block1_Size_and_Encoding_6_Sweeps.zip (CC BY 4.0);
  * the 54 measured inter-transfer gaps in traces/public/nrf9151_coap_block1.trace
    and config/sim_public_nrf9151.cfg;
  * per-interval threshold decisions of the shipped C policies dumped by
    build/waveform_decisions (tools/waveform_decisions.c) for the balanced
    context label (mode 1) and, for UATimer only, for the duty-cycled label
    (mode 3) so both plausible context labels are reported.

What is measured and what is modelled (honest split)
  * ACTIVE windows: the 60 D0 application windows (preparation + CoAP
    submission) are integrated directly from the measured samples; they are
    identical for every policy and excluded from the policy table (reported
    as active_measured_mj).
  * SLEEP: every slept sub-interval of a gap is integrated directly from the
    measured 1 ms samples (so gaps in which the measured device stayed in the
    connected state are charged as measured, for every policy alike).
  * The counterfactual "awake wait" T after a D0 window ends (before the
    device would be suspended) is charged at the measured awake plateau power
    P_awake = median current inside the 60 D0 windows x 4.0 V.
  * Extra LR re-entries inside one gap are charged the measured wake-ramp
    excess E_tr (mean positive excess above the plateau in the 20 ms after a
    D0 rise).

Outputs
  results/waveform_replay_nrf9151.csv
  results/waveform_replay_nrf9151.json
  results/table_waveform_replay_nrf9151.tex

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACE = os.path.join(ROOT, "traces", "public", "nrf9151_coap_block1.trace")
CFG = os.path.join(ROOT, "config", "sim_public_nrf9151.cfg")
DEC = os.path.join(ROOT, "build", "waveform_decisions")
NPZ_DEFAULT = "/workspace/tmp/uatimer-r5/nrf9151_sweeps.npz"
V_NOM = 4.0

CONDS = ["baseline", "fixed", "fixed_tbe", "lr_floor", "lr", "spin", "sliding",
         "uatimer", "uatimer_duty", "A0_ewma", "oracle", "oracle_dm"]
LABEL = {
    "baseline": "Baseline (no suspend)",
    "fixed": "Fixed 10 s timeout",
    "fixed_tbe": r"Fixed $T_{be}$ (11 ms)",
    "lr_floor": r"LR + $T_{be}$ floor",
    "lr": "LR re-arming",
    "spin": "Adaptive spin-down",
    "sliding": "Sliding window (16)",
    "uatimer": "UATimer (balanced label)",
    "uatimer_duty": "UATimer (duty-cycled label)",
    "A0_ewma": "A0 EWMA only",
    "oracle": "Clairvoyant",
    "oracle_dm": "Clairvoyant at same delay",
}


def ensure_decisions_binary():
    if os.path.exists(DEC):
        return
    os.makedirs(os.path.dirname(DEC), exist_ok=True)
    cmd = [sys.executable, "-m", "ziglang", "cc", "-std=c11", "-O2", "-Wall", "-Wextra",
           "-Iinclude", "src/uatimer.c", "src/lr_baseline.c", "tools/waveform_decisions.c",
           "-o", DEC, "-lm"]
    subprocess.run(cmd, cwd=ROOT, check=True)


def read_cfg(path):
    c = {}
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split()
        if len(p) >= 2:
            try:
                c[p[0]] = float(p[1])
            except ValueError:
                pass
    return c


def run_decisions(trace_path, cfg_path):
    r = subprocess.run([DEC, trace_path, cfg_path], cwd=ROOT, capture_output=True, text=True, check=True)
    out = {}
    for row in csv.DictReader(r.stdout.strip().splitlines()):
        out.setdefault(row["condition"], []).append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", default=NPZ_DEFAULT)
    args = ap.parse_args()
    ensure_decisions_binary()

    z = np.load(args.npz)
    sweeps = [1, 2, 3, 4, 5, 6]
    cur, cums, bounds = {}, {}, []
    for s in sweeps:
        c = z[f"c_{s}"].astype(np.float64)           # uA, 1 ms samples
        cur[s] = c
        cums[s] = np.concatenate([[0.0], np.cumsum(c)]) * V_NOM * 1e-6   # mJ prefix
        for a_idx, b_idx in z[f"gap_bounds_{s}"]:
            bounds.append((s, int(a_idx), int(b_idx)))

    def seg_mj(s, i, j):
        return float(cums[s][j] - cums[s][i])

    cfg = read_cfg(CFG)
    P_awake = cfg["p_idle_mw"]              # measured D0-window median plateau, mW
    P_awake_mean = 114.7                    # measured D0-window mean (sensitivity only)
    P_sleep = cfg["p_sleep_mw"]
    E_tr = cfg["e_tr_mj"]
    tau_tr = cfg["tau_tr_ms"]
    n = len(bounds)
    gaps = [(b - a) for _, a, b in bounds]

    dec = run_decisions(TRACE, CFG)
    # duty-cycled label run for UATimer only
    tmp = os.path.join(ROOT, "build", "nrf9151_coap_block1_duty.trace")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w") as f:
        for g in gaps:
            f.write(f"{int(g)} 3\n")
    dec_duty = run_decisions(tmp, CFG)
    dec["uatimer_duty"] = dec_duty["uatimer"]
    os.remove(tmp)

    scal = json.load(open(os.path.join(RES, "public_nrf9151_scalars.json")))
    active_mj = scal["active_window_energy_measured_total_mJ"]

    per = {}
    for cond in CONDS:
        rows = dec[cond]
        assert len(rows) == n, (cond, len(rows), n)
        wait_mj = sleep_mj = extra_mj = two_state = 0.0
        suspends = 0
        wait_sens = 0.0
        for idx, row in enumerate(rows):
            s, ga, gb = bounds[idx]
            g = float(gaps[idx])
            kind = row["kind"]
            param = float(row["param_ms"])
            if kind == "N":
                wait_mj += P_awake * g / 1000.0
                wait_sens += P_awake_mean * g / 1000.0
                two_state += P_awake * g / 1000.0
            elif kind == "T":
                T = min(max(param, 0.0), g)
                wait_mj += P_awake * T / 1000.0
                wait_sens += P_awake_mean * T / 1000.0
                two_state += P_awake * T / 1000.0
                if param < g:
                    sleep_mj += seg_mj(s, ga + int(round(T)), gb)
                    suspends += 1
                    two_state += E_tr + P_sleep * (g - T) / 1000.0
            elif kind == "R":
                sleep_mj += seg_mj(s, ga, gb)
                chunks = int(np.ceil(g / param)) if param > 0 else n
                suspends += chunks
                extra_mj += max(0, chunks - 1) * E_tr
                two_state += chunks * E_tr + P_sleep * g / 1000.0
            else:
                raise ValueError(kind)
        e_gap = wait_mj + sleep_mj + extra_mj
        per[cond] = {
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
            "mean_delay_ms": tau_tr * suspends / n,
            "energy_gap_sensitivity_awake_mean_mj": wait_sens + sleep_mj + extra_mj,
        }

    base = per["baseline"]["energy_gap_waveform_mj"]
    ora = per["oracle"]["energy_gap_waveform_mj"]
    for k, v in per.items():
        v["pct_vs_baseline"] = 100.0 * (v["energy_gap_waveform_mj"] - base) / base
        v["pct_above_oracle"] = 100.0 * (v["energy_gap_waveform_mj"] - ora) / ora
        v["pct_above_oracle_sensitivity_awake_mean"] = (
            100.0 * (v["energy_gap_sensitivity_awake_mean_mj"] - ora) / ora)

    fields = ["condition", "energy_gap_waveform_mj", "two_state_gap_mj",
              "waveform_minus_model_pct", "wait_mj", "sleep_measured_mj",
              "extra_reentry_mj", "active_measured_mj", "whole_device_mj",
              "suspends", "mean_delay_ms", "pct_vs_baseline", "pct_above_oracle",
              "energy_gap_sensitivity_awake_mean_mj", "pct_above_oracle_sensitivity_awake_mean"]
    with open(os.path.join(RES, "waveform_replay_nrf9151.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for cond in CONDS:
            r = {k: (f"{per[cond][k]:.4f}" if isinstance(per[cond][k], float) else per[cond][k])
                 for k in fields}
            w.writerow(r)

    out = {
        "source": "Zenodo 24407093 (doi:10.5281/zenodo.24407093), CC BY 4.0; archive "
                  "CoAP_Block1_Size_and_Encoding_6_Sweeps.zip; nRF9151 Thingy:91 X whole-device "
                  "current at 4.0 V, Nordic PPK II, 1 ms samples",
        "npz": args.npz,
        "samples_total": int(sum(len(cur[s]) for s in sweeps)),
        "sweeps": len(sweeps), "transfers": 60, "gaps": n,
        "gap_ms_min": int(min(gaps)), "gap_ms_median": float(np.median(gaps)),
        "gap_ms_mean": round(float(np.mean(gaps)), 1), "gap_ms_max": int(max(gaps)),
        "P_awake_mW_measured": P_awake,
        "P_awake_window_mean_mW_measured": scal["P_awake_window_mean_mW_measured"],
        "P_sleep_mW_measured": P_sleep,
        "E_tr_mJ_measured": E_tr,
        "tau_tr_ms_measured": tau_tr,
        "t_be_ms": scal["t_be_ms"],
        "context_label_primary": "balanced (mode 1); duty-cycled (mode 3) reported as uatimer_duty",
        "active_measured_total_mJ": active_mj,
        "gap_energy_measured_total_mJ": scal["gap_energy_measured_total_mJ"],
        "total_measured_energy_mJ": scal["total_measured_energy_mJ"],
        "policies": per,
        "label": ("energy_gap_waveform_mj is the policy-comparable idle-gap energy: measured D0 active-window "
                  "energy is excluded (constant across policies, reported as active_measured_mj); sleep is "
                  "integrated from the measured 1 ms samples (gaps that measured connected-state activity are "
                  "charged as measured for every policy); the counterfactual awake wait uses the measured "
                  "awake plateau P_awake (median of the 60 D0 windows)"),
        "two_state_gap_label": "two-state Eq. (12) applied to the same measured gaps with the measured scalars",
        "sensitivity_label": ("recomputed with P_awake replaced by the measured D0-window mean "
                              "(%.3f mW instead of the median plateau %.3f mW); only the wait term changes"
                              % (P_awake_mean, P_awake)),
    }
    json.dump(out, open(os.path.join(RES, "waveform_replay_nrf9151.json"), "w"), indent=2)

    lines = [
        "% auto-generated by tools/waveform_replay_nrf9151.py -- MEASURED nRF9151 LTE-M waveform replay",
        "\\begin{tabular}{lrrrrr}",
        "\\toprule",
        "Policy & Energy (mJ) & vs.\\ base & vs.\\ oracle & Suspend & Waveform$-$model \\\\",
        "\\midrule",
    ]
    for cond in CONDS:
        v = per[cond]
        lines.append(f"{LABEL[cond]} & {v['energy_gap_waveform_mj']:,.1f} & "
                     f"{v['pct_vs_baseline']:+.2f}\\% & {v['pct_above_oracle']:+.2f}\\% & "
                     f"{v['suspends']} & {v['waveform_minus_model_pct']:+.2f}\\% \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_waveform_replay_nrf9151.tex"), "w").write("\n".join(lines))

    for cond in CONDS:
        v = per[cond]
        print(f"{cond:12s} E_gap={v['energy_gap_waveform_mj']:12.1f} mJ  wait={v['wait_mj']:10.1f}  "
              f"sleep={v['sleep_measured_mj']:9.1f}  extra={v['extra_reentry_mj']:6.1f}  "
              f"vsBase={v['pct_vs_baseline']:+9.2f}%  aboveOra={v['pct_above_oracle']:+9.2f}%  "
              f"susp={v['suspends']}  modelDiff={v['waveform_minus_model_pct']:+.2f}%")
    print("active measured total:", active_mj, "mJ; gap measured total:", scal["gap_energy_measured_total_mJ"], "mJ")


if __name__ == "__main__":
    main()
