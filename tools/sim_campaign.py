#!/usr/bin/env python3
"""Run the MODELED trace-driven campaign behind the paper's tables.

Pipeline
  traces/campaign/<workload>_rNN.trace  (synthetic, tools/gen_trace.py)
        x config/sim_<workload>.cfg      (modeled profiles + modeled platform)
        -> build/uatimer_simulate        (real policy core, src/uatimer.c)
        -> results/sim_runs.csv          one row per (workload, run, condition)
        -> results/sim_summary.csv       means, 95% CI, paired tests
        -> results/sim_ablation.csv      ablation contrasts A1-A0, A2-A1, A3-A2, ...
        -> results/sim_sensitivity.csv   sweep over the modeled E_tr / P_idle
        -> results/sim_param_sweep.csv   sweep over the policy hyperparameters lambda / alpha
        -> results/sim_tail_delay.csv    wake-up delay incidence / percentiles and sleep-duration
                                         distribution per workload and condition (model level)
        -> results/table_results.tex, table_ablation.tex, table_reductions.tex,
           table_oracle.tex

Every number produced here is a MODELED simulation output. No device was
measured: the traces are synthetic and the power levels come from the synthetic
profiles in data/synthetic_profiles/ plus the modeled low-power-state constants
in tools/build_sim_configs.py.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import math
import os
import shutil
import statistics as st
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "results")
TRACES = os.path.join(ROOT, "traces", "campaign")
EXE = os.path.join(ROOT, "build", "uatimer_simulate")

WORKLOADS = ["web", "arvr", "sensing"]
LABEL = {"web": "Web browsing", "arvr": "AR/VR gaming", "sensing": "IoT sensing"}
COND_LABEL = {
    "baseline": "Baseline", "fixed": "Fixed timeout",
    "lr": "LR re-arming", "lr_oneshot": "LR single-shot",
    "lr_floor": "LR + $T_{be}$ floor", "spin": "Spin-down",
    "sliding": "Sliding window (16)",
    "uatimer": "UATimer", "fixed_tbe": r"Fixed $T_{be}$",
    "fixed_oracle": "Tuned fixed", "A0_ewma": "A0 EWMA only",
    "A1_floor": "A1 +floor", "A2_mode": "A2 +mode",
    "duty_off": r"A3 $-$ duty", "no_amort": r"A3 $-$ amort. floor", "A3_full": "A3 full (+inhibit)",
    "oracle": "Clairvoyant", "oracle_dm": "Clairvoyant at same delay",
}
MAIN_CONDS = ["baseline", "fixed", "lr_oneshot", "lr", "lr_floor", "spin", "sliding", "uatimer"]
ORACLE_CONDS = ["oracle", "oracle_dm"]
FIG_CONDS = ["baseline", "fixed", "lr", "uatimer", "fixed_tbe", "fixed_oracle",
             "oracle", "oracle_dm"]
ABL_CONDS = ["A0_ewma", "A1_floor", "A2_mode", "uatimer", "duty_off", "no_amort", "fixed_tbe"]
REF_CONDS = ["baseline", "fixed", "lr", "sliding", "fixed_tbe", "fixed_oracle"]
METRICS = ["energy_mj", "mean_delay_ms"]
# The paired Wilcoxon contrasts over which Holm's procedure corrects: every
# baseline against the no-suspension baseline, and every baseline against
# UATimer. The two ablation-only contrasts (A3 - duty, A3 - amort.) live in
# results/sim_ablation.csv instead, because they are undefined on workloads
# where the duty-cycled label never occurs.
PAIRS = [("fixed", "baseline"), ("lr_oneshot", "baseline"), ("lr", "baseline"),
         ("lr_floor", "baseline"), ("spin", "baseline"), ("uatimer", "baseline"),
         ("uatimer", "fixed"), ("uatimer", "lr_oneshot"), ("uatimer", "lr"),
         ("uatimer", "lr_floor"), ("uatimer", "spin"), ("uatimer", "fixed_tbe"),
         ("sliding", "baseline"), ("uatimer", "sliding")]


def run(exe, trace, cfg, only=None, timeout=None, lam=None, alpha=None):
    cmd = [exe, trace, cfg]
    if only:
        cmd += ["--only", only]
    if timeout is not None:
        cmd += ["--timeout", f"{timeout}"]
    if lam is not None:
        cmd += ["--lambda", f"{lam}"]
    if alpha is not None:
        cmd += ["--alpha", f"{alpha}"]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    rows = list(csv.DictReader(out.strip().splitlines()))
    return rows


def campaign(runs):
    rows = []
    for wl in WORKLOADS:
        cfg = os.path.join(ROOT, "config", f"sim_{wl}.cfg")
        for r in range(1, runs + 1):
            trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
            if not os.path.exists(trace):
                sys.exit(f"missing {trace}; run: python3 tools/gen_trace.py --campaign --runs {runs}")
            for row in run(EXE, trace, cfg):
                row.update(workload=wl, run=r)
                rows.append(row)
    return rows


def mislabelled(runs):
    """Cost of a wrong context label: run the full policy with every event
    relabelled to the duty-cycled mode on the two mobile workloads and to the
    balanced mode on sensing. Reported in the discussion, not as a policy row."""
    plans = (("web", "duty label on browsing", 3), ("arvr", "duty label on AR/VR", 3),
             ("sensing", "balanced label on sensing", 1))
    out = []
    for wl, label, m in plans:
        cfg = os.path.join(ROOT, "config", f"sim_{wl}.cfg")
        e, dl = [], []
        for r in range(1, runs + 1):
            trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
            row = subprocess.run([EXE, trace, cfg, "--only", "uatimer",
                                  "--force-mode", str(m)],
                                 capture_output=True, text=True, check=True).stdout
            row = list(csv.DictReader(row.strip().splitlines()))[0]
            e.append(float(row["energy_mj"]))
            dl.append(float(row["mean_delay_ms"]))
        out.append({"workload": wl, "relabel": label, "energy_mj": f"{st.mean(e):.1f}",
                    "mean_delay_ms": f"{st.mean(dl):.2f}"})
        print(f"  mislabelled {label:26s} energy {st.mean(e):9.1f} mJ  delay {st.mean(dl):6.2f} ms")
    return out


def oracle(runs, grid_log=(1, 30000), points=14):
    """In-sample tuned static timeout per workload (upper bound for a static
    policy, fitted on the same 20 traces; said so in the paper)."""
    out = []
    for wl in WORKLOADS:
        cfg = os.path.join(ROOT, "config", f"sim_{wl}.cfg")
        lo, hi = grid_log
        grid = sorted({round(math.exp(math.log(lo) + (math.log(hi) - math.log(lo)) * i / (points - 1)), 3)
                       for i in range(points)} | {100.0, 226.0, 500.0, 3000.0})
        best, best_e = None, None
        for t in grid:
            e = []
            for r in range(1, runs + 1):
                trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
                row = run(EXE, trace, cfg, only="fixed", timeout=t)[0]
                e.append(float(row["energy_mj"]))
            m = st.mean(e)
            if best_e is None or m < best_e:
                best, best_e = t, m
        for r in range(1, runs + 1):
            trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
            row = run(EXE, trace, cfg, only="fixed", timeout=best)[0]
            row.update(workload=wl, run=r, condition="fixed_oracle",
                       tuned_timeout_ms=f"{best:.1f}")
            out.append(row)
        print(f"  tuned static timeout for {wl:8s}: {best:8.1f} ms  (mean energy {best_e:9.1f} mJ)")
    return out


def mean_ci(vals):
    """Mean and 95% CI half-width with the Student-t distribution (n=20 -> 2.093)."""
    from scipy import stats
    n = len(vals)
    m = st.mean(vals)
    if n < 2:
        return m, 0.0, 0.0
    sd = st.stdev(vals)
    return m, sd, stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)


def wilcoxon(a, b):
    from scipy import stats
    d = [x - y for x, y in zip(a, b)]
    if all(abs(v) < 1e-12 for v in d):
        return 1.0
    try:
        return float(stats.wilcoxon(d).pvalue)
    except ValueError:
        return 1.0


def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    out, m, prev = [0.0] * len(ps), len(ps), 0.0
    for rank, i in enumerate(idx):
        prev = max(prev, min(1.0, (m - rank) * ps[i]))
        out[i] = prev
    return out


def aggregate(rows):
    cell = {}
    for r in rows:
        key = (r["workload"], r["condition"])
        cell.setdefault(key, {"energy_mj": [], "mean_delay_ms": [], "suspends": [],
                              "unprofitable": [], "events": [], "sleep_ms": []})
        for m in ("energy_mj", "mean_delay_ms", "suspends", "unprofitable", "events", "sleep_ms"):
            cell[key][m].append(float(r[m]))
    return cell


def summarize(cell):
    lines, pvals, records = [], [], []
    for wl in WORKLOADS:
        for hi, lo in PAIRS:
            a = cell.get((wl, hi))
            b = cell.get((wl, lo))
            if not a or not b:
                continue
            for m in METRICS:
                pairs = list(zip(a[m], b[m]))
                d = [x - y for x, y in pairs]
                p = wilcoxon([x for x, _ in pairs], [y for _, y in pairs])
                mu, sd, ci = mean_ci(d)
                ref = st.mean(b[m])
                records.append({"workload": wl, "metric": m, "contrast": f"{hi} - {lo}",
                                "n": len(d), "mean_diff": mu, "ci95": ci,
                                "pct_of_reference": 100 * mu / ref if ref else float("nan"),
                                "p_wilcoxon": p})
                pvals.append(p)
    adj = holm(pvals)
    for rec, q in zip(records, adj):
        rec["p_holm"] = q
    return records


def fmt(v, nd=1):
    return f"{v:,.{nd}f}"


def write_tables(cell, abl_records, summary_records, n_runs):
    os.makedirs(RES, exist_ok=True)

    # ---- main results table ----
    lines = [
        "% auto-generated by tools/sim_campaign.py -- MODELED simulation output, not a measurement",
        "\\begin{tabular}{llrrrr}",
        "\\toprule",
        "Workload & Policy & Energy (mJ) & Delay (ms) & Suspend & Unprof. \\\\",
        "\\midrule",
    ]
    for wi, wl in enumerate(WORKLOADS):
        first = True
        for cnd in MAIN_CONDS:
            c = cell[(wl, cnd)]
            e, _, eci = mean_ci(c["energy_mj"])
            d, _, dci = mean_ci(c["mean_delay_ms"])
            s = st.mean(c["suspends"])
            u = st.mean(c["unprofitable"])
            name = LABEL[wl] if first else ""
            means = [mean_ci(cell[(wl, k)]["energy_mj"])[0] for k in MAIN_CONDS]
            best = min(means)
            unique = sum(1 for v in means if abs(v - best) < 1e-6) == 1
            bold = "\\textbf{" if unique and abs(e - best) < 1e-6 else ""
            endbold = "}" if bold else ""
            lines.append(f"{name} & {COND_LABEL[cnd]} & {bold}{fmt(e)}{endbold}$\\pm${fmt(eci)} & "
                         f"{fmt(d)}$\\pm${fmt(dci)} & {fmt(s,0)} & {fmt(u,0)} \\\\")
            first = False
        if wi < len(WORKLOADS) - 1:
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_results.tex"), "w").write("\n".join(lines))

    # ---- reductions vs baseline / fixed / LR / fixed T_be / tuned fixed ----
    lines = [
        "% auto-generated by tools/sim_campaign.py -- MODELED simulation output, not a measurement",
        "\\begin{tabular}{lrrrrrr}",
        "\\toprule",
        "Workload & vs. Baseline & vs. Fixed 3/5 s & vs. LR & vs. Sliding & vs. Fixed $T_{be}$ & vs. Tuned fixed \\\\",
        "\\midrule",
    ]
    for wl in WORKLOADS:
        vals = []
        for ref in REF_CONDS:
            x = st.mean(cell[(wl, "uatimer")]["energy_mj"])
            r = st.mean(cell[(wl, ref)]["energy_mj"])
            pct = 100 * (x - r) / r
            # a percentage over 200 % is unreadable; report the ratio instead
            vals.append(f"{pct:+.1f}\\%" if abs(pct) <= 200 else f"$\\times${x / r:.0f}")
        lines.append(f"{LABEL[wl]} & " + " & ".join(vals) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_reductions.tex"), "w").write("\n".join(lines))

    # ---- energy-delay figure (pgfplots body, input by the manuscript) ----
    fig = [
        "% auto-generated by tools/sim_campaign.py -- MODELED simulation output, not a measurement",
        "% marker: open square=baseline, open triangle=fixed timeout, diamond=LR,",
        "%         filled circle=UATimer, star=fixed T_be, plus=tuned fixed, open circle=clairvoyant,",
        "%         cross=clairvoyant at UATimer's mean delay",
        "\\begin{tikzpicture}",
        "\\begin{axis}[",
        "    width=0.72\\columnwidth, height=4.6cm,",
        "    xlabel={Mean event delay (ms)}, ylabel={Idle-state energy / baseline},",
        "    xmin=-6, xmax=132, ymin=0.0003, ymax=1.5, ymode=log,",
        "    grid=major, grid style={gray!22},",
        "    tick label style={font=\\scriptsize}, label style={font=\\small},",
        "    legend style={font=\\scriptsize, at={(0.5,1.02)}, anchor=south, legend columns=3},",
        "]",
    ]
    colors = {"web": "blue!70!black", "arvr": "red!70!black", "sensing": "green!45!black"}
    # Coincident operating points are drawn nested (large hollow marker with a
    # small filled one inside), so the (0 ms, 1.0) cluster of the baseline, the
    # 3/5-s timeout and the inhibited policy is still visible as three shapes.
    marks = {"baseline": "square", "fixed": "triangle", "lr": "diamond*",
             "uatimer": "*", "fixed_tbe": "star", "fixed_oracle": "+",
             "oracle": "o", "oracle_dm": "x"}
    hollow = {"baseline": (3.8, 0.9), "fixed": (3.4, 0.7)}   # size, line width
    for wl in WORKLOADS:
        fig.append(f"\\addlegendimage{{only marks, draw={colors[wl]}, mark=*, mark size=2.6pt}}")
    for wl in WORKLOADS:
        base = mean_ci(cell[(wl, "baseline")]["energy_mj"])[0]
        pts = []
        for cnd in FIG_CONDS:
            c = cell[(wl, cnd)]
            e = mean_ci(c["energy_mj"])[0] / base
            d = mean_ci(c["mean_delay_ms"])[0]
            pts.append((d, e, cnd))
        pts.sort()
        for d, e, cnd in pts:
            m = marks[cnd]
            if m in ("+", "x"):
                fig.append(f"\\addplot[only marks, mark={m}, mark size=3pt, draw={colors[wl]}] coordinates {{({d:.2f},{e:.5f})}};")
            elif m == "o":   # clairvoyant bound: hollow marker
                fig.append(f"\\addplot[only marks, mark=o, mark size=3.2pt, draw={colors[wl]}, fill=white, line width=0.6pt] "
                           f"coordinates {{({d:.2f},{e:.5f})}};")
            elif cnd in hollow:   # baseline / fixed timeout: large hollow marker
                size, lw = hollow[cnd]
                fig.append(f"\\addplot[only marks, mark={m}, mark size={size}pt, draw={colors[wl]}, "
                           f"fill=white, line width={lw}pt] coordinates {{({d:.2f},{e:.5f})}};")
            else:
                size = 2.2 if m == "*" else 2.8      # UATimer small enough to sit inside
                fig.append(f"\\addplot[only marks, mark={m}, mark size={size}pt, draw={colors[wl]}, fill={colors[wl]}] "
                           f"coordinates {{({d:.2f},{e:.5f})}};")
    fig += ["\\legend{Web,AR/VR,Sensing}", "\\end{axis}", "\\end{tikzpicture}", ""]
    open(os.path.join(RES, "fig_tradeoff.tex"), "w").write("\n".join(fig))

    # ---- ablation table ----
    # Browsing is now listed too: its ablation rows are the honest attribution
    # of the headline result (A0, the EWMA predictor alone, accounts for the
    # whole reduction there). The duty-cycled label occurs only in the sensing
    # workload, so the two duty-removal rows are printed for sensing only;
    # on web and AR/VR they are identical to A3 by construction.
    lines = [
        "% auto-generated by tools/sim_campaign.py -- MODELED simulation output, not a measurement",
        "\\begin{tabular}{llrrrr}",
        "\\toprule",
        "Workload & Condition & Energy (mJ) & Delay (ms) & Suspend & Unprofit. \\\\",
        "\\midrule",
    ]
    for wi, wl in enumerate(WORKLOADS):
        first = True
        for cnd in ABL_CONDS:
            if cnd in ("duty_off", "no_amort") and wl != "sensing":
                continue            # duty mode is selected on sensing only
            c = cell[(wl, cnd)]
            e, _, eci = mean_ci(c["energy_mj"])
            d, _, dci = mean_ci(c["mean_delay_ms"])
            name = LABEL[wl] if first else ""
            lines.append(f"{name} & {COND_LABEL[cnd]} & {fmt(e)}$\\pm${fmt(eci)} & "
                         f"{fmt(d)}$\\pm${fmt(dci)} & {fmt(st.mean(c['suspends']),0)} & "
                         f"{fmt(st.mean(c['unprofitable']),0)} \\\\")
            first = False
        if wi < len(WORKLOADS) - 1:
            lines.append("\\midrule")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_ablation.tex"), "w").write("\n".join(lines))

    # ---- reachability table: how far the online policy is from the two
    #      clairvoyant bounds (unconstrained, and at the same mean wake-up delay)
    lines = [
        "% auto-generated by tools/sim_campaign.py -- MODELED simulation output, not a measurement",
        "\\begin{tabular}{lrrrr}",
        "\\toprule",
        "& \\multicolumn{2}{c}{Clairvoyant bound} & \\multicolumn{2}{c}{UATimer}\\\\",
        "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}",
        "Workload & Energy & Delay & $E/E^{\\star}$ & $E/E^{\\star}_{d}$ \\\\",
        "\\midrule",
    ]
    for wl in WORKLOADS:
        e_u = mean_ci(cell[(wl, "uatimer")]["energy_mj"])[0]
        e_o = mean_ci(cell[(wl, "oracle")]["energy_mj"])[0]
        d_o = mean_ci(cell[(wl, "oracle")]["mean_delay_ms"])[0]
        e_d = mean_ci(cell[(wl, "oracle_dm")]["energy_mj"])[0]
        lines.append(f"{LABEL[wl]} & {fmt(e_o)} & {fmt(d_o)} & "
                     f"{100 * (e_u - e_o) / e_o:+.1f}\\% & {100 * (e_u - e_d) / e_d:+.1f}\\% \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", ""]
    open(os.path.join(RES, "table_oracle.tex"), "w").write("\n".join(lines))


def sensitivity(runs):
    """Sweep the modeled low-power-state constants and report how the ranking of
    policies changes. Values are rewritten into temporary config files."""
    out_rows = []
    base = {}
    for wl in WORKLOADS:
        base[wl] = dict(line.split() for line in
                        open(os.path.join(ROOT, "config", f"sim_{wl}.cfg")).read().splitlines()
                        if line and not line.startswith("#"))
    for label, over in (("E_tr x0.25", {"e_tr_mj": 0.25}), ("E_tr x0.5", {"e_tr_mj": 0.5}),
                        ("E_tr x2", {"e_tr_mj": 2.0}), ("E_tr x4", {"e_tr_mj": 4.0}),
                        ("P_idle x0.5", {"p_idle_mw": 0.5}), ("P_idle x2", {"p_idle_mw": 2.0})):
        for wl in WORKLOADS:
            kv = dict(base[wl])
            for k, f in over.items():
                kv[k] = f"{float(kv[k]) * f:.6f}"
            # keep the config self-consistent: T_be follows Eq. (1)
            p_i, p_s = float(kv["p_idle_mw"]), float(kv["p_sleep_mw"])
            e_tr, tau = float(kv["e_tr_mj"]), float(kv["tau_tr_ms"])
            t_be = max(tau, (e_tr - p_s * tau / 1000.0) / (p_i - p_s) * 1000.0)
            kv["t_be"] = f"{max(1, int(round(t_be - 0.5)))}"
            tmp = os.path.join(RES, f"tmp_{wl}_{label.replace(' ', '_')}.cfg")
            with open(tmp, "w") as f:
                for k, v in kv.items():
                    f.write(f"{k} {v}\n")
            for cnd in ("baseline", "fixed", "lr", "uatimer", "fixed_tbe"):
                e, dl = [], []
                for r in range(1, runs + 1):
                    trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
                    row = run(EXE, trace, tmp, only=cnd)[0]
                    e.append(float(row["energy_mj"]))
                    dl.append(float(row["mean_delay_ms"]))
                out_rows.append({"sweep": label, "workload": wl, "condition": cnd,
                                 "t_be_ms": kv["t_be"], "energy_mj": f"{st.mean(e):.2f}",
                                 "mean_delay_ms": f"{st.mean(dl):.3f}", "pct_vs_baseline": ""})
            os.remove(tmp)
    # recompute pct_vs_baseline within each (sweep, workload)
    base_e = {(r["sweep"], r["workload"]): float(r["energy_mj"]) for r in out_rows if r["condition"] == "baseline"}
    for r in out_rows:
        b = base_e[(r["sweep"], r["workload"])]
        r["pct_vs_baseline"] = f"{100 * (float(r['energy_mj']) - b) / b:+.1f}"
    path = os.path.join(RES, "sim_sensitivity.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    print("wrote", os.path.relpath(path, ROOT))
    return out_rows


def param_sweep(runs, lambdas=(0.3, 0.5, 0.7), alphas=(0.25, 0.5, 0.75)):
    """Sweep the two policy hyperparameters with the real policy core.

    The shipped setting is (lambda, alpha) = (0.5, 0.5) on the mobile class and
    (0.7, 0.5) on the IoT class (Section III-D). Three conditions are swept so that
    the answer is informative where a coefficient can matter at all: the full
    policy (A3), the mean-tracking ladder with inhibit disabled (A2), and A3
    with the duty-cycled label remapped to the energy-conservative mode, whose
    scale rho = 1 - 0.6*alpha is the one place alpha moves the threshold of a
    reported row. Every value is a simulator output on the same 20 traces.
    """
    rows = []
    for lam in lambdas:
        for al in alphas:
            for wl in WORKLOADS:
                cfg = os.path.join(ROOT, "config", f"sim_{wl}.cfg")
                for cnd in ("uatimer", "A2_mode", "duty_off"):
                    e, dl, sp = [], [], []
                    for r in range(1, runs + 1):
                        trace = os.path.join(TRACES, f"{wl}_r{r:02d}.trace")
                        row = run(EXE, trace, cfg, only=cnd, lam=lam, alpha=al)[0]
                        e.append(float(row["energy_mj"]))
                        dl.append(float(row["mean_delay_ms"]))
                        sp.append(float(row["suspends"]))
                    mu, _, ci = mean_ci(e)
                    rows.append({"lambda": f"{lam:.2f}", "alpha": f"{al:.2f}",
                                 "workload": wl, "condition": cnd,
                                 "energy_mj": f"{mu:.2f}", "energy_ci95": f"{ci:.2f}",
                                 "mean_delay_ms": f"{st.mean(dl):.2f}",
                                 "suspends": f"{st.mean(sp):.1f}"})
    path = os.path.join(RES, "sim_param_sweep.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", os.path.relpath(path, ROOT), f"({len(rows)} cells)")
    reg = {}
    for r in rows:
        reg.setdefault((r["workload"], r["condition"]), []).append(float(r["energy_mj"]))
    for (wl, cnd), vals in reg.items():
        print(f"  {wl:8s} {cnd:10s} energy over the 9 settings: {min(vals):9.1f} .. {max(vals):9.1f} mJ")
    return rows


def _nearest_rank(n, at_hi, hi, q):
    """Percentile of a sample that takes only the values 0 and hi."""
    if n <= 0:
        return 0.0
    k = math.ceil(q * n)
    return hi if k > n - at_hi else 0.0


def tail_delay(rows, runs):
    """Delay incidence/percentiles and sleep-duration distribution (MODEL).

    The two-state model makes every event delay either 0 or tau_tr, so the delay
    percentiles are exact per-interval quantities computed from the pooled count
    of delayed events over the runs; the sleep duration is a continuous sample,
    for which the reported percentiles are means of the per-run percentiles.
    Nothing here is a measured latency: see the caveat printed with the file."""
    conds = ["baseline", "fixed", "lr_oneshot", "lr", "lr_floor", "spin", "sliding", "uatimer",
             "fixed_tbe", "fixed_oracle", "oracle", "oracle_dm"]
    out = []
    for wl in WORKLOADS:
        for cnd in conds:
            rs = [r for r in rows if r["workload"] == wl and r["condition"] == cnd]
            if not rs:
                continue
            n = sum(int(r["events"]) for r in rs)
            delayed = sum(int(r["delayed"]) for r in rs)
            tau = max((float(r["max_delay_ms"]) for r in rs), default=0.0)
            mean_d = st.mean(float(r["mean_delay_ms"]) for r in rs)
            var = (delayed * tau * tau / n - mean_d * mean_d) if n else 0.0
            out.append({
                "workload": wl, "condition": cnd, "traces": len(rs), "events": n,
                "delayed_events": delayed,
                "delay_incidence_pct": f"{100.0 * delayed / n:.2f}" if n else "0.00",
                "tau_tr_ms": f"{tau:.2f}",
                "mean_delay_ms": f"{mean_d:.3f}",
                "p50_delay_ms": f"{_nearest_rank(n, delayed, tau, 0.50):.2f}",
                "p95_delay_ms": f"{_nearest_rank(n, delayed, tau, 0.95):.2f}",
                "p99_delay_ms": f"{_nearest_rank(n, delayed, tau, 0.99):.2f}",
                "delay_sd_ms": f"{math.sqrt(var) if var > 0 else 0.0:.2f}",
                "sleep_p50_ms": f"{st.mean(float(r['sleep_p50_ms']) for r in rs):.2f}" if delayed else "0.00",
                "sleep_p95_ms": f"{st.mean(float(r['sleep_p95_ms']) for r in rs):.2f}" if delayed else "0.00",
                "sleep_p99_ms": f"{st.mean(float(r['sleep_p99_ms']) for r in rs):.2f}" if delayed else "0.00",
                "sleep_max_ms": f"{max(float(r['sleep_max_ms']) for r in rs):.2f}",
                "p99_over_p50_delay": "",
            })
            row = out[-1]
            p50, p99 = float(row["p50_delay_ms"]), float(row["p99_delay_ms"])
            row["p99_over_p50_delay"] = ("n/a" if p50 == 0 else f"{p99 / p50:.2f}")
    path = os.path.join(RES, "sim_tail_delay.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("wrote", os.path.relpath(path, ROOT), f"({len(out)} cells)")
    for r in out:
        if r["condition"] in ("uatimer", "lr", "fixed"):
            print(f"  {r['workload']:8s} {r['condition']:6s} incidence {r['delay_incidence_pct']:>6s}%  "
                  f"p95 {r['p95_delay_ms']:>6s} ms  p99 {r['p99_delay_ms']:>6s} ms  "
                  f"sd {r['delay_sd_ms']:>5s}  sleep p50/p99 {r['sleep_p50_ms']:>9s}/{r['sleep_p99_ms']:>9s} ms")
    return out


def check_bounds(cell):
    """The clairvoyant rows are bounds, so no policy row may undercut them.

    oracle <= oracle_dm <= UATimer must hold on every trace: the first picks the
    cheaper action per interval, the second the k largest single-interval savings
    for the same number of suspensions, and UATimer's own saving from an interval
    is at most the full-interval saving. A violation means the accounting code
    changed, so this exits instead of publishing the table."""
    bad = []
    for wl in WORKLOADS:
        u = cell[(wl, "uatimer")]["energy_mj"]
        o = cell[(wl, "oracle")]["energy_mj"]
        d = cell[(wl, "oracle_dm")]["energy_mj"]
        for i, (eu, eo, ed) in enumerate(zip(u, o, d)):
            if eo > eu + 1e-9 or ed > eu + 1e-9 or eo > ed + 1e-9:
                bad.append((wl, i + 1, eu, eo, ed))
    if bad:
        for b in bad[:10]:
            print("BOUND VIOLATION", b, file=sys.stderr)
        sys.exit("clairvoyant bound violated; see above")
    print("bounds ok: oracle <= oracle_dm <= UATimer on every trace")


def sensing_comparison(cell, summary, mis):
    """The IoT-sensing comparison table the revision is judged on: energy and
    delay of every condition plus the Holm-corrected contrast against each
    reference. Written to results/sim_sensing_comparison.csv."""
    rows = []
    for cnd in ("baseline", "fixed", "lr_oneshot", "lr", "lr_floor", "spin", "sliding", "fixed_tbe",
                "duty_off", "no_amort", "uatimer", "fixed_oracle"):
        c = cell[("sensing", cnd)]
        e, _, eci = mean_ci(c["energy_mj"])
        d, _, dci = mean_ci(c["mean_delay_ms"])
        ref = st.mean(cell[("sensing", "baseline")]["energy_mj"])
        rows.append({"condition": cnd, "label": COND_LABEL[cnd],
                     "energy_mj": f"{e:.2f}", "energy_ci95": f"{eci:.2f}",
                     "mean_delay_ms": f"{d:.2f}", "delay_ci95": f"{dci:.2f}",
                     "suspends": f"{st.mean(c['suspends']):.0f}",
                     "unprofitable": f"{st.mean(c['unprofitable']):.0f}",
                     "pct_vs_baseline": f"{100 * (e - ref) / ref:+.2f}"})
    with open(os.path.join(RES, "sim_sensing_comparison.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # misclassification cost, kept in its own file: it is a discussion figure
    # (Table \ref{tab:context}); the UATimer reference row of the same workload
    # is included so the ratio is computed, never typed by hand.
    ref_rows = []
    for r in mis:
        ue = st.mean(cell[(r["workload"], "uatimer")]["energy_mj"])
        ud = st.mean(cell[(r["workload"], "uatimer")]["mean_delay_ms"])
        rr = dict(r)
        rr["uatimer_energy_mj"] = f"{ue:.4f}"
        rr["uatimer_delay_ms"] = f"{ud:.2f}"
        rr["energy_ratio_vs_uatimer"] = f"{float(r['energy_mj']) / ue:.4g}"
        rr["energy_pct_vs_uatimer"] = f"{100 * (float(r['energy_mj']) - ue) / ue:+.1f}"
        ref_rows.append(rr)
    with open(os.path.join(RES, "sim_mislabelled_context.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ref_rows[0].keys()))
        w.writeheader()
        w.writerows(ref_rows)
    print("wrote results/sim_sensing_comparison.csv, results/sim_mislabelled_context.csv")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--skip-sensitivity", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(EXE):
        sys.exit("build first: make all (or cc src/*.c)")

    print(f"campaign: {len(WORKLOADS)} workloads x {a.runs} traces")
    rows = campaign(a.runs)
    print(f"tuning static reference (in-sample):")
    rows += oracle(a.runs)

    path = os.path.join(RES, "sim_runs.csv")
    fields = ["workload", "run", "condition", "events", "suspends", "unprofitable",
              "inhibited", "sleep_ms", "idle_ms", "awake_ms", "energy_mj", "mean_delay_ms",
              "delayed", "p50_delay_ms", "p95_delay_ms", "p99_delay_ms", "max_delay_ms",
              "delay_std_ms", "sleep_p50_ms", "sleep_p95_ms", "sleep_p99_ms", "sleep_max_ms"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in fields})
    print("wrote", os.path.relpath(path, ROOT), f"({len(rows)} rows)")

    cell = aggregate(rows)
    summary = summarize(cell)
    with open(os.path.join(RES, "sim_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["workload", "metric", "contrast", "n", "mean_diff",
                                          "ci95", "pct_of_reference", "p_wilcoxon", "p_holm"])
        w.writeheader()
        for r in summary:
            w.writerow({k: (f"{r[k]:.6g}" if isinstance(r[k], float) else r[k]) for k in w.fieldnames})

    # ablation contrasts
    abl = []
    abl_pairs = [("A1_floor", "A0_ewma"), ("A2_mode", "A1_floor"),
                 ("uatimer", "A2_mode"), ("uatimer", "duty_off"), ("uatimer", "no_amort"),
                 ("duty_off", "A2_mode"), ("fixed_tbe", "A0_ewma")]
    for wl in WORKLOADS:
        for hi, lo in abl_pairs:
            a_, b_ = cell[(wl, hi)]["energy_mj"], cell[(wl, lo)]["energy_mj"]
            d = [x - y for x, y in zip(a_, b_)]
            mu, _, ci = mean_ci(d)
            abl.append({"workload": wl, "contrast": f"{hi} - {lo}",
                        "mean_diff_mj": f"{mu:.2f}", "ci95_mj": f"{ci:.2f}",
                        "pct": f"{100 * mu / st.mean(b_):+.1f}",
                        "p_wilcoxon": f"{wilcoxon(a_, b_):.4g}"})
    with open(os.path.join(RES, "sim_ablation.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(abl[0].keys()))
        w.writeheader()
        w.writerows(abl)

    write_tables(cell, abl, summary, a.runs)
    tail_delay(rows, a.runs)
    check_bounds(cell)
    sensing_comparison(cell, summary, mislabelled(a.runs))
    for name in ("table_results.tex", "table_reductions.tex", "table_ablation.tex",
                 "table_oracle.tex", "fig_tradeoff.tex"):
        shutil.copy(os.path.join(RES, name), os.path.join(ROOT, "paper", name))
    print("wrote results/table_*.tex, fig_tradeoff.tex")
    print("copied them into paper/ (\\input by paper/main.tex)")

    if not a.skip_sensitivity:
        sensitivity(a.runs)
        param_sweep(a.runs)

    # console digest
    print("\nworkload  condition    energy_mj      delay_ms  suspends  unprofit")
    for wl in WORKLOADS:
        for cnd in MAIN_CONDS + ["fixed_tbe", "fixed_oracle", "oracle", "oracle_dm"]:
            c = cell[(wl, cnd)]
            e, _, eci = mean_ci(c["energy_mj"])
            d, _, dci = mean_ci(c["mean_delay_ms"])
            print(f"{wl:9s} {cnd:11s} {e:9.1f}+-{eci:6.1f} {d:7.2f}+-{dci:5.2f} "
                  f"{st.mean(c['suspends']):8.0f} {st.mean(c['unprofitable']):8.0f}")
    print("\nHOLM-corrected contrasts (energy):")
    for r in summary:
        if r["metric"] == "energy_mj":
            print(f"  {r['workload']:9s} {r['contrast']:22s} {r['mean_diff']:10.1f} mJ "
                  f"({r['pct_of_reference']:+7.1f}%)  p_holm={r['p_holm']:.3g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
