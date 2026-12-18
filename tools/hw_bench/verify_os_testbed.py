#!/usr/bin/env python3
"""Verify results/linux_os_testbed.csv (the Linux OS wall-clock testbed output).

The file is produced by tools/hw_bench/run_linux_os_testbed.py, which drives
build/uatimer_realtime (src/realtime.c: production C policy core + LR baseline
on real timerfd/epoll Linux timers) and build/uatimer_simulate (the modeled
reference) on the same traces and configs.

Checks (exit 1 on any failure):
  1. schema and coverage: the expected columns exist and every required
     (workload, policy) pair has at least one row;
  2. internal consistency of the measured OS counters:
       event_timer_wakeups == events,
       kernel_timer_wakeups == event_timer_wakeups + policy_timer_wakeups,
       0 <= p50 <= p95 <= p99 <= max for wake-up jitter (finite, < 1 s),
       active_wait_frac + sleep_state_frac == 1, both in [0, 1],
       non-negative CPU time, positive RSS;
  3. policy sanity on real timers:
       baseline never suspends and has no policy timer wake-ups,
       AR/VR UATimer never suspends (inhibit mode) and reports inhibited
       events for every event;
  4. agreement with the C simulator on the same trace/config:
       |measured suspends - modeled suspends| <= max(1, 2% of events),
       |measured sleep fraction - modeled sleep fraction| <= 0.02.

This tool measures OS timer behaviour of the control logic, not device power:
no mW/mJ claim is made or checked here.

Usage:
  python3 tools/hw_bench/verify_os_testbed.py [results/linux_os_testbed.csv]

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import math
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

REQUIRED_COLUMNS = [
    "workload", "trace", "policy", "time_scale", "events",
    "kernel_timer_wakeups", "event_timer_wakeups", "policy_timer_wakeups",
    "suspends", "sim_suspends", "sleep_state_frac", "sim_sleep_frac",
    "active_wait_frac", "wake_jitter_p50_us", "wake_jitter_p95_us",
    "wake_jitter_p99_us", "wake_jitter_max_us", "cpu_total_ms",
    "rss_kb", "rss_hwm_kb",
]
REQUIRED_WORKLOADS = {"web", "arvr", "sensing"}
REQUIRED_POLICIES = {"baseline", "fixed3", "fixed5", "fixed_tbe", "lr", "uatimer"}


def f(v):
    return float(v)


def i(v):
    return int(float(v))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv_path", nargs="?",
                    default=os.path.join(ROOT, "results", "linux_os_testbed.csv"))
    ap.add_argument("--min-runs", type=int, default=18,
                    help="minimum number of rows expected (default 18 = 3 workloads x 6 policies)")
    args = ap.parse_args(argv)

    if not os.path.exists(args.csv_path):
        print(f"FAIL: missing file {args.csv_path}", file=sys.stderr)
        return 1

    with open(args.csv_path, newline="") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        rows = list(reader)

    problems = []
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in cols]
    if missing_cols:
        problems.append(f"missing columns: {', '.join(missing_cols)}")
    if len(rows) < args.min_runs:
        problems.append(f"only {len(rows)} rows (expected at least {args.min_runs})")

    seen = defaultdict(int)
    for idx, r in enumerate(rows, start=2):
        where = f"row {idx} ({r.get('workload')}/{r.get('policy')}/"
        where += f"{os.path.basename(r.get('trace', ''))})"
        try:
            events = i(r["events"])
            ev_w = i(r["event_timer_wakeups"])
            pol_w = i(r["policy_timer_wakeups"])
            kern_w = i(r["kernel_timer_wakeups"])
            sus = i(r["suspends"])
            sim_sus = i(r["sim_suspends"])
            sleep_frac = f(r["sleep_state_frac"])
            sim_sleep = f(r["sim_sleep_frac"])
            awake_frac = f(r["active_wait_frac"])
            p50, p95, p99, pmax = (f(r["wake_jitter_p50_us"]), f(r["wake_jitter_p95_us"]),
                                   f(r["wake_jitter_p99_us"]), f(r["wake_jitter_max_us"]))
            cpu = f(r["cpu_total_ms"])
            rss = i(r["rss_kb"])
            hwm = i(r["rss_hwm_kb"])
        except (KeyError, TypeError, ValueError) as exc:
            problems.append(f"{where}: unparsable field ({exc})")
            continue

        seen[(r["workload"], r["policy"])] += 1
        if events <= 0:
            problems.append(f"{where}: events must be > 0")
        if ev_w != events:
            problems.append(f"{where}: event_timer_wakeups={ev_w} != events={events}")
        if kern_w != ev_w + pol_w:
            problems.append(f"{where}: kernel_timer_wakeups={kern_w} != "
                            f"event({ev_w}) + policy({pol_w})")
        for label, v in (("p50", p50), ("p95", p95), ("p99", p99), ("max", pmax)):
            if not math.isfinite(v) or v < 0:
                problems.append(f"{where}: wake jitter {label} not finite/non-negative: {v}")
        if not (p50 <= p95 <= p99 <= pmax):
            problems.append(f"{where}: jitter quantiles not ordered: {p50}/{p95}/{p99}/{pmax}")
        if pmax >= 1e6:
            problems.append(f"{where}: wake jitter max {pmax} us >= 1 s (suspicious)")
        if not (0.0 <= sleep_frac <= 1.0 and 0.0 <= awake_frac <= 1.0):
            problems.append(f"{where}: fractions out of [0,1]: sleep={sleep_frac} awake={awake_frac}")
        if abs(sleep_frac + awake_frac - 1.0) > 1e-3:
            problems.append(f"{where}: active+sleep fractions do not sum to 1 "
                            f"({awake_frac}+{sleep_frac})")
        if cpu < 0 or not math.isfinite(cpu):
            problems.append(f"{where}: cpu_total_ms invalid: {cpu}")
        if rss <= 0 or hwm <= 0:
            problems.append(f"{where}: rss invalid: rss={rss} hwm={hwm}")

        if r["policy"] == "baseline":
            if sus != 0 or pol_w != 0 or sleep_frac > 1e-6:
                problems.append(f"{where}: baseline must not suspend (sus={sus}, "
                                f"policy_timer_wakeups={pol_w}, sleep_frac={sleep_frac})")
        if r["workload"] == "arvr" and r["policy"] == "uatimer":
            if sus != 0 or sleep_frac > 1e-3:
                problems.append(f"{where}: AR/VR UATimer must inhibit suspension "
                                f"(sus={sus}, sleep_frac={sleep_frac})")
            if "inhibited_events" in r and i(r["inhibited_events"]) != events:
                problems.append(f"{where}: AR/VR UATimer inhibited_events="
                                f"{r['inhibited_events']} != events={events}")

        tol_s = max(1, int(round(0.02 * events)))
        if abs(sus - sim_sus) > tol_s:
            problems.append(f"{where}: suspends measured {sus} vs modeled {sim_sus} "
                            f"exceed tolerance {tol_s}")
        if abs(sleep_frac - sim_sleep) > 0.02:
            problems.append(f"{where}: sleep fraction measured {sleep_frac:.4f} vs "
                            f"modeled {sim_sleep:.4f} differ by more than 0.02")

    for w in sorted(REQUIRED_WORKLOADS):
        for p in sorted(REQUIRED_POLICIES):
            if seen[(w, p)] == 0:
                problems.append(f"missing rows for workload={w} policy={p}")

    # ---- summary table ----
    print(f"file: {args.csv_path}")
    print(f"rows: {len(rows)}   host kernel(s): "
          f"{', '.join(sorted({r.get('host_kernel', '?') for r in rows}))}")
    print()
    hdr = (f"{'workload':8s} {'policy':9s} {'n':>2s} {'susp(meas/sim)':>15s} "
           f"{'sleep frac (meas/sim)':>22s} {'wake p50 us':>11s} {'p99 us':>8s} "
           f"{'max us':>9s} {'cpu ms':>7s} {'rss kB':>7s} {'kern wakes':>10s}")
    print(hdr)
    print("-" * len(hdr))
    groups = defaultdict(list)
    for r in rows:
        groups[(r["workload"], r["policy"])].append(r)
    for w in sorted(groups, key=lambda k: (["web", "arvr", "sensing"].index(k[0])
                                           if k[0] in ("web", "arvr", "sensing") else 9, k[1])):
        g = groups[w]
        n = len(g)
        ms = sum(i(r["suspends"]) for r in g) / n
        ss = sum(i(r["sim_suspends"]) for r in g) / n
        mf = sum(f(r["sleep_state_frac"]) for r in g) / n
        sf = sum(f(r["sim_sleep_frac"]) for r in g) / n
        j50 = sum(f(r["wake_jitter_p50_us"]) for r in g) / n
        j99 = sum(f(r["wake_jitter_p99_us"]) for r in g) / n
        jmax = max(f(r["wake_jitter_max_us"]) for r in g)
        cpu = sum(f(r["cpu_total_ms"]) for r in g) / n
        rss = sum(i(r["rss_kb"]) for r in g) / n
        kw = sum(i(r["kernel_timer_wakeups"]) for r in g) / n
        print(f"{w[0]:8s} {w[1]:9s} {n:2d} {ms:7.1f}/{ss:7.1f} "
              f"{mf:10.4f}/{sf:10.4f} {j50:11.1f} {j99:8.1f} {jmax:9.1f} "
              f"{cpu:7.2f} {rss:7.0f} {kw:10.1f}")

    # ---- paper-ready pooled numbers (measured OS testbed only) ----
    if rows:
        all_j50 = [f(r["wake_jitter_p50_us"]) for r in rows]
        all_j99 = [f(r["wake_jitter_p99_us"]) for r in rows]
        all_jmax = [f(r["wake_jitter_max_us"]) for r in rows]
        cpus = [f(r["cpu_total_ms"]) for r in rows]
        rsss = [i(r["rss_kb"]) for r in rows]
        hmws = [i(r["rss_hwm_kb"]) for r in rows]
        max_sdiff = max(abs(i(r["suspends"]) - i(r["sim_suspends"])) for r in rows)
        max_fdiff = max(abs(f(r["sleep_state_frac"]) - f(r["sim_sleep_frac"])) for r in rows)
        exact = sum(1 for r in rows if i(r["suspends"]) == i(r["sim_suspends"]))
        print()
        print("pooled OS testbed numbers (measured wall-clock, NOT device power):")
        print(f"  wake-up jitter p50 {min(all_j50):.1f}-{max(all_j50):.1f} us, "
              f"pooled mean p50 {sum(all_j50)/len(all_j50):.1f} us; "
              f"mean p99 {sum(all_j99)/len(all_j99):.1f} us; "
              f"max {max(all_jmax):.1f} us")
        print(f"  process CPU time {min(cpus):.2f}-{max(cpus):.2f} ms per replay "
              f"(mean {sum(cpus)/len(cpus):.2f} ms)")
        print(f"  RSS {min(rsss)}-{max(rsss)} kB (VmHWM {min(hmws)}-{max(hmws)} kB)")
        print(f"  suspends exact match with simulator on {exact}/{len(rows)} rows "
              f"(max |delta| = {max_sdiff}); max |sleep-fraction delta| = {max_fdiff:.4f}")
        print(f"  RAPL available rows: {sum(1 for r in rows if i(r['rapl_available'])==1)}/"
              f"{len(rows)}; cpuidle available rows: "
              f"{sum(1 for r in rows if i(r['cpuidle_available'])==1)}/{len(rows)}")

    if problems:
        print(f"\nFAIL: {len(problems)} problem(s):", file=sys.stderr)
        for p in problems[:50]:
            print(f"  - {p}", file=sys.stderr)
        if len(problems) > 50:
            print(f"  ... and {len(problems) - 50} more", file=sys.stderr)
        return 1
    print("\nOK: linux OS testbed results verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
