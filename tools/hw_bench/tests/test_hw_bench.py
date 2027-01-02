#!/usr/bin/env python3
"""Unit and integration tests for the UATimer hardware/OS experiment harness.

Run with:  python3 -m unittest discover -s tools/hw_bench/tests -v
(or `pytest -q tools/hw_bench/tests`)

The power-log fixture generated here is a SYNTHETIC UNIT-TEST FIXTURE built to
exercise extract_scalars.py's math (broadband correlated ripple, wake/sleep
segments, linear ramps).  It is never written into config/ or results/ and is
not measurement data.  The provenance rejection test uses the repository's own
modeled profiles (data/synthetic_profiles/) and asserts that they are refused.

SPDX-License-Identifier: Apache-2.0
"""
import csv
import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
HW_DIR = os.path.join(ROOT, "tools", "hw_bench")
sys.path.insert(0, HW_DIR)

import calibrate_and_verify as cav  # noqa: E402
import extract_scalars as exs        # noqa: E402

REALTIME = os.path.join(ROOT, "build", "uatimer_realtime")
SIMULATE = os.path.join(ROOT, "build", "uatimer_simulate")


def run_cmd(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, **kw)


def write_tiny_trace(path, mode_col=True):
    """Small trace with gaps far from thresholds for robust real-time decisions."""
    lines = ["# synthetic unit-test trace (not measurement data)"]
    gaps_modes = [(400, 1), (400, 1), (400, 1), (400, 1), (6000, 1),
                  (400, 1), (400, 1), (6000, 1), (10000, 3), (10000, 3),
                  (2000, 2), (2000, 2)]
    for gap, mode in gaps_modes:
        lines.append(f"{gap} {mode}" if mode_col else f"{gap}")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")


def make_power_fixture(path, fmt="ms_power", cycles=3, noise_mw=0.8, fs=1000):
    """Write a synthetic unit-test power log; returns ground-truth scalars.

    Signal: awake plateau 40 mW -> 20 ms linear entry ramp -> sleep plateau
    5 mW -> 25 ms linear exit ramp, repeated, with correlated broadband ripple
    so the provenance checker sees a non-generator spectral signature.  This is
    a unit-test fixture, NOT a device measurement.
    """
    dt = 1.0 / fs
    idle_s, entry_s, sleep_s, exit_s = 1.8, 0.020, 1.5, 0.025
    powers = []
    for _ in range(cycles):
        powers += [40.0] * int(round(idle_s * fs))
        k = int(round(entry_s * fs))
        powers += [40.0 + (5.0 - 40.0) * ((j + 1) / k) for j in range(k)]
        powers += [5.0] * int(round(sleep_s * fs))
        k = int(round(exit_s * fs))
        powers += [5.0 + (40.0 - 5.0) * ((j + 1) / k) for j in range(k)]
    n = len(powers)
    for i in range(n):
        t = i * dt
        ripple = noise_mw * (
            0.55 * math.sin(2 * math.pi * 63.0 * t)
            + 0.35 * math.sin(2 * math.pi * 157.0 * t + 0.4)
            + 0.25 * math.sin(2 * math.pi * 283.0 * t + 1.1)
            + 0.18 * math.sin(2 * math.pi * 401.0 * t + 2.0))
        wander = 0.6 * noise_mw * math.sin(2 * math.pi * 0.7 * t + 0.3)
        powers[i] += ripple + wander
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        if fmt == "ms_power":
            w.writerow(["timestamp_ms", "power_mw"])
            for i, p in enumerate(powers):
                w.writerow(["%.3f" % (i * dt * 1000.0), "%.6f" % p])
        elif fmt == "ms_current":
            w.writerow(["timestamp_ms", "current_ma", "voltage_v"])
            for i, p in enumerate(powers):
                w.writerow(["%.3f" % (i * dt * 1000.0),
                            "%.6f" % (p / 3.8), "3.800000"])
        else:
            raise ValueError(fmt)
    return {
        "p_idle_mw": 40.0,
        "p_sleep_mw": 5.0,
        "tau_tr_ms": (entry_s + exit_s) * 1000.0,       # 45 ms
        "e_tr_mj": 17.5 * entry_s + 17.5 * exit_s,      # 0.7875 mJ
        "cycles": cycles,
        "samples": n,
    }


class TestRealtimeRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(REALTIME):
            raise AssertionError(
                "build/uatimer_realtime missing; build it first: make all "
                "(or CC='python3 -m ziglang cc' make all)")

    def test_wall_clock_replay_all_policies(self):
        with tempfile.TemporaryDirectory() as td:
            trace = os.path.join(td, "tiny.trace")
            write_tiny_trace(trace)
            events_csv = os.path.join(td, "events.csv")
            summary_csv = os.path.join(td, "summary.csv")
            proc = run_cmd([REALTIME, trace, os.path.join(ROOT, "config", "sim_web.cfg"),
                            "--policy", "all", "--time-scale", "0.01",
                            "--out", events_csv, "--summary", summary_csv, "--quiet"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(os.path.exists(events_csv))
            self.assertTrue(os.path.exists(summary_csv))

            with open(events_csv, newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 12 * 6)
            policies = ["baseline", "fixed3", "fixed5", "fixed_tbe", "lr", "uatimer"]
            self.assertEqual(sorted({r["policy"] for r in rows}), sorted(policies))
            by_pol = {}
            for r in rows:
                by_pol.setdefault(r["policy"], []).append(r)
            for pol in policies:
                self.assertEqual(len(by_pol[pol]), 12, pol)
                self.assertEqual([int(r["event_idx"]) for r in by_pol[pol]],
                                 list(range(12)), pol)
                for r in by_pol[pol]:
                    self.assertIn(r["decision"],
                                  ("awake", "inhibited", "suspend_resume", "pred_wake"))
                    self.assertGreaterEqual(int(r["event_jitter_ns"]), 0)
                    self.assertGreaterEqual(int(r["awake_wall_ns"]), 0)
                    self.assertGreaterEqual(int(r["sleep_wall_ns"]), 0)

            # baseline never suspends; latency-mode events (10,11) are inhibited
            self.assertTrue(all(r["decision"] == "awake" for r in by_pol["baseline"]))
            ua = by_pol["uatimer"]
            self.assertEqual(ua[10]["decision"], "inhibited")
            self.assertEqual(ua[11]["decision"], "inhibited")
            # duty-mode long gaps (8,9) suspend at the 226 ms floor
            self.assertEqual(ua[8]["decision"], "suspend_resume")
            self.assertEqual(ua[9]["decision"], "suspend_resume")
            self.assertGreaterEqual(sum(1 for r in ua if r["decision"] == "suspend_resume"), 3)
            self.assertGreaterEqual(sum(1 for r in by_pol["fixed_tbe"]
                                       if r["decision"] == "suspend_resume"), 1)

            with open(summary_csv, newline="") as fh:
                kv = {}
                for row in csv.DictReader(fh):
                    kv.setdefault(row["policy"], {})[row["key"]] = row["value"]
            for pol in policies:
                s = kv[pol]
                for key in ("events", "suspends", "kernel_timer_wakeups",
                            "event_timer_wakeups", "policy_timer_wakeups",
                            "event_jitter_p50_ns", "event_jitter_p99_ns",
                            "event_jitter_max_ns", "active_wait_frac",
                            "sleep_state_frac", "cpu_user_ms", "cpu_sys_ms",
                            "cpu_total_ms", "rss_kb", "rss_hwm_kb",
                            "rapl_available", "cpuidle_available"):
                    self.assertIn(key, s, f"{pol} missing {key}")
                self.assertEqual(int(s["events"]), 12)
                self.assertEqual(int(s["event_timer_wakeups"]), 12)
                self.assertEqual(int(s["kernel_timer_wakeups"]),
                                 int(s["event_timer_wakeups"]) + int(s["policy_timer_wakeups"]))
                p50 = float(s["event_jitter_p50_ns"])
                p99 = float(s["event_jitter_p99_ns"])
                mx = float(s["event_jitter_max_ns"])
                self.assertTrue(0 <= p50 <= p99 <= mx)
                aw = float(s["active_wait_frac"])
                sl = float(s["sleep_state_frac"])
                self.assertAlmostEqual(aw + sl, 1.0, places=3)
                self.assertGreaterEqual(float(s["cpu_total_ms"]), 0.0)
                self.assertGreater(int(s["rss_kb"]), 0)
                self.assertIn(s["rapl_available"], ("0", "1"))
                self.assertIn(s["cpuidle_available"], ("0", "1"))
            self.assertEqual(kv["baseline"]["suspends"], "0")
            self.assertEqual(kv["baseline"]["sleep_state_frac"], "0.000000")
            self.assertGreater(int(kv["uatimer"]["suspends"]), 0)
            self.assertEqual(int(kv["uatimer"]["inhibited_events"]), 2)

    def test_bad_input_returns_nonzero(self):
        proc = run_cmd([REALTIME, "/nonexistent/trace.trace",
                        os.path.join(ROOT, "config", "sim_web.cfg"), "--quiet"])
        self.assertNotEqual(proc.returncode, 0)


class TestExtractScalars(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        cls.dir = cls.td.name
        cls.fixture = os.path.join(cls.dir, "fixture_ms_power.csv")
        cls.truth = make_power_fixture(cls.fixture, fmt="ms_power")

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def _run_extract(self, log, out, *extra):
        return run_cmd([sys.executable, os.path.join(HW_DIR, "extract_scalars.py"),
                        log, "--device", "unitdev", "--workload", "sensing",
                        "--out", out, "--json", *extra])

    def test_fixture_scalars_and_config(self):
        out_cfg = os.path.join(self.dir, "hw_unitdev.cfg")
        if os.path.exists(out_cfg):
            os.unlink(out_cfg)
        proc = self._run_extract(self.fixture, out_cfg)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        rep = json.loads(proc.stdout)
        self.assertEqual(rep["status"], "OK")
        self.assertEqual(rep["provenance"]["verdict"], "NO_SYNTHETIC_EVIDENCE")
        st = rep["states"]
        tr = rep["transitions"]
        truth = self.truth
        self.assertAlmostEqual(st["p_idle_mw"], truth["p_idle_mw"],
                               delta=truth["p_idle_mw"] * 0.03)
        self.assertAlmostEqual(st["p_sleep_mw"], truth["p_sleep_mw"],
                               delta=truth["p_sleep_mw"] * 0.10)
        self.assertEqual(tr["n_cycles"], truth["cycles"])
        self.assertAlmostEqual(tr["tau_tr_ms"], truth["tau_tr_ms"],
                               delta=truth["tau_tr_ms"] * 0.25)
        self.assertAlmostEqual(tr["e_tr_mj"], truth["e_tr_mj"],
                               delta=truth["e_tr_mj"] * 0.30)
        expected_tbe = exs.breakeven_ms(st["p_idle_mw"], st["p_sleep_mw"],
                                        tr["e_tr_mj"], tr["tau_tr_ms"])
        self.assertAlmostEqual(rep["T_be_ms"], expected_tbe, places=6)
        self.assertEqual(rep["T_be_floor_ms"], max(1, math.floor(expected_tbe)))

        self.assertTrue(os.path.exists(out_cfg))
        cfg = cav.read_cfg(out_cfg)
        self.assertEqual(cfg["workload"], "sensing")
        self.assertAlmostEqual(float(cfg["p_idle_mw"]), st["p_idle_mw"], places=3)
        self.assertAlmostEqual(float(cfg["p_sleep_mw"]), st["p_sleep_mw"], places=4)
        self.assertAlmostEqual(float(cfg["e_tr_mj"]), tr["e_tr_mj"], places=3)
        self.assertAlmostEqual(float(cfg["tau_tr_ms"]), tr["tau_tr_ms"], places=1)
        self.assertEqual(int(cfg["t_be"]), rep["T_be_floor_ms"])
        self.assertEqual(int(cfg["t_min_duty"]), rep["T_be_floor_ms"])
        with open(out_cfg) as fh:
            header = fh.read()
        self.assertIn("NO_SYNTHETIC_EVIDENCE", header)
        self.assertIn("sha256=", header)

    def test_current_voltage_format(self):
        cur_log = os.path.join(self.dir, "fixture_ms_current.csv")
        truth = make_power_fixture(cur_log, fmt="ms_current")
        out_cfg = os.path.join(self.dir, "hw_unitdev_cur.cfg")
        proc = self._run_extract(cur_log, out_cfg)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        rep = json.loads(proc.stdout)
        self.assertEqual(rep["meta"]["power_from"], "current*voltage")
        self.assertAlmostEqual(rep["states"]["p_idle_mw"], truth["p_idle_mw"], delta=1.5)
        self.assertAlmostEqual(rep["states"]["p_sleep_mw"], truth["p_sleep_mw"], delta=0.7)

    def test_rejects_repository_synthetic_profile(self):
        log = os.path.join(ROOT, "data", "synthetic_profiles", "web_browsing.csv")
        out_cfg = os.path.join(self.dir, "hw_rejected.cfg")
        if os.path.exists(out_cfg):
            os.unlink(out_cfg)
        proc = self._run_extract(log, out_cfg)
        self.assertEqual(proc.returncode, 3, proc.stderr + proc.stdout)
        rep = json.loads(proc.stdout)
        self.assertEqual(rep["status"], "REJECTED")
        self.assertEqual(rep["provenance"]["verdict"], "SYNTHETIC_SUSPECTED")
        self.assertFalse(os.path.exists(out_cfg))

    def test_missing_columns_rejected(self):
        bad = os.path.join(self.dir, "bad.csv")
        with open(bad, "w") as fh:
            fh.write("a,b\n1,2\n3,4\n")
        proc = self._run_extract(bad, os.path.join(self.dir, "hw_bad.cfg"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error:", proc.stderr.lower())

    def test_no_sleep_cycles_rejected(self):
        flat = os.path.join(self.dir, "flat.csv")
        with open(flat, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["timestamp_s", "power_mw"])
            for i in range(400):
                w.writerow(["%.3f" % (i / 1000.0), "%.3f" % (40 + (i % 7) * 0.1)])
        proc = self._run_extract(flat, os.path.join(self.dir, "hw_flat.cfg"))
        self.assertEqual(proc.returncode, 4, proc.stderr + proc.stdout)


class TestCalibrateAndVerify(unittest.TestCase):
    def test_parse_paper_params(self):
        tbl = cav.parse_paper_param_table(os.path.join(ROOT, "paper", "main.tex"))
        self.assertEqual(set(tbl), {"web", "arvr", "sensing"})
        self.assertAlmostEqual(tbl["web"]["p_idle_mw"], 37.0757, places=4)
        self.assertAlmostEqual(tbl["web"]["p_sleep_mw"], 3.8, places=3)
        self.assertAlmostEqual(tbl["sensing"]["p_sleep_mw"], 0.006, places=6)
        self.assertAlmostEqual(tbl["arvr"]["tau_tr_ms"], 120.0, places=3)
        self.assertAlmostEqual(tbl["web"]["t_be"], 226, places=3)
        self.assertAlmostEqual(tbl["sensing"]["t_max_ms"], 60000, places=3)
        self.assertEqual(tbl["web"]["t_min_duty"], 226)
        # Table 2 prints the effective floor max(t_min, T_be), so on the mobile
        # class all four floors clamp to T_be (226 ms web, 120 ms AR/VR).
        self.assertEqual(tbl["web"]["t_min_energy"], 226)
        self.assertEqual(tbl["web"]["t_min_balanced"], 226)
        self.assertEqual(tbl["web"]["t_min_latency"], 226)
        self.assertEqual(tbl["arvr"]["t_min_energy"], 120)
        self.assertEqual(tbl["sensing"]["t_min_duty"], 2)
        self.assertEqual(tbl["sensing"]["t_min_energy"], 20)
        self.assertEqual(tbl["sensing"]["t_min_balanced"], 20)
        self.assertEqual(tbl["sensing"]["t_min_latency"], 100)

    def test_modelled_config_matches_paper(self):
        for wl in ("web", "arvr", "sensing"):
            cfg = cav.read_cfg(os.path.join(ROOT, "config", "sim_%s.cfg" % wl))
            tbl = cav.parse_paper_param_table(os.path.join(ROOT, "paper", "main.tex"))
            rows = cav.compare_params(cfg, tbl[wl])
            changed = [r["key"] for r in rows if r["changed"]]
            self.assertEqual(changed, [], f"{wl}: {changed}")

    def test_cli_reruns_simulator_with_hw_config(self):
        if not os.path.exists(SIMULATE):
            raise AssertionError("build/uatimer_simulate missing; build first: make all")
        with tempfile.TemporaryDirectory() as td:
            base = cav.read_cfg(os.path.join(ROOT, "config", "sim_sensing.cfg"))
            cfg = dict(base)
            cfg["p_idle_mw"] = "25.0000"
            cfg["p_sleep_mw"] = "0.020000"
            cfg["e_tr_mj"] = "0.0500"
            cfg["tau_tr_ms"] = "4.0"
            cfg["t_be"] = "80"
            cfg["t_min_duty"] = "80"
            cfg["workload"] = "sensing"
            hw_cfg = os.path.join(td, "hw_testdev.cfg")
            with open(hw_cfg, "w") as fh:
                for k, v in cfg.items():
                    fh.write(f"{k} {v}\n")
            out_txt = os.path.join(td, "report.txt")
            proc = run_cmd([sys.executable, os.path.join(HW_DIR, "calibrate_and_verify.py"),
                            hw_cfg, "--runs", "1", "--json", "--out", out_txt])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rep = json.loads(proc.stdout)
            self.assertEqual(rep["workload"], "sensing")
            self.assertEqual(rep["n_traces"], 1)
            changed = {r["key"] for r in rep["param_comparison"] if r["changed"]}
            self.assertTrue({"p_idle_mw", "p_sleep_mw", "e_tr_mj", "tau_tr_ms",
                             "t_be", "t_min_duty"} <= changed, changed)
            conds = {r["condition"] for r in rep["sim_comparison"]}
            self.assertEqual(conds, {"baseline", "fixed", "fixed_tbe", "lr", "uatimer"})
            self.assertIn("modeled", rep["note"].lower())
            with open(out_txt) as fh:
                self.assertIn("MODELED", fh.read())

    def test_cli_with_extracted_fixture_config(self):
        if not os.path.exists(SIMULATE):
            raise AssertionError("build/uatimer_simulate missing; build first: make all")
        with tempfile.TemporaryDirectory() as td:
            log = os.path.join(td, "fixture.csv")
            make_power_fixture(log, fmt="ms_power", cycles=2)
            hw_cfg = os.path.join(td, "hw_fixture.cfg")
            proc = run_cmd([sys.executable, os.path.join(HW_DIR, "extract_scalars.py"),
                            log, "--device", "fixture", "--workload", "sensing",
                            "--out", hw_cfg, "--quiet"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            proc = run_cmd([sys.executable, os.path.join(HW_DIR, "calibrate_and_verify.py"),
                            hw_cfg, "--runs", "1"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("parameters", proc.stdout.lower())
            self.assertIn("MODELED", proc.stdout)
            self.assertIn("uatimer", proc.stdout)


class TestShellScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(REALTIME):
            raise AssertionError("build/uatimer_realtime missing; build first: make all")

    def test_linux_os_baseline_script_graceful(self):
        script = os.path.join(HW_DIR, "run_linux_os_baseline.sh")
        self.assertTrue(os.path.exists(script))
        with tempfile.TemporaryDirectory() as td:
            trace = os.path.join(td, "tiny.trace")
            write_tiny_trace(trace)
            outdir = os.path.join(td, "out")
            proc = run_cmd(["bash", script, "--trace", trace,
                            "--config", os.path.join(ROOT, "config", "sim_web.cfg"),
                            "--time-scale", "0.01", "--max-events", "6",
                            "--governors", "teo", "--no-governor-switch",
                            "--outdir", outdir])
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue(os.path.exists(os.path.join(outdir, "env.txt")))
            combined = os.path.join(outdir, "linux_os_baseline_summary.csv")
            self.assertTrue(os.path.exists(combined))
            with open(combined, newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 6)
            self.assertEqual({r["policy"] for r in rows},
                             {"baseline", "fixed3", "fixed5", "fixed_tbe", "lr", "uatimer"})
            for r in rows:
                self.assertEqual(int(r["events"]), 6)
                self.assertIn(r["rapl_available"], ("0", "1"))
                self.assertIn(r["cpuidle_available"], ("0", "1"))
            with open(os.path.join(outdir, "env.txt")) as fh:
                env_txt = fh.read()
            self.assertIn("time_scale: 0.01", env_txt)

    def test_android_adb_missing_adb_message(self):
        script = os.path.join(HW_DIR, "run_android_adb.sh")
        with tempfile.TemporaryDirectory() as td:
            trace = os.path.join(td, "tiny.trace")
            write_tiny_trace(trace)
            env = dict(os.environ)
            env["ADB"] = "definitely-not-adb-xyz"
            proc = run_cmd(["bash", script, "--trace", trace, "--max-events", "2",
                            "--outdir", os.path.join(td, "out")], env=env)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("adb", proc.stderr.lower())
            self.assertIn("platform-tools", proc.stderr.lower())

    def test_android_adb_no_device_message(self):
        script = os.path.join(HW_DIR, "run_android_adb.sh")
        with tempfile.TemporaryDirectory() as td:
            trace = os.path.join(td, "tiny.trace")
            write_tiny_trace(trace)
            mock = os.path.join(td, "adb")
            with open(mock, "w") as fh:
                fh.write("#!/usr/bin/env bash\n"
                         "if [ \"${1:-}\" = \"devices\" ]; then "
                         "printf 'List of devices attached\\n\\n'; exit 0; fi\n"
                         "exit 0\n")
            os.chmod(mock, os.stat(mock).st_mode | stat.S_IEXEC)
            env = dict(os.environ)
            env["ADB"] = mock
            proc = run_cmd(["bash", script, "--trace", trace, "--max-events", "2",
                            "--outdir", os.path.join(td, "out")], env=env)
            self.assertEqual(proc.returncode, 3, proc.stderr + proc.stdout)
            self.assertIn("no android device", proc.stderr.lower())

    def test_android_adb_mock_device_flow(self):
        script = os.path.join(HW_DIR, "run_android_adb.sh")
        with tempfile.TemporaryDirectory() as td:
            trace = os.path.join(td, "tiny.trace")
            write_tiny_trace(trace)
            mock = os.path.join(td, "adb")
            mock_src = r"""#!/usr/bin/env bash
cmd="$*"
case "$cmd" in
  *start-server*) exit 0 ;;
  *devices*) printf 'List of devices attached\nMOCKDEV123\tdevice\n\n'; exit 0 ;;
  *" shell "*)
    sh_args="${cmd#* shell }"
    case "$sh_args" in
      *getprop*model*) echo "MockPhone X";;
      *getprop*release*) echo "14";;
      *getprop*) echo "mock";;
      *dumpsys*battery*) printf '  level: 85\n  status: 1\n';;
      *dumpsys*deviceidle*) printf '  mState=ACTIVE\n  mLightState=IDLE\n';;
      *dumpsys*power*) printf '  mWakefulness=Awake\n';;
      *uname*) echo "Linux mockphone 6.1.0";;
      *input*) exit 0;;
      *cpuidle*) echo "/sys/state0/name=POLL";;
      *power_supply*) printf '500000\n4000000\n';;
      *) exit 0;;
    esac
    exit 0 ;;
esac
exit 0
"""
            with open(mock, "w") as fh:
                fh.write(mock_src)
            os.chmod(mock, os.stat(mock).st_mode | stat.S_IEXEC)
            outdir = os.path.join(td, "out")
            env = dict(os.environ)
            env["ADB"] = mock
            proc = run_cmd(["bash", script, "--trace", trace,
                            "--time-scale", "0.001", "--max-events", "3",
                            "--tap-x", "100", "--tap-y", "200",
                            "--outdir", outdir], env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue(os.path.exists(os.path.join(outdir, "android_events.csv")))
            with open(os.path.join(outdir, "android_events.csv"), newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 3)
            for r in rows:
                float(r["send_jitter_us"])
                float(r["adb_latency_ms"])
                self.assertEqual(r["battery_level"], "85")
                self.assertEqual(r["wakefulness"], "Awake")
                self.assertEqual(r["doze_state"], "ACTIVE")
            with open(os.path.join(outdir, "device_state_timeline.csv"), newline="") as fh:
                tl = list(csv.DictReader(fh))
            self.assertGreaterEqual(len(tl), 2)
            with open(os.path.join(outdir, "device_info.txt")) as fh:
                info = fh.read()
            self.assertIn("MockPhone X", info)
            with open(os.path.join(outdir, "android_replay_summary.txt")) as fh:
                summary = fh.read()
            self.assertIn("sends_ok: 3", summary)
            self.assertIn("sends_failed: 0", summary)
            self.assertTrue(os.path.exists(os.path.join(outdir, "dumpsys_deviceidle_before.txt")))
            self.assertTrue(os.path.exists(os.path.join(outdir, "dumpsys_deviceidle_after.txt")))


class TestOsTestbedResults(unittest.TestCase):
    def test_committed_linux_os_testbed_csv_verifies(self):
        csv_path = os.path.join(ROOT, "results", "linux_os_testbed.csv")
        self.assertTrue(os.path.exists(csv_path))
        proc = run_cmd([sys.executable, os.path.join(HW_DIR, "verify_os_testbed.py"),
                        csv_path])
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn("OK: linux OS testbed results verified", proc.stdout)
        with open(csv_path, newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 18)
        self.assertEqual({r["workload"] for r in rows}, {"web", "arvr", "sensing"})
        self.assertEqual({r["policy"] for r in rows},
                         {"baseline", "fixed3", "fixed5", "fixed_tbe", "lr", "uatimer"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
