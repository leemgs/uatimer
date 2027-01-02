#!/usr/bin/env python3
"""Verify a hardware-calibrated config against the paper's parameter table and re-run the simulator.

Input: a config/hw_<device>.cfg produced by tools/hw_bench/extract_scalars.py
(or any simulator config with the same key/value format).

What it does:
  1. Parses the parameter table of paper/main.tex (\\label{tab:params}; "Policy
     and Modeled Platform Parameters Used Here", Table I) and reports the difference between the
     paper's modeled scalars and the hardware-calibrated config (p_idle_mw,
     p_sleep_mw, e_tr_mj, tau_tr_ms, t_be, lambda, alpha, t_max, t_min_*).
  2. Re-runs build/uatimer_simulate with the hardware-calibrated config on the
     workload's traces (default: all 20 traces/campaign/<workload>_r*.trace)
     and compares the mean outputs with the modeled config
     (config/sim_<workload>.cfg) on the same traces: energy_mj, mean_delay_ms,
     suspends, unprofitable for baseline, fixed, fixed_tbe, lr and uatimer.

Research-integrity note: step 2 is still the MODELED two-state simulator. It
shows how measured platform scalars shift the modeled projection; it is not a
device measurement. Only the physical hardware replay (see
tools/hw_bench/README.md) can supply measured energy.

Usage:
  python3 tools/hw_bench/calibrate_and_verify.py config/hw_<device>.cfg \
      [--runs 20] [--paper paper/main.tex] [--sim build/uatimer_simulate] \
      [--modeled-config config/sim_<workload>.cfg] [--workload web|arvr|sensing] \
      [--json] [--out FILE]

Exit status: 0 ok, 2 missing input/binary.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import glob
import io
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# cfg key -> (paper table row matcher, display unit)
PARAM_KEYS = [
    ("p_idle_mw", "P_{i}", "mW"),
    ("p_sleep_mw", "P_{s}", "mW"),
    ("e_tr_mj", "E_{tr}", "mJ"),
    ("tau_tr_ms", r"\tau_{tr}", "ms"),
    ("t_be", "T_{be}", "ms"),
    ("lambda", r"\lambda", ""),
    ("alpha", r"\alpha", ""),
    ("t_max_ms", "T_{max}", "ms"),
]
FLOOR_KEYS = ["t_min_duty", "t_min_energy", "t_min_balanced", "t_min_latency"]
ROW_TO_KEY = {
    "P_{i}": "p_idle_mw",
    "P_{s}": "p_sleep_mw",
    "E_{tr}": "e_tr_mj",
    r"\tau_{tr}": "tau_tr_ms",
    "T_{be}": "t_be",
    r"\lambda": "lambda",
    r"\alpha": "alpha",
    "T_{max}": "t_max_ms",
    r"T_{min}^{(m)}": "t_min",
}
CONDITIONS = ["baseline", "fixed", "fixed_tbe", "lr", "uatimer"]


def read_cfg(path):
    """Read a simulator config key/value file (strings kept for non-numeric keys)."""
    cfg = {}
    with open(path, "r") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split()
            if len(parts) >= 2:
                cfg[parts[0]] = parts[1]
    return cfg


def cfg_float(cfg, key, default=0.0):
    try:
        return float(cfg.get(key, default))
    except (TypeError, ValueError):
        return default


def parse_quantity(cell):
    """Parse a LaTeX table cell such as '37.1 mW', '6.0 $\\mu$W', '30 s', '0.5'."""
    s = cell.strip()
    s = s.replace("$", "").replace("{", "").replace("}", "")
    s = s.replace("\\,", "").replace("~", " ").strip()
    is_micro = ("\\mu" in s) or ("µ" in s) or ("μ" in s)
    s = s.replace("\\mu", "").replace("µ", "").replace("μ", "")
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(.*?)\s*$", s)
    if not m:
        return None, ""
    val = float(m.group(1))
    unit = m.group(2).strip().lower().rstrip("\\").strip()
    if is_micro and unit == "w":
        return val * 1e-3, "mW"        # micro-watt -> mW
    if is_micro and unit == "a":
        return val * 1e-3, "mA"
    return val, unit


def parse_paper_param_table(paper_path):
    """Parse \\label{tab:params} into {workload: {cfg_key: value}}."""
    with open(paper_path, "r") as fh:
        text = fh.read()
    lab = text.find(r"\label{tab:params}")
    if lab < 0:
        raise ValueError("label tab:params not found in %s" % paper_path)
    start = text.rfind(r"\begin{table}", 0, lab)
    end = text.find(r"\end{table}", lab)
    if start < 0 or end < 0:
        raise ValueError("could not bracket tab:params table in %s" % paper_path)
    block = text[start:end]
    m = re.search(r"Symbol\s*&\s*Meaning\s*&\s*Web\s*&\s*AR/VR\s*&\s*Sensing", block)
    if not m:
        raise ValueError("unexpected tab:params column header in %s" % paper_path)
    out = {"web": {}, "arvr": {}, "sensing": {}}
    cols = ["web", "arvr", "sensing"]
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if "&" not in line or line.startswith("%"):
            continue
        line = line.rstrip()
        if line.endswith(r"\\"):
            line = line[:-2]
        cells = [c.strip() for c in line.split("&")]
        if len(cells) < 5:
            continue
        sym = cells[0].strip()
        key = None
        for tok, k in ROW_TO_KEY.items():
            if tok in sym:
                key = k
                break
        if key is None:
            continue
        for ci, wl in enumerate(cols):
            cell = cells[2 + ci]
            if key == "t_min":
                parts = [p.strip() for p in cell.split("/")]
                if len(parts) == 4:
                    for fk, p in zip(FLOOR_KEYS, parts):
                        v, _ = parse_quantity(p)
                        if v is not None:
                            out[wl][fk] = v
                continue
            v, unit = parse_quantity(cell)
            if v is None:
                continue
            if key == "t_max_ms" and unit == "s":
                v *= 1000.0
            elif key == "t_max_ms" and unit == "ms":
                pass
            elif key == "p_sleep_mw" and unit == "mw":
                pass
            out[wl][key] = v
    return out


def compare_params(cfg, paper_col):
    """Return a list of comparison dicts: paper vs hw cfg, with rel error."""
    rows = []
    cfg_vals = {
        "p_idle_mw": cfg_float(cfg, "p_idle_mw"),
        "p_sleep_mw": cfg_float(cfg, "p_sleep_mw"),
        "e_tr_mj": cfg_float(cfg, "e_tr_mj"),
        "tau_tr_ms": cfg_float(cfg, "tau_tr_ms"),
        "t_be": cfg_float(cfg, "t_be"),
        "lambda": cfg_float(cfg, "lambda"),
        "alpha": cfg_float(cfg, "alpha"),
        "t_max_ms": cfg_float(cfg, "t_max"),
        "t_min_duty": cfg_float(cfg, "t_min_duty"),
        "t_min_energy": cfg_float(cfg, "t_min_energy"),
        "t_min_balanced": cfg_float(cfg, "t_min_balanced"),
        "t_min_latency": cfg_float(cfg, "t_min_latency"),
    }
    for key in [k for k, _, _ in PARAM_KEYS] + FLOOR_KEYS:
        paper_v = paper_col.get(key)
        hw_v = cfg_vals.get(key)
        if paper_v is None or hw_v is None:
            continue
        if key in FLOOR_KEYS:
            # Table 2 of the manuscript prints the *effective* mode floor the
            # core applies, max(t_min, T_be); the config carries the raw value.
            hw_v = max(hw_v, cfg_vals["t_be"])
        diff = hw_v - paper_v
        rel = diff / paper_v if paper_v != 0 else (0.0 if diff == 0 else float("inf"))
        changed = abs(rel) > 0.01 if paper_v != 0 else diff != 0
        rows.append({
            "key": key, "paper": paper_v, "hw": hw_v,
            "diff": diff, "rel_pct": rel * 100.0, "changed": bool(changed),
        })
    return rows


def run_sim(sim_bin, trace, cfg):
    proc = subprocess.run([sim_bin, trace, cfg], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("simulator failed on %s: %s" % (trace, proc.stderr.strip()))
    rows = {}
    reader = csv.DictReader(io.StringIO(proc.stdout))
    for row in reader:
        rows[row["condition"]] = row
    return rows


def mean(xs):
    return sum(xs) / float(len(xs)) if xs else float("nan")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cfg", help="hardware-calibrated config (config/hw_<device>.cfg)")
    ap.add_argument("--runs", type=int, default=20,
                    help="number of traces per workload (default 20)")
    ap.add_argument("--paper", default=os.path.join(ROOT, "paper", "main.tex"))
    ap.add_argument("--sim", default=os.path.join(ROOT, "build", "uatimer_simulate"))
    ap.add_argument("--modeled-config",
                    help="reference modeled config (default config/sim_<workload>.cfg)")
    ap.add_argument("--workload", choices=["web", "arvr", "sensing"],
                    help="override workload from the cfg file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="also write the text report to this file")
    args = ap.parse_args(argv)

    if not os.path.exists(args.cfg):
        print("error: config not found: %s" % args.cfg, file=sys.stderr)
        return 2
    if not os.path.exists(args.paper):
        print("error: paper not found: %s" % args.paper, file=sys.stderr)
        return 2
    if not os.path.exists(args.sim):
        print("error: simulator binary not found: %s\n"
              "Build it first: make all (or CC='python3 -m ziglang cc' make all)."
              % args.sim, file=sys.stderr)
        return 2

    cfg = read_cfg(args.cfg)
    workload = args.workload or cfg.get("workload")
    if workload not in ("web", "arvr", "sensing"):
        mode = int(cfg_float(cfg, "trace_mode", 0))
        workload = {1: "web", 2: "arvr", 3: "sensing"}.get(mode)
    if workload not in ("web", "arvr", "sensing"):
        print("error: cannot determine workload from cfg; pass --workload", file=sys.stderr)
        return 2

    modeled_cfg = args.modeled_config or os.path.join(ROOT, "config",
                                                      "sim_%s.cfg" % workload)
    traces = sorted(glob.glob(os.path.join(ROOT, "traces", "campaign",
                                           "%s_r*.trace" % workload)))
    traces = traces[:args.runs]
    if not traces:
        print("error: no traces/campaign/%s_r*.trace found" % workload, file=sys.stderr)
        return 2
    if not os.path.exists(modeled_cfg):
        print("error: modeled config not found: %s" % modeled_cfg, file=sys.stderr)
        return 2

    paper_params = parse_paper_param_table(args.paper)
    if workload not in paper_params:
        print("error: workload %s not in parameter table" % workload, file=sys.stderr)
        return 2
    param_rows = compare_params(cfg, paper_params[workload])

    # Re-run the simulator with the hardware config and with the modeled config.
    hw_agg = {c: [] for c in CONDITIONS}
    model_agg = {c: [] for c in CONDITIONS}
    for tr in traces:
        hr = run_sim(args.sim, tr, args.cfg)
        mr = run_sim(args.sim, tr, modeled_cfg)
        for c in CONDITIONS:
            if c in hr:
                hw_agg[c].append(hr[c])
            if c in mr:
                model_agg[c].append(mr[c])

    sim_rows = []
    for c in CONDITIONS:
        if not hw_agg[c] or not model_agg[c]:
            continue
        h_e = mean([float(r["energy_mj"]) for r in hw_agg[c]])
        m_e = mean([float(r["energy_mj"]) for r in model_agg[c]])
        h_d = mean([float(r["mean_delay_ms"]) for r in hw_agg[c]])
        m_d = mean([float(r["mean_delay_ms"]) for r in model_agg[c]])
        h_s = mean([float(r["suspends"]) for r in hw_agg[c]])
        m_s = mean([float(r["suspends"]) for r in model_agg[c]])
        h_u = mean([float(r["unprofitable"]) for r in hw_agg[c]])
        m_u = mean([float(r["unprofitable"]) for r in model_agg[c]])
        sim_rows.append({
            "condition": c,
            "energy_hw_mj": h_e, "energy_model_mj": m_e,
            "energy_delta_pct": (h_e - m_e) / m_e * 100.0 if m_e else float("nan"),
            "delay_hw_ms": h_d, "delay_model_ms": m_d,
            "delay_delta_ms": h_d - m_d,
            "suspends_hw": h_s, "suspends_model": m_s,
            "unprofitable_hw": h_u, "unprofitable_model": m_u,
        })

    report = {
        "cfg": os.path.relpath(args.cfg, ROOT),
        "workload": workload,
        "modeled_config": os.path.relpath(modeled_cfg, ROOT),
        "n_traces": len(traces),
        "param_comparison": param_rows,
        "sim_comparison": sim_rows,
        "note": ("Simulator rows are modeled two-state projections using the supplied "
                 "config; they are not device measurements."),
    }

    lines = []
    lines.append("== calibrate_and_verify: %s (workload %s, %d traces)"
                 % (os.path.relpath(args.cfg, ROOT), workload, len(traces)))
    lines.append("")
    lines.append("1) Parameters: paper/main.tex tab:params (%s column) vs hardware cfg" % workload)
    lines.append("   %-16s %12s %12s %12s %10s  %s"
                 % ("key", "paper", "hw_cfg", "diff", "rel %", "status"))
    for r in param_rows:
        status = "changed" if r["changed"] else "match"
        lines.append("   %-16s %12.4g %12.4g %12.4g %+9.2f%%  %s"
                     % (r["key"], r["paper"], r["hw"], r["diff"], r["rel_pct"], status))
    n_changed = sum(1 for r in param_rows if r["changed"])
    lines.append("   -> %d of %d parameter rows differ by more than 1%% from the paper table"
                 % (n_changed, len(param_rows)))
    lines.append("")
    lines.append("2) Simulator re-run (MODELED, mean over %d traces): hw cfg vs modeled cfg"
                 % len(traces))
    lines.append("   %-10s %14s %14s %8s %12s %12s %8s"
                 % ("condition", "energy_hw_mJ", "energy_mod_mJ", "dE %",
                    "delay_hw_ms", "delay_mod_ms", "dSusp"))
    for r in sim_rows:
        lines.append("   %-10s %14.2f %14.2f %+7.1f%% %12.2f %12.2f %+8.1f"
                     % (r["condition"], r["energy_hw_mj"], r["energy_model_mj"],
                        r["energy_delta_pct"], r["delay_hw_ms"], r["delay_model_ms"],
                        r["suspends_hw"] - r["suspends_model"]))
    lines.append("")
    lines.append("NOTE: " + report["note"])
    text = "\n".join(lines)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(text + "\n")
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
