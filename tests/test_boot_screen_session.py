"""Exercise the launcher's session guard without starting a desktop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile
import unittest


class BootScreenSession(unittest.TestCase):
    def test_only_first_launch_per_compositor_shows_splash(self):
        source = (Path(__file__).resolve().parents[1] / "modules/rice.nix").read_text()
        start = source.index('session="', source.index(' = boot-screen ]; then'))
        guard = source[start:source.index("export QUICKINTOSH_BOOT_QS=", start)]
        guard = guard.replace("''${", "${").replace("${pkgs.coreutils}/bin/mkdir", "mkdir")
        with tempfile.TemporaryDirectory() as runtime:
            def launch(signature):
                result = subprocess.run(
                    ["bash", "-eu", "-c", guard + "echo splash"],
                    env={"XDG_RUNTIME_DIR": runtime, "HYPRLAND_INSTANCE_SIGNATURE": signature},
                    capture_output=True, text=True, check=True,
                )
                return result.stdout.strip()

            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(launch, ["abc_123"] * 8))
            self.assertEqual(results.count("splash"), 1)
            self.assertEqual(launch("abc_123"), "")
            self.assertEqual(launch("abc_456"), "splash")
            self.assertEqual(launch(""), "")
