#!/usr/bin/env python3
"""Post-synthesis (gate-level) functional verification of the UATimer RTL cores.

For each design (base rtl/uatimer_core.v and pipelined rtl/uatimer_core_pipe.v):
  1. yosys 0.52 `synth_ice40 -top <top>; write_verilog -noattr` produces the
     iCE40-mapped gate-level netlist (SB_LUT4 / SB_CARRY / SB_DFF*);
  2. Icarus Verilog 12.0 simulates the netlist together with yosys's iCE40
     cell simulation models (`ice40/cells_sim.v`) and the design's testbench
     over a deterministic 1,1xx-command stimulus (4 browsing traces including
     duty-cycle amortisation/revocation segments + a randomized stress stream
     covering all four modes, repeated timestamps, long gaps and clock wrap);
  3. the gate-level output is compared line by line with the C twin
     (rtl/uatimer_fixed_ref.c), i.e. bit-exactness of the synthesised netlist.

The routine stimulus is sized so the whole check runs in about two minutes;
`--full` runs the complete 10,897-command stimulus of tools/rtl_verify.py
(about 6 minutes per design on Icarus Verilog).

Outputs
  results/gatelevel_verification.json
  results/table_gatelevel.tex

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build", "gate")
EDA = "/workspace/.tools/eda/root"
EDA_BIN = os.path.join(EDA, "usr", "bin")
EDA_IVL = os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu", "ivl")
CELLS_SIM = os.path.join(EDA, "usr", "share", "yosys", "ice40", "cells_sim.v")

ENV = dict(os.environ)
ENV["LD_LIBRARY_PATH"] = (ENV.get("LD_LIBRARY_PATH", "") + ":/lib/x86_64-linux-gnu:"
                          ":/usr/lib/x86_64-linux-gnu:" + os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu")).lstrip(":")
if os.path.isdir(EDA_BIN) and EDA_BIN not in ENV.get("PATH", ""):
    ENV["PATH"] = EDA_BIN + ":" + ENV.get("PATH", "")

DESIGNS = [
    {"name": "base", "rtl": "rtl/uatimer_core.v", "top": "uatimer_core", "tb": "rtl/tb_uatimer_core.v"},
    {"name": "pipe", "rtl": "rtl/uatimer_core_pipe.v", "top": "uatimer_core_pipe", "tb": "rtl/tb_uatimer_core_pipe.v"},
]


def tool(name):
    w = shutil.which(name, path=ENV["PATH"])
    if w:
        return w
    cand = os.path.join(EDA_BIN, name)
    if os.path.exists(cand):
        return cand
    raise SystemExit(f"missing tool {name}")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=ROOT, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-2000:] + "\n" + r.stderr[-3000:] + "\n")
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}")
    return r


def build_gate_stimulus(full=False):
    """Deterministic stimulus: 4 web traces + randomized stress commands."""
    lines = []
    web = sorted(os.listdir(os.path.join(ROOT, "traces", "campaign")))
    chosen = [f for f in web if f.startswith("web_r") and f.endswith(".trace")]
    picks = [chosen[0], chosen[5], chosen[1], chosen[2]] if len(chosen) > 5 else chosen[:4]
    for ti, fn in enumerate(picks):
        tp = os.path.join(ROOT, "traces", "campaign", fn)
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
            mm = 3 if (ti % 2 == 0 and 20 <= i < 34) else m
            lines.append(f"M {mm}")
            clock += g
            lines.append(f"E {clock}")
    rng = random.Random(20270102)
    n = 4000 if full else 450
    lines.append("R")
    clock = 0
    mode = 1
    for i in range(n):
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


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="use the full 10,897-command stimulus")
    args = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    yosys = tool("yosys")
    iverilog = tool("iverilog")
    vvp = tool("vvp")
    cc = [sys.executable, "-m", "ziglang", "cc"]

    twin_exe = os.path.join(ROOT, "build", "uatimer_fixed_ref")
    if not os.path.exists(twin_exe):
        run(cc + ["-std=c11", "-O2", "-Wall", "-Wextra", "-Iinclude",
                  "rtl/uatimer_fixed_ref.c", "src/uatimer.c", "-o", twin_exe, "-lm"], cwd=ROOT)

    stim = os.path.join(BUILD, "gate_stimulus.txt")
    open(stim, "w").write(build_gate_stimulus(full=args.full))
    n_cmd = sum(1 for l in open(stim) if l[:1] in ("E", "M"))
    exp = os.path.join(BUILD, "gate_expected.txt")
    run([twin_exe, "--twin", stim, exp])
    expected = open(exp).read().strip().splitlines()

    results = {}
    for d in DESIGNS:
        t0 = time.time()
        netlist = os.path.join(BUILD, f"{d['name']}_ice40_netlist.v")
        run([yosys, "-q", "-p",
             f"read_verilog {d['rtl']}; synth_ice40 -top {d['top']}; write_verilog -noattr {netlist}"])
        vvpfile = os.path.join(BUILD, f"gate_{d['name']}.vvp")
        run([iverilog, "-B", EDA_IVL, "-g2012", "-o", vvpfile, netlist, CELLS_SIM, d["tb"]])
        got = os.path.join(BUILD, f"gate_{d['name']}_out.txt")
        sim = run([vvp, vvpfile, f"+STIM={stim}", f"+OUT={got}"])
        rows = open(got).read().strip().splitlines()
        mism = sum(1 for x, y in zip(expected, rows) if x != y) + abs(len(expected) - len(rows))
        elapsed = time.time() - t0
        results[d["name"]] = {
            "rtl": d["rtl"], "top": d["top"], "tb": d["tb"],
            "netlist_cells_from_yosys": True,
            "netlist_lines": sum(1 for _ in open(netlist)),
            "netlist_sha256": sha256_file(netlist),
            "commands": n_cmd, "output_lines": len(rows), "mismatches": mism,
            "bit_exact": mism == 0 and len(rows) == len(expected),
            "sim_seconds": round(elapsed, 1),
            "scope": ("post-synthesis iCE40 gate-level functional simulation with yosys cell models; "
                      "no timing annotation, no power, not a board"),
        }
        print(f"[gate {d['name']}] commands={n_cmd} lines={len(rows)} mismatches={mism} "
              f"bit_exact={results[d['name']]['bit_exact']} ({elapsed:.1f}s, netlist {results[d['name']]['netlist_lines']} lines)")
        if not results[d["name"]]["bit_exact"]:
            sys.exit(1)

    out = {
        "tools": {"yosys": run([yosys, "-V"]).stdout.strip(),
                  "iverilog": run([iverilog, "-V"]).stdout.splitlines()[0]},
        "stimulus": {
            "commands": n_cmd,
            "kind": "4 browsing traces with duty-amortisation segments + randomized stress",
            "sha256": sha256_file(stim),
        },
        "designs": results,
        "scope": ("synthesis (yosys synth_ice40) followed by gate-level functional simulation of the "
                  "mapped netlist against the C twin; functional equivalence, no gate delays and no power"),
    }
    json.dump(out, open(os.path.join(RES, "gatelevel_verification.json"), "w"), indent=2)

    base = results["base"]
    pipe = results["pipe"]
    lines = [
        "% auto-generated by tools/gatelevel_verify.py",
        "\\begin{tabular}{>{\\raggedright\\arraybackslash}p{0.34\\linewidth}>{\\raggedright\\arraybackslash}p{0.28\\linewidth}>{\\raggedright\\arraybackslash}p{0.28\\linewidth}}",
        "\\toprule",
        "Post-synthesis gate-level check & Base core & Pipelined core \\\\",
        "\\midrule",
        f"Stimulus commands & \\multicolumn{{2}}{{c}}{{{n_cmd:,} (deterministic)}} \\\\",
        f"Gate-level output lines & {base['output_lines']:,} & {pipe['output_lines']:,} \\\\",
        f"Mismatches vs C twin & {base['mismatches']} & {pipe['mismatches']} \\\\",
        f"Result & {'bit-exact' if base['bit_exact'] else 'FAIL'} & {'bit-exact' if pipe['bit_exact'] else 'FAIL'} \\\\",
        f"Synthesised netlist & {base['netlist_lines']:,} lines & {pipe['netlist_lines']:,} lines \\\\",
        "\\bottomrule", "\\end{tabular}", "",
    ]
    open(os.path.join(RES, "table_gatelevel.tex"), "w").write("\n".join(lines))
    print("gate-level verification complete")


if __name__ == "__main__":
    main()
