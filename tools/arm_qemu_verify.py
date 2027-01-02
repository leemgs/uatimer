#!/usr/bin/env python3
"""Build the UATimer policy core + RTOS port for a real Cortex-M4 target with
arm-none-eabi-gcc, execute the firmware on the QEMU MPS2-AN386 (Cortex-M4)
machine with ARM semihosting, and compare its output bit-for-bit with the
same harness compiled for the host (x86-64).

What is measured (all free, offline, open-source tools):
  * section sizes (.text/.rodata/.data/.bss) of the policy core object
    (src/uatimer.c) and the RTOS port object (src/rtos_port.c) for
    -Os/-O2/-O3/-Oz, and of the complete bare-metal image;
  * static stack frames from arm-none-eabi-gcc -fstack-usage and the sum of
    frames along each policy entry path;
  * runtime stack high-water mark measured on the emulated Cortex-M4 with an
    0xA5 paint pattern below the workload frame (quiet pass of the harness);
  * functional equivalence: every step of a 400-event workload (4 modes,
    duty-cycle amortisation, radio-tail veto, clock-rewind/repeated-timestamp
    gaps, long gaps) emits t_eff, deadline, armed, mode, the double estimate
    as raw IEEE-754 bits, counters and hook-call counts.  The emulated
    Cortex-M4 trace must equal the host trace line by line and by digest.

Honest scope: QEMU emulates the ARMv7E-M instruction set; it is NOT a
physical MCU.  No cycle count, timing or power is taken from QEMU.  The
soft-float double helpers come from libgcc (Cortex-M4 has no double-precision
FPU).

Outputs
  results/arm_qemu_verification.json
  results/arm_memmap.csv
  results/arm_stack_usage.csv
  results/table_arm.tex

SPDX-License-Identifier: Apache-2.0
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
BUILD = os.path.join(ROOT, "build", "arm")
FW = os.path.join(ROOT, "tools", "arm_fw")
EDA = "/workspace/.tools/eda/root"
EDA_BIN = os.path.join(EDA, "usr", "bin")

ENV = dict(os.environ)
ENV["LD_LIBRARY_PATH"] = (ENV.get("LD_LIBRARY_PATH", "") + ":" +
                          os.path.join(EDA, "usr", "lib", "x86_64-linux-gnu")).lstrip(":")
if os.path.isdir(EDA_BIN) and EDA_BIN not in ENV.get("PATH", ""):
    ENV["PATH"] = EDA_BIN + ":" + ENV.get("PATH", "")

OPTS = ["-Os", "-O2", "-O3", "-Oz"]
EXEC_OPTS = ["-Os", "-O2"]

ARM_CFLAGS = ["-mcpu=cortex-m4", "-mthumb", "-std=c11", "-ffreestanding",
              "-ffp-contract=off", "-fno-builtin", "-fstack-usage",
              "-Wall", "-Wextra", "-I", "include", "-DARM_TARGET"]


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
    r = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=ROOT, **kw)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-2000:] + "\n" + r.stderr[-2000:] + "\n")
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}")
    return r


def parse_size_output(txt):
    """Parse `arm-none-eabi-size -A file` sections into a dict of key sections."""
    out = {}
    for line in txt.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("."):
            try:
                out[parts[0]] = int(parts[1])
            except ValueError:
                pass
    return out


def collect_sections(sec):
    """Group ELF sections into .text/.rodata/.data/.bss bytes."""
    g = {"text": 0, "rodata": 0, "data": 0, "bss": 0}
    for name, size in sec.items():
        base = name.split(".")[1] if "." in name[1:] else name[1:]
        if name == ".text" or base.startswith("text"):
            g["text"] += size
        elif base.startswith("rodata"):
            g["rodata"] += size
        elif base.startswith("data") or base.startswith("sdata") or base.startswith("got"):
            g["data"] += size
        elif base.startswith("bss") or base.startswith("sbss") or base.startswith("COMMON"):
            g["bss"] += size
    return g


def parse_su(path):
    rows = []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.rstrip("\n")
        if not line or "\t" not in line:
            continue
        head, rest = line.split("\t", 1)
        parts = rest.split("\t")
        try:
            nbytes = int(parts[0])
        except (ValueError, IndexError):
            continue
        qual = parts[1] if len(parts) > 1 else ""
        func = head.split(":")[-1]
        src = ":".join(head.split(":")[:2])
        rows.append({"function": func, "source": src, "bytes": nbytes, "qualifier": qual})
    return rows


def parse_trace(text):
    lines = [l.rstrip("\r") for l in text.splitlines() if l.strip()]
    return lines


def split_harness_output(lines):
    """Return (trace_block, digest_line, extras)."""
    body, digest = None, None
    for i, l in enumerate(lines):
        if l == "BEGIN-TRACE":
            start = i
        if l == "END-TRACE":
            body = lines[start:i + 1]
        if l.startswith("DIGEST "):
            digest = l
    return body, digest


def main():
    os.makedirs(RES, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    for n in os.listdir(BUILD):
        if n.endswith((".su", ".o", ".elf")):
            os.remove(os.path.join(BUILD, n))
    gcc = tool("arm-none-eabi-gcc")
    size = tool("arm-none-eabi-size")
    qemu = tool("qemu-system-arm")
    host_cc = [sys.executable, "-m", "ziglang", "cc"]

    gcc_ver = run([gcc, "--version"]).stdout.splitlines()[0]
    qemu_ver = run([qemu, "--version"]).stdout.splitlines()[0]
    size_ver = run([size, "--version"]).stdout.splitlines()[1] if len(run([size, "--version"]).stdout.splitlines()) > 1 else ""

    memmap_rows = []
    stack_rows = []
    per_opt = {}

    for opt in OPTS:
        tag = opt.lstrip("-")
        u_obj = os.path.join(BUILD, f"uatimer_{tag}.o")
        r_obj = os.path.join(BUILD, f"rtos_port_{tag}.o")
        # object files (with -fstack-usage) from separate compilation units
        run([gcc] + ARM_CFLAGS + [opt, "-c", "src/uatimer.c", "-o", u_obj])
        run([gcc] + ARM_CFLAGS + [opt, "-c", "src/rtos_port.c", "-o", r_obj])
        for obj, comp in ((u_obj, "src/uatimer.c"), (r_obj, "src/rtos_port.c")):
            secs = parse_size_output(run([size, "-A", obj]).stdout)
            g = collect_sections(secs)
            memmap_rows.append({"unit": os.path.basename(comp), "opt": opt,
                                "text": g["text"], "rodata": g["rodata"],
                                "data": g["data"], "bss": g["bss"],
                                "total_alloc": g["text"] + g["rodata"] + g["data"] + g["bss"]})
        # .su files: gcc names them <object-without-.o>.su
        su_files = [os.path.splitext(o)[0] + ".su" for o in (u_obj, r_obj)]
        su_files = [p for p in su_files if os.path.exists(p)]
        for sf in su_files:
            for row in parse_su(sf):
                row["opt"] = opt
                row["unit"] = "src/uatimer.c" if "uatimer" in os.path.basename(sf) else "src/rtos_port.c"
                stack_rows.append(row)
        per_opt[opt] = {"objects": {"uatimer": u_obj, "rtos_port": r_obj}}

        if opt in EXEC_OPTS:
            # complete bare-metal image
            elf = os.path.join(BUILD, f"uatimer_arm_{tag}.elf")
            for p in os.listdir(BUILD):
                if p.startswith(f"uatimer_arm_{tag}.elf-") and p.endswith(".su"):
                    os.remove(os.path.join(BUILD, p))
            run([gcc] + ARM_CFLAGS + [opt,
                 os.path.join(FW, "harness.c"), "src/uatimer.c", "src/rtos_port.c",
                 os.path.join(FW, "startup.c"), "-T", os.path.join(FW, "linker_mps2_an386.ld"),
                 "-nostdlib", "-o", elf, "-lgcc"])
            secs = parse_size_output(run([size, "-A", elf]).stdout)
            g = collect_sections(secs)
            memmap_rows.append({"unit": "firmware_elf", "opt": opt,
                                "text": g["text"], "rodata": g["rodata"],
                                "data": g["data"], "bss": g["bss"],
                                "total_alloc": g["text"] + g["rodata"] + g["data"] + g["bss"]})
            # firmware .su files (named <elf>-<src>.su)
            for p in sorted(os.listdir(BUILD)):
                if p.startswith(f"uatimer_arm_{tag}.elf-") and p.endswith(".su"):
                    for row in parse_su(os.path.join(BUILD, p)):
                        row["opt"] = opt
                        row["unit"] = p.split(f"uatimer_arm_{tag}.elf-")[1][:-3] + ".c"
                        row["firmware"] = True
                        stack_rows.append(row)
            # execute on the emulated Cortex-M4
            r = subprocess.run([qemu, "-M", "mps2-an386", "-cpu", "cortex-m4", "-nographic",
                                "-semihosting-config", "enable=on,target=native", "-kernel", elf],
                               capture_output=True, text=True, env=ENV, cwd=ROOT, timeout=120)
            if r.returncode != 0:
                sys.stderr.write(r.stderr[-2000:])
                raise SystemExit(f"qemu failed for {elf}")
            out = parse_trace(r.stdout + "\n" + r.stderr)
            body, digest = split_harness_output(out)
            wm = [l for l in out if l.startswith("POLICY_STACK_WATERMARK")]
            swm = [l for l in out if l.startswith("STACK_WATERMARK")]
            open(os.path.join(BUILD, f"qemu_{tag}_output.txt"), "w").write("\n".join(out) + "\n")
            per_opt[opt]["elf"] = elf
            per_opt[opt]["trace"] = body
            per_opt[opt]["digest"] = digest
            per_opt[opt]["policy_stack_watermark"] = (int(re.search(r"bytes=(\d+)", wm[0]).group(1))
                                                      if wm else None)
            per_opt[opt]["firmware_stack_watermark"] = (int(re.search(r"bytes_used=(\d+)", swm[0]).group(1))
                                                        if swm else None)

    # host build (x86-64, same harness source, -O2 and -Os)
    host_traces = {}
    for opt in ("-Os", "-O2"):
        tag = opt.lstrip("-")
        hexe = os.path.join(BUILD, f"uatimer_host_{tag}")
        run(host_cc + ["-std=c11", opt, "-ffp-contract=off", "-Wall", "-Wextra", "-I", "include",
                       "src/uatimer.c", "src/rtos_port.c", os.path.join(FW, "harness.c"),
                       "-o", hexe, "-lm"])
        hr = run([hexe])
        open(os.path.join(BUILD, f"host_{tag}_output.txt"), "w").write(hr.stdout)
        body, digest = split_harness_output(parse_trace(hr.stdout))
        host_traces[opt] = (body, digest)

    # compare line by line
    host_body, host_digest = host_traces["-O2"]
    eq = {}
    for opt in EXEC_OPTS:
        body = per_opt[opt]["trace"]
        mism = [i for i, (a, b) in enumerate(zip(body, host_body)) if a != b]
        same_len = len(body) == len(host_body)
        steps = sum(1 for l in body if l.startswith("STEP "))
        modes = {}
        teff0 = did1 = veto = 0
        for l in body:
            if l.startswith("STEP "):
                kv = dict(p.split("=") for p in l.split()[2:])
                modes[kv["m"]] = modes.get(kv["m"], 0) + 1
                if kv["teff"] == "0":
                    teff0 += 1
                if kv["did"] == "1":
                    did1 += 1
                if kv["did"] == "0" and kv["rb"] == "1":
                    veto += 1
        eq[opt] = {
            "bit_exact_vs_host": same_len and not mism and per_opt[opt]["digest"] == host_digest,
            "lines": len(body), "mismatched_lines": len(mism),
            "digest": per_opt[opt]["digest"], "host_digest": host_digest,
            "steps": steps, "modes": modes,
            "steps_teff_zero_amortized": teff0,
            "steps_suspended": did1,
            "steps_vetoed_by_radio_tail": veto,
            "policy_stack_watermark_bytes": per_opt[opt]["policy_stack_watermark"],
            "firmware_stack_watermark_bytes": per_opt[opt]["firmware_stack_watermark"],
        }
    # host -Os must also equal host -O2 (optimisation-independent policy outputs)
    eq["host_Os_equals_host_O2"] = (host_traces["-Os"][0] == host_body and
                                    host_traces["-Os"][1] == host_digest)

    # static call-chain stack bounds (-Os and -O2), policy source only
    chains = {}
    for opt in ("-Os", "-O2"):
        fr = {r["function"]: r["bytes"] for r in stack_rows
              if r["opt"] == opt and not r.get("firmware") and r["unit"] in ("src/uatimer.c", "src/rtos_port.c")}
        chains[opt] = {
            "ua_on_event_path": fr.get("ua_on_event", 0) + fr.get("ua_rearm", 0) + fr.get("ua_effective_threshold", 0),
            "ua_set_mode_path": fr.get("ua_set_mode", 0) + fr.get("ua_rearm", 0) + fr.get("ua_effective_threshold", 0),
            "ua_on_expiry_path": fr.get("ua_on_expiry", 0),
            "ua_rtos_idle_step_path": fr.get("ua_rtos_idle_step", 0) + fr.get("ua_on_expiry", 0),
            "ua_init_path": fr.get("ua_init", 0) + fr.get("ua_effective_threshold", 0),
            "frames": fr,
        }

    # libgcc soft-float helper stack use (check disassembly of linked helpers)
    helper_stack = {}
    elf_o2 = per_opt["-O2"]["elf"]
    dis = run([tool("arm-none-eabi-objdump"), "-d", elf_o2]).stdout
    for blk in re.split(r"\n(?=[0-9a-f]{8} <[^>]+>:)", dis):
        m = re.match(r"[0-9a-f]{8} <([^>]+)>:", blk)
        if not m or not m.group(1).startswith("__aeabi_"):
            continue
        n = 0
        for p in re.findall(r"\tpush\s*\{([^}]*)\}", blk):
            n += 4 * len([x for x in p.split(",") if x.strip()])
        for s in re.findall(r"\tsub\s+sp,\s*(?:sp,\s*)?#(\d+)", blk):
            n += int(s)
        helper_stack[m.group(1)] = n
    max_helper = max(helper_stack.values()) if helper_stack else 0

    out = {
        "tools": {
            "arm-none-eabi-gcc": gcc_ver,
            "arm-none-eabi-size": size_ver.strip(),
            "qemu-system-arm": qemu_ver,
            "host_cc": "ziglang cc (clang) -std=c11 -ffp-contract=off",
        },
        "target": {"machine": "QEMU MPS2-AN386 (AN386 FPGA image)", "cpu": "cortex-m4 (ARMv7E-M, FPv4-SP)",
                   "float_abi": "soft-float double via libgcc (no double-precision FPU on Cortex-M4)",
                   "linking": "-nostdlib -lgcc, linker_mps2_an386.ld (SSRAM at 0x00000000)"},
        "execution_equivalence": eq,
        "stack": {
            "static_chain_bounds_bytes": chains,
            "libgcc_helper_stack_bytes": helper_stack,
            "max_libgcc_helper_stack_bytes": max_helper,
            "note": ("static bounds are the sum of -fstack-usage frames along each entry path "
                     "(upper bound; libgcc soft-float helpers not included in the sum, "
                     "their own frames are listed separately); runtime watermark is measured "
                     "on the emulated Cortex-M4 by painting 2048 B below the workload frame"),
        },
        "memmap": [r for r in memmap_rows if r["unit"] in ("uatimer.c", "rtos_port.c")
                   or r["opt"] in EXEC_OPTS],
        "scope": ("arm-none-eabi-gcc 14.2.1 cross-compiled objects and bare-metal image; "
                  "functional execution on the QEMU Cortex-M4 machine (instruction-set emulation, "
                  "not a physical MCU); stack high-water measured on emulated SRAM; no QEMU cycle "
                  "count, timing or power is claimed"),
    }
    json.dump(out, open(os.path.join(RES, "arm_qemu_verification.json"), "w"), indent=2)

    with open(os.path.join(RES, "arm_memmap.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["unit", "opt", "text", "rodata", "data", "bss", "total_alloc"])
        w.writeheader()
        for r in out["memmap"]:
            w.writerow(r)
    with open(os.path.join(RES, "arm_stack_usage.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["unit", "opt", "function", "source", "bytes", "qualifier", "firmware"])
        w.writeheader()
        for r in stack_rows:
            w.writerow({"unit": r["unit"], "opt": r["opt"], "function": r["function"],
                        "source": r["source"], "bytes": r["bytes"], "qualifier": r["qualifier"],
                        "firmware": "yes" if r.get("firmware") else ""})

    # LaTeX table body
    def mm(unit, opt):
        for r in memmap_rows:
            if r["unit"] == unit and r["opt"] == opt:
                return r
        return None
    u_os, u_o2 = mm("uatimer.c", "-Os"), mm("uatimer.c", "-O2")
    r_os, r_o2 = mm("rtos_port.c", "-Os"), mm("rtos_port.c", "-O2")
    f_os, f_o2 = mm("firmware_elf", "-Os"), mm("firmware_elf", "-O2")
    c_os, c_o2 = chains["-Os"], chains["-O2"]
    e_os, e_o2 = eq["-Os"], eq["-O2"]
    rows = [
        "% auto-generated by tools/arm_qemu_verify.py -- Cortex-M4 (arm-none-eabi-gcc + QEMU)",
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        "Component (Cortex-M4, Thumb) & .text & .rodata & .data & .bss \\\\",
        "\\midrule",
        f"Core \\texttt{{uatimer.c}}, \\texttt{{-Os}} / \\texttt{{-O2}} & {u_os['text']:,} / {u_o2['text']:,} & {u_os['rodata']} / {u_o2['rodata']} & {u_os['data']} / {u_o2['data']} & {u_os['bss']} / {u_o2['bss']} \\\\",
        f"RTOS port \\texttt{{rtos\\_port.c}}, \\texttt{{-Os}} / \\texttt{{-O2}} & {r_os['text']:,} / {r_o2['text']:,} & {r_os['rodata']} / {r_o2['rodata']} & {r_os['data']} / {r_o2['data']} & {r_os['bss']} / {r_o2['bss']} \\\\",
        f"Bare-metal image (core+port+harness), \\texttt{{-Os}} / \\texttt{{-O2}} & {f_os['text']:,} / {f_o2['text']:,} & {f_os['rodata']} / {f_o2['rodata']} & {f_os['data']} / {f_o2['data']} & {f_os['bss']} / {f_o2['bss']} \\\\",
        "\\midrule",
        f"Static stack: event / RTOS expiry path, \\texttt{{-Os}} & \\multicolumn{{4}}{{l}}{{{c_os['ua_on_event_path']} / {c_os['ua_rtos_idle_step_path']} B (\\texttt{{-O2}}: {c_o2['ua_on_event_path']} / {c_o2['ua_rtos_idle_step_path']} B)}} \\\\",
        f"Runtime stack high-water (emulated M4) & \\multicolumn{{4}}{{l}}{{{e_os['policy_stack_watermark_bytes']} B (\\texttt{{-Os}} and \\texttt{{-O2}})}} \\\\",
        f"QEMU M4 vs.\\ host trace (400 events) & \\multicolumn{{4}}{{l}}{{{e_os['steps']} steps, "
        f"{'bit-identical' if e_os['bit_exact_vs_host'] and e_o2['bit_exact_vs_host'] else 'MISMATCH'}, digest \\texttt{{{e_os['digest'].split()[-1]}}}}} \\\\",
        "\\bottomrule", "\\end{tabular}", "",
    ]
    open(os.path.join(RES, "table_arm.tex"), "w").write("\n".join(rows))

    print(json.dumps({"tools": out["tools"], "execution_equivalence": eq,
                      "stack_bounds": {k: {kk: vv for kk, vv in v.items() if kk != "frames"} for k, v in chains.items()},
                      "max_helper": max_helper, "memmap": out["memmap"]}, indent=2)[:4000])
    ok = all(eq[o]["bit_exact_vs_host"] for o in EXEC_OPTS) and eq["host_Os_equals_host_O2"]
    print("ALL BIT-EXACT:", ok)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
