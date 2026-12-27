"""Run with python -m unittest test_session_logs. No game or live settings needed."""
import os
import tempfile
import unittest
from unittest.mock import patch

# Isolate the tuner's first-import migration from any existing installation.
with tempfile.TemporaryDirectory() as home, patch.dict(os.environ, LOCALAPPDATA=home):
    from sammich_tuner import parse_launcher_log


class SessionLogTests(unittest.TestCase):
    def test_terminal_styles_do_not_hide_performance_fields(self):
        def session(host, eq):
            return parse_launcher_log("\n".join([
                "[launcher] Play • vodka.exe",
                "[stderr] 2026-01-01T12:00:00Z INFO starting",
                f"[stderr] 2026-01-01T12:04:00Z INFO {host} 40.0 fps, 25.0 ms/frame, 2200 draws/frame",
                f"[stderr] 2026-01-01T12:04:01Z INFO card_mb{eq}8040 budget_mb{eq}12100",
                "[stderr] 2026-01-01T12:04:02Z WARN hitch: frame interval exceeded threshold "
                f"dt_ms{eq}320.5 pso_wait_ms{eq}300.0",
                "[launcher] Play finished",
            ]))[0]

        plain = session("larp_gpu::host:", "=")
        styled = session("\x1b[2mlarp_gpu::host\x1b[0m\x1b[2m:\x1b[0m", "\x1b[0m\x1b[2m=\x1b[0m")
        self.assertEqual(plain["fps_median"], 40.0)
        self.assertEqual(plain["vram_peak_mb"], 8040)
        self.assertEqual(plain["hitch_worst_ms"], 320.5)
        self.assertEqual(plain["compile_hitches_warm"], 1)
        self.assertEqual(styled, plain)
