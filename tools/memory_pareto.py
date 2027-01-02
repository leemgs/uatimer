#!/usr/bin/env python3
"""Memory-regret Pareto experiment (MODELED, Eq. (7) accounting).

Runs build/uatimer_memory on four trace suites and writes

  results/sim_memory_pareto.csv   per (suite, policy): mutable state bytes,
                                  mean energy, regret vs the clairvoyant oracle
                                  (mJ, uJ per event, % of oracle), Pareto flag
  results/sim_memory_runs.csv     per trace x policy rows

Suites
  burst20    the 20 seeded synthetic browsing traces of the campaign
             (config/sim_web.cfg; burst/pause mixture, mode label 1)
  drift20    20 seeded piecewise-stationary traces (360 events each) that
             switch between a burst/pause regime, a 2 s stream, a 30 s periodic
             stream and a 100 ms stream (config/sim_web.cfg, mode label 1)
  lorawan50  the 50 public LoRaWAN uplink sessions (traces/public/; real
             receptions, config/sim_sensing.cfg, mode label 3)
  esp32      the public 24 h PPK2 ESP32 inter-wake trace (traces/public/;
             real, measured scalars in config/sim_public_esp32.cfg)

The drift traces are generated here from a documented deterministic process
(random.Random(seed)) and written to traces/memory/.
"""
import csv
import os
import random
import statistics as st
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
MEM = os.path.join(ROOT, "build", "uatimer_memory")
TRACES = os.path.join(ROOT, "traces")


def gen_drift(seed, n_events=360):
    """Piecewise-stationary stream: four regimes cycled in blocks of 60."""
    rng = random.Random(seed)
    out = []
    regimes = ["burst", "stream2s", "periodic30s", "stream100ms"]
    while len(out) < n_events:
        for reg in regimes:
            if len(out) >= n_events:
                break
            if reg == "burst":
                for _ in range(4):
                    for _ in range(rng.randint(3, 8)):
                        out.append(rng.uniform(80, 400))
                    out.append(rng.uniform(4000, 30000))
            elif reg == "stream2s":
                for _ in range(15):
                    out.append(max(50.0, rng.gauss(2000, 200)))
            elif reg == "periodic30s":
                for _ in range(6):
                    out.append(max(50.0, rng.gauss(30000, 200)))
            elif reg == "stream100ms":
                for _ in range(15):
                    out.append(max(20.0, rng.gauss(100, 10)))
    return [int(round(x)) for x in out[:n_events]]


def run(trace, cfg):
    out = subprocess.run([MEM, trace, cfg], capture_output=True, text=True, check=True).stdout
    return list(csv.DictReader(out.strip().splitlines()))


def suites():
    os.makedirs(os.path.join(TRACES, "memory"), exist_ok=True)
    cfg_web = os.path.join(ROOT, "config", "sim_web.cfg")
    cfg_sens = os.path.join(ROOT, "config", "sim_sensing.cfg")
    cfg_esp = os.path.join(ROOT, "config", "sim_public_esp32.cfg")
    s = []
    for r in range(1, 21):
        s.append(("burst20", f"web_r{r:02d}", os.path.join(TRACES, "campaign", f"web_r{r:02d}.trace"), cfg_web))
    for r in range(1, 21):
        p = os.path.join(TRACES, "memory", f"drift_r{r:02d}.trace")
        with open(p, "w") as f:
            f.write("# piecewise-stationary drift trace (tools/memory_pareto.py)\n")
            for g in gen_drift(2000 + r):
                f.write(f"{g} 1\n")
        s.append(("drift20", f"drift_r{r:02d}", p, cfg_web))
    with open(os.path.join(TRACES, "public", "index.csv")) as f:
        for row in csv.DictReader(f):
            s.append(("lorawan50", row["trace"], os.path.join(TRACES, "public", row["trace"]), cfg_sens))
    s.append(("esp32", "esp32_ppk2_24h", os.path.join(TRACES, "public", "esp32_ppk2_24h.trace"), cfg_esp))
    return s


def main():
    if not os.path.exists(MEM):
        sys.exit("build/uatimer_memory missing: compile src/memory_regret.c")
    os.makedirs(RES, exist_ok=True)
    runs = []
    for suite, name, trace, cfg in suites():
        for row in run(trace, cfg):
            row = dict(row)
            row["suite"] = suite
            row["trace"] = name
            runs.append(row)
    fields = ["suite", "trace", "policy", "mem_bytes", "events", "suspends", "sleep_ms",
              "delay_ms", "energy_mj", "oracle_mj", "regret_mj", "regret_uj_per_event",
              "regret_pct_of_oracle"]
    with open(os.path.join(RES, "sim_memory_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(runs)

    order = ["floor", "ewma8", "ewma16", "ewma32", "ewma64", "hist8", "hist16", "hist32",
             "hist64", "hist128", "hist256", "win4", "win8", "win16", "win32", "win64",
             "win128", "win256", "win512", "win1024", "win2048", "fullpast", "uatimer",
             "uatimer_sw"]
    agg = []
    for suite in ("burst20", "drift20", "lorawan50", "esp32"):
        for pol in order + ["baseline", "oracle_opt"]:
            rs = [r for r in runs if r["suite"] == suite and r["policy"] == pol]
            if not rs:
                continue
            ev = sum(float(r["events"]) for r in rs)
            en = sum(float(r["energy_mj"]) for r in rs)
            reg = sum(float(r["regret_mj"]) for r in rs)
            ora = sum(float(r["oracle_mj"]) for r in rs)
            mem = st.mean(float(r["mem_bytes"]) for r in rs)
            agg.append({"suite": suite, "policy": pol, "mem_bytes": f"{mem:.0f}",
                        "traces": len(rs), "events": f"{ev:.0f}",
                        "energy_mj": f"{en:.2f}", "oracle_mj": f"{ora:.2f}",
                        "regret_mj": f"{reg:.2f}",
                        "regret_uj_per_event": f"{1000.0 * reg / ev:.3f}",
                        "regret_pct_of_oracle": f"{100.0 * reg / ora:.2f}",
                        "energy_pct_above_oracle": f"{100.0 * (en - ora) / ora:.2f}"})
        # nondominated (memory, regret) flag among policies (not baseline/oracle)
        cand = [a for a in agg if a["suite"] == suite and a["policy"] not in ("baseline", "oracle_opt")]
        for a in agg:
            if a["suite"] != suite:
                continue
            if a in cand:
                mem, reg = float(a["mem_bytes"]), float(a["regret_uj_per_event"])
                dom = any(float(b["mem_bytes"]) <= mem and float(b["regret_uj_per_event"]) <= reg
                          and (float(b["mem_bytes"]) < mem or float(b["regret_uj_per_event"]) < reg)
                          for b in cand)
                a["pareto"] = "no" if dom else "yes"
            else:
                a["pareto"] = "-"
    with open(os.path.join(RES, "sim_memory_pareto.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(agg[0].keys()))
        w.writeheader()
        w.writerows(agg)
    for suite in ("burst20", "drift20", "lorawan50", "esp32"):
        print(f"== {suite}")
        for a in agg:
            if a["suite"] == suite:
                print(f"  {a['policy']:10s} mem {a['mem_bytes']:>5s} B  regret {a['regret_uj_per_event']:>9s} uJ/ev "
                      f"({a['regret_pct_of_oracle']:>7s}% of oracle)  Pareto {a['pareto']}")


if __name__ == "__main__":
    main()
