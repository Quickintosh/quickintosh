"""Accounting invariants for cgroup and DRM samples."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / "tools/performance/sample.py"
spec = importlib.util.spec_from_file_location("sample", path)
sample = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sample)


class Accounting(unittest.TestCase):
    def test_shared_client_and_reused_pid(self):
        with tempfile.TemporaryDirectory() as folder:
            proc = Path(folder)
            (proc / "fd").mkdir()
            (proc / "fdinfo").mkdir()
            for fd in ("4", "8"):
                (proc / "fd" / fd).symlink_to("/dev/dri/renderD128")
                (proc / "fdinfo" / fd).write_text(
                    "drm-pdev: gpu0\ndrm-client-id: 35\ndrm-engine-gfx: 500000000 ns\n")
            engines = {}
            sample.drm(proc, engines)
            self.assertEqual(len(engines), 1)
            old = dict(name="worker", pss_kib=100, read_bytes=30, write_bytes=10, rchar=50, wchar=15)
            new = dict(old, pss_kib=10, read_bytes=2)
            data = sample.delta(
                (0, 100, {("1", "10"): old}, dict.fromkeys(engines, 0), []),
                (2_000_000_000, 1000100, {("1", "12"): new}, engines, []))
            self.assertEqual(data["drm_engine_pct"], {"gfx": 25})
            self.assertEqual(data["cpu_one_core_pct"], 50)
            self.assertEqual(data["pss_swap_kib"], 10)
            self.assertEqual(data["survivor_io"]["read_bytes"], 0)
            self.assertEqual((data["joined"], data["left"]), (1, 1))
