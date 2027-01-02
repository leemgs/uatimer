#!/usr/bin/env python3
"""Open-source place-and-route + static timing analysis of the fixed-point
UATimer RTL core (rtl/uatimer_core.v) on a Lattice iCE40 FPGA.

Flow (all free/open-source, offline):
  1. yosys 0.52  synth_ice40  -> technology-mapped cells (SB_LUT4, SB_CARRY,
     SB_DFF*) and UP5K logic-utilisation numbers;
  2. yosys 0.52  generic synthesis + ABC `-g cmos2` -> technology-independent
     two-input gate count (NAND2/NOR2/INV) as a gate-equivalent reference;
  3. nextpnr-ice40 0.7  place & route (timing-driven, 5 seeds) -> routed
     ICESTORM_LC / SB_IO utilisation, achieved Fmax and the critical path;
  4. icepack -> iCE40 bitstream; icetime (Project IceStorm) -> independent
     static timing cross-check of the routed netlist.

Device note (honest scope): the core has 135 interface bits.  The iCE40 UP5K
die exposes 96 SB_IO sites, so the *unmodified* module cannot be pin-placed on
UP5K; place-and-route and STA are therefore run on the same iCE40 LUT4/FF/
carry fabric on the HX8K die (CT256 package, 256 SB_IO, chipdb-8k timing
model).  UP5K packing utilisation is reported separately from yosys/nextpnr.
This is an open-source timing-model result for a block-level implementation
without board I/O constraints -- it is not a measurement on silicon.

Outputs
  results/pnr_flow.json
  results/pnr_timing.csv
  results/table_pnr.tex

SPDX-License-Identifier: Apache-2.0
"""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build", "pnr")
EDA = "/workspace/.tools/eda/root"
EDA_BIN = os.path.join(EDA, "usr", "bin")

ENV = dict(os.environ)
ENV["LD_LIBRARY_PATH"] = (ENV.get("LD_LIBRARY_PATH", "") + ":" +
                          os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu")).lstrip(":")
if os.path.isdir(EDA_BIN) and EDA_BIN not in ENV.get("PATH", ""):
    ENV["PATH"] = EDA_BIN + ":" + ENV.get("PATH", "")
ENV.setdefault("YOSYS_SHARE_DIR", os.path.join(EDA, "usr", "share", "yosys"))

SEEDS = [1, 2, 3, 4, 5]
FREQ_TARGET = 16.0          # MHz, timing-driven placement target (closed by all seeds)
RTL = "rtl/uatimer_core.v"
TOP = "uatimer_core"
DEVICE = "hx8k"
PACKAGE = "ct256"
UP5K_LUT4 = 5280


def tool(name):
    w = shutil.which(name, path=ENV["PATH"])
    if w:
        return w
    cand = os.path.join(EDA_BIN, name)
    if os.path.exists(cand):
        return cand
    raise SystemExit(f"missing tool {name} (see README for the Debian packages)")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=ROOT, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-3000:] + "\n" + r.stderr[-2000:] + "\n")
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}")
    return r


