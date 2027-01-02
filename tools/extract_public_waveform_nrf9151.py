#!/usr/bin/env python3
"""Extract the measured nRF9151 (LTE-M) CoAP Block1 sweep waveform and the
inter-transfer idle gaps from the archived Nordic PPK2 CSVs.

Source (CC BY 4.0, live DOI verified in docs/reference_audit_2027-01-02_r4.md):
  R. Neves, J. M. Q. R. Sarmento, F. B. N. dos Santos,
  "Energy Measurements of Three Edge-to-Gateway Submission Strategies for
  Livestock IoT", Zenodo, doi:10.5281/zenodo.24407093,
  archive CoAP_Block1_Size_and_Encoding_6_Sweeps.zip
  (six PPK CSVs + six CoAP receiver CSVs, 60 receiver-confirmed transfers).

What the data is (from Experimental_Methodology_V2.pdf, same record):
  * whole-device supply current of an nRF9151-based Thingy:91 X at 4.0 V,
    Nordic Power Profiler Kit II, nominal 1 ms samples (Timestamp(ms),
    Current(uA), D0-D7 GPIO state string, D0 leftmost);
  * six sweeps; each sweep submits a signed proposal over CoAP Block1 in
    JSON and binary at block sizes 64, 128, 256, 512, 1024 B (JSON first):
    10 transfers per sweep, 60 total;
  * D0 / P0.25 = application window (preparation + submission), D2 / P0.23 =
    nested CoAP communication window;
  * each sweep starts with three ~50 ms identification pulses in the order
    D2 -> D1 -> D0.  These are wiring identifiers, not transfers, and are
    excluded (some sweeps also contain an earlier aborted attempt before the
    identification triple; it is excluded as well).  GPIO strings can contain
    isolated X / - characters; the previous valid state is held (documented
    in the methodology).

Measured scalars produced here (used by config/sim_public_nrf9151.cfg):
  P_awake  = median whole-device current inside the 60 D0 application windows
             (measured connected/awake plateau) x 4.0 V
  P_sleep  = median current inside the 54 inter-transfer gaps (measured idle
             floor) x 4.0 V
  E_tr     = mean positive excess current energy above the plateau in the
             20 ms after each D0 rise (measured wake-transition excess at
             1 ms resolution)
  tau_tr   = max time after the D0 rise to reach 90 % of the window plateau
             (0-3 ms, i.e. at/below the 1 ms sampling resolution)
  T_be     = Eq. (1) from (P_awake, P_sleep, E_tr, tau_tr), rounded up to ms

Outputs
  traces/public/nrf9151_coap_block1.trace         54 measured gaps "<gap_ms> <mode>"
  data/public_traces/nrf9151_coap_block1_gaps.csv per-gap measured table
  data/public_traces/SOURCES.json                 provenance entry (added)
  config/sim_public_nrf9151.cfg                   simulator/replay configuration
  results/public_nrf9151_scalars.json             all measured scalars + provenance
  <npz>                                           per-sweep current arrays + bounds
                                                  (default /workspace/tmp/uatimer-r5/nrf9151_sweeps.npz)

Usage:
  python3 tools/extract_public_waveform_nrf9151.py --zip /path/CoAP_Block1_Size_and_Encoding_6_Sweeps.zip
SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import zipfile

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACES = os.path.join(ROOT, "traces", "public")
DATA = os.path.join(ROOT, "data", "public_traces")
CFG = os.path.join(ROOT, "config", "sim_public_nrf9151.cfg")
NPZ_DEFAULT = "/workspace/tmp/uatimer-r5/nrf9151_sweeps.npz"

V_NOM = 4.0
SWEEPS = [1, 2, 3, 4, 5, 6]
DOI = "10.5281/zenodo.24407093"
ARCHIVE = "CoAP_Block1_Size_and_Encoding_6_Sweeps.zip"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def runs(b):
    diff = np.diff(b)
    st = list(np.flatnonzero(diff == 1) + 1)
    en = list(np.flatnonzero(diff == -1) + 1)
    if b[0] == 1:
        st = [0] + st
    if b[-1] == 1:
        en = en + [len(b)]
    return list(zip(st, en))


def parse_ppk(zf, name):
    """Stream one PPK CSV: t[ms], c[uA], D0/D1/D2 with stateful hold on X/-."""
    t, c, d0, d1, d2 = [], [], [], [], []
    last = ["0"] * 8
    with zf.open(name) as fh:
        rd = csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"))
        hdr = next(rd)
        assert hdr[0].startswith("Timestamp") and hdr[1].startswith("Current"), hdr
        for row in rd:
            if not row or len(row) < 3:
                continue
            t.append(int(float(row[0])))
            c.append(float(row[1]))
            s = row[2]
            for k in range(min(8, len(s))):
                if s[k] in "01":
                    last[k] = s[k]
            d0.append(int(last[0]))
            d1.append(int(last[1]))
            d2.append(int(last[2]))
    return np.array(t, dtype=np.int64), np.array(c, dtype=np.float64), \
        np.array(d0, dtype=np.int8), np.array(d1, dtype=np.int8), np.array(d2, dtype=np.int8)


def receiver_rows(zf, name):
    with zf.open(name) as fh:
        rd = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"))
        return [r for r in rd if r.get("status") == "ok"]


def extract(zip_path, npz_path, mode_label):
    zf = zipfile.ZipFile(zip_path)
    sweeps = []
    pooled_d0, pooled_gap, pooled_d2, pooled_nod2 = [], [], [], []
    gap_energy, gap_table, tr_energy, e_trs, taus = [], [], [], [], []
    npz = {}
    for s in SWEEPS:
        ppk = f"JSON_BIN_sweep{s}_PPK.csv"
        rcv = f"JSON_BIN_sweep{s}_CoAP_receiver.csv"
        t, c, d0, d1, d2 = parse_ppk(zf, ppk)
        assert len(t) > 100000 and np.all(np.diff(t) == 1), f"{ppk}: expected 1 ms uniform grid"
        # identification triple D2(~50ms) -> D1(~50ms) -> D0(~50ms)
        ident = None
        r2 = [x for x in runs(d2) if 40 <= x[1] - x[0] <= 60]
        for a, b in runs(d0):
            if 40 <= b - a <= 60:
                if any(0 < a - a2 < 400 for a2, b2 in r2):
                    ident = (int(a), int(b))
                    break
        assert ident is not None, f"{ppk}: identification D0 pulse not found"
        transfers = [(int(a), int(b)) for a, b in runs(d0) if a > ident[1] + 1 and b - a >= 200]
        n_rcv = len(receiver_rows(zf, rcv)) if rcv in zf.namelist() else None
        assert len(transfers) == 10, f"{ppk}: expected 10 transfers after the ident pulse, got {len(transfers)}"
        if n_rcv is not None:
            assert n_rcv == 10, f"{ppk}: receiver log has {n_rcv} ok rows (expected 10)"

        gap_bounds, tr_bounds = [], []
        for a, b in transfers:
            plateau = float(np.median(c[a:b]))
            j = a
            while j < min(b, a + 200) and c[j] < 0.9 * plateau:
                j += 1
            tau = int(j - a)
            lo, hi = max(0, a - 2), min(len(c), a + 20)
            ex = np.maximum(c[lo:hi] - plateau, 0.0)
            e_tr = float(V_NOM * ex.sum() * 1e-6)
            e_trs.append(e_tr)
            taus.append(tau)
            tr_energy.append(float(V_NOM * c[a:b].sum() * 1e-6))
            tr_bounds.append((a, b))
            pooled_d0.append(c[a:b])
            d2w = d2[a:b] == 1
            pooled_d2.append(c[a:b][d2w])
            pooled_nod2.append(c[a:b][~d2w])
        for i in range(len(transfers) - 1):
            a, b = transfers[i][1], transfers[i + 1][0]
            g = int(b - a)
            e = float(V_NOM * c[a:b].sum() * 1e-6)
            gap_bounds.append((a, b))
            gap_energy.append(e)
            gap_table.append({
                "sweep": s, "gap_index": i, "gap_ms": g,
                "gap_energy_measured_mj": round(e, 4),
                "gap_median_ua": round(float(np.median(c[a:b])), 1),
                "gap_mean_ua": round(float(c[a:b].mean()), 1),
                "next_transfer_ms": int(transfers[i + 1][1] - transfers[i + 1][0]),
                "prev_transfer_ms": int(transfers[i][1] - transfers[i][0]),
            })
            pooled_gap.append(c[a:b])
        sweeps.append({"sweep": s, "samples": int(len(t)), "duration_ms": int(t[-1] + 1),
                       "ident": ident, "transfers": transfers, "gap_bounds": gap_bounds})
        npz[f"c_{s}"] = c.astype(np.float32)
        npz[f"gap_bounds_{s}"] = np.array(gap_bounds, dtype=np.int32)
        npz[f"transfer_bounds_{s}"] = np.array(tr_bounds, dtype=np.int32)

    d0c = np.concatenate(pooled_d0)
    gc = np.concatenate(pooled_gap)
    d2c = np.concatenate(pooled_d2)
    nod2c = np.concatenate(pooled_nod2)
    d2_share = 100.0 * len(d2c) / max(1, len(d0c))
    plateau_ua = float(np.median(d0c))
    d0_mean_ua = float(d0c.mean())
    idle_ua = float(np.median(gc))
    gap_mean_ua = float(gc.mean())
    p_awake = plateau_ua * V_NOM / 1000.0            # uA x V / 1000 = mW
    p_awake_mean = d0_mean_ua * V_NOM / 1000.0
    p_sleep = idle_ua * V_NOM / 1000.0
    e_tr_mean = float(np.mean(e_trs))
    e_tr_median = float(np.median(e_trs))
    e_tr_max = float(np.max(e_trs))
    tau_tr = float(max(taus)) if max(taus) > 0 else 1.0
    # Eq. (1) (same expression as ua_tail_adjusted_t_be with e_tail = 0)
    q = p_awake - p_sleep
    tbe_raw = max(tau_tr, (e_tr_mean - p_sleep * tau_tr / 1000.0) / q * 1000.0)
    t_be = int(math.ceil(tbe_raw - 1e-9))
    gaps_ms = [r["gap_ms"] for r in gap_table]

    scalars = {
        "source": f"Zenodo 24407093 (doi:{DOI}), CC BY 4.0; archive {ARCHIVE}; "
                  "nRF9151 Thingy:91 X whole-device current at 4.0 V, Nordic PPK II, 1 ms samples",
        "record_url": "https://zenodo.org/records/24407093",
        "archive_sha256": sha256_file(zip_path),
        "v_nom_v": V_NOM,
        "sweeps": len(sweeps), "transfers": 60, "gaps": len(gaps_ms),
        "samples_total": int(sum(s["samples"] for s in sweeps)),
        "sample_period_ms": 1,
        "sweep_details": [{"sweep": s["sweep"], "samples": s["samples"], "duration_ms": s["duration_ms"],
                           "n_transfers": len(s["transfers"]),
                           "transfer_durations_ms": [b - a for a, b in s["transfers"]]} for s in sweeps],
        "P_awake_mW_measured": round(p_awake, 4),
        "P_awake_window_mean_mW_measured": round(p_awake_mean, 4),
        "P_awake_d2_comm_mW_measured": round(float(np.median(d2c)) * V_NOM / 1000.0, 4),
        "I_d2_comm_uA_median": round(float(np.median(d2c)), 1),
        "I_d0_outside_d2_uA_median": round(float(np.median(nod2c)), 1),
        "d2_comm_share_of_d0_pct": round(d2_share, 1),
        "P_sleep_mW_measured": round(p_sleep, 4),
        "I_plateau_uA_median": round(plateau_ua, 1),
        "I_plateau_uA_mean": round(d0_mean_ua, 1),
        "I_gap_idle_uA_median": round(idle_ua, 1),
        "I_gap_uA_mean": round(gap_mean_ua, 1),
        "P_gap_mean_mW_measured": round(gap_mean_ua * V_NOM / 1000.0, 3),
        "E_tr_mJ_mean": round(e_tr_mean, 4),
        "E_tr_mJ_median": round(e_tr_median, 4),
        "E_tr_mJ_max": round(e_tr_max, 4),
        "tau_tr_ms_max": tau_tr,
        "tau_tr_ms_median": float(np.median(taus)),
        "t_be_ms": t_be,
        "t_be_raw_ms": round(tbe_raw, 3),
        "gap_ms": {"min": int(min(gaps_ms)), "median": float(np.median(gaps_ms)),
                   "mean": round(float(np.mean(gaps_ms)), 1), "max": int(max(gaps_ms))},
        "gap_energy_measured_total_mJ": round(float(sum(gap_energy)), 1),
        "gaps_with_median_above_5mA": sum(1 for r in gap_table if r["gap_median_ua"] > 5000),
        "gap_energy_in_awake_gaps_mJ": round(sum(r["gap_energy_measured_mj"] for r in gap_table
                                                 if r["gap_median_ua"] > 5000), 1),
        "active_window_energy_measured_total_mJ": round(float(sum(tr_energy)), 1),
        "total_measured_energy_mJ": round(float(sum(gap_energy) + sum(tr_energy)), 1),
        "label": ("whole-device supply current including the Thingy:91 X board (not modem-only); "
                  "P_awake is the measured median current of the 60 D0 application windows; "
                  "P_sleep is the measured median current of the 54 inter-transfer gaps (RRC-idle floor); "
                  "some gaps contain measured connected-state activity, so the mean gap power and the "
                  "measured gap energy are higher than P_sleep and are integrated as measured"),
        "trace_file": "traces/public/nrf9151_coap_block1.trace",
        "context_mode": int(mode_label),
        "context_label": "balanced (1): background telemetry upload without an interactive latency requirement"
                         if int(mode_label) == 1 else f"mode {mode_label}",
    }

    # ---- write trace ----
    os.makedirs(TRACES, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    os.makedirs(os.path.dirname(npz_path), exist_ok=True)
    trace_path = os.path.join(TRACES, "nrf9151_coap_block1.trace")
    with open(trace_path, "w") as f:
        f.write("# MEASURED inter-transfer idle gaps of an nRF9151 LTE-M node\n")
        f.write(f"# Zenodo 24407093 (doi:{DOI}), CC BY 4.0; archive {ARCHIVE}\n")
        f.write("# Nordic PPK II, whole-device current at 4.0 V, 1 ms samples; 6 sweeps x 9 gaps = 54 gaps\n")
        f.write("# gap = D0 application-window fall -> next D0 rise (measured, ms)\n")
        f.write(f"# context label {int(mode_label)}: balanced (background telemetry upload)\n"
                if int(mode_label) == 1 else f"# context label {int(mode_label)}\n")
        for g in gaps_ms:
            f.write(f"{int(g)} {int(mode_label)}\n")
    scalars["sha256_trace"] = sha256_file(trace_path)

    # ---- gaps CSV ----
    csv_path = os.path.join(DATA, "nrf9151_coap_block1_gaps.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(gap_table[0].keys()))
        w.writeheader()
        for r in gap_table:
            w.writerow(r)

    # ---- config ----
    with open(CFG, "w") as f:
        f.write("# Simulator / replay configuration for the MEASURED nRF9151 LTE-M CoAP sweep gaps.\n")
        f.write(f"# Source: Zenodo 24407093 (doi:{DOI}), CC BY 4.0, archive {ARCHIVE};\n")
        f.write("# generated by tools/extract_public_waveform_nrf9151.py, do not edit by hand.\n")
        f.write(f"#   P_awake = {p_awake:.4f} mW  (measured: median whole-device current {plateau_ua:.1f} uA inside the 60 D0 windows x 4.0 V)\n")
        f.write(f"#   P_sleep = {p_sleep:.4f} mW  (measured: median gap current {idle_ua:.1f} uA x 4.0 V; RRC-idle floor)\n")
        f.write(f"#   E_tr    = {e_tr_mean:.4f} mJ  (measured: mean positive excess above the D0 plateau in the 20 ms after D0 rise)\n")
        f.write(f"#   tau_tr  = {tau_tr:.0f} ms      (measured: max time to 90 %% of plateau, 1 ms sampling)\n")
        f.write(f"#   t_be    = {t_be} ms    (Eq. 1 from the measured scalars, rounded up)\n")
        f.write(f"#   gaps    = 54 measured inter-transfer gaps (7.2-94.1 s); fixed_ms = 10000 (10 s)\n")
        f.write("platform iot\n")
        f.write("workload public_nrf9151\n")
        f.write(f"v_nom {V_NOM:.4f}\n")
        f.write(f"p_idle_mw {p_awake:.4f}\n")
        f.write(f"p_sleep_mw {p_sleep:.4f}\n")
        f.write(f"e_tr_mj {e_tr_mean:.4f}\n")
        f.write(f"tau_tr_ms {tau_tr:.1f}\n")
        f.write("lambda 0.700\n")
        f.write("alpha 0.500\n")
        f.write("t_hat0 5000\n")
        f.write(f"t_be {t_be}\n")
        f.write("t_max 60000\n")
        f.write(f"t_min_energy {t_be}\n")
        f.write(f"t_min_balanced {t_be}\n")
        f.write("t_min_latency 100\n")
        f.write(f"t_min_duty {t_be}\n")
        f.write("inhibit_latency 1\n")
        f.write("fixed_ms 10000\n")
        f.write(f"trace_mode {int(mode_label)}\n")
        f.write("amort_k 3\n")
        f.write("amort_tol 0.1\n")

    # ---- npz + scalars json ----
    np.savez_compressed(npz_path, **npz)
    scalars["npz"] = npz_path
    scalars["npz_sha256"] = sha256_file(npz_path)
    scalars["config_file"] = "config/sim_public_nrf9151.cfg"
    scalars["gaps_csv"] = "data/public_traces/nrf9151_coap_block1_gaps.csv"
    json.dump(scalars, open(os.path.join(RES, "public_nrf9151_scalars.json"), "w"), indent=2)

    # ---- SOURCES.json provenance entry ----
    src_path = os.path.join(DATA, "SOURCES.json")
    sources = json.load(open(src_path)) if os.path.exists(src_path) else {}
    sources["nrf9151_coap_block1"] = {
        "dataset": "Energy Measurements of Three Edge-to-Gateway Submission Strategies for Livestock IoT "
                   "(Campaign 3: CoAP Block1 size and JSON/binary encoding, 6 sweeps)",
        "creators": "R. Neves, J. M. Q. R. Sarmento, F. B. N. dos Santos",
        "doi": DOI,
        "record_url": "https://zenodo.org/records/24407093",
        "license": "CC BY 4.0",
        "archive": ARCHIVE,
        "archive_sha256": sha256_file(zip_path),
        "method_note": "Experimental_Methodology_V2.pdf in the same record",
    }
    json.dump(sources, open(src_path, "w"), indent=2)

    print(json.dumps({k: scalars[k] for k in
                      ("P_awake_mW_measured", "P_sleep_mW_measured", "E_tr_mJ_mean", "tau_tr_ms_max",
                       "t_be_ms", "gap_ms", "gaps", "transfers", "samples_total",
                       "gap_energy_measured_total_mJ", "active_window_energy_measured_total_mJ")}, indent=2))
    return scalars


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True, help="CoAP_Block1_Size_and_Encoding_6_Sweeps.zip")
    ap.add_argument("--npz", default=NPZ_DEFAULT)
    ap.add_argument("--mode", type=int, default=1, help="context label written into the trace (default 1 balanced)")
    a = ap.parse_args()
    extract(a.zip, a.npz, a.mode)


if __name__ == "__main__":
    main()
