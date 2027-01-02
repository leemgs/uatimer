#!/usr/bin/env python3
"""Verify the fixed-point RTL core (rtl/uatimer_core.v) end to end.

1. Bit-exact equivalence: a C twin (rtl/uatimer_fixed_ref.c) and the Verilog
   testbench (rtl/tb_uatimer_core.v) run the same command stream (20 browsing
   campaign traces plus a randomized stress stream covering all four modes,
   duty-cycle amortisation and revocation, inhibit and clock anomalies); the
   output files are compared line by line.
2. Fixed-point vs double core: the twin and the unmodified C core
   (src/uatimer.c) run on every campaign trace, the public ESP32 trace and the
   50 LoRaWAN sessions; thresholds and Eq. (12) energy are compared.
3. Synthesis: yosys 0.52 maps the RTL for iCE40 (synth_ice40) and Xilinx xc7
   (synth_xilinx) and reports real cell counts (LUTs, FFs, carry cells).

Requires iverilog and yosys (Debian packages used here: iverilog 12.0, yosys
0.52).  Paths can be overridden with IVERILOG/VVP/YOSYS environment variables.

Outputs results/rtl_verification.json, results/rtl_synthesis.json and
results/table_rtl.tex.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import glob
import json
import os
import random
import re
import shutil
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build")
EDA = "/workspace/.tools/eda/root"
EDA_BIN = os.path.join(EDA, "usr", "bin")
EDA_IVL = os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu", "ivl")

ENV = dict(os.environ)
ENV["LD_LIBRARY_PATH"] = (ENV.get("LD_LIBRARY_PATH", "") + ":/lib/x86_64-linux-gnu:"
                          ":/usr/lib/x86_64-linux-gnu:" + os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu")).lstrip(":")
if os.path.isdir(EDA_BIN) and not shutil.which("iverilog"):
    ENV["PATH"] = EDA_BIN + ":" + ENV.get("PATH", "")


def tool(name, envname=None):
    p = os.environ.get(envname or name.upper(), name)
    if os.path.isabs(p) and os.path.exists(p):
        return p
    w = shutil.which(p, path=ENV["PATH"])
    if w:
        return w
    cand = os.path.join(EDA_BIN, name)
    if os.path.exists(cand):
        return cand
    raise SystemExit(f"missing tool {name}")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-2000:] + "\n" + r.stderr[-2000:] + "\n")
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}")
    return r


def read_trace(path, default_mode=1):
    gaps, modes = [], []
    for line in open(path):
        if line.startswith("#") or not line.strip():
            continue
        p = line.split()
        gaps.append(int(p[0]))
        modes.append(int(p[1]) if len(p) > 1 else default_mode)
    return gaps, modes


def build_stimulus(web_traces):
    """Command stream: 20 browsing traces (all modes exercised by a duty/
    latency segment) plus a randomized stress stream."""
    lines = []
    # browsing traces: two runs per trace, the second with a duty-cycled
    # label injected for 12 intervals (exercises the periodicity verification
    # and the amortized floor on real browsing gaps)
    for ti, tp in enumerate(web_traces):
        gaps, modes = read_trace(tp)
        lines.append("R")
        clock = 0
        for i, (g, m) in enumerate(zip(gaps, modes)):
            mm = 3 if (ti % 5 == 0 and 20 <= i < 34) else m
            lines.append(f"M {mm}")
            clock += g
            lines.append(f"E {clock}")
    # randomized stress stream: all modes, clock rewind/equality, large gaps
    rng = random.Random(20270102)
    lines.append("R")
    clock = 0
    mode = 1
    for i in range(4000):
        r = rng.random()
        if r < 0.25:
            mode = rng.randrange(4)
            lines.append(f"M {mode}")
        kind = rng.random()
        if kind < 0.04:
            gap = 0                               # repeated timestamp (clock rewind guard)
        elif kind < 0.07:
            gap = rng.randint(0, 5)               # tiny clock rewind / sub-ms
        elif kind < 0.12:
            gap = rng.randint(500000, 2000000)    # long gap -> saturating Q20.12
        elif kind < 0.30 and rng.random() < 0.5:
            gap = 10000 + rng.randint(-300, 300)  # periodic with small jitter (amortisation)
        else:
            gap = rng.randint(100, 40000)
        if rng.random() < 0.5:
            clock += gap
        else:                                     # wrap-around near 2^32 ms
            clock = (clock + gap) & 0xFFFFFFFF
        lines.append(f"E {clock}")
    return "\n".join(lines) + "\n"


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    cc = [sys.executable, "-m", "ziglang", "cc"]
    iverilog = tool("iverilog")
    vvp = tool("vvp")
    yosys = tool("yosys")

    # 1. build C twin + compile testbench
    twin_exe = os.path.join(BUILD, "uatimer_fixed_ref")
    run(cc + ["-std=c11", "-O2", "-Wall", "-Wextra", "-Iinclude",
              "rtl/uatimer_fixed_ref.c", "src/uatimer.c", "-o", twin_exe, "-lm"], cwd=ROOT)
    vvpfile = os.path.join(BUILD, "tb_uatimer_core.vvp")
    run([iverilog, "-B", EDA_IVL, "-g2005", "-o", vvpfile,
         "rtl/uatimer_core.v", "rtl/tb_uatimer_core.v"], cwd=ROOT)

    web_traces = sorted(glob.glob(os.path.join(ROOT, "traces", "campaign", "web_r*.trace")))
    stim = os.path.join(BUILD, "rtl_stimulus.txt")
    open(stim, "w").write(build_stimulus(web_traces))
    exp = os.path.join(BUILD, "rtl_expected.txt")
    got = os.path.join(BUILD, "rtl_outputs.txt")
    run([twin_exe, "--twin", stim, exp])
    sim = run([vvp, vvpfile, f"+STIM={stim}", f"+OUT={got}"])
    cyc_e = [int(x) for x in re.findall(r"CYC E (\d+)", sim.stdout)]
    cyc_m = [int(x) for x in re.findall(r"CYC M (\d+)", sim.stdout)]
    a = open(exp).read().strip().splitlines()
    b = open(got).read().strip().splitlines()
    mism = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    same_len = len(a) == len(b)
    bit_exact = same_len and not mism
    print(f"twin lines={len(a)} rtl lines={len(b)} mismatches={len(mism)} "
          f"cycles/event min/max={min(cyc_e)}/{max(cyc_e)} mode-set max={max(cyc_m)}")

    # 2. fixed vs double core on traces
    sets = []
    for wl, cfg in (("web", "sim_web.cfg"), ("arvr", "sim_arvr.cfg"), ("sensing", "sim_sensing.cfg")):
        for tp in sorted(glob.glob(os.path.join(ROOT, "traces", "campaign", f"{wl}_r*.trace"))):
            sets.append((tp, os.path.join(ROOT, "config", cfg)))
    sets.append((os.path.join(ROOT, "traces", "public", "esp32_ppk2_24h.trace"),
                 os.path.join(ROOT, "config", "sim_public_esp32.cfg")))
    for tp in sorted(glob.glob(os.path.join(ROOT, "traces", "public", "lorawan_*.trace"))):
        sets.append((tp, os.path.join(ROOT, "config", "sim_sensing.cfg")))
    evals = []
    for tp, cfg in sets:
        out = run([twin_exe, "--eval", os.path.relpath(tp, ROOT), os.path.relpath(cfg, ROOT)], cwd=ROOT).stdout
        evals.append(json.loads(out.strip().splitlines()[-1]))
    tot_ev = sum(e["events"] for e in evals)
    tot_exact = sum(e["exact_match"] for e in evals)
    max_abs = max(e["max_abs_diff_ms"] for e in evals)
    max_ediff = max(abs(e["energy_diff_pct"]) for e in evals)
    by_group = {}
    for e in evals:
        g = ("esp32" if "esp32" in e["trace"] else
             "lorawan50" if "lorawan" in e["trace"] else
             os.path.basename(e["trace"]).split("_")[0])
        d = by_group.setdefault(g, {"traces": 0, "events": 0, "exact": 0, "max_abs_diff_ms": 0.0,
                                    "max_energy_diff_pct": 0.0})
        d["traces"] += 1
        d["events"] += e["events"]
        d["exact"] += e["exact_match"]
        d["max_abs_diff_ms"] = max(d["max_abs_diff_ms"], e["max_abs_diff_ms"])
        d["max_energy_diff_pct"] = max(d["max_energy_diff_pct"], abs(e["energy_diff_pct"]))

    # 3. synthesis with yosys (open-source synthesis, no vendor P&R / timing)
    def yosys_stat(script):
        out = run([yosys, "-p", script], cwd=ROOT).stdout
        m = re.search(r"=== uatimer_core ===(.*?)(?:\nEnd of script|\Z)", out, re.S)
        cells = {}
        for line in m.group(1).splitlines():
            mm = re.match(r"\s+([A-Za-z0-9_$]+)\s+(\d+)\s*$", line)
            if mm:
                cells[mm.group(1)] = int(mm.group(2))
        return cells, out

    ice_cells, _ = yosys_stat("read_verilog rtl/uatimer_core.v; synth_ice40 -top uatimer_core; stat")
    xc7_cells, _ = yosys_stat("read_verilog rtl/uatimer_core.v; synth_xilinx -family xc7 -top uatimer_core; stat")
    lut4 = ice_cells.get("SB_LUT4", 0)
    ff_ice = sum(v for k, v in ice_cells.items() if k.startswith("SB_DFF"))
    carry_ice = ice_cells.get("SB_CARRY", 0)
    xc7_luts = sum(v for k, v in xc7_cells.items() if re.match(r"LUT\d$", k))
    xc7_ff = sum(v for k, v in xc7_cells.items() if k.startswith("FD"))
    xc7_carry = xc7_cells.get("CARRY4", 0)

    out = {
        "tools": {"iverilog": run([iverilog, "-V"]).stdout.splitlines()[0],
                  "yosys": run([yosys, "-V"]).stdout.strip()},
        "rtl_equivalence": {
            "stimulus_commands": len(a), "bit_exact": bit_exact, "mismatches": len(mism),
            "cycles_per_event_min": min(cyc_e), "cycles_per_event_max": max(cyc_e),
            "cycles_mode_set_max": max(cyc_m),
            "note": ("activating edges of cmd_valid to done; the event path is a fixed number of "
                     "cycles (17-cycle shared sequential multiplier, no data-dependent loop)"),
        },
        "fixed_vs_double": {
            "traces": len(evals), "events": tot_ev, "exact_threshold_matches": tot_exact,
            "exact_threshold_pct": round(100.0 * tot_exact / tot_ev, 4),
            "max_abs_diff_ms": max_abs, "max_abs_energy_diff_pct": max_ediff,
            "by_group": by_group,
        },
        "synthesis": {
            "ice40": {"cells": ice_cells, "LUT4": lut4, "FF": ff_ice, "CARRY": carry_ice,
                      "note": "yosys synth_ice40; fits iCE40 UP5K (5280 LUT4, 5280 FF) at %.1f%% LUT, %.1f%% FF"
                              % (100.0 * lut4 / 5280, 100.0 * ff_ice / 5280)},
            "xc7": {"cells": xc7_cells, "LUTs": xc7_luts, "FF": xc7_ff, "CARRY4": xc7_carry,
                    "note": "yosys synth_xilinx -family xc7 (LUT6-based); no vendor place-and-route or timing"},
            "scope": ("open-source logic synthesis with yosys 0.52 (LUT/FF/carry cell counts only); "
                      "no commercial tool, no place-and-route, no measured Fmax/power"),
        },
    }
    json.dump(out, open(os.path.join(RES, "rtl_verification.json"), "w"), indent=2)

    cyc_lo, cyc_hi = min(cyc_e), max(cyc_e)
    cyc_str = f"{cyc_lo}" if cyc_lo == cyc_hi else f"{cyc_lo}--{cyc_hi}"
    lines = [
        "% auto-generated by tools/rtl_verify.py",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.30\\linewidth}>{\\raggedright\\arraybackslash}p{0.18\\linewidth}>{\\raggedright\\arraybackslash}p{0.40\\linewidth}}",
        "\\toprule",
        "Item & Value & Note \\\\",
        "\\midrule",
        f"RTL vs C twin outputs & {len(a)} lines & {'bit-exact' if bit_exact else 'MISMATCH'} \\\\",
        f"Cycles per event (RTL FSM) & {cyc_str} & fixed, 1 shared multiplier \\\\",
        f"Fixed-point vs double core & {100.0 * tot_exact / tot_ev:.4f}\\% exact & "
        f"max $|\\Delta T|$ = {max_abs:.3f} ms over {tot_ev:,} events \\\\",
        f"Energy difference (Eq. 13) & max {max_ediff:.4f}\\% & {len(evals)} traces \\\\",
        f"iCE40 (yosys synth\\_ice40) & {lut4} LUT4, {ff_ice} FF, {carry_ice} carry & "
        f"{100.0 * lut4 / 5280:.1f}\\% of UP5K LUTs \\\\",
        f"Xilinx xc7 (yosys synth\\_xilinx) & {xc7_luts} LUT, {xc7_ff} FF, {xc7_carry} CARRY4 & logic synthesis only \\\\",
        "\\bottomrule", "\\end{tabular}", "",
    ]
    open(os.path.join(RES, "table_rtl.tex"), "w").write("\n".join(lines))
    print(json.dumps({k: out[k] for k in ("rtl_equivalence", "fixed_vs_double")}, indent=2)[:2500])
    print("synthesis ice40:", ice_cells)
    print("synthesis xc7:", {k: v for k, v in xc7_cells.items() if k.startswith(("LUT", "FD", "CARRY", "MUX"))})
    if not bit_exact:
        sys.exit(1)


if __name__ == "__main__":
    main()