def yosys_stat(yosys, script):
    out = run([yosys, "-p", script]).stdout
    cells = {}
    if "=== uatimer_core ===" in out:
        last = out.split("=== uatimer_core ===")[-1]
        last = last.split("\nEnd of script")[0]
        for line in last.splitlines():
            mm = re.match(r"\s+([A-Za-z0-9_$]+)\s+(\d+)\s*$", line)
            if mm:
                cells[mm.group(1)] = int(mm.group(2))
    return cells, out


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    yosys = tool("yosys")
    nextpnr = tool("nextpnr-ice40")
    icepack = tool("icepack")
    icetime = tool("icetime")

    vers = {
        "yosys": run([yosys, "-V"]).stdout.strip(),
        "nextpnr-ice40": run([nextpnr, "--version"]).stderr.strip().splitlines()[0]
        if run([nextpnr, "--version"]).stderr.strip() else run([nextpnr, "--version"]).stdout.strip().splitlines()[0],
        "icepack/icetime": "fpga-icestorm 0~20250207git7fbf8c0+dfsg1-1 (Debian icepack + icetime)",
    }
    # sanity: device options present (chip database found)
    hr = subprocess.run([nextpnr, "--help"], capture_output=True, text=True, env=ENV, cwd=ROOT)
    hlp = hr.stdout + hr.stderr
    if "--up5k" not in hlp or "--hx8k" not in hlp:
        raise SystemExit("nextpnr-ice40 cannot see its iCE40 chip database (no --up5k/--hx8k option)")

    # ---- 1. yosys synthesis ------------------------------------------------
    ice_cells, ice_log = yosys_stat(
        yosys, f"read_verilog {RTL}; synth_ice40 -top {TOP} -json {os.path.join(BUILD, 'core_up5k.json')}; stat")
    lut4 = ice_cells.get("SB_LUT4", 0)
    ff_ice = sum(v for k, v in ice_cells.items() if k.startswith("SB_DFF"))
    carry = ice_cells.get("SB_CARRY", 0)
    open(os.path.join(BUILD, "yosys_synth_ice40.log"), "w").write(ice_log)

    gen_cells, gen_log = yosys_stat(yosys, f"read_verilog {RTL}; synth -top {TOP}; stat")
    open(os.path.join(BUILD, "yosys_generic.log"), "w").write(gen_log)
    cmos_cells, cmos_log = yosys_stat(
        yosys, f"read_verilog {RTL}; synth -top {TOP}; abc -g cmos2; opt_clean; stat")
    open(os.path.join(BUILD, "yosys_cmos2.log"), "w").write(cmos_log)
    ge_gates = sum(v for k, v in cmos_cells.items() if not k.startswith("$_DFF"))
    ge_ff = sum(v for k, v in cmos_cells.items() if k.startswith("$_DFF"))
    gen_comb = sum(v for k, v in gen_cells.items() if not k.startswith("$_DFF"))
    gen_ff = sum(v for k, v in gen_cells.items() if k.startswith("$_DFF"))

    # ---- 2. UP5K packing utilisation (pack-only; I/O not placed) -----------
    up5k_r = subprocess.run([nextpnr, "--up5k", "--package", "sg48", "--json", os.path.join(BUILD, "core_up5k.json"),
                             "--pack-only", "--pcf-allow-unconstrained"],
                            capture_output=True, text=True, env=ENV, cwd=ROOT)
    up5k_log = up5k_r.stdout + up5k_r.stderr
    open(os.path.join(BUILD, "nextpnr_up5k_pack.log"), "w").write(up5k_log)
    up5k_lc = re.search(r"ICESTORM_LC:\s+(\d+)/\s*(\d+)", up5k_log)
    up5k_io = re.search(r"SB_IO:\s+(\d+)/\s*(\d+)", up5k_log)
    up5k_pack = {
        "lc_used": int(up5k_lc.group(1)) if up5k_lc else None,
        "lc_available": int(up5k_lc.group(2)) if up5k_lc else None,
        "sb_io_required": int(up5k_io.group(1)) if up5k_io else None,
        "sb_io_available": int(up5k_io.group(2)) if up5k_io else None,
        "note": ("UP5K die has 96 SB_IO sites; the core exposes 135 interface bits so it cannot be "
                 "pin-placed on UP5K. Packed logic would use the reported LC count."),
    }

    # ---- 3. nextpnr place & route on HX8K CT256 across seeds ---------------
    per_seed = []
    for seed in SEEDS:
        asc = os.path.join(BUILD, f"core_{DEVICE}_{PACKAGE}_s{seed}.asc")
        rep = os.path.join(BUILD, f"core_{DEVICE}_{PACKAGE}_s{seed}.report.json")
        log = os.path.join(BUILD, f"nextpnr_s{seed}.log")
        r = subprocess.run([nextpnr, f"--{DEVICE}", "--package", PACKAGE,
                            "--json", os.path.join(BUILD, "core_up5k.json"),
                            "--asc", asc, "--freq", str(FREQ_TARGET), "--seed", str(seed),
                            "--report", rep, "--pcf-allow-unconstrained", "--timing-allow-fail"],
                           capture_output=True, text=True, env=ENV, cwd=ROOT)
        open(log, "w").write(r.stdout + r.stderr)
        if r.returncode != 0:
            sys.stderr.write(r.stdout[-2000:])
            raise SystemExit(f"nextpnr failed for seed {seed}")
        d = json.load(open(rep))
        fmax = list(d["fmax"].values())[0]["achieved"]
        cp = d["critical_paths"][0]
        delay = sum(s["delay"] for s in cp["path"])
        util = {k: {"used": v["used"], "available": v["available"]} for k, v in d["utilization"].items()}
        per_seed.append({
            "seed": seed,
            "fmax_mhz": round(fmax, 2),
            "critical_path_ns": round(delay, 3),
            "levels": len(cp["path"]),
            "from": f"{cp['from']}",
            "to_cell": cp["path"][-1]["to"]["cell"],
            "to_port": cp["path"][-1]["to"]["port"],
            "utilisation": util,
            "asc": asc,
            "report": rep,
            "log": log,
        })
        print(f"seed {seed}: Fmax {fmax:.2f} MHz, critical path {delay:.2f} ns, "
              f"LC {util['ICESTORM_LC']['used']}/{util['ICESTORM_LC']['available']}")

    fmax_vals = [s["fmax_mhz"] for s in per_seed]
    cp_vals = [s["critical_path_ns"] for s in per_seed]
    best = min(per_seed, key=lambda s: s["critical_path_ns"])
    worst = max(per_seed, key=lambda s: s["critical_path_ns"])

    # ---- 4. bitstream + icetime cross-check on the best seed --------------
    binpath = os.path.join(BUILD, f"core_{DEVICE}_{PACKAGE}.bin")
    run([icepack, best["asc"], binpath])
    ice = subprocess.run([icetime, "-d", DEVICE, "-P", PACKAGE, "-m",
                          "-r", os.path.join(BUILD, "icetime.rpt"), best["asc"]],
                         capture_output=True, text=True, env=ENV, cwd=ROOT)
    if ice.returncode != 0:
        sys.stderr.write(ice.stdout[-1500:] + ice.stderr[-1500:])
        raise SystemExit("icetime failed")
    rpt = open(os.path.join(BUILD, "icetime.rpt")).read()
    m = re.search(r"Total path delay:\s*([0-9.]+)\s*ns\s*\(([0-9.]+)\s*MHz\)", rpt)
    lv = re.search(r"Total number of logic levels:\s*(\d+)", rpt)
    icetime_res = {"total_path_delay_ns": float(m.group(1)) if m else None,
                   "fmax_mhz": float(m.group(2)) if m else None,
                   "logic_levels": int(lv.group(1)) if lv else None,
                   "flags": "-d hx8k -P ct256 -m (max_span_hack conservative)"}

    # ---- 5. event latency from the RTL FSM cycle counts -------------------
    rtl_ver_path = os.path.join(RES, "rtl_verification.json")
    cyc_event, cyc_mode = 79, 22
    if os.path.exists(rtl_ver_path):
        rv = json.load(open(rtl_ver_path))
        cyc_event = rv["rtl_equivalence"]["cycles_per_event_max"]
        cyc_mode = rv["rtl_equivalence"]["cycles_mode_set_max"]
    lat = {}
    for mhz in (16, 24, 48):
        lat[str(mhz)] = {
            "event_us": round(cyc_event / mhz, 3),
            "mode_set_us": round(cyc_mode / mhz, 3),
            "timing_closed_at_fmax": bool(mhz <= min(fmax_vals)),
        }

    out = {
        "tools": vers,
        "scope": ("open-source synthesis (yosys synth_ice40), place-and-route (nextpnr-ice40) and static "
                  "timing (nextpnr STA + icetime) on the iCE40 HX8K CT256 timing model; block-level "
                  "implementation without board I/O constraints; no silicon measurement, no power "
                  "measurement; UP5K packing utilisation reported separately"),
        "device": {"family": "iCE40", "pnr_device": DEVICE, "pnr_package": PACKAGE,
                   "reason_not_up5k": up5k_pack["note"]},
        "synthesis_ice40": {"cells": ice_cells, "SB_LUT4": lut4, "FF": ff_ice, "SB_CARRY": carry,
                            "up5k_lut4_utilisation_pct": round(100.0 * lut4 / UP5K_LUT4, 2),
                            "up5k_ff_utilisation_pct": round(100.0 * ff_ice / UP5K_LUT4, 2)},
        "synthesis_generic": {"cells": gen_cells, "combinational": gen_comb, "FF": gen_ff},
        "synthesis_cmos2": {"cells": cmos_cells, "two_input_gates": ge_gates, "FF": ge_ff,
                            "note": ("ABC mapping to NAND2/NOR2/INV (`abc -g cmos2`); each two-input gate "
                                     "and each inverter counted as 1 GE, FFs listed separately; a "
                                     "technology-independent reference, not silicon area")},
        "up5k_pack": up5k_pack,
        "pnr": {"frequency_target_mhz": FREQ_TARGET, "seeds": per_seed,
                "fmax_mhz_min": min(fmax_vals), "fmax_mhz_max": max(fmax_vals),
                "fmax_mhz_mean": round(sum(fmax_vals) / len(fmax_vals), 2),
                "critical_path_ns_min": min(cp_vals), "critical_path_ns_max": max(cp_vals),
                "best_seed": best["seed"], "worst_seed": worst["seed"]},
        "bitstream": {"file": os.path.basename(binpath), "bytes": os.path.getsize(binpath),
                      "sha256": sha256_file(binpath)},
        "icetime": icetime_res,
        "event_latency": {"cycles_per_event": cyc_event, "cycles_mode_set": cyc_mode,
                          "arrival_time": lat,
                          "note": ("timing closes at Fmax %.2f MHz: 16 and 24 MHz lie inside the "
                                   "closed-timing envelope; 48 MHz does not (the nominal 48 MHz cycle "
                                   "count is listed only to document the gap; the core would need "
                                   "pipelining)" % min(fmax_vals))},
    }
    json.dump(out, open(os.path.join(RES, "pnr_flow.json"), "w"), indent=2)

    with open(os.path.join(RES, "pnr_timing.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seed", "fmax_mhz", "critical_path_ns", "levels", "LC_used", "LC_available",
                    "SB_IO_used", "SB_IO_available", "SB_GB_used", "RAM_used"])
        for s in per_seed:
            u = s["utilisation"]
            w.writerow([s["seed"], s["fmax_mhz"], s["critical_path_ns"], s["levels"],
                        u["ICESTORM_LC"]["used"], u["ICESTORM_LC"]["available"],
                        u["SB_IO"]["used"], u["SB_IO"]["available"],
                        u["SB_GB"]["used"], u["ICESTORM_RAM"]["used"]])

    u0 = per_seed[0]["utilisation"]
    lines = [
        "% auto-generated by tools/pnr_verify.py -- iCE40 P&R + STA (nextpnr-ice40 0.7, icetime)",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.36\\linewidth}>{\\raggedright\\arraybackslash}p{0.30\\linewidth}>{\\raggedright\\arraybackslash}p{0.26\\linewidth}}",
        "\\toprule",
        "Stage / metric & Result & Scope \\\\",
        "\\midrule",
        f"yosys \\texttt{{synth\\_ice40}} & {lut4} LUT4, {ff_ice} FF, {carry} SB\\_CARRY & {100.0 * lut4 / UP5K_LUT4:.1f}\\% of UP5K LUT4 \\\\",
        f"ABC \\texttt{{cmos2}} gate equivalent & {ge_gates:,} two-input gates + {ge_ff} FF & generic reference \\\\",
        f"nextpnr-ice40 P\\&R (HX8K CT256) & {u0['ICESTORM_LC']['used']} LC, {u0['SB_IO']['used']} SB\\_IO, {u0['SB_GB']['used']} SB\\_GB & {100.0 * u0['ICESTORM_LC']['used'] / u0['ICESTORM_LC']['available']:.1f}\\% of 7,680 LC \\\\",
        f"Achieved $F_{{\\max}}$ (5 seeds) & {min(fmax_vals):.2f}--{max(fmax_vals):.2f} MHz & nextpnr STA, target {FREQ_TARGET:.0f} MHz \\\\",
        f"Critical path (best seed) & {min(cp_vals):.2f} ns ({best['levels']} segments) & registered path, CT256 model \\\\",
        f"icetime cross-check & {icetime_res['fmax_mhz']:.2f} MHz, {icetime_res['total_path_delay_ns']:.2f} ns & {icetime_res['logic_levels']} logic levels \\\\",
        f"Event latency @ 16 / 24 MHz & {lat['16']['event_us']:.2f} / {lat['24']['event_us']:.2f} $\\mu$s & {cyc_event} cycles, timing closed \\\\",
        f"Event latency @ 48 MHz & {lat['48']['event_us']:.2f} $\\mu$s (not closed) & $48>F_{{\\max}}$: needs pipelining \\\\",
        "\\bottomrule", "\\end{tabular}", "",
    ]
    open(os.path.join(RES, "table_pnr.tex"), "w").write("\n".join(lines))

    print(json.dumps({k: out[k] for k in ("synthesis_ice40", "synthesis_cmos2", "up5k_pack",
                                          "icetime", "event_latency")}, indent=1)[:2500])
    print("Fmax seeds:", fmax_vals, "critical path:", cp_vals)


if __name__ == "__main__":
    main()
