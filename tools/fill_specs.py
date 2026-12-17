#!/usr/bin/env python3
"""Inject the platform specs from paper/PLATFORM_SPECS.md into paper/main.tex,
replacing every \\authorcheck{...} placeholder.

Run after filling every TODO in PLATFORM_SPECS.md:
    python tools/fill_specs.py

Optional arguments (useful for a dry run on copies):
    python tools/fill_specs.py --specs paper/PLATFORM_SPECS.md --tex paper/main.tex

It refuses to run while any TODO remains, reports how many placeholders are
left in main.tex afterwards, and -- when none remain -- deletes the
\\authorcheck macro definition so that a later edit that reintroduces a
placeholder fails the build instead of printing a quiet red note.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_specs(path):
    vals = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^([A-Z_]+):\s*(.+?)\s*(?:#.*)?$", line)
        if m:
            vals[m.group(1)] = m.group(2).strip()
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", default=os.path.join(ROOT, "paper", "PLATFORM_SPECS.md"))
    ap.add_argument("--tex", default=os.path.join(ROOT, "paper", "main.tex"))
    args = ap.parse_args()

    v = load_specs(args.specs)
    todo = [k for k, val in v.items() if val == "TODO"]
    if todo:
        sys.exit("Fill these keys in " + args.specs + " first: " + ", ".join(todo))

    # Each entry: the exact \authorcheck{...} inner text -> replacement phrase
    # that reads grammatically after the preceding words in main.tex.
    repl = {
        "confirm the rule table and the mode assigned to each evaluated workload":
            v["RULE_TABLE"],
        "confirm the $\\lambda$, $\\alpha$, $\\hat T_0$, $T_{be}$, $T_{min}^{(m)}$, and $T_{max}$ values used in the experiments":
            v["PARAMS"],
        "name RTOS or bare-metal environment, sleep mode, and wake sources":
            f"(the {v['SLEEP_MODE']} mode of the {v['MCU_ENV']} environment), "
            f"entered from the firmware event loop and left on {v['WAKE_SOURCES']}",
        "state what was run on the RISC-V board: firmware build, functional test, or trace replay":
            f", where we ran {v['RISCV_CHECK']}",
        "state the workload(s) the samples came from and whether one model was fitted per workload":
            v["LR_TRAIN"],
        "describe the Android integration actually used (daemon, event hooks, permissions); the archived repository contains only the Linux adaptation layer":
            v["ANDROID_IMPL"],
        "SoC model, Android and kernel versions":
            f"({v['PHONE_SOC']}, Android {v['PHONE_ANDROID']}, kernel {v['PHONE_KERNEL']})",
        "confirm whether the tablet contributed measurements; if so, add them to Table~\\ref{tab:results}; otherwise delete this sentence":
            v["TABLET"],
        "MCU model, radio":
            f"({v['MCU_MODEL']}, {v['NODE_RADIO']})",
        "meter model and sampling rate":
            f"({v['METER_MODEL']} at {v['METER_RATE']})",
        "window length per workload":
            f"of {v['WINDOW_LENGTH']}",
        "confirm the device used for each workload":
            v["WORKLOAD_DEVICE"],
        "specify the managed low-power state: e.g., display, radio, peripheral runtime PM, or system suspend between inference batches":
            v["MANAGED_STATE"],
        "define the baseline: e.g., stock Android idle/Doze settings and default firmware behavior on the node":
            v["BASELINE_DEF"],
        "add the recorded event traces to the repository before submission":
            v["TRACES"],
        "verify the provenance of the per-run values in \\texttt{data/raw\\_runs.csv}: all 48 cell means are exact at one decimal place (e.g., 1200.0~mJ, 30.0~ms, 2.50\\%), so the file appears to have been derived from Table~\\ref{tab:results} rather than measured; replace it with the logged runs, or state that the table is illustrative":
            v["DATA_PROVENANCE"],
    }

    tex = open(args.tex, encoding="utf-8").read()
    applied = 0
    for inner, phrase in repl.items():
        token = "\\authorcheck{" + inner + "}"
        # A preceding space before the token often needs trimming when the
        # replacement starts with a comma or a parenthesis.
        if (" " + token) in tex and phrase.startswith((",", ".", ")")):
            tex = tex.replace(" " + token, phrase)
            applied += 1
        elif token in tex:
            tex = tex.replace(token, phrase)
            applied += 1
        else:
            print(f"WARNING: placeholder not found: {inner[:48]}...")

    remaining = tex.count("\\authorcheck{")
    if remaining == 0:
        # Remove the macro definition and its explanatory comment so that a
        # reintroduced placeholder is a build error, not a silent red note.
        tex = re.sub(
            r"% Items that only the author can supply.*?\\newcommand\{\\authorcheck\}\[1\]\{\\textcolor\{red\}\{\[#1\]\}\}\n",
            "", tex, flags=re.S)
        tex = tex.replace("\\usepackage{xcolor}\n", "")
    open(args.tex, "w", encoding="utf-8").write(tex)

    print(f"Applied {applied} replacements. Remaining \\authorcheck: {remaining}")
    if remaining:
        print("(Some placeholders were not matched; check the WARNINGs above.)")
    else:
        print("All placeholders resolved; the \\authorcheck macro was removed.")
        print("Recompile: cd paper && pdflatex main.tex")


if __name__ == "__main__":
    main()
