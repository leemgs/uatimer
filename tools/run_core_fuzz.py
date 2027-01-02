#!/usr/bin/env python3
"""Build and run tools/core_fuzz.c with AddressSanitizer + UBSan.

Compiles the unmodified policy core (src/uatimer.c) and the fuzz driver with
python3 -m ziglang cc (clang 22.1.8) under -fsanitize=address,undefined
-fno-sanitize-recover=all, runs the two fuzz phases, and records the result in
results/core_fuzz.json together with a static check that the core calls no
allocator, clock or random source.

Usage: tools/run_core_fuzz.py [n_valid] [n_extreme]
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BUILD = os.path.join(ROOT, "build")
RES = os.path.join(ROOT, "results")
CC = [sys.executable, "-m", "ziglang", "cc"]


def main():
    n_valid = int(sys.argv[1]) if len(sys.argv) > 1 else 5_000_000
    n_ext = int(sys.argv[2]) if len(sys.argv) > 2 else 2_000_000
    os.makedirs(BUILD, exist_ok=True)
    exe = os.path.join(BUILD, "core_fuzz_san")
    cmd = CC + ["-std=c11", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
                "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                "-Iinclude", "src/uatimer.c", "tools/core_fuzz.c", "-o", exe]
    subprocess.run(cmd, cwd=ROOT, check=True)
    out = os.path.join(RES, "core_fuzz.json")
    r = subprocess.run([exe, str(n_valid), str(n_ext), out], cwd=ROOT,
                       capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr[-2000:], file=sys.stderr)
        sys.exit(r.returncode)
    data = json.load(open(out))
    # static check: no allocator / clock / random call in the core
    src = open(os.path.join(ROOT, "src", "uatimer.c")).read()
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    forbidden = re.findall(r"\b(malloc|calloc|realloc|free|rand|srand|time|clock|gettimeofday)\s*\(", src)
    loops = re.findall(r"\b(for|while)\s*\(", src)
    data["compiler"] = "python3 -m ziglang cc (clang 22.1.8)"
    data["sanitizers"] = ["address", "undefined", "-fno-sanitize-recover=all"]
    data["static_forbidden_calls"] = forbidden
    data["static_loops_in_core"] = len(loops)
    data["flags"] = "-std=c11 -O1 -g -Wall -Wextra -Werror"
    ok = (data["valid_violations"] == 0 and data["extreme_violations"] == 0
          and not forbidden and not loops)
    data["all_pass"] = bool(ok)
    json.dump(data, open(out, "w"), indent=2)
    print(json.dumps(data, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
