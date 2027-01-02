#!/usr/bin/env python3
"""Floor alignment check (r4, MODELED Eq. (7) accounting).

Theorem 1 is stated for the energy accounting of Eq. (7), whose optimal fixed
threshold is b = 1000 E_tr / (P_i - P_s). The platform configuration of the
article sets the floor to the physical break-even time T_be of Eq. (1),
T_be = max(tau_tr, b - P_s tau_tr / q), which differs from b whenever the
transition time is not negligible (Table 1 of the manuscript). This script
quantifies the difference under the *same* Eq. (7) simulator:

  * for each platform config it computes b, Eq. (1) T_be, the configured
    floor, and the worst-case ratio rho(T) = 1 + K/(P_i T) (T <= b) or
    (K + P_i T)/(K + P_s T) (T >= b);
  * it replays the unmodified simulator with the configured floor and with an
    accounting-aligned floor (t_be and the duty floor set to ceil(b)), on every
    trace suite used in the paper (20 web, 20 AR/VR, 20 sensing campaign
    traces, 50 LoRaWAN sessions, the ESP32 trace), condition `uatimer`.

Outputs
  results/floor_alignment_summary.csv  per suite: floors, energies, change
  results/floor_alignment_runs.csv     per trace x configuration rows
  results/floor_alignment.json         platform arithmetic (b, T_be, ratios)

All values are simulator outputs (MODELED Eq. (7)); no device was measured.
SPDX-License-Identifier: Apache-2.0
"""
import csv
import json
import math
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build")
EXE = os.path.join(BUILD, "uatimer_simulate")


def read_cfg(path):
    kv = {}
    for line in open(path):
        p = line.split()
        if len(p) == 2 and not p[0].startswith("#"):
            try:
                kv[p[0]] = float(p[1])
            except ValueError:
                pass
    return kv


def write_cfg(src, dst, overrides):
    out = []
    seen = set()
    for line in open(src):
        p = line.split()
        if len(p) == 2 and not p[0].startswith("#") and p[0] in overrides:
            out.append(f"{p[0]} {overrides[p[0]]}\n")
            seen.add(p[0])
        else:
            out.append(line)
    for k, v in overrides.items():
        if k not in seen:
            out.append(f"{k} {v}\n")
    open(dst, "w").write("".join(out))


def platform_arith(kv):
    pi, ps, e, tau = kv["p_idle_mw"], kv["p_sleep_mw"], kv["e_tr_mj"], kv["tau_tr_ms"]
    q = pi - ps
    K = 1000.0 * e
    b = K / q
    tbe_eq1 = max(tau, b - ps * tau / q)
    tconf = kv["t_be"]

    def rho(T):
        if T <= b:
            return 1.0 + K / (pi * T)
        return (K + pi * T) / (K + ps * T)

    return {
        "b_ms": b, "K_mWms": K, "q_mW": q, "T_be_EQ1_ms": tbe_eq1,
        "T_be_config_ms": tconf, "rho_opt_b": 2.0 - ps / pi,
        "rho_Tbe_config": rho(tconf), "rho_Tbe_EQ1": rho(tbe_eq1),
        "aligned_floor_ms": int(math.ceil(b)),
    }


def run_one(trace, cfg):
    out = subprocess.run([EXE, trace, cfg, "--only", "uatimer"],
                         capture_output=True, text=True, check=True).stdout
    rows = list(csv.DictReader(out.strip().splitlines()))
    return rows[0]


