#!/usr/bin/env python3
"""Verify the pipelined fixed-point RTL core (rtl/uatimer_core_pipe.v).

Mirrors tools/rtl_verify.py for the base core:
  1. Bit-exact equivalence of the pipelined Verilog core (rtl/tb_uatimer_core_pipe.v,
     Icarus Verilog 12.0) with the same C twin (rtl/uatimer_fixed_ref.c) over the
     same 10,897-command stimulus (20 browsing traces + randomized stress stream).
  2. Fixed-point vs double core on the same 111 traces (identical arithmetic to
     the base core; the pipelined core only moves registers).
  3. Synthesis with yosys 0.52 for iCE40 (synth_ice40) and Xilinx xc7
     (synth_xilinx -family xc7).

Outputs
  results/rtl_verification_pipe.json
  results/table_rtl_pipe.tex

SPDX-License-Identifier: Apache-2.0
"""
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

RTL = "rtl/uatimer_core_pipe.v"
TB = "rtl/tb_uatimer_core_pipe.v"
TOP = "uatimer_core_pipe"


def tool(name):
    p = os.environ.get(name.upper(), name)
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


def build_stimulus(web_traces):
    """Same command stream as tools/rtl_verify.py (must stay identical)."""
    lines = []
    for ti, tp in enumerate(web_traces):
        gaps, modes = [], []
        for line in open(tp):
            if line.startswith("#") or not line.strip():
                continue
            p = line.split()
            gaps.append(int(p[0]))
            modes.append(int(p[1]) if len(p) > 1 else 1)
        lines.append("R")
        clock = 0
        for i, (g, m) in enumerate(zip(gaps, modes)):
            mm = 3 if (ti % 5 == 0 and 20 <= i < 34) else m
            lines.append(f"M {mm}")
            clock += g
            lines.append(f"E {clock}")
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
            gap = 0
        elif kind < 0.07:
            gap = rng.randint(0, 5)
        elif kind < 0.12:
            gap = rng.randint(500000, 2000000)
        elif kind < 0.30 and rng.random() < 0.5:
            gap = 10000 + rng.randint(-300, 300)
        else:
            gap = rng.randint(100, 40000)
        if rng.random() < 0.5:
            clock += gap
        else:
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

    twin_exe = os.path.join(BUILD, "uatimer_fixed_ref")
    if not os.path.exists(twin_exe):
        run(cc + ["-std=c11", "-O2", "-Wall", "-Wextra", "-Iinclude",
                  "rtl/uatimer_fixed_ref.c", "src/uatimer.c", "-o", twin_exe, "-lm"], cwd=ROOT)
    vvpfile = os.path.join(BUILD, "tb_uatimer_core_pipe.vvp")
    run([iverilog, "-B", EDA_IVL, "-g2005", "-o", vvpfile, RTL, TB], cwd=ROOT)

    web_traces = sorted(glob.glob(os.path.join(ROOT, "traces", "campaign", "web_r*.trace")))
    stim = os.path.join(BUILD, "rtl_stimulus.txt")
    open(stim, "w").write(build_stimulus(web_traces))
    exp = os.path.join(BUILD, "rtl_expected.txt")
    got = os.path.join(BUILD, "rtl_outputs_pipe.txt")
    if not os.path.exists(exp):
        run([twin_exe, "--twin", stim, exp])
    sim = run([vvp, vvpfile, f"+STIM={stim}", f"+OUT={got}"])
    cyc_e = [int(x) for x in re.findall(r"CYC E (\d+)", sim.stdout)]
    cyc_m = [int(x) for x in re.findall(r"CYC M (\d+)", sim.stdout)]
    a = open(exp).read().strip().splitlines()
    b = open(got).read().strip().splitlines()
    mism = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    same_len = len(a) == len(b)
    bit_exact = same_len and not mism
    print(f"[pipe] twin lines={len(a)} rtl lines={len(b)} mismatches={len(mism)} "
          f"cycles/event min/max={min(cyc_e)}/{max(cyc_e)} mode-set max={max(cyc_m)}")

    # fixed vs double on the same 111 traces (datapath identical to base)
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

    def yosys_stat(script):
        out = run([yosys, "-p", script], cwd=ROOT).stdout
        m = re.search(r"=== %s ===(.*?)(?:\nEnd of script|\Z)" % TOP, out, re.S)
        cells = {}
        for line in m.group(1).splitlines():
            mm = re.match(r"\s+([A-Za-z0-9_$]+)\s+(\d+)\s*$", line)
            if mm:
                cells[mm.group(1)] = int(mm.group(2))
        return cells, out

    ice_cells, _ = yosys_stat(f"read_verilog {RTL}; synth_ice40 -top {TOP}; stat")
    xc7_cells, _ = yosys_stat(f"read_verilog {RTL}; synth_xilinx -family xc7 -top {TOP}; stat")
    lut4 = ice_cells.get("SB_LUT4", 0)
    ff_ice = sum(v for k, v in ice_cells.items() if k.startswith("SB_DFF"))
    carry_ice = ice_cells.get("SB_CARRY", 0)
    xc7_luts = sum(v for k, v in xc7_cells.items() if re.match(r"LUT\d$", k))
    xc7_ff = sum(v for k, v in xc7_cells.items() if k.startswith("FD"))
    xc7_carry = xc7_cells.get("CARRY4", 0)

    out = {
        "design": TOP,
        "rtl": RTL,
        "testbench": TB,
        "tools": {"iverilog": run([iverilog, "-V"]).stdout.splitlines()[0],
                  "yosys": run([yosys, "-V"]).stdout.strip()},
        "rtl_equivalence": {
            "stimulus_commands": len(a), "bit_exact": bit_exact, "mismatches": len(mism),
            "cycles_per_event_min": min(cyc_e), "cycles_per_event_max": max(cyc_e),
            "cycles_mode_set_max": max(cyc_m),
            "note": ("pipelined variant (three registered threshold stages S_FIN0/S_FIN1/S_FIN2); "
                     "the event path is 81 fixed cycles, mode change 24 cycles, no data-dependent loop"),
        },
        "fixed_vs_double": {
            "traces": len(evals), "events": tot_ev, "exact_threshold_matches": tot_exact,
            "exact_threshold_pct": round(100.0 * tot_exact / tot_ev, 4),
            "max_abs_diff_ms": max_abs, "max_abs_energy_diff_pct": max_ediff,
            "note": "datapath arithmetic identical to rtl/uatimer_core.v; only register boundaries moved",
        },
        "synthesis": {
            "ice40": {"cells": ice_cells, "LUT4": lut4, "FF": ff_ice, "CARRY": carry_ice,
                      "note": "yosys synth_ice40; UP5K LUT4 %.1f%%" % (100.0 * lut4 / 5280)},
            "xc7": {"cells": xc7_cells, "LUTs": xc7_luts, "FF": xc7_ff, "CARRY4": xc7_carry,
                    "note": "yosys synth_xilinx -family xc7 (LUT6-based); no vendor place-and-route"},
            "scope": "open-source logic synthesis with yosys 0.52 (cell counts only); no power number",
        },
    }
    json.dump(out, open(os.path.join(RES, "rtl_verification_pipe.json"), "w"), indent=2)

    lines = [
        "% auto-generated by tools/rtl_verify_pipe.py",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.30\\linewidth}>{\\raggedright\\arraybackslash}p{0.18\\linewidth}>{\\raggedright\\arraybackslash}p{0.40\\linewidth}}",
        "\\toprule",
        "Item & Value & Note \\\\",
        "\\midrule",
        f"Pipelined RTL vs C twin & {len(a)} lines & {'bit-exact' if bit_exact else 'MISMATCH'} \\\\",
        f"Cycles per event (pipelined FSM) & {min(cyc_e)}--{max(cyc_e)} & fixed, 3-stage threshold pipeline \\\\",
        f"Fixed-point vs double core & {100.0 * tot_exact / tot_ev:.4f}\\% exact & "
        f"max $|\\Delta T|$ = {max_abs:.0f} ms over {tot_ev:,} events \\\\",
        f"Energy difference (Eq. 13) & max {max_ediff:.4f}\\% & {len(evals)} traces \\\\",
        f"iCE40 (yosys synth\\_ice40) & {lut4} LUT4, {ff_ice} FF, {carry_ice} carry & "
        f"{100.0 * lut4 / 5280:.1f}\\% of UP5K LUTs \\\\",
        f"Xilinx xc7 (yosys synth\\_xilinx) & {xc7_luts} LUT, {xc7_ff} FF, {xc7_carry} CARRY4 & logic synthesis only \\\\",
        "\\bottomrule", "\\end{tabular}", "",
    ]
    open(os.path.join(RES, "table_rtl_pipe.tex"), "w").write("\n".join(lines))
    print(json.dumps({"rtl_equivalence": out["rtl_equivalence"],
                      "fixed_vs_double": out["fixed_vs_double"]}, indent=2))
    print("synthesis ice40:", ice_cells)
    if not bit_exact:
        sys.exit(1)


if __name__ == "__main__":
    main()
