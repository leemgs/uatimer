#!/usr/bin/env python3
"""Run the real Linux OS wall-clock testbed and write results/linux_os_testbed.csv.

This orchestrator invokes the compiled C real-time runner
(build/uatimer_realtime, src/realtime.c) once per (workload, trace, policy).
Each invocation executes the production C policy core (src/uatimer.c) and the
LR baseline (src/lr_baseline.c) on real Linux kernel timers (timerfd + epoll,
CLOCK_MONOTONIC) and measures:

  * kernel timer wake-ups (timerfd expirations),
  * active-wait vs policy-sleep residence (wall-clock time spent awake vs in
    the runner's suspend state waiting on the event timer),
  * observed kernel wake-up jitter quantiles (event timer and policy timer),
  * process CPU time / context switches / max RSS (getrusage) and RSS/VmHWM,

and then runs build/uatimer_simulate on the same trace and config to compute
the modeled suspends, unprofitable transitions, sleep fraction and mean delay
for direct comparison.  The simulator columns are MODEL outputs, not
measurements; the real-time columns are measured on the host OS but are NOT
device power measurements (no mW/mJ).

Time scaling (--time-scale S: wall seconds per trace second) is recorded in
every row.  Defaults: web 0.01 (100x), arvr 0.05 (20x), sensing 0.01 (100x).

Usage:
  python3 tools/hw_bench/run_linux_os_testbed.py \
      [--runner build/uatimer_realtime] [--sim build/uatimer_simulate] \
      [--out results/linux_os_testbed.csv] \
      [--raw-dir results/linux_os_testbed_raw] \
      [--workloads web,arvr,sensing] [--traces-per-workload 3] \
      [--policies baseline,fixed3,fixed5,fixed_tbe,lr,uatimer] \
      [--scale-web 0.01] [--scale-arvr 0.05] [--scale-sensing 0.01] \
      [--max-events 0] [--quiet]

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import datetime
import os
import platform
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SIM_COND = {
    "baseline": ["--only", "baseline"],
    "fixed3": ["--only", "fixed", "--fixed-ms", "3000"],
    "fixed5": ["--only", "fixed", "--fixed-ms", "5000"],
    "fixed_tbe": ["--only", "fixed_tbe"],
    "lr": ["--only", "lr"],
    "uatimer": ["--only", "uatimer"],
}

COLUMNS = [
    "run_utc", "host_kernel", "host_cpu", "workload", "trace", "policy",
    "time_scale", "events",
    "kernel_timer_wakeups", "event_timer_wakeups", "policy_timer_wakeups",
    "suspends", "unprofitable", "inhibited_events",
    "wake_jitter_mean_us", "wake_jitter_p50_us", "wake_jitter_p95_us",
    "wake_jitter_p99_us", "wake_jitter_max_us",
    "timer_jitter_samples", "timer_jitter_p50_us", "timer_jitter_p99_us",
    "timer_jitter_max_us",
    "awake_wall_ms", "sleep_wall_ms", "wall_total_ms",
    "active_wait_frac", "sleep_state_frac",
    "sleep_virtual_ms", "idle_virtual_ms",
    "cpu_user_ms", "cpu_sys_ms", "cpu_total_ms",
    "rss_kb", "rss_hwm_kb", "maxrss_kb",
    "voluntary_ctxt_switches", "involuntary_ctxt_switches",
    "sim_suspends", "sim_unprofitable", "sim_sleep_frac", "sim_mean_delay_ms",
    "suspends_abs_diff", "sleep_frac_abs_diff",
    "rapl_available", "cpuidle_available", "cpuidle_governor",
    "cpuidle_total_usage_delta", "cpuidle_total_time_us_delta",
]


def host_cpu_model():
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def parse_summary(path):
    kv = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            kv[row["key"]] = row["value"]
    return kv


def parse_sim_row(stdout_text):
    lines = [ln for ln in stdout_text.splitlines() if ln.strip() and not ln.startswith("condition")]
    if not lines:
        raise ValueError("simulator printed no data row")
    header = None
    for ln in stdout_text.splitlines():
        if ln.startswith("condition,"):
            header = next(csv.reader([ln]))
            break
    if header is None:
        raise ValueError("simulator header missing")
    row = next(csv.reader([lines[0]]))
    return dict(zip(header, row))


def fnum(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def inum(v, default=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runner", default=os.path.join(ROOT, "build", "uatimer_realtime"))
    ap.add_argument("--sim", default=os.path.join(ROOT, "build", "uatimer_simulate"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "linux_os_testbed.csv"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "results", "linux_os_testbed_raw"))
    ap.add_argument("--workloads", default="web,arvr,sensing")
    ap.add_argument("--traces-per-workload", type=int, default=3)
    ap.add_argument("--policies", default="baseline,fixed3,fixed5,fixed_tbe,lr,uatimer")
    ap.add_argument("--scale-web", type=float, default=0.01)
    ap.add_argument("--scale-arvr", type=float, default=0.05)
    ap.add_argument("--scale-sensing", type=float, default=0.01)
    ap.add_argument("--max-events", type=int, default=0)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    for label, path in (("runner", args.runner), ("simulator", args.sim)):
        if not os.path.exists(path):
            sys.exit(f"error: {label} not found: {path}\n"
                     "Build first: make all (or with the fallback compiler: "
                     "CC='python3 -m ziglang cc' make all).")

    workloads = [w.strip() for w in args.workloads.split(",") if w.strip()]
    policies = [p.strip() for p in args.policies.split(",") if p.strip()]
    scales = {"web": args.scale_web, "arvr": args.scale_arvr, "sensing": args.scale_sensing}
    for w in workloads:
        if w not in scales:
            sys.exit(f"error: unknown workload '{w}' (expected web, arvr, sensing)")
    for p in policies:
        if p not in SIM_COND:
            sys.exit(f"error: unknown policy '{p}' (expected {', '.join(SIM_COND)})")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    os.makedirs(args.raw_dir, exist_ok=True)

    kernel = platform.release()
    cpu = host_cpu_model()
    run_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    rows = []
    for workload in workloads:
        cfg = os.path.join(ROOT, "config", f"sim_{workload}.cfg")
        if not os.path.exists(cfg):
            sys.exit(f"error: missing config {cfg}")
        trace_paths = sorted(
            os.path.join(ROOT, "traces", "campaign", f)
            for f in os.listdir(os.path.join(ROOT, "traces", "campaign"))
            if f.startswith(workload + "_r") and f.endswith(".trace")
        )[:args.traces_per_workload]
        if not trace_paths:
            sys.exit(f"error: no traces for workload {workload}")
        scale = scales[workload]
        for trace in trace_paths:
            trace_rel = os.path.relpath(trace, ROOT)
            for policy in policies:
                stem = os.path.splitext(os.path.basename(trace))[0]
                raw_events = os.path.join(args.raw_dir, f"{stem}_{policy}_events.csv")
                raw_summary = os.path.join(args.raw_dir, f"{stem}_{policy}_summary.csv")
                cmd = [args.runner, trace, cfg, "--policy", policy,
                       "--time-scale", f"{scale:g}", "--out", raw_events,
                       "--summary", raw_summary, "--quiet"]
                if args.max_events > 0:
                    cmd += ["--max-events", str(args.max_events)]
                proc = subprocess.run(cmd, capture_output=True, text=True)
                if proc.returncode != 0:
                    sys.stderr.write(proc.stderr)
                    sys.exit(f"error: realtime runner failed for {trace_rel} {policy}")
                s = parse_summary(raw_summary)

                sim_cmd = [args.sim, trace, cfg] + SIM_COND[policy]
                sproc = subprocess.run(sim_cmd, capture_output=True, text=True)
                if sproc.returncode != 0:
                    sys.stderr.write(sproc.stderr)
                    sys.exit(f"error: simulator failed for {trace_rel} {policy}")
                sim = parse_sim_row(sproc.stdout)
                sim_sleep_ms = fnum(sim.get("sleep_ms"))
                sim_idle_ms = fnum(sim.get("idle_ms"), 1.0)
                sim_sleep_frac = sim_sleep_ms / sim_idle_ms if sim_idle_ms > 0 else 0.0

                events = inum(s.get("events"))
                suspends = inum(s.get("suspends"))
                sim_suspends = inum(sim.get("suspends"))
                sleep_frac = fnum(s.get("sleep_state_frac"))
                row = {
                    "run_utc": run_utc,
                    "host_kernel": kernel,
                    "host_cpu": cpu,
                    "workload": workload,
                    "trace": trace_rel,
                    "policy": policy,
                    "time_scale": scale,
                    "events": events,
                    "kernel_timer_wakeups": inum(s.get("kernel_timer_wakeups")),
                    "event_timer_wakeups": inum(s.get("event_timer_wakeups")),
                    "policy_timer_wakeups": inum(s.get("policy_timer_wakeups")),
                    "suspends": suspends,
                    "unprofitable": inum(s.get("unprofitable")),
                    "inhibited_events": inum(s.get("inhibited_events")),
                    "wake_jitter_mean_us": round(fnum(s.get("event_jitter_mean_ns")) / 1000.0, 3),
                    "wake_jitter_p50_us": round(fnum(s.get("event_jitter_p50_ns")) / 1000.0, 3),
                    "wake_jitter_p95_us": round(fnum(s.get("event_jitter_p95_ns")) / 1000.0, 3),
                    "wake_jitter_p99_us": round(fnum(s.get("event_jitter_p99_ns")) / 1000.0, 3),
                    "wake_jitter_max_us": round(fnum(s.get("event_jitter_max_ns")) / 1000.0, 3),
                    "timer_jitter_samples": inum(s.get("timer_jitter_samples")),
                    "timer_jitter_p50_us": round(fnum(s.get("timer_jitter_p50_ns")) / 1000.0, 3),
                    "timer_jitter_p99_us": round(fnum(s.get("timer_jitter_p99_ns")) / 1000.0, 3),
                    "timer_jitter_max_us": round(fnum(s.get("timer_jitter_max_ns")) / 1000.0, 3),
                    "awake_wall_ms": round(fnum(s.get("awake_wall_ns")) / 1e6, 3),
                    "sleep_wall_ms": round(fnum(s.get("sleep_wall_ns")) / 1e6, 3),
                    "wall_total_ms": round(fnum(s.get("wall_total_ns")) / 1e6, 3),
                    "active_wait_frac": round(fnum(s.get("active_wait_frac")), 6),
                    "sleep_state_frac": round(sleep_frac, 6),
                    "sleep_virtual_ms": round(fnum(s.get("sleep_virtual_ms")), 3),
                    "idle_virtual_ms": round(fnum(s.get("idle_virtual_ms")), 3),
                    "cpu_user_ms": round(fnum(s.get("cpu_user_ms")), 3),
                    "cpu_sys_ms": round(fnum(s.get("cpu_sys_ms")), 3),
                    "cpu_total_ms": round(fnum(s.get("cpu_total_ms")), 3),
                    "rss_kb": inum(s.get("rss_kb")),
                    "rss_hwm_kb": inum(s.get("rss_hwm_kb")),
                    "maxrss_kb": inum(s.get("maxrss_kb")),
                    "voluntary_ctxt_switches": inum(s.get("voluntary_ctxt_switches")),
                    "involuntary_ctxt_switches": inum(s.get("involuntary_ctxt_switches")),
                    "sim_suspends": sim_suspends,
                    "sim_unprofitable": inum(sim.get("unprofitable")),
                    "sim_sleep_frac": round(sim_sleep_frac, 6),
                    "sim_mean_delay_ms": round(fnum(sim.get("mean_delay_ms")), 4),
                    "suspends_abs_diff": abs(suspends - sim_suspends),
                    "sleep_frac_abs_diff": round(abs(sleep_frac - sim_sleep_frac), 6),
                    "rapl_available": inum(s.get("rapl_available")),
                    "cpuidle_available": inum(s.get("cpuidle_available")),
                    "cpuidle_governor": s.get("cpuidle_governor", "unknown"),
                    "cpuidle_total_usage_delta": inum(s.get("cpuidle_total_usage_delta")),
                    "cpuidle_total_time_us_delta": inum(s.get("cpuidle_total_time_us_delta")),
                }
                rows.append(row)
                if not args.quiet:
                    print(f"[testbed] {workload:7s} {stem} {policy:9s} "
                          f"susp={suspends:4d}/{sim_suspends:4d} "
                          f"sleep={sleep_frac:.4f}/{sim_sleep_frac:.4f} "
                          f"jit_p99={row['wake_jitter_p99_us']:.1f}us "
                          f"cpu={row['cpu_total_ms']:.2f}ms rss={row['rss_kb']}kB",
                          flush=True)

    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {os.path.relpath(args.out, ROOT)} ({len(rows)} rows, "
          f"host kernel {kernel}; time scales {scales})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