def main():
    if not os.path.exists(EXE):
        sys.exit("build/uatimer_simulate missing")
    os.makedirs(BUILD, exist_ok=True)
    cfgs = {
        "web": "sim_web.cfg", "arvr": "sim_arvr.cfg",
        "sensing": "sim_sensing.cfg", "esp32": "sim_public_esp32.cfg",
    }
    arith = {}
    aligned_paths = {}
    for name, fn in cfgs.items():
        src = os.path.join(ROOT, "config", fn)
        kv = read_cfg(src)
        a = platform_arith(kv)
        arith[name] = a
        # accounting-aligned configuration: floor = ceil(b) (t_be and duty floor)
        over = {"t_be": a["aligned_floor_ms"], "t_min_duty": a["aligned_floor_ms"]}
        dst = os.path.join(BUILD, f"floor_aligned_{name}.cfg")
        write_cfg(src, dst, over)
        aligned_paths[name] = dst
        a["aligned_config"] = os.path.relpath(dst, ROOT)

    suites = []
    for r in range(1, 21):
        suites.append(("web", f"web_r{r:02d}", os.path.join(ROOT, "traces", "campaign", f"web_r{r:02d}.trace"),
                       os.path.join(ROOT, "config", "sim_web.cfg"), aligned_paths["web"]))
    for r in range(1, 21):
        suites.append(("arvr", f"arvr_r{r:02d}", os.path.join(ROOT, "traces", "campaign", f"arvr_r{r:02d}.trace"),
                       os.path.join(ROOT, "config", "sim_arvr.cfg"), aligned_paths["arvr"]))
    for r in range(1, 21):
        suites.append(("sensing", f"sensing_r{r:02d}",
                       os.path.join(ROOT, "traces", "campaign", f"sensing_r{r:02d}.trace"),
                       os.path.join(ROOT, "config", "sim_sensing.cfg"), aligned_paths["sensing"]))
    with open(os.path.join(ROOT, "traces", "public", "index.csv")) as f:
        for row in csv.DictReader(f):
            suites.append(("lorawan50", row["trace"],
                           os.path.join(ROOT, "traces", "public", row["trace"]),
                           os.path.join(ROOT, "config", "sim_sensing.cfg"), aligned_paths["sensing"]))
    suites.append(("esp32", "esp32_ppk2_24h",
                   os.path.join(ROOT, "traces", "public", "esp32_ppk2_24h.trace"),
                   os.path.join(ROOT, "config", "sim_public_esp32.cfg"), aligned_paths["esp32"]))

    runs, agg = [], {}
    for suite, name, trace, cfg_orig, cfg_al in suites:
        r0 = run_one(trace, cfg_orig)
        r1 = run_one(trace, cfg_al)
        for tag, r, cfgp in (("configured", r0, cfg_orig), ("aligned", r1, cfg_al)):
            runs.append({
                "suite": suite, "trace": name, "floor": tag,
                "config": os.path.relpath(cfgp, ROOT),
                "events": r["events"], "suspends": r["suspends"],
                "energy_mj": r["energy_mj"], "mean_delay_ms": r["mean_delay_ms"],
            })
        g = agg.setdefault(suite, {"suite": suite, "traces": 0, "events": 0,
                                   "energy_conf": 0.0, "energy_aligned": 0.0,
                                   "delay_num_conf": 0.0, "delay_num_aligned": 0.0})
        g["traces"] += 1
        g["events"] += int(r0["events"])
        g["energy_conf"] += float(r0["energy_mj"])
        g["energy_aligned"] += float(r1["energy_mj"])
        g["delay_num_conf"] += float(r0["mean_delay_ms"]) * int(r0["events"])
        g["delay_num_aligned"] += float(r1["mean_delay_ms"]) * int(r1["events"])

    fields = ["suite", "trace", "floor", "config", "events", "suspends", "energy_mj", "mean_delay_ms"]
    with open(os.path.join(RES, "floor_alignment_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(runs)

    summary = []
    for suite in ("web", "arvr", "sensing", "lorawan50", "esp32"):
        g = agg[suite]
        e0, e1 = g["energy_conf"], g["energy_aligned"]
        pct = 100.0 * (e1 - e0) / e0 if e0 else 0.0
        d0 = g["delay_num_conf"] / g["events"]
        d1 = g["delay_num_aligned"] / g["events"]
        summary.append({
            "suite": suite, "traces": g["traces"], "events": g["events"],
            "energy_configured_mj": f"{e0:.2f}", "energy_aligned_mj": f"{e1:.2f}",
            "pct_change_aligned_vs_conf": f"{pct:+.3f}",
            "delay_configured_ms": f"{d0:.3f}", "delay_aligned_ms": f"{d1:.3f}",
        })
    with open(os.path.join(RES, "floor_alignment_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    with open(os.path.join(RES, "floor_alignment.json"), "w") as f:
        json.dump({"note": "MODELED Eq. (7) simulator; no device was measured",
                   "platform": arith, "summary": summary}, f, indent=2)

    print("platform arithmetic:")
    for k, v in arith.items():
        print(f"  {k:8s} b={v['b_ms']:.4f} ms  T_be(Eq1)={v['T_be_EQ1_ms']:.3f} ms  "
              f"conf={v['T_be_config_ms']:.0f} ms  rho(conf)={v['rho_Tbe_config']:.4f}  "
              f"rho(b)={v['rho_opt_b']:.4f}  aligned={v['aligned_floor_ms']} ms")
    print("suite summary (configured -> aligned floor):")
    for s in summary:
        print(f"  {s['suite']:10s} E {s['energy_configured_mj']} -> {s['energy_aligned_mj']} mJ "
              f"({s['pct_change_aligned_vs_conf']}%)  delay {s['delay_configured_ms']} -> {s['delay_aligned_ms']} ms")


if __name__ == "__main__":
    main()
