#!/usr/bin/env python3
"""Check the provenance of a power log: measured trace, or the synthetic profiles?

Why this exists
---------------
UATimer's evaluation uses *modeled* power profiles and *generated* traces. The
risk this tool addresses is that a synthetic or modeled series drifts back into
a paper, a figure, or a dataset as if it had been measured. It therefore takes a
power log and answers one question:

    does this log carry the construction-level signature of the synthetic
    profiles shipped in this repository, or is there no such evidence?

It is deliberately a *rejection* test. "No evidence" does not certify a log as
measured; it only says this check did not find the signatures below.

Evidence used
-------------
The three families are reported separately because they have different reach.

1. Structural, scale free (generalizable):
   S1 fast-variability deficit -- share of the power-series variance that lies
      above 5 Hz (i.e. faster than a 200 ms envelope), computed over the log's own
      band up to Nyquist. A measured series carries activity on the 10-200 ms scale
      (radio state cycling, display refresh, DVFS) and broadband instrument noise,
      so at 1 kHz it cannot put almost everything below 5 Hz unless it was smoothed
      or generated; the generator's envelope does exactly that. Requires no knowledge
      of absolute power. Sampling-rate caveat: the 3% threshold is set for 1 kHz
      logs. A generated series logged at a higher rate spreads its noise floor over
      a wider band, so S1 stops firing (on this repository's own 5 kHz profiles the
      share is 0.12-0.40); S1 then loses power rather than producing false positives,
      and S2/D1 carry the verdict.
   S2 sign of the lag-1 autocorrelation of the first differences. A generated
      AR(1) / i.i.d. noise floor under a slowly varying envelope gives a negative
      value (about (rho-1)/2 -> -0.5 for white noise); a measured series whose
      increments are dominated by a smooth physical envelope gives a positive one.
   S3 timestamp grid: an exact uniform grid with no missing samples, or a grid
      carrying artificial micro-jitter, is consistent with generation but also
      occurs in real instrument exports (a PPK2 export is on an exact 1 kHz grid),
      so S3 is corroborating only and never decides a verdict.

2. Design-target match (specific to this repository):
   D1 the window integral equals one of the documented profile energies
      (750.0, 1800.0, 290.0 mJ) to within 1%, at the documented window length.

3. Domain magnitude (requires a paraphrased workload label):
   P1 an implausibly low whole-device power for a mobile workload
      (< 500 mW mean for Web_Browsing / AR_VR_Gaming). A screen-on smartphone is
      watt-scale, so 60-150 mW is 17-50 times off. Reported separately
      so that a detector cannot take credit for specificity by flagging on unit
      size alone. No such bound applies to the IoT class, whose measured range
      (41.7-138.0 mW) overlaps the modeled 29 mW locally.

Usage
-----
    python3 tools/check_log_provenance.py LOG.csv [LOG2.csv ...] [--json]
    python3 tools/check_log_provenance.py --features LOG.csv     # features only

Exit status: 0 if no synthetic evidence, 1 if the log is rejected, 2 on error.
Standard library only, no third-party dependency.
"""

import argparse
import cmath
import csv
import json
import math
import os
import sys

# ---------------------------------------------------------------------------
# Documented targets of data/synthetic_profiles/*.csv (window integral, window).
# Kept here as literal constants on purpose: the check must not depend on the
# profile files being present, and a silent change to them must not change the
# verdict of an already reviewed log.
# ---------------------------------------------------------------------------
DESIGN_TARGETS = {
    "Web_Browsing": {"energy_mj": 750.0, "window_s": 12.5, "mean_mw": 60.0},
    "AR_VR_Gaming": {"energy_mj": 1800.0, "window_s": 12.0, "mean_mw": 150.0},
    "IoT_Sensing": {"energy_mj": 290.0, "window_s": 10.0, "mean_mw": 29.0},
}
MOBILE_WORKLOADS = ("Web_Browsing", "AR_VR_Gaming")

# Thresholds. Set from the physical argument in the module docstring, not from
# a labelled set. The stability of every verdict under a wide range of both
# thresholds is reported in paper/main.tex (Sec. VII-C) and can be reproduced
# with tools/check_log_provenance.py --sweep.
TH_FAST_SHARE = 0.03           # S1: share of power variance above 5 Hz
TH_DIFF_ACF1 = -0.12           # S2: lag-1 autocorrelation of first differences
TH_JITTER_REL = 0.002          # S3: relative std of the sample interval
TH_TARGET_TOL = 0.01           # D1: relative tolerance on the window integral
TH_MOBILE_LOW_MW = 500.0       # P1: implausibly low mobile mean power


