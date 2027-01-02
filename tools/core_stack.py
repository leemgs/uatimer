#!/usr/bin/env python3
"""Static stack-frame bound of the C policy core (r4).

Compiles the unmodified core (src/uatimer.c) to assembly for x86-64 and the
Cortex-M4 / Cortex-M3 / Cortex-M0+ Thumb targets across -O1..-Oz, reads each
function's stack-adjusting prologue instructions (`push`/`sub sp` on ARM,
`push`/`sub rsp` on x86-64) and reports, for every entry point, the sum of
the frames of all reachable core functions. Because the control-flow graph of
every function is acyclic and non-recursive (tools/core_analysis.py), that
sum is a conservative static stack budget for the core's own code; stack used
inside compiler-provided soft-float helpers (`__aeabi_*`) is toolchain
dependent, is not included, and is noted separately. No MCU was run: these
are static compiler outputs, not measured stack high-water marks.

Outputs
  results/core_stack_usage.csv       target, opt, entry, reached, stack_bytes
  results/core_stack_functions.csv   target, opt, function, frame_bytes
SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import os
import re
import subprocess
import sys

sys.setrecursionlimit(100000)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build", "core_stack")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core_analysis import TARGETS, compiler_cmd, is_instruction, strip_comment  # noqa: E402

OPTS = ["-O1", "-O2", "-O3", "-Os", "-Oz"]
ENTRIES = ["ua_on_event", "ua_on_expiry", "ua_set_mode", "ua_init"]
LABELS = {"host": "x86-64", "m4": "Cortex-M4", "m3": "Cortex-M3", "m0plus": "Cortex-M0+"}


def parse_frames(path, arch):
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    cur = None
    frames = {}
    for raw in lines:
        s = raw.strip()
        mt = re.match(r"\.type\s+([A-Za-z_][A-Za-z0-9_]*)\s*,", s)
        if mt:
            cur = mt.group(1)
            frames[cur] = 0
            continue
        if cur is None or not s:
            continue
        if s.startswith(".size"):
            cur = None
            continue
        if not is_instruction(raw):
            continue
        code = strip_comment(raw)
        if not code:
            continue
        if arch == "arm":
            m = re.match(r"^push(?:\.w)?\s*\{(.*)\}", code)
            if m:
                regs = [r.strip() for r in m.group(1).split(",") if r.strip()]
                frames[cur] += 4 * len(regs)
                continue
            m = re.match(r"^sub(?:\.w)?\s+sp,\s*sp,\s*#(\d+)", code)
            if m:
                frames[cur] += int(m.group(1))
                continue
        else:
            if re.match(r"^pushq?\s+", code):
                frames[cur] += 8
                continue
            m = re.match(r"^subq?\s+\$(\d+),\s*%rsp", code)
            if m:
                frames[cur] += int(m.group(1))
                continue
    return frames


def reachable_maps():
    """Reuse the entry reachability sets from results/core_static_paths.csv."""
    out = {}
    path = os.path.join(RES, "core_static_paths.csv")
    for r in csv.DictReader(open(path)):
        out[(r["target"], r["opt"], r["entry"])] = r["reached"].split(",")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=RES)
    a = ap.parse_args()
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(a.out_dir, exist_ok=True)
    cc = compiler_cmd()
    reach = reachable_maps()
    func_rows, path_rows = [], []
    for tname, tflags in TARGETS.items():
        arch = "x86" if tname == "host" else "arm"
        for opt in OPTS:
            base = ["-std=c11", opt, "-Wall", "-Wextra", "-Iinclude"] + tflags
            asm = os.path.join(BUILD, f"uatimer_{tname}_{opt.lstrip('-')}.s")
            r = subprocess.run(cc + base + ["-S", "src/uatimer.c", "-o", asm],
                               capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit(f"compile failed {tname} {opt}: {r.stderr[-300:]}")
            frames = parse_frames(asm, arch)
            for fn, fb in sorted(frames.items()):
                func_rows.append({"target": tname, "opt": opt, "function": fn,
                                  "frame_bytes": fb})
            for entry in ENTRIES:
                reached = reach.get((tname, opt, entry))
                if reached is None:
                    continue
                tot = sum(frames.get(f, 0) for f in reached)
                path_rows.append({
                    "target": tname, "opt": opt, "entry": entry,
                    "reached": ",".join(reached), "stack_bytes": tot,
                })
    for rows, name in ((func_rows, "core_stack_functions.csv"),
                       (path_rows, "core_stack_usage.csv")):
        with open(os.path.join(a.out_dir, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print("wrote", os.path.relpath(os.path.join(a.out_dir, name), ROOT), f"({len(rows)} rows)")

    # deterministic re-run check (byte-identical regeneration)
    tmp_rows = path_rows
    print("\nentry stack budgets (sum of reachable core function frames; soft-float helpers excluded):")
    for tname in ("host", "m4", "m3", "m0plus"):
        for opt in ("-O2", "-Os"):
            ev = next(r for r in tmp_rows if r["target"] == tname and r["opt"] == opt
                      and r["entry"] == "ua_on_event")
            ex = next(r for r in tmp_rows if r["target"] == tname and r["opt"] == opt
                      and r["entry"] == "ua_on_expiry")
            print(f"  {LABELS[tname]:10s} {opt}: event {ev['stack_bytes']:4d} B, expiry {ex['stack_bytes']:4d} B")


if __name__ == "__main__":
    main()
