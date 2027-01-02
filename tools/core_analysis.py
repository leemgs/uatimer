#!/usr/bin/env python3
"""Static footprint and control-flow verification of the C policy core.

For every optimization level in {-O0, -O1, -O2, -O3, -Os, -Oz} this tool
compiles the unmodified core (src/uatimer.c) for

  * the host x86-64 target, and
  * Cortex-M4, Cortex-M3 and Cortex-M0+ Thumb targets
    (thumb-freestanding-eabi with -mcpu=cortex_m4 / cortex_m3 / cortex_m0plus),

reads the ELF section sizes with tools/elf_size.py, emits the compiler assembly
(-S) and analyses each function's control-flow graph: instruction count,
branches, cycles (loops), and the longest acyclic path through the function,
counting a call to another core function as the callee's own bound. A path
bound for an entry point is therefore the maximum number of the core's own
instructions that one call can execute (a static instruction-count bound, not
a cycle measurement on an MCU; calls through platform function pointers and
calls to compiler soft-float helpers are counted as one instruction each and
reported separately).

Outputs
  results/core_flags.csv            target, opt, section sizes (bytes)
  results/core_static_paths.csv     per (target, opt, entry): path instruction bound
  results/core_static_functions.csv per (target, opt, function): instructions,
                                    branches, cycles, longest path, unresolved calls
  results/core_flags_env.txt        compiler, host, CPU, version, exact commands

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import os
import re
import shlex
import subprocess
import sys

sys.setrecursionlimit(100000)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build", "core_analysis")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elf_size import measure as elf_measure  # noqa: E402

TARGETS = {
    "host": [],
    "m4": ["--target=thumb-freestanding-eabi", "-mcpu=cortex_m4", "-ffreestanding"],
    "m3": ["--target=thumb-freestanding-eabi", "-mcpu=cortex_m3", "-ffreestanding"],
    "m0plus": ["--target=thumb-freestanding-eabi", "-mcpu=cortex_m0plus", "-ffreestanding"],
}
OPTS = ["-O0", "-O1", "-O2", "-O3", "-Os", "-Oz"]
ENTRIES = ["ua_on_event", "ua_on_expiry", "ua_set_mode", "ua_init"]

COND = r"(eq|ne|cs|cc|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le|al)?"
ARM_B = re.compile(r"^b" + COND + r"(\.w|\.n)?$")
ARM_BL = re.compile(r"^(bl|blx)" + COND + r"(\.w|\.n)?$")
ARM_BX = re.compile(r"^bx" + COND + r"(\.w|\.n)?$")


def compiler_cmd():
    cc_env = os.environ.get("CC")
    if cc_env:
        return shlex.split(cc_env)
    return [sys.executable, "-m", "ziglang", "cc"]


def run_cmd(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def is_instruction(line):
    s = line.strip()
    if not s or s.startswith(".") or s.startswith("#") or s.startswith("@") or s.startswith("//"):
        return False
    if s.endswith(":"):
        return False
    return line[:1] in ("\t", " ")


def strip_comment(line):
    for ch in ("#", "@", "//"):
        idx = line.find(ch)
        if idx >= 0:
            line = line[:idx]
    return line.strip()


def classify(mnemonic, arch, operands):
    """Return (kind, conditional, target) with kind in branch|call|ret|other."""
    m = mnemonic.lower()
    if arch == "x86":
        if m == "jmp" or m == "jmpq":
            return "branch", False, operands[-1] if operands else None
        if m.startswith("j"):
            return "branch", True, operands[-1] if operands else None
        if m.startswith("call"):
            return "call", False, operands[-1] if operands else None
        if m.startswith("ret"):
            return "ret", False, None
        return "other", False, None
    # ARM / Thumb
    if ARM_BL.match(m):
        return "call", False, operands[-1] if operands else None
    if ARM_BX.match(m):
        if operands and operands[-1].strip() == "lr":
            return "ret", False, None
        return "branch", False, operands[-1] if operands else None
    if m.split(".")[0] in ("cbz", "cbnz"):
        return "branch", True, operands[-1] if operands else None
    if ARM_B.match(m):
        base = m.split(".")[0]
        return "branch", base != "b", operands[-1] if operands else None
    # pop / ldm that loads pc is a function return
    if (m.startswith("pop") or m.startswith("ldm")) and any("pc" in o for o in operands):
        return "ret", False, None
    return "other", False, None


def parse_assembly(path, arch):
    """Return {func: {'insns': [mnemonic...], 'labels': {label: idx},
    'edges': [(idx, kind, conditional, target)]}}."""
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    funcs, order = {}, []
    cur = None
    for raw in lines:
        s = raw.strip()
        mt = re.match(r"\.type\s+([A-Za-z_][A-Za-z0-9_]*)\s*,", s)
        if mt:
            name = mt.group(1)
            funcs[name] = {"insns": [], "labels": {}, "edges": []}
            order.append(name)
            cur = name
            continue
        if cur is None or not s:
            continue
        if s.startswith(".size") and s.split()[1].rstrip(",") == cur:
            cur = None
            continue
        if s.endswith(":"):
            nm = s[:-1].strip()
            if nm != cur:
                funcs[cur]["labels"][nm] = len(funcs[cur]["insns"])
            continue
        if not is_instruction(raw):
            continue
        code = strip_comment(raw)
        if not code:
            continue
        parts = code.split()
        mnem = parts[0]
        ops = parts[1:]
        idx = len(funcs[cur]["insns"])
        funcs[cur]["insns"].append(mnem)
        kind, cond, target = classify(mnem, arch, ops)
        if kind in ("branch", "call", "ret"):
            # a target counts only when it looks like a label or symbol
            if target is not None:
                t = target.strip().rstrip(",")
                if not (re.match(r"^\.L[A-Za-z0-9_]+$", t) or
                        re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", t)):
                    target = None
                else:
                    target = t
            funcs[cur]["edges"].append((idx, kind, cond, target))
    return funcs


def analyse(funcs):
    sym_names = set(funcs)

    def successors(name, i):
        f = funcs[name]
        n = len(f["insns"])
        for (idx, kind, cond, target) in f["edges"]:
            if idx != i:
                continue
            if kind == "ret":
                return []
            if kind == "call":
                return [i + 1] if i + 1 < n else []
            # branch
            if target is None:
                return []                       # indirect branch leaves the function
            if target in f["labels"]:
                t = f["labels"][target]
                return [t, i + 1] if cond and i + 1 < n else [t]
            if target in sym_names and target != name:
                return []                       # tail call to another core function
            return [i + 1] if i + 1 < n else []
        return [i + 1] if i + 1 < n else []

    def call_cost(name, i):
        """Extra cost beyond the call instruction itself (callee bound)."""
        f = funcs[name]
        for (idx, kind, cond, target) in f["edges"]:
            if idx == i and kind in ("call", "branch") and target in sym_names and target != name:
                return bound(target)
        return 0

    # cycle detection + longest path via iterative DFS with memo
    cache = {}

    def bound(name):
        if name in cache:
            return cache[name]
        cache[name] = len(funcs[name]["insns"])   # guard against recursion
        f = funcs[name]
        n = len(f["insns"])
        edge_at = {idx: (kind, cond, target) for (idx, kind, cond, target) in f["edges"]}
        # build adjacency once
        adj = [successors(name, i) for i in range(n)]
        color = [0] * n
        state = {"cyclic": False}

        def dfs_cycle(u):
            color[u] = 1
            for v in adj[u]:
                if color[v] == 1:
                    state["cyclic"] = True
                elif color[v] == 0:
                    dfs_cycle(v)
            color[u] = 2

        for i in range(n):
            if color[i] == 0:
                dfs_cycle(i)
        memo = [None] * n

        def dp(i):
            if i >= n:
                return 0
            if memo[i] is not None:
                return memo[i]
            cost = 1
            e = edge_at.get(i)
            if e is not None:
                kind, cond, target = e
                if kind in ("call", "branch") and target in sym_names and target != name:
                    cost += bound(target)          # internal call or tail call
            best = 0
            for v in adj[i]:
                best = max(best, dp(v))
            memo[i] = cost + best
            return memo[i]

        if state["cyclic"]:
            res = {"bound": None, "cycles": 1}
        else:
            res = {"bound": max((dp(i) for i in range(n)), default=0), "cycles": 0}
        cache[name] = res["bound"] if res["bound"] is not None else n
        return cache[name]

    stats = {}
    for name, f in funcs.items():
        n = len(f["insns"])
        edge_at = {idx: (kind, cond, target) for (idx, kind, cond, target) in f["edges"]}
        # independent cycle check per function
        adj = [successors(name, i) for i in range(n)]
        color = [0] * n
        cyclic = [False]

        def dfs(u):
            color[u] = 1
            for v in adj[u]:
                if color[v] == 1:
                    cyclic[0] = True
                elif color[v] == 0:
                    dfs(v)
            color[u] = 2

        for i in range(n):
            if color[i] == 0:
                dfs(i)
        unresolved, indirect, internal_edges = 0, 0, set()
        for (idx, kind, cond, target) in f["edges"]:
            if kind == "ret":
                continue
            if target is None:
                if kind == "call":
                    indirect += 1
                else:
                    unresolved += 1
                continue
            if target in f["labels"]:
                continue
            if target in sym_names and target != name:
                internal_edges.add(target)
            else:
                unresolved += 1
        stats[name] = {
            "instructions": n,
            "branches": len(f["edges"]),
            "cycles": 1 if cyclic[0] else 0,
            "longest_path": bound(name) if not cyclic[0] else None,
            "internal_calls": sorted(internal_edges),
            "unresolved_refs": unresolved,
            "indirect_calls": indirect,
        }
    paths = {}
    for entry in ENTRIES:
        if entry not in stats:
            continue
        seen, stack = set(), [entry]
        while stack:
            x = stack.pop()
            if x in seen or x not in stats:
                continue
            seen.add(x)
            stack.extend(stats[x]["internal_calls"])
        paths[entry] = {
            "functions": len(seen),
            "path_instructions": stats[entry]["longest_path"],
            "cycles": sum(stats[x]["cycles"] for x in seen),
            "unresolved_refs": sum(stats[x]["unresolved_refs"] for x in seen),
            "indirect_calls": sum(stats[x]["indirect_calls"] for x in seen),
            "reached": ",".join(sorted(seen)),
        }
    return stats, paths


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", default=RES)
    a = ap.parse_args()
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(a.out_dir, exist_ok=True)
    cc = compiler_cmd()
    ver = run_cmd(cc + ["--version"])
    version_lines = (ver.stdout + ver.stderr).strip().splitlines()[:2]

    env_lines = [
        "# Core static analysis: compiler, host and commands",
        f"compiler: {' '.join(cc)}",
        *[f"compiler_version: {v}" for v in version_lines],
        f"host: {os.uname().sysname} {os.uname().release} {os.uname().machine}",
    ]
    try:
        cpu = next(l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name"))
        env_lines.append(f"cpu: {cpu}")
    except Exception:
        env_lines.append("cpu: unknown")

    flag_rows, path_rows, func_rows = [], [], []
    for tname, tflags in TARGETS.items():
        for opt in OPTS:
            base = ["-std=c11", opt, "-Wall", "-Wextra", "-Iinclude"] + tflags
            obj = os.path.join(BUILD, f"uatimer_{tname}_{opt.lstrip('-')}.o")
            asm = os.path.join(BUILD, f"uatimer_{tname}_{opt.lstrip('-')}.s")
            cmd_obj = cc + base + ["-c", "src/uatimer.c", "-o", obj]
            cmd_asm = cc + base + ["-S", "src/uatimer.c", "-o", asm]
            env_lines.append("  " + " ".join(shlex.quote(x) for x in cmd_obj))
            r1 = run_cmd(cmd_obj)
            r2 = run_cmd(cmd_asm)
            if r1.returncode != 0 or r2.returncode != 0:
                print(f"compile failed for {tname} {opt}: {r1.stderr[-300:]} {r2.stderr[-300:]}",
                      file=sys.stderr)
                return 1
            sz, _ = elf_measure(obj)
            flag_rows.append({
                "target": tname, "opt": opt,
                "text_B": sz["text"], "rodata_B": sz["rodata"],
                "data_B": sz["data"], "bss_B": sz["bss"],
                "flash_B": sz["flash"], "ram_B": sz["ram"],
            })
            arch = "x86" if tname == "host" else "arm"
            funcs = parse_assembly(asm, arch)
            stats, paths = analyse(funcs)
            for fn, st in sorted(stats.items()):
                func_rows.append({
                    "target": tname, "opt": opt, "function": fn,
                    "instructions": st["instructions"], "branches": st["branches"],
                    "cycles": st["cycles"],
                    "longest_path_instructions": st["longest_path"],
                    "internal_calls": ",".join(st["internal_calls"]) or "-",
                    "unresolved_refs": st["unresolved_refs"],
                    "indirect_calls": st["indirect_calls"],
                })
            for entry, p in paths.items():
                path_rows.append({
                    "target": tname, "opt": opt, "entry": entry,
                    "functions": p["functions"],
                    "path_instructions": p["path_instructions"],
                    "cycles": p["cycles"],
                    "unresolved_refs": p["unresolved_refs"],
                    "indirect_calls": p["indirect_calls"],
                    "reached": p["reached"],
                })

    for rows, name in ((flag_rows, "core_flags.csv"),
                       (path_rows, "core_static_paths.csv"),
                       (func_rows, "core_static_functions.csv")):
        path = os.path.join(a.out_dir, name)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print("wrote", os.path.relpath(path, ROOT), f"({len(rows)} rows)")
    with open(os.path.join(a.out_dir, "core_flags_env.txt"), "w") as f:
        f.write("\n".join(env_lines) + "\n")
    print("wrote", os.path.relpath(os.path.join(a.out_dir, "core_flags_env.txt"), ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
