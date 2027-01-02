#!/usr/bin/env python3
"""Verify results/core_flags.csv, core_static_paths.csv and core_static_functions.csv.

Checks
  1. Re-running tools/core_analysis.py into a temporary directory reproduces the
     three CSVs byte for byte with the local compiler; likewise the static
     stack-frame budget of tools/core_stack.py (r4).
  2. Every function in the core has zero CFG cycles (the event path has no loop),
     every entry-path instruction bound is positive and does not exceed the sum
     of the instruction counts of the reachable functions, and optimized builds
     (-O1..-Oz) stay within a 4 KB code budget on both targets.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TOOL = os.path.join(ROOT, "tools", "core_analysis.py")
STACK_TOOL = os.path.join(ROOT, "tools", "core_stack.py")


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, TOOL, "--out-dir", tmp], check=True,
                       capture_output=True)
        for name in ("core_flags.csv", "core_static_paths.csv",
                     "core_static_functions.csv"):
            a = open(os.path.join(RES, name), "rb").read()
            b = open(os.path.join(tmp, name), "rb").read()
            if a != b:
                problems.append(f"re-run differs from committed {name}")
        stack_out = os.path.join(tmp, "stack")
        os.makedirs(stack_out, exist_ok=True)
        subprocess.run([sys.executable, STACK_TOOL, "--out-dir", stack_out], check=True,
                       capture_output=True)
        for name in ("core_stack_usage.csv", "core_stack_functions.csv"):
            a = open(os.path.join(RES, name), "rb").read()
            b = open(os.path.join(stack_out, name), "rb").read()
            if a != b:
                problems.append(f"re-run differs from committed {name}")

    funcs = read(os.path.join(RES, "core_static_functions.csv"))
    paths = read(os.path.join(RES, "core_static_paths.csv"))
    flags = read(os.path.join(RES, "core_flags.csv"))
    fn = {(r["target"], r["opt"], r["function"]): r for r in funcs}
    for r in funcs:
        if int(r["cycles"]) != 0:
            problems.append(f"cycle in {r['target']} {r['opt']} {r['function']}")
        if int(r["instructions"]) <= 0:
            problems.append(f"no instructions in {r['function']}")
    for r in paths:
        reached = r["reached"].split(",")
        total = sum(int(fn[(r["target"], r["opt"], f)]["instructions"]) for f in reached)
        b = int(r["path_instructions"])
        if b <= 0 or b > total:
            problems.append(f"bad path bound {r['target']} {r['opt']} {r['entry']}: {b} vs {total}")
        if int(r["cycles"]) != 0:
            problems.append(f"path cycle {r['target']} {r['opt']} {r['entry']}")
    for r in flags:
        if r["opt"] not in ("-O0",) and int(r["flash_B"]) > 4096:
            problems.append(f"flash above 4 KB: {r['target']} {r['opt']} {r['flash_B']}")
    stack = read(os.path.join(RES, "core_stack_usage.csv"))
    for r in stack:
        if r["entry"] in ("ua_on_event", "ua_on_expiry") and int(r["stack_bytes"]) > 256:
            problems.append(f"event/expiry stack above 256 B: {r['target']} {r['opt']} {r['entry']} {r['stack_bytes']}")

    if problems:
        for p in problems[:20]:
            print("FAIL:", p)
        print(f"\n{len(problems)} core-analysis problems")
        return 1
    print(f"core analysis verified: {len(flags)} builds, {len(funcs)} function rows, "
          f"{len(paths)} path rows; zero cycles in every build; deterministic re-run matches; "
          f"static stack budget verified ({len(stack)} entries)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
