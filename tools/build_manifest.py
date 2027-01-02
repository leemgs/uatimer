#!/usr/bin/env python3
"""Build results/reproducibility_manifest.json (r5.1).

Records SHA-256 hashes of the manuscript, bibliography, tables, core sources,
verification tools and key result artifacts together with the toolchain
versions observed on the build host. File hashes are deterministic; no
timestamp is embedded so a re-run on unchanged files yields the same manifest.
SPDX-License-Identifier: Apache-2.0
"""
import hashlib
import json
import os
import platform
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "results", "reproducibility_manifest.json")

GROUPS = {
    "manuscript": ["paper/main.tex", "paper/main.pdf", "paper/references.bib",
                   "paper/highlights_micpro.txt", "paper/cover_letter_micpro.md",
                   "paper/SUBMISSION_METADATA_micpro.md"],
    "tables": sorted(os.path.relpath(os.path.join(ROOT, "paper", f), ROOT)
                     for f in os.listdir(os.path.join(ROOT, "paper"))
                     if f.startswith("table_") and f.endswith(".tex")),
    "core_sources": ["include/uatimer.h", "include/rtos_port.h", "src/uatimer.c",
                     "src/simulate.c", "src/memory_regret.c", "src/rtos_port.c",
                     "src/lr_baseline.c", "src/realtime.c",
                     "rtl/uatimer_core.v", "rtl/uatimer_core_pipe.v",
                     "rtl/uatimer_fixed_ref.c", "rtl/tb_uatimer_core.v",
                     "rtl/tb_uatimer_core_pipe.v"],
    "tools": sorted("tools/" + f for f in os.listdir(os.path.join(ROOT, "tools"))
                    if f.endswith((".py", ".c", ".sh")))
             + sorted("tools/arm_fw/" + f for f in os.listdir(os.path.join(ROOT, "tools", "arm_fw"))),
    "data": ["config/sim_public_nrf9151.cfg", "traces/public/nrf9151_coap_block1.trace",
             "data/public_traces/nrf9151_coap_block1_gaps.csv", "data/public_traces/SOURCES.json"],
    "results": ["results/theory_verification.json", "results/core_fuzz.json",
                "results/core_flags.csv", "results/core_static_paths.csv",
                "results/core_static_functions.csv", "results/core_stack_usage.csv",
                "results/core_stack_functions.csv", "results/floor_alignment.json",
                "results/floor_alignment_summary.csv", "results/sim_summary.csv",
                "results/sim_memory_pareto.csv", "results/sim_public_traces.csv",
                "results/public_esp32_scalars.json", "results/public_traces_summary.json",
                "results/public_nrf9151_scalars.json", "results/waveform_replay_nrf9151.csv",
                "results/waveform_replay_nrf9151.json", "results/pnr_flow.json",
                "results/pnr_timing.csv", "results/arm_qemu_verification.json",
                "results/arm_memmap.csv", "results/arm_stack_usage.csv",
                "results/rtl_verification.json", "results/rtl_verification_pipe.json",
                "results/pnr_flow_pipe.json", "results/pnr_timing_pipe.csv",
                "results/gatelevel_verification.json", "results/core_formal_proofs.json",
                "results/fx_error_scan.json", "results/bootstrap_stats.json",
                "results/pdf_submission_check.json",
                "results/reference_live_audit_r4.json"],
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return (r.stdout + r.stderr).strip().splitlines()[0] if (r.stdout + r.stderr).strip() else ""
    except Exception:  # noqa: BLE001
        return ""


def main():
    files = {}
    missing = []
    for group, paths in GROUPS.items():
        files[group] = {}
        for rel in paths:
            p = os.path.join(ROOT, rel)
            if os.path.exists(p):
                files[group][rel] = {"sha256": sha(p), "bytes": os.path.getsize(p)}
            else:
                missing.append(rel)
    try:
        import sympy
        import numpy
        pydeps = {"sympy": sympy.__version__, "numpy": numpy.__version__}
    except Exception:  # noqa: BLE001
        pydeps = {}
    env = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo")
                     if l.startswith("model name")), "unknown") if os.path.exists("/proc/cpuinfo") else "unknown",
        "zig_cc": run([sys.executable, "-m", "ziglang", "cc", "--version"]),
        "pdflatex": run(["pdflatex", "--version"]),
        "python_deps": pydeps,
    }
    out = {"note": "SHA-256 manifest of tracked r5.1 artifacts; no timestamps embedded",
           "environment": env, "files": files, "missing": missing}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    n = sum(len(v) for v in files.values())
    print(f"manifest written: {n} files hashed, {len(missing)} missing -> {os.path.relpath(OUT, ROOT)}")
    if missing:
        print("missing:", missing)


if __name__ == "__main__":
    main()
