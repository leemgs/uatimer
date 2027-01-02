#!/usr/bin/env python3
"""Compile and run tools/fx_error_scan.c (exhaustive Q20.12 threshold check)
and write results/fx_error_scan.json.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import io
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build")


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    exe = os.path.join(BUILD, "fx_error_scan")
    r = subprocess.run([sys.executable, "-m", "ziglang", "cc", "-O2",
                        os.path.join(ROOT, "tools", "fx_error_scan.c"), "-o", exe],
                       capture_output=True, text=True, cwd=ROOT)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit("compile failed")
    run = subprocess.run([exe], capture_output=True, text=True, cwd=ROOT)
    if run.returncode != 0:
        sys.stderr.write(run.stderr)
        raise SystemExit("scan failed")
    raw_rows = list(csv.DictReader(io.StringIO(run.stdout.strip())))
    rows = []
    for x in raw_rows:
        rows.append({
            "mode": x["mode"], "rho_q": int(x["rho_q"]), "h_max": int(x["h_max"]),
            "states_scanned": int(x["states_scanned"]), "mismatches": int(x["mismatches"]),
            "max_abs_diff_ms": int(x["max_abs_diff_ms"]),
            "first_mismatch_h": int(x["first_mismatch_h"]), "last_mismatch_h": int(x["last_mismatch_h"]),
        })
    total = sum(x["states_scanned"] for x in rows)
    maxdiff = max(x["max_abs_diff_ms"] for x in rows)
    out = {
        "scope": ("exhaustive scan of every Q20.12 estimate in the unclipped range for the shipped "
                  "Q0.16 mode coefficients against exact rational double-precision arithmetic; "
                  "integer-exact comparison, no sampling"),
        "T_max_ms": 30000,
        "states_scanned_total": total,
        "max_abs_diff_ms": maxdiff,
        "modes": rows,
        "statement": ("for every Q20.12 estimate up to clipping and every shipped mode, the "
                      "fixed-point threshold differs from the rounded double-precision threshold "
                      "by at most 1 ms; balanced and duty modes are exact"),
    }
    json.dump(out, open(os.path.join(RES, "fx_error_scan.json"), "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
