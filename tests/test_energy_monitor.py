"""Battery page regression tests. No actual profile or charge limit changes."""
import importlib.util
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / "shell/src"
spec = importlib.util.spec_from_file_location("energy_usage", SOURCE / "tools/energy-usage/sample-processes.py")
energy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(energy)


class EnergyTest(unittest.TestCase):
    def test_group_rank_and_reused_pid(self):
        old = {("a", "1"): ("app", 0, 0), ("b", "1"): ("app", 800, 0)}
        current = {("a", "1"): ("app", energy.TICKS, 60000),
                   ("b", "2"): ("app", 1800, 60000),
                   ("c", "1"): ("other", 0, 90000)}
        with patch.object(energy, "memory", side_effect=lambda p: (90000 if p=="c" else 60000, 0)):
            rows = energy.rank(old, current, 2)
        self.assertEqual([r["name"] for r in rows], ["app", "other"])
        self.assertEqual(rows[0]["cpu"], 50)
        self.assertEqual(rows[0]["rssMb"], 120000/1024)

    def test_pss_cache_and_pruning(self):
        current = {(str(i), "1"): (str(i), 0, i*50000) for i in range(1, 6)}
        cache = {}
        with patch.object(energy, "memory", side_effect=lambda p: (int(p)*50000, 0)) as read:
            for _ in range(2):
                rows = energy.rank({}, current, 1, cache)
                self.assertEqual([r["name"] for r in rows], ["5", "4", "3"])
            self.assertEqual(read.call_count, 3)
            current[("5","1")] = ("5", 1, 300000)
            energy.rank({}, current, 1, cache)
            self.assertEqual(read.call_count, 4)

    @unittest.skipUnless(shutil.which("node"), "requires node")
    def test_history_bins(self):
        script = (SOURCE / "ui/settings/pages/BatteryBuckets.js").read_text() + """
const assert=require('node:assert/strict')
const now=new Date(2026,11,15,12).getTime()
const entries=[60,10,5].map((m,i)=>({timestamp:now/1000-m*60,percent:[90,80,75][i],screenOn:i===1,state:'charging'}))
const hourly=series(entries,now,false), daily=series(entries,now,true)
assert.equal(hourly.charge.length,96)
assert.equal(hourly.charge[95].value,77.5)
assert.equal(hourly.charge[95].charging,true)
assert.equal(hourly.screen[23].value,10)
assert.equal(daily.charge.length,10)
assert.equal(daily.charge[9].value,5)
assert.equal(series([],now,true).available,false)
"""
        subprocess.run(["node","-e",script],check=True)


if __name__ == "__main__":
    unittest.main()
