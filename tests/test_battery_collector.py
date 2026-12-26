"""Run the packaged collector with synthetic UPower and Hyprland responses."""
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest


class Collector(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        root = Path(folder.name)
        self.addCleanup(folder.cleanup)
        self.history = root / "history.csv"
        self.env = dict(os.environ, HOME=str(root), PATH=str(root) + ":" + os.environ["PATH"])
        self.source = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))
        for name, program in {
            "upower": '''case "$1" in
            -e) printf '%s\\n' /devices/line_power_AC "$DEVICE" /devices/mouse ;;
            -i) test "$2" = /devices/battery_BAT0 || exit 1
                printf '  state:  %s\\n  percentage:  %s%%\\n' "$STATE" "$PERCENT" ;;
            esac''',
            "hyprctl": 'echo "$MONITORS"',
        }.items():
            tool = root / name
            tool.write_text("#!/bin/sh\n" + program + "\n")
            tool.chmod(0o700)

    def collect(self, **options):
        command = self.source / "tools/battery-history/collect.sh"
        args = ["bash", command]
        defaults = dict(DEVICE="/devices/battery_BAT0", STATE="discharging",
                        PERCENT="81.5", MONITORS='[{"dpmsStatus":false}]')
        subprocess.run([*args, self.history], env=self.env | defaults | options, timeout=5, check=True)

    def test_screen_and_percent(self):
        self.collect()
        self.collect(STATE="charging", MONITORS='[{"dpmsStatus":false},{"dpmsStatus":true}]')
        self.collect(MONITORS="unavailable")
        header, *rows = self.history.read_text().splitlines()
        self.assertEqual(header, "timestamp,percent,state,screen_on")
        self.assertEqual([line.split(",", 1)[1] for line in rows],
                         ["81,discharging,0", "81,charging,1", "81,discharging,1"])

    def test_upgrade_and_expiration(self):
        now = int(time.time())
        self.history.write_text(f"timestamp,percent,state\n{now-864001},4,charging\n{now-3600},99,charging\n")
        self.collect()
        header, prior, latest = self.history.read_text().splitlines()
        self.assertEqual(header, "timestamp,percent,state,screen_on")
        self.assertEqual(prior, f"{now-3600},99,charging,1")
        self.assertTrue(latest.endswith(",81,discharging,0"))

    def test_missing_percentage_preserves_history(self):
        self.history.write_text("timestamp,percent,state\n")
        self.collect(PERCENT="unavailable")
        self.assertEqual(self.history.read_text(), "timestamp,percent,state\n")

    def test_without_battery(self):
        self.collect(DEVICE="")
        self.assertFalse(self.history.exists())


if __name__ == "__main__":
    unittest.main()
