#!/usr/bin/env python3
"""UATimer ablation campaign driver (protocol conditions A0-A4).

Subcommands
  replay   policy-level replay on traces/*.trace (no energy model) -> results/ablation_replay.csv
  plan     randomized, blocked run schedule              -> results/ablation_plan.csv
  run      execute the plan with YOUR measurement command, append to results/ablation_runs.csv
  analyze  paired statistics from ablation_runs.csv       -> results/ablation_summary.csv

The driver never generates energy/latency values. `run` only records what the
measurement command prints. See paper/ABLATION_PROTOCOL.md.

SPDX-License-Identifier: Apache-2.0
"""
import argparse, csv, glob, itertools, os, random, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
CONDS = ["A0_ewma", "A1_floor", "A2_mode", "A3_full", "A4_fixed_tbe"]
WORKLOADS = ["Web Browsing", "Video Playback", "AI Inference", "AR/VR Gaming", "IoT Sensing"]
# Pre-registered paired comparisons (fixed BEFORE data are seen).
PAIRS = [("A1_floor", "A0_ewma"), ("A2_mode", "A1_floor"), ("A3_full", "A2_mode"),
         ("A3_full", "A0_ewma"), ("A3_full", "A4_fixed_tbe")]
METRICS = ["energy_mj", "delay_ms"]
FIELDS = ["platform", "workload", "condition", "run", "order", "energy_mj", "delay_ms",
          "frame_drop_pct", "jitter_ms"]


def cmd_replay(a):
    exe = os.path.join(ROOT, "build", "uatimer_ablate")
    if not os.path.exists(exe):
        sys.exit("build first: make all")
    os.makedirs(RES, exist_ok=True)
    out = os.path.join(RES, "ablation_replay.csv")
    traces = sorted(glob.glob(os.path.join(ROOT, a.traces, "*.trace")))
    if not traces:
        sys.exit("no traces; run: python3 tools/gen_trace.py")
    with open(out, "w") as fo:
        fo.write("trace,condition,events,suspends,profitable,unprofitable,sleep_ms,idle_ms\n")
        for t in traces:
            r = subprocess.run([exe, t, os.path.join(ROOT, a.config)], capture_output=True, text=True, check=True)
            fo.write("".join(r.stdout.splitlines(True)[1:]))
    print("wrote", os.path.relpath(out, ROOT), "(policy counts only; NOT energy)")


def cmd_plan(a):
    rng = random.Random(a.seed)
    rows = []
    for wl in a.workloads:
        for run in range(1, a.runs + 1):
            order = CONDS[:]
            rng.shuffle(order)          # block randomization: every run index sees all 5 conditions
            for pos, c in enumerate(order, 1):
                rows.append({"platform": a.platform, "workload": wl, "condition": c,
                             "run": run, "order": pos})
    os.makedirs(RES, exist_ok=True)
    out = os.path.join(RES, "ablation_plan.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["platform", "workload", "condition", "run", "order"])
        w.writeheader(); w.writerows(rows)
    print(f"wrote {os.path.relpath(out, ROOT)}: {len(rows)} runs, seed={a.seed} "
          f"(record the seed in the paper)")


def cmd_run(a):
    plan = list(csv.DictReader(open(os.path.join(RES, "ablation_plan.csv"))))
    out = os.path.join(RES, "ablation_runs.csv")
    done = set()
    if os.path.exists(out):
        done = {(r["platform"], r["workload"], r["condition"], r["run"]) for r in csv.DictReader(open(out))}
    new = not os.path.exists(out)
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new: w.writeheader()
        for r in plan:
            key = (r["platform"], r["workload"], r["condition"], r["run"])
            if key in done: continue
            cmd = a.cmd.format(platform=r["platform"], workload=r["workload"],
                               condition=r["condition"], run=r["run"])
            print(f"[{r['workload']} | {r['condition']} | run {r['run']}] {cmd}")
            if a.dry_run: continue
            p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            last = (p.stdout.strip().splitlines() or [""])[-1]
            vals = [v.strip() for v in last.split(",")]
            if p.returncode or len(vals) < 2:
                sys.exit(f"measurement command failed or printed no 'energy_mj,delay_ms[,drop,jitter]' line: {last!r}")
            row = dict(r); row.update(zip(["energy_mj", "delay_ms", "frame_drop_pct", "jitter_ms"], vals))
            w.writerow({k: row.get(k, "") for k in FIELDS}); f.flush()


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i]); out = [None] * len(ps); m = len(ps); prev = 0
    for rank, i in enumerate(idx):
        prev = max(prev, min(1.0, (m - rank) * ps[i])); out[i] = prev
    return out


