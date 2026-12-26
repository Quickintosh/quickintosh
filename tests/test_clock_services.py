"""Exercise the clock services in a private shell, without accessing audio or user configuration."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SERVICES = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src")) / "services"


@unittest.skipUnless(qml.QS, "Quickshell required")
class ClockServices(unittest.TestCase):
    def test_clock_transitions(self):
        with tempfile.TemporaryDirectory(prefix="qi-clocks-") as tmp:
            home = Path(tmp)
            (home/".config/quickintosh/core").mkdir(parents=True)
            services = home/"services"
            services.mkdir()
            names = ["AlarmState", "TimerState", "StopwatchState", "PomodoroState"]
            manifest = []
            for name in names:
                manifest.append(f"singleton {name} {name}.qml")
                (services/f"{name}.qml").write_bytes((SERVICES/f"{name}.qml").read_bytes())
            for path in SERVICES.glob("Clock*.qml"):
                manifest.append(f"{path.stem} {path.name}")
                (services/path.name).write_bytes(path.read_bytes())
            (services/"qmldir").write_text("\n".join(manifest)+"\n")
            for name in ("canberra-gtk-play", "paplay"):
                stub = home/name
                stub.write_text("#!/bin/sh\necho \"$@\" >> \"$HOME/events\"\n")
                stub.chmod(0o700)
            with patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp+"/.config",
                            XDG_CACHE_HOME=tmp+"/.cache", XDG_STATE_HOME=tmp+"/.state",
                            DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent",
                            PATH=tmp+":"+os.environ["PATH"]):
                output = qml.Interface.run_qml(self, tmp, SCENARIO)
            self.assertIn("CLOCK_TRANSITIONS_OK", output)
            self.assertNotIn("CLOCK_FAIL", output)
            self.assertNotIn("Binding loop", output)
            events = (home / "events").read_text().splitlines()
            self.assertEqual(events.count("-i complete"), 2)
            if (SERVICES / "ClockCountdown.qml").exists():
                self.assertEqual(events.count("-i alarm-clock-elapsed"), 1)
                saved = json.loads((home / ".config/quickintosh/core/alarms.json").read_text())
                self.assertEqual([item["enabled"] for item in saved["list"]], [False, True, True, True])


SCENARIO = """
import QtQuick
import Quickshell
import qs.services

Scope {
    property int step: 0
    property double frozen: 0
    function check(ok, name) {
        if (!ok) { console.error("CLOCK_FAIL", name); Qt.exit(1) }
    }
    Timer {
        interval: 200; repeat: true; running: true
        onTriggered: {
            switch (step++) {
            case 0:
                check(StopwatchState.formatElapsed(3599999) === "59:59.99", "centiseconds")
                check(StopwatchState.formatElapsed(3600123) === "01:00:00", "hour")
                check(TimerState.formatRemaining(59999) === "1:00", "round up")
                check(TimerState.formatRemaining(3600001) === "1:00:01", "long timer")
                check(PomodoroState.remainingMs === 1500000, "default focus")
                AlarmState.addAlarm((new Date().getHours() + 1) % 24, 15, "test", [1, 4])
                StopwatchState.start()
                TimerState.start(60000)
                PomodoroState.start()
                break
            case 1:
                check(AlarmState.alarms.length === 1, "alarm added")
                const id = AlarmState.alarms[0].id
                AlarmState.setAlarmEnabled(id, false)
                check(!AlarmState.alarms[0].enabled, "alarm disabled")
                AlarmState.removeAlarm(id)
                StopwatchState.toggle()
                frozen = StopwatchState.elapsedMs
                check(frozen > 0 && !StopwatchState.running, "stop")
                TimerState.pause()
                check(!TimerState.running && TimerState.remainingMs < 60000, "pause")
                PomodoroState.pause()
                check(PomodoroState.remainingMs < 1500000, "pause focus")
                break
            case 2:
                check(!AlarmState.alarms.length, "alarm removed")
                check(frozen === StopwatchState.elapsedMs, "paused elapsed")
                StopwatchState.toggle()
                TimerState.resume()
                check(TimerState.running && TimerState.remainingMs > 0, "resume")
                TimerState.cancel()
                check(!TimerState.running && !TimerState.totalMs, "cancel")
                PomodoroState.cyclesBeforeLongBreak = 1
                PomodoroState.skip()
                check(PomodoroState.phase === "longBreak" && PomodoroState.remainingMs === 900000, "long break")
                PomodoroState.reset()
                check(PomodoroState.phase === "work" && !PomodoroState.cyclesCompleted, "reset focus")
                break
            case 3:
                check(StopwatchState.elapsedMs > frozen, "continued")
                StopwatchState.reset()
                check(!StopwatchState.elapsedMs && !StopwatchState.running, "reset")
                TimerState.start(50)
                break
            case 7:
                check(TimerState.firing && !TimerState.running && !TimerState.remainingMs, "fire once")
                TimerState.dismissFiring()
                check(!TimerState.firing && !TimerState.totalMs, "dismiss")
                // Only the new scheduler accepts a specific date for deterministic tests.
                if (typeof AlarmState.checkDue === "function") {
                    const hour = (new Date().getHours() + 1) % 24
                    AlarmState.addAlarm(hour, 15, "once", [])
                    AlarmState.addAlarm(hour, 15, "other weekday", [2])
                    AlarmState.addAlarm(hour, 15, "Monday", [1])
                    check(new Set(AlarmState.alarms.map(a => a.id)).size === 3, "unique alarm ids")
                    AlarmState.checkDue(new Date(2026, 0, 5, hour, 15))
                    check(!AlarmState.alarms[0].enabled && AlarmState.alarms[2].enabled, "repeat policy")
                    check(AlarmState.firingAlarmId === AlarmState.alarms[2].id, "last due")
                    AlarmState.snoozeFiringAlarm(9)
                    check(!AlarmState.firingAlarmId && AlarmState.alarms.length === 4, "snooze")
                }
                break
            case 10:
                console.log("CLOCK_TRANSITIONS_OK")
                Qt.quit()
            }
        }
    }
}
"""

if __name__ == "__main__":
    unittest.main()
