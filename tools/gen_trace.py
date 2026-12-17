#!/usr/bin/env python3
"""Generate synthetic inter-event traces for the UATimer simulator.

Two modes:

  python3 tools/gen_trace.py                 # the four illustrative demo traces
  python3 tools/gen_trace.py --campaign --runs 20 --seed 2026
                                             # traces/campaign/<workload>_rNN.trace
                                             # used by tools/sim_campaign.py

Trace format (one event per line): "<idle_ms> [mode]", where idle_ms is the
time since the previous event and mode is 0=energy, 1=balanced, 2=latency,
3=duty-cycled (immediate sleep at the floor). The mode column is the context
label the policy's rule table would supply for that event.
Lines starting with '#' are comments.

Provenance: the traces are SYNTHETIC. They are generated from the workload
shapes listed below, not recorded from a device. Each campaign run uses its own
seed (base seed + run index), and the seed is written to
traces/campaign/index.csv so any run can be regenerated exactly.

SPDX-License-Identifier: Apache-2.0
"""
import argparse
import csv
import os
import random

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "traces")

# Campaign workloads: name -> (generator, context mode, window in ms, description)
# The context mode is what the shipped rule table assigns: browsing -> balanced,
# AR/VR rendering -> latency-critical, periodic sensing -> duty-cycled.
CAMPAIGN = {
    "web": (None, 1, 300_000,
            "bursts of 3-12 input events (80-400 ms apart) separated by 4-30 s reading pauses"),
    "arvr": (None, 2, 60_000,
             "60 Hz event stream (16-17 ms), 3% scene-transition gaps of 0.4-2 s"),
    "sensing": (None, 0, 600_000,
                "periodic sampling every 10 s (uniform jitter +/-200 ms)"),
}


def gen_web(rng, dur_ms):
    rows, t = [], 0
    while t < dur_ms:
        for _ in range(rng.randint(3, 12)):
            d = rng.randint(80, 400)
            rows.append((d, 1))
            t += d
            if t >= dur_ms:
                break
        if t >= dur_ms:
            break
        d = rng.randint(4000, 30000)
        rows.append((d, 1))
        t += d
    return rows


def gen_arvr(rng, dur_ms):
    rows, t = [], 0
    while t < dur_ms:
        if rng.random() < 0.03:
            d = rng.randint(400, 2000)      # scene transition / settling
        else:
            d = rng.randint(16, 17)         # 60 Hz frame interval
        rows.append((d, 2))
        t += d
    return rows


def gen_sensing(rng, dur_ms):
    rows, t = [], 0
    while t < dur_ms:
        d = 10000 + rng.randint(-200, 200)
        rows.append((d, 3))
        t += d
    return rows


CAMPAIGN["web"] = (gen_web, 1, 300_000, CAMPAIGN["web"][3])
CAMPAIGN["arvr"] = (gen_arvr, 2, 60_000, CAMPAIGN["arvr"][3])
CAMPAIGN["sensing"] = (gen_sensing, 3, 600_000, CAMPAIGN["sensing"][3])


def write(path, name, rows, note=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(f"# synthetic {name} trace (generated, not measured)\n")
        if note:
            f.write(f"# {note}\n")
        for d, m in rows:
            f.write(f"{d} {m}\n")


# ---- the original four illustrative demo traces (kept for `make demo`) ----

def demo_web(n=2000):
    rng = random.Random(42)
    rows = []
    while len(rows) < n:
        for _ in range(rng.randint(3, 12)):
            rows.append(f"{rng.randint(80, 400)} 1")
        rows.append(f"{rng.randint(4000, 30000)} 1")
    return rows[:n]


def demo_video(n=2000):
    rng = random.Random(42)
    return [f"{rng.randint(30, 60)} 1" if rng.random() > 0.05
            else f"{rng.randint(2000, 8000)} 1" for _ in range(n)]


def demo_sensing(n=2000):
    rng = random.Random(42)
    return [f"{10000 + rng.randint(-200, 200)} 0" for _ in range(n)]


def demo_arvr(n=2000):
    rng = random.Random(42)
    return [f"{16 + rng.randint(0, 1)} 2" for _ in range(n)]


def demo():
    for name, rows in (("web", demo_web()), ("video", demo_video()),
                       ("sensing", demo_sensing()), ("arvr", demo_arvr())):
        path = os.path.join(OUT, f"{name}.trace")
        os.makedirs(OUT, exist_ok=True)
        with open(path, "w") as f:
            f.write(f"# synthetic {name} trace (illustrative, not measured)\n")
            for r in rows:
                f.write(r + "\n")
        print("wrote", os.path.relpath(path, ROOT))


def campaign(runs, seed):
    outdir = os.path.join(OUT, "campaign")
    os.makedirs(outdir, exist_ok=True)
    index = []
    for wl, (gen, mode, dur, desc) in CAMPAIGN.items():
        for r in range(1, runs + 1):
            s = seed + r - 1
            rng = random.Random(s)
            rows = gen(rng, dur)
            path = os.path.join(outdir, f"{wl}_r{r:02d}.trace")
            write(path, f"{wl} run {r}", rows, f"seed={s}; {desc}")
            index.append({
                "workload": wl, "run": r, "seed": s, "mode": mode,
                "window_ms": dur, "events": len(rows),
                "duration_ms": sum(d for d, _ in rows),
                "trace": os.path.relpath(path, ROOT),
                "description": desc,
            })
    with open(os.path.join(outdir, "index.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(index[0].keys()))
        w.writeheader()
        w.writerows(index)
    print(f"wrote {len(index)} campaign traces in traces/campaign/ (seed base {seed})")
    for wl, (gen, mode, dur, desc) in CAMPAIGN.items():
        ev = [r["events"] for r in index if r["workload"] == wl]
        print(f"  {wl:8s} mode={mode} window={dur/1000:.0f}s events/run="
              f"{min(ev)}-{max(ev)}  ({desc})")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campaign", action="store_true", help="write the run traces used by tools/sim_campaign.py")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    if a.campaign:
        campaign(a.runs, a.seed)
    else:
        demo()


if __name__ == "__main__":
    main()
