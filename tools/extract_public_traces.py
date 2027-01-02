#!/usr/bin/env python3
"""Derive public, non-synthetic inter-arrival traces from two archived datasets.

Both sources are real measurements archived on Zenodo under CC BY 4.0; this
script only *derives* inter-event intervals and platform scalars from them and
records the provenance (DOI, URL, licence, archive SHA-256). The archives
themselves are not committed; pass their paths with --raw-dir.

Source A - Nordic PPK2 24 h current trace of a power-gated ESP32 sensing node
  Zenodo record 25514918, doi:10.5281/zenodo.25514918 (CC BY 4.0)
  file DrMontaserRamadan/agentic-iot-milliwatt-edge-v1.0.zip
    -> power_trace/Power_consumption.csv.gz (10 ms samples, 24 h, 8,640,001 rows)
  Derived:
    * traces/public/esp32_ppk2_24h.trace   284 real inter-wake intervals (ms)
    * results/public_esp32_scalars.json    MEASURED platform scalars:
        P_sleep  mean sleep current (samples below the 100 uA activity split)
        P_awake  mean active-window current, 3.3 V rail (the idle-wait level
                 of the counterfactual where the node waits awake)
        tau_tr   time from the first active sample to 95 % of the steady
                 active current (median over the 284 wake edges)
        E_tr     excess energy above the steady active current during the
                 wake ramp, integrated over tau_tr (mean over the wake edges)
      The supply voltage 3.3 V and the 100 uA split are the dataset's own
      documented conventions (power_trace/analyze_power.py).

Source B - Indoor LoRaWAN uplink reception timestamps
  Zenodo record 25089841, doi:10.5281/zenodo.25089841 (CC BY 4.0)
  file aariflhoussaine/indoor-lorawan-propagation-classification-v2.4.zip
    -> Dataset/By_Environment_and_Node/<env>/<node>.csv
  Derived:
    * traces/public/lorawan_<session>.trace  inter-uplink intervals (ms) of
      each per-node recording (36 sessions, 30,066 intervals in total)
  The node transmits on a 30 s schedule; a gap longer than 30 s is one or
  more lost receptions, which is what a receiver-side idle policy sees.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import statistics as st
import zipfile
from datetime import datetime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT_TRACES = os.path.join(ROOT, "traces", "public")
OUT_DATA = os.path.join(ROOT, "data", "public_traces")
OUT_RES = os.path.join(ROOT, "results")

MILLI_MEMBER = "power_trace/Power_consumption.csv.gz"
LORA_PREFIX = "/Dataset/By_Environment_and_Node/"
LORA_ENVS = ("Nodes_Laboratory", "Nodes_Residential",
             "Nodes_MultiFloorBuilding", "Nodes_UndergroundIndustrial")
V_RAIL = 3.3          # dataset convention (README / analyze_power.py)
THR_UA = 100.0        # dataset convention: sleep/active split
DT_MS = 10.0          # sample period


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_iso(s):
    return datetime.strptime(s.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()


def extract_esp32(zip_path):
    import array
    z = zipfile.ZipFile(zip_path)
    member = next(n for n in z.namelist() if n.endswith(MILLI_MEMBER))
    t, c = array.array("q"), array.array("d")
    with io.TextIOWrapper(gzip.GzipFile(fileobj=z.open(member)), encoding="utf-8") as fh:
        hdr = fh.readline().strip().split(",")
        assert hdr[0].startswith("Timestamp"), hdr
        for line in fh:
            p = line.split(",")
            if len(p) < 2:
                continue
            t.append(int(float(p[0])))
            c.append(float(p[1]))
    n = len(c)
    if n <= 8_000_000:
        raise SystemExit(f"unexpected sample count {n}")
    # activity split
    act = [x > THR_UA for x in c]
    rises = [i for i in range(1, n) if act[i] and not act[i - 1]]
    falls = [i for i in range(1, n) if not act[i] and act[i - 1]]
    gaps_ms = [t[b] - t[a] for a, b in zip(rises, rises[1:])]
    sleep_vals = [c[i] for i in range(0, n, 10) if not act[i]]
    active_vals = [c[i] for i in range(0, n, 10) if act[i]]
    p_sleep_uw = st.mean(sleep_vals) * V_RAIL            # uA * V = uW
    p_awake_mw = st.mean(active_vals) * V_RAIL / 1000.0  # uA * V -> mW
    # wake-edge profile: tau_tr to 95 % of the session's steady active current,
    # E_tr = excess energy over steady current during that ramp.
    taus, e_tr_mj = [], []
    for i in rises:
        seg = c[i:i + 30]
        steady = st.median(seg[10:25])           # 100-250 ms after the edge
        reach = next((k for k, v in enumerate(seg) if v >= 0.95 * steady), 29)
        excess_ua_samples = sum(max(0.0, seg[k] - steady) for k in range(reach + 1))
        # uA * ms * V = nJ ; /1e6 -> mJ
        e_tr_mj.append(excess_ua_samples * DT_MS * V_RAIL / 1e6)
        taus.append((reach + 1) * DT_MS)
    tau_tr_ms = st.median(taus)
    e_tr_measured = st.mean(e_tr_mj)
    # Eq. (1) break-even time from the measured scalars (T_be in ms)
    p_i, p_s = p_awake_mw, p_sleep_uw / 1000.0
    b_ms = (e_tr_measured - p_s * tau_tr_ms / 1000.0) / (p_i - p_s) * 1000.0
    t_be = max(tau_tr_ms, b_ms)
    # b of the paper's energy accounting Eq. (8): b = 1000 E_tr / (P_i - P_s)
    b_accounting = 1000.0 * e_tr_measured / (p_i - p_s)
    scalars = {
        "source": "Zenodo 25514918 (doi:10.5281/zenodo.25514918), CC BY 4.0",
        "instrument": "Nordic Power Profiler Kit II, ampere-meter mode, 10 ms samples, 24 h",
        "samples": n,
        "duration_s": (t[-1] - t[0]) / 1000.0,
        "wake_cycles": len(rises),
        "P_sleep_uW": round(p_sleep_uw, 3),
        "P_awake_mW": round(p_awake_mw, 3),
        "tau_tr_ms_median": round(tau_tr_ms, 1),
        "E_tr_mJ_mean": round(e_tr_measured, 5),
        "E_tr_mJ_p95": round(sorted(e_tr_mj)[int(0.95 * len(e_tr_mj))], 5),
        "b_eq1_premax_ms": round(b_ms, 4),
        "b_accounting_ms": round(b_accounting, 4),
        "T_be_EQ1_ms": round(t_be, 3),
        "V_rail": V_RAIL,
        "gap_ms_min": min(gaps_ms), "gap_ms_median": int(st.median(gaps_ms)),
        "gap_ms_max": max(gaps_ms),
        "note": ("Measured scalars extracted from the archived PPK2 trace. P_awake is the mean "
                 "current of the active windows times 3.3 V; it is the idle-wait power of the "
                 "modelled counterfactual in which the node stays awake between wake events. "
                 "E_tr is the excess energy of the rising edge over the steady active current."),
    }
    return gaps_ms, scalars


def extract_lorawan(zip_path):
    z = zipfile.ZipFile(zip_path)
    names = [n for n in z.namelist()
             if LORA_PREFIX in n and n.endswith(".csv")
             and any(e in n for e in LORA_ENVS)]
    out = []
    for name in sorted(names):
        env = next(e for e in LORA_ENVS if e in name)
        session = os.path.basename(name)[:-4]
        by_node = {}
        with io.TextIOWrapper(z.open(name), encoding="utf-8-sig") as fh:
            for line in fh:
                delim = ";" if line.count(";") >= 5 else ","
                p = line.rstrip("\n").split(delim)
                if len(p) < 10 or p[0] == "DR_Time":
                    continue
                try:
                    ts = float(p[0])
                except ValueError:
                    try:
                        ts = parse_iso(p[8])
                    except ValueError:
                        continue
                    node = p[0]
                else:
                    node = p[1]
                by_node.setdefault(node, []).append(ts)
        for node, v in by_node.items():
            v.sort()
            gaps = [int(round((b - a) * 1000.0)) for a, b in zip(v, v[1:])]
            gaps = [g for g in gaps if g > 0]
            if len(gaps) < 50:
                continue
            out.append({"env": env[len("Nodes_"):], "session": session, "node": node,
                        "packets": len(v), "span_s": round(v[-1] - v[0], 1),
                        "gaps_ms": gaps})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="/workspace/tmp/uatimer-r3",
                    help="directory holding milliwatt.zip and lorawan.zip")
    a = ap.parse_args()
    os.makedirs(OUT_TRACES, exist_ok=True)
    os.makedirs(OUT_DATA, exist_ok=True)
    os.makedirs(OUT_RES, exist_ok=True)

    mz = os.path.join(a.raw_dir, "milliwatt.zip")
    lz = os.path.join(a.raw_dir, "lorawan.zip")
    sources = {
        "esp32_ppk2_24h": {
            "dataset": "Agentic IoT at the Milliwatt Edge: data, code and measurement materials",
            "creator": "Montaser N. A. Ramadan",
            "doi": "10.5281/zenodo.25514918",
            "record_url": "https://zenodo.org/records/25514918",
            "license": "CC BY 4.0",
            "archive_sha256": sha256_file(mz),
        },
        "lorawan_indoor": {
            "dataset": "Indoor LoRaWAN multi-environment dataset and analysis code (v2.4)",
            "doi": "10.5281/zenodo.25089841",
            "record_url": "https://zenodo.org/records/25089841",
            "license": "CC BY 4.0",
            "archive_sha256": sha256_file(lz),
        },
    }
    json.dump(sources, open(os.path.join(OUT_DATA, "SOURCES.json"), "w"), indent=2)

    gaps, scalars = extract_esp32(mz)
    with open(os.path.join(OUT_TRACES, "esp32_ppk2_24h.trace"), "w") as f:
        f.write("# real measured inter-wake intervals: Nordic PPK2 24 h ESP32 trace\n")
        f.write("# Zenodo 25514918 (CC BY 4.0); 10 ms samples; context label 3 (periodic sensing)\n")
        for g in gaps:
            f.write(f"{int(g)} 3\n")
    scalars["sha256_trace"] = sha256_file(os.path.join(OUT_TRACES, "esp32_ppk2_24h.trace"))
    json.dump(scalars, open(os.path.join(OUT_RES, "public_esp32_scalars.json"), "w"), indent=2)

    lora = extract_lorawan(lz)
    index = []
    for rec in lora:
        fname = f"lorawan_{rec['env']}_{rec['session']}.trace"
        with open(os.path.join(OUT_TRACES, fname), "w") as f:
            f.write(f"# real LoRaWAN uplink inter-arrival intervals ({rec['env']}, {rec['node']})\n")
            f.write("# Zenodo 25089841 (CC BY 4.0); context label 3 (periodic sensing uplink)\n")
            for g in rec["gaps_ms"]:
                f.write(f"{g} 3\n")
        gs = sorted(rec["gaps_ms"])
        index.append({"trace": fname, "environment": rec["env"], "session": rec["session"],
                      "node": rec["node"], "packets": rec["packets"], "intervals": len(gs),
                      "span_s": rec["span_s"], "gap_ms_min": gs[0],
                      "gap_ms_median": gs[len(gs) // 2], "gap_ms_max": gs[-1],
                      "sha256": sha256_file(os.path.join(OUT_TRACES, fname))})
    with open(os.path.join(OUT_TRACES, "index.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(index[0].keys()))
        w.writeheader()
        w.writerows(index)

    # derived table for transparency (gaps only, no raw current samples)
    with open(os.path.join(OUT_DATA, "esp32_ppk2_24h_inter_wake_intervals.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index", "interval_ms"])
        for i, g in enumerate(gaps, 1):
            w.writerow([i, int(g)])

    allg = sorted(g for rec in lora for g in rec["gaps_ms"])
    summary = {
        "esp32": scalars,
        "lorawan": {
            "sessions": len(index), "intervals": len(allg),
            "gap_ms_p10": allg[int(0.1 * len(allg))], "gap_ms_p50": allg[len(allg) // 2],
            "gap_ms_p90": allg[int(0.9 * len(allg))], "gap_ms_max": allg[-1],
            "fraction_gt_45s": round(sum(1 for x in allg if x > 45000) / len(allg), 4),
            "environments": sorted(set(r["environment"] for r in index)),
        },
    }
    json.dump(summary, open(os.path.join(OUT_RES, "public_traces_summary.json"), "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