def cmd_analyze(a):
    import numpy as np
    from scipy import stats
    rows = list(csv.DictReader(open(a.csv)))
    cell = {}
    for r in rows:
        for m in METRICS:
            if r[m] != "":
                cell.setdefault((r["workload"], r["condition"], m), {})[int(r["run"])] = float(r[m])
    # provenance guard: measured means are almost never exact at one decimal
    exact = [k for k, d in cell.items() if abs(np.mean(list(d.values())) * 10 - round(np.mean(list(d.values())) * 10)) < 1e-9]
    if cell and len(exact) / len(cell) > 0.5:
        print(f"WARNING: {len(exact)}/{len(cell)} cell means are exact at 1 decimal; "
              "check the data are measurements (paper/DATA_PROVENANCE_REVIEW.md).", file=sys.stderr)
    out = []
    pvals = []
    for wl in sorted({k[0] for k in cell}):
        for m in METRICS:
            for hi, lo in PAIRS:
                x, y = cell.get((wl, hi, m), {}), cell.get((wl, lo, m), {})
                runs = sorted(set(x) & set(y))
                if len(runs) < 5: continue
                d = np.array([x[r] - y[r] for r in runs])
                try: p = stats.wilcoxon(d).pvalue
                except ValueError: p = 1.0
                se = d.std(ddof=1) / np.sqrt(len(d)); h = stats.t.ppf(0.975, len(d) - 1) * se
                out.append([wl, m, f"{hi} - {lo}", len(d), d.mean(), d.mean() - h, d.mean() + h,
                            100 * d.mean() / np.mean([y[r] for r in runs]), p])
                pvals.append(p)
    adj = holm(pvals) if pvals else []
    path = os.path.join(RES, "ablation_summary.csv"); os.makedirs(RES, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workload", "metric", "contrast", "n_pairs", "mean_diff", "ci95_lo", "ci95_hi",
                    "pct_of_reference", "p_wilcoxon", "p_holm"])
        for row, q in zip(out, adj): w.writerow([*row[:-1], f"{row[-1]:.4g}", f"{q:.4g}"])
    print("wrote", os.path.relpath(path, ROOT), f"({len(out)} contrasts; Holm over all of them)")
    print("Report mean_diff with CI; negative energy diff = the added component saves energy.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="c", required=True)
    r = sp.add_parser("replay"); r.add_argument("--traces", default="traces"); r.add_argument("--config", default="config/mobile.cfg"); r.set_defaults(f=cmd_replay)
    p = sp.add_parser("plan"); p.add_argument("--runs", type=int, default=20); p.add_argument("--seed", type=int, required=True)
    p.add_argument("--platform", default="phone"); p.add_argument("--workloads", nargs="+", default=WORKLOADS); p.set_defaults(f=cmd_plan)
    u = sp.add_parser("run"); u.add_argument("--cmd", required=True, help="template with {platform} {workload} {condition} {run}; must print 'energy_mj,delay_ms[,frame_drop_pct,jitter_ms]' as last line")
    u.add_argument("--dry-run", action="store_true"); u.set_defaults(f=cmd_run)
    z = sp.add_parser("analyze"); z.add_argument("csv", nargs="?", default=os.path.join(RES, "ablation_runs.csv")); z.set_defaults(f=cmd_analyze)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
