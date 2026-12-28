"""Offline tests for the trace replay/simulation configuration readers."""
import csv
import pathlib
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = pathlib.Path(self.temp.name)
        self.trace = self.directory / "trace.txt"
        self.trace.write_text("5000 3\n5000 3\n", encoding="utf-8")

    def run_program(self, program, cfg):
        return subprocess.run([str(BUILD / program), str(self.trace), str(cfg)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_replay_and_ablation_read_commented_iot_config(self):
        cfg = ROOT / "config/iot.cfg"
        replay = self.run_program("uatimer_replay", cfg)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertIn("lambda=0.700", replay.stdout)
        self.assertIn("t_be=200 t_max=60000", replay.stdout)
        ablate = self.run_program("uatimer_ablate", cfg)
        self.assertEqual(ablate.returncode, 0, ablate.stderr)
        rows = list(csv.DictReader(ablate.stdout.splitlines()))
        fixed = next(r for r in rows if r["condition"] == "A4_fixed_tbe")
        self.assertEqual(int(fixed["sleep_ms"]), 9600)

    def test_missing_explicit_config_is_an_error(self):
        for binary in ("uatimer_replay", "uatimer_ablate"):
            with self.subTest(binary=binary):
                result = self.run_program(binary, self.directory / "missing.cfg")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("open config", result.stderr)

    def test_simulator_ignores_comment_token_count(self):
        original = ROOT / "config/sim_sensing.cfg"
        variant = self.directory / "commented.cfg"
        variant.write_text("#\n" + original.read_text(encoding="utf-8"),
                           encoding="utf-8")
        first = self.run_program("uatimer_simulate", original)
        second = self.run_program("uatimer_simulate", variant)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)


if __name__ == "__main__":
    unittest.main()