# ---------------------------------------------------------------------------
# I/O
# ---------------------------------------------------------------------------
def load_log(path):
    """Read timestamp_s,power_mw[,workload,mode] from a CSV log."""
    ts, power, workload, mode = [], [], None, None
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("%s: empty file" % path)
        missing = [c for c in ("timestamp_s", "power_mw") if c not in reader.fieldnames]
        if missing:
            raise ValueError("%s: missing column(s) %s" % (path, ", ".join(missing)))
        for row in reader:
            ts.append(float(row["timestamp_s"]))
            power.append(float(row["power_mw"]))
            if workload is None:
                workload = row.get("workload")
                mode = row.get("mode")
    if len(power) < 64:
        raise ValueError("%s: only %d samples, need at least 64" % (path, len(power)))
    return ts, power, workload, mode


# ---------------------------------------------------------------------------
# Spectral helpers (radix-2 FFT, Welch average; standard library only)
# ---------------------------------------------------------------------------
def _fft(a):
    """Iterative radix-2 Cooley-Tukey FFT of a list of complex numbers."""
    n = len(a)
    if n & (n - 1):
        raise ValueError("FFT length must be a power of two")
    a = list(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        ang = -2.0 * math.pi / length
        wl = cmath.exp(1j * ang)
        for i in range(0, n, length):
            w = 1 + 0j
            for k in range(i, i + length // 2):
                u = a[k]
                v = a[k + length // 2] * w
                a[k] = u + v
                a[k + length // 2] = u - v
                w *= wl
        length <<= 1
    return a


def _hann(n):
    return [0.5 - 0.5 * math.cos(2.0 * math.pi * i / n) for i in range(n)]


def welch_psd(x, fs, seg=1024):
    """Welch PSD of x with 50% overlap and a Hann window.

    Returns (freqs, psd) with bin width fs/seg. Mean of each segment removed.
    """
    if len(x) < seg:
        seg = 1 << (len(x).bit_length() - 1)
        if seg < 64:
            raise ValueError("series too short for a spectrum")
    hop = seg // 2
    win = _hann(seg)
    wpower = sum(w * w for w in win)
    acc = [0.0] * seg
    nseg = 0
    pos = 0
    while pos + seg <= len(x):
        chunk = x[pos:pos + seg]
        m = sum(chunk) / seg
        buf = [complex((chunk[i] - m) * win[i]) for i in range(seg)]
        spec = _fft(buf)
        for k in range(seg):
            acc[k] += (spec[k].real ** 2 + spec[k].imag ** 2)
        nseg += 1
        pos += hop
    if nseg == 0:
        raise ValueError("no complete segment for the spectrum")
    scale = 1.0 / (fs * wpower * nseg)
    psd = [acc[k] * scale for k in range(seg // 2 + 1)]
    freqs = [k * fs / float(seg) for k in range(seg // 2 + 1)]
    return freqs, psd


def band_shares(freqs, psd, bands):
    """Fraction of the total in-band power that falls in each band."""
    total = 0.0
    per = {}
    for f, p in zip(freqs, psd):
        if f <= 0.5:
            continue
        total += p
        for name, (lo, hi) in bands.items():
            if lo <= f < hi:
                per[name] = per.get(name, 0.0) + p
    if total <= 0:
        return {name: float("nan") for name in bands}
    return {name: per.get(name, 0.0) / total for name in bands}


# ---------------------------------------------------------------------------
# Features
# ---------------------------------------------------------------------------
def _acf(x, lag):
    n = len(x)
    m = sum(x) / n
    var = sum((v - m) ** 2 for v in x)
    if var <= 0:
        return float("nan")
    return sum((x[i] - m) * (x[i + lag] - m) for i in range(n - lag)) / var


def _moments(x):
    n = len(x)
    m = sum(x) / n
    m2 = sum((v - m) ** 2 for v in x) / n
    if m2 <= 0:
        return 0.0, 0.0
    skew = sum((v - m) ** 3 for v in x) / n / (m2 ** 1.5)
    kurt = sum((v - m) ** 4 for v in x) / n / (m2 * m2) - 3.0
    return skew, kurt


def _percentile(sorted_x, q):
    if not sorted_x:
        return float("nan")
    if q <= 0:
        return sorted_x[0]
    if q >= 1:
        return sorted_x[-1]
    pos = q * (len(sorted_x) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_x) - 1)
    frac = pos - lo
    return sorted_x[lo] * (1 - frac) + sorted_x[hi] * frac


def extract_features(ts, power, workload=None, mode=None):
    """All evidence features for one log. Pure function of the samples."""
    n = len(power)
    dts = [ts[i + 1] - ts[i] for i in range(n - 1)]
    dt_nominal = sorted(dts)[len(dts) // 2]
    if dt_nominal <= 0:
        raise ValueError("non-monotonic timestamps")
    fs = 1.0 / dt_nominal

    dt_mean = sum(dts) / len(dts)
    dt_var = sum((d - dt_mean) ** 2 for d in dts) / len(dts)
    dt_std = math.sqrt(dt_var)
    dt_min, dt_max = min(dts), max(dts)
    # a "gap" is an interval at least twice the nominal one: a dropped sample
    gaps = sum(1 for d in dts if d >= 1.5 * dt_nominal)
    nonmono = sum(1 for d in dts if d <= 0)
    grid_unique = len({round(d, 9) for d in dts})

    mean = sum(power) / n
    diffs = [power[i + 1] - power[i] for i in range(n - 1)]
    dmean = sum(diffs) / len(diffs)
    sd_p = math.sqrt(sum((v - mean) ** 2 for v in power) / n)
    sd_d = math.sqrt(sum((v - dmean) ** 2 for v in diffs) / len(diffs))
    skew, kurt = _moments(power)
    sp = sorted(power)

    xs = [v - mean for v in power]
    freqs, psd = welch_psd(xs, fs)
    bands_power = band_shares(freqs, psd, {
        "low_0p5_5hz": (0.5, 5.0),
        "mid_5_25hz": (5.0, 25.0),
        "high_25_200hz": (25.0, 200.0),
        "veryhigh_200_500hz": (200.0, 500.0),
    })
    freqs_d, psd_d = welch_psd(diffs, fs)
    bands_diff = band_shares(freqs_d, psd_d, {
        "low_0p5_5hz": (0.5, 5.0),
        "mid_5_25hz": (5.0, 25.0),
        "high_25_200hz": (25.0, 200.0),
        "veryhigh_200_500hz": (200.0, 500.0),
    })

    duration = ts[-1] - ts[0]
    energy = sum(power) * dt_nominal  # mW * s = mJ
    p50 = _percentile(sp, 0.5)
    crossings = sum(1 for i in range(1, n) if (power[i - 1] - p50) * (power[i] - p50) < 0)

    feats = {
        "samples": n,
        "duration_s": duration,
        "fs_hz": fs,
        "workload": workload,
        "mode": mode,
        # timestamp structure
        "dt_nominal_s": dt_nominal,
        "dt_min_s": dt_min,
        "dt_max_s": dt_max,
        "dt_std_s": dt_std,
        "dt_std_rel": dt_std / dt_nominal,
        "dt_unique_values": grid_unique,
        "gap_count": gaps,
        "nonmonotonic_count": nonmono,
        "uniform_grid": grid_unique == 1 and gaps == 0 and nonmono == 0,
        # power statistics
        "mean_power_mw": mean,
        "sd_power_mw": sd_p,
        "cv": sd_p / mean if mean else float("nan"),
        "skew": skew,
        "kurtosis_excess": kurt,
        "p10_mw": _percentile(sp, 0.10),
        "p50_mw": p50,
        "p90_mw": _percentile(sp, 0.90),
        "p99_mw": _percentile(sp, 0.99),
        "crest_p99_over_p10": (_percentile(sp, 0.99) / _percentile(sp, 0.10)
                               if _percentile(sp, 0.10) > 0 else float("nan")),
        "acf1_power": _acf(power, 1),
        "acf5_power": _acf(power, 5),
        "acf50_power": _acf(power, 50),
        # burst structure
        "frac_below_half_median": sum(1 for v in power if v < 0.5 * p50) / n,
        "frac_above_double_median": sum(1 for v in power if v > 2.0 * p50) / n,
        "median_crossings_per_s": crossings / duration if duration > 0 else float("nan"),
        # increments
        "roughness_sd_diff_over_sd": sd_d / sd_p if sd_p else float("nan"),
        "acf1_diff": _acf(diffs, 1),
        # spectra
        "power_band_shares": bands_power,
        "diff_band_shares": bands_diff,
        "fast_share": (bands_power["mid_5_25hz"] + bands_power["high_25_200hz"]
                       + bands_power["veryhigh_200_500hz"]),
        "mid_share_diff": bands_diff["mid_5_25hz"],
        # window energy
        "window_energy_mj": energy,
    }
    return feats


# ---------------------------------------------------------------------------
# Verdict
# ---------------------------------------------------------------------------
def _target_match(feats):
    """D1: does the window integral reproduce a documented synthetic profile?"""
    wl = feats.get("workload")
    best = None
    for key, tgt in DESIGN_TARGETS.items():
        if wl is not None and wl != key:
            continue
        rel_e = abs(feats["window_energy_mj"] - tgt["energy_mj"]) / tgt["energy_mj"]
        rel_t = abs(feats["duration_s"] - tgt["window_s"]) / tgt["window_s"]
        cand = {"target_workload": key, "target_energy_mj": tgt["energy_mj"],
                "energy_rel_error": rel_e, "window_rel_error": rel_t,
                "match": rel_e <= TH_TARGET_TOL and rel_t <= TH_TARGET_TOL}
        if best is None or cand["energy_rel_error"] < best["energy_rel_error"]:
            best = cand
    return best


def classify(feats):
    """Turn features into named flags and a verdict."""
    flags = {}
    reasons = []

    fast = feats["fast_share"]
    s1 = fast == fast and fast < TH_FAST_SHARE
    flags["S1_fast_variability_deficit"] = bool(s1)
    if s1:
        reasons.append("only %.2e of the power variance lies above 5 Hz (< %.0e)"
                       % (fast, TH_FAST_SHARE))

    dacf = feats["acf1_diff"]
    s2 = dacf == dacf and dacf < TH_DIFF_ACF1
    flags["S2_negative_increment_acf"] = bool(s2)
    if s2:
        reasons.append("lag-1 autocorrelation of first differences is %.3f (< %.2f)"
                       % (dacf, TH_DIFF_ACF1))

    s3 = bool(feats["uniform_grid"])
    flags["S3_uniform_grid_no_gaps"] = s3
    if s3:
        reasons.append("timestamps lie on an exact uniform grid with no missing samples")

    tm = _target_match(feats)
    flags["D1_design_target_match"] = bool(tm and tm["match"])
    if tm and tm["match"]:
        reasons.append("window integral matches the %s profile target of %.1f mJ to %.3f%%"
                       % (tm["target_workload"], tm["target_energy_mj"],
                          100.0 * tm["energy_rel_error"]))

    wl = feats.get("workload")
    p1 = bool(wl in MOBILE_WORKLOADS and feats["mean_power_mw"] < TH_MOBILE_LOW_MW)
    flags["P1_implausibly_low_mobile_power"] = p1
    if p1:
        reasons.append("%s at %.1f mW mean is implausible for a screen-on smartphone"
                       % (wl, feats["mean_power_mw"]))

    both_structural = s1 and s2
    one_structural = s1 != s2
    if both_structural:
        verdict = "SYNTHETIC_SUSPECTED"
    elif one_structural and flags["D1_design_target_match"]:
        verdict = "SYNTHETIC_SUSPECTED"
    elif one_structural or flags["D1_design_target_match"]:
        verdict = "INCONCLUSIVE"
    else:
        verdict = "NO_SYNTHETIC_EVIDENCE"

    return {
        "verdict": verdict,
        "structural_cues_fired": sum([bool(s1), bool(s2)]),
        "flags": flags,
        "target_check": tm,
        "reasons": reasons,
    }


def check_path(path):
    ts, power, workload, mode = load_log(path)
    feats = extract_features(ts, power, workload, mode)
    return {"path": path, "features": feats, "classification": classify(feats)}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _fmt(v, nd=3):
    if isinstance(v, float):
        if v != v:
            return "n/a"
        if v != 0 and (abs(v) < 1e-3 or abs(v) >= 1e5):
            return "%.2e" % v
        return ("%." + str(nd) + "f") % v
    return str(v)


def print_report(res, verbose=False):
    f = res["features"]
    c = res["classification"]
    print("== %s" % res["path"])
    print("   workload=%s mode=%s samples=%d duration=%.3f s fs=%.0f Hz"
          % (f["workload"], f["mode"], f["samples"], f["duration_s"], f["fs_hz"]))
    print("   mean=%.2f mW (sd %.2f, cv %.3f) skew=%.2f kurt=%.2f acf1=%.4f acf50=%.4f"
          % (f["mean_power_mw"], f["sd_power_mw"], f["cv"], f["skew"],
             f["kurtosis_excess"], f["acf1_power"], f["acf50_power"]))
    print("   energy=%.2f mJ  p10/p50/p90=%.2f/%.2f/%.2f mW  rough=%.4f acf1(diff)=%.3f"
          % (f["window_energy_mj"], f["p10_mw"], f["p50_mw"], f["p90_mw"],
             f["roughness_sd_diff_over_sd"], f["acf1_diff"]))
    print("   dt: nominal=%.6f s std_rel=%.2e unique=%d gaps=%d nonmono=%d uniform=%s"
          % (f["dt_nominal_s"], f["dt_std_rel"], f["dt_unique_values"],
             f["gap_count"], f["nonmonotonic_count"], f["uniform_grid"]))
    ps = f["power_band_shares"]
    print("   power-spectrum shares: <5Hz=%.3f 5-25Hz=%.3f 25-200Hz=%.3f >200Hz=%.3f"
          % (ps["low_0p5_5hz"], ps["mid_5_25hz"], ps["high_25_200hz"],
             ps["veryhigh_200_500hz"]))
    print("   fast variability (>5 Hz share of variance) = %.4f" % f["fast_share"])
    if verbose:
        for k, v in sorted(f.items()):
            if k in ("power_band_shares", "diff_band_shares"):
                continue
            print("     %-28s %s" % (k, _fmt(v, 4)))
    fired = [k for k, v in c["flags"].items() if v]
    print("   flags fired: %s" % (", ".join(fired) if fired else "none"))
    for r in c["reasons"]:
        print("     - %s" % r)
    print("   verdict: %s" % c["verdict"])
    print()


def stability(res):
    """Per-cue threshold values at which this log's verdict would flip.

    A cue fires while its statistic stays below its threshold, so the feature
    value itself is the flip point. Reported so that a reader can see how far a
    log sits from the decision boundary without needing ground truth.
    """
    f = res["features"]
    return {
        "S1_flip_fast_share": f["fast_share"],
        "S1_margin_ratio": (f["fast_share"] / TH_FAST_SHARE
                            if f["fast_share"] == f["fast_share"] else float("nan")),
        "S2_flip_diff_acf1": f["acf1_diff"],
        "S2_margin": f["acf1_diff"] - TH_DIFF_ACF1,
        "D1_energy_rel_error": (res["classification"]["target_check"] or {}).get("energy_rel_error"),
        "P1_margin_mw": f["mean_power_mw"] - TH_MOBILE_LOW_MW,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Check whether a power log shows evidence of being synthetic "
                    "rather than measured.")
    ap.add_argument("logs", nargs="+", help="CSV log(s) with timestamp_s,power_mw columns")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a text report")
    ap.add_argument("--features", action="store_true", help="print the feature table")
    ap.add_argument("--sweep", action="store_true",
                    help="print, per log, the threshold at which each cue would flip")
    args = ap.parse_args(argv)

    results = []
    status = 0
    for path in args.logs:
        if not os.path.exists(path):
            print("error: %s: no such file" % path, file=sys.stderr)
            status = 2
            continue
        try:
            res = check_path(path)
        except (ValueError, KeyError) as exc:
            print("error: %s: %s" % (path, exc), file=sys.stderr)
            status = 2
            continue
        results.append(res)
        if res["classification"]["verdict"] == "SYNTHETIC_SUSPECTED" and status == 0:
            status = 1

    if args.json:
        print(json.dumps(results, indent=2, default=str))
    elif args.sweep:
        print("%-34s %-9s %-10s %-10s %-9s %-9s" % ("log", "verdict", "fast_share",
                                                     "thr_flip", "diff_acf1", "thr_flip"))
        for res in results:
            s = stability(res)
            print("%-34s %-9s %-10.4f %-10.3f %-9.3f %-9.3f" % (
                os.path.basename(res["path"]),
                "SYN" if res["classification"]["verdict"] == "SYNTHETIC_SUSPECTED" else
                ("?" if res["classification"]["verdict"] == "INCONCLUSIVE" else "real"),
                s["S1_flip_fast_share"], TH_FAST_SHARE, s["S2_flip_diff_acf1"], TH_DIFF_ACF1))
        print("\nA cue fires while its statistic is below its threshold, so the statistic is")
        print("the flip point: S1 stays fired for every threshold above %.4f and S2 for" %
              max((r["features"]["fast_share"] for r in results), default=float("nan")))
        print("every threshold above %.3f, per log." %
              max((r["features"]["acf1_diff"] for r in results), default=float("nan")))
    else:
        for res in results:
            print_report(res, verbose=args.features)
        if len(results) > 1:
            print("%-40s %-22s %s" % ("log", "verdict", "flags"))
            for res in results:
                fired = [k for k, v in res["classification"]["flags"].items() if v]
                print("%-40s %-22s %s" % (os.path.basename(res["path"]),
                                          res["classification"]["verdict"],
                                          ",".join(fired) or "-"))
    return status


if __name__ == "__main__":
    sys.exit(main())
