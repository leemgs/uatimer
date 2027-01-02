"""Build and run the tickless-idle + radio-tail wrapper self-test."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")


class RtosPortTest(unittest.TestCase):
    def test_rtos_port_self_test(self):
        os.makedirs(BUILD, exist_ok=True)
        exe = os.path.join(BUILD, "rtos_port_test")
        cmd = [sys.executable, "-m", "ziglang", "cc", "-std=c11", "-O2",
               "-Wall", "-Wextra", "-Werror", "-Iinclude",
               "src/uatimer.c", "src/rtos_port.c", "tools/rtos_port_test.c",
               "-o", exe, "-lm"]
        subprocess.run(cmd, cwd=ROOT, check=True)
        r = subprocess.run([exe], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertIn("rtos_port ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
