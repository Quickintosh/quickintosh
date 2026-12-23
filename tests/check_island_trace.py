"""What the Island decides, step by step, for demos, tasks, timers, calls, screenshots and notifications.

Every value each one takes is recorded in order. They are the inputs of its springs, so equal traces mean equal motion."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
EXPECTED = Path(__file__).with_name("fixtures") / "island-trace.json"
HUB = {
    "kind": "kind", "left": "leftKind", "flash": "flashKind", "glyph": "flashGlyph", "text": "flashText", "fraction": "flashFraction",
    "stacked": "stacked", "demo": "demos.demo", "demoKind": "demos.demoKind", "demoWide": "demos.demoWide",
    "call": "callState", "caller": "calls.call?.name", "callIcon": "calls.callIconUrl",
    "task": "terminal.taskShown", "taskLong": "terminal.taskLong", "taskResult": "terminal.taskResult", "taskGlyph": "terminal.taskGlyph", "taskLine": "terminal.taskLine",
    "cmd": "terminal.cmd", "notif": "notices.notifSummary", "body": "notices.notifBody", "app": "notices.notifApp", "notifCount": "notices.notifCount",
    "messages": "notices.notifMsgs", "critical": "notices.notifCritical", "total": "notices.notifTotal", "index": "notices.notifIndex", "live": "notices.notifLive !== null",
    "sky": "skyInfo.kind", "shot": "shotPath", "bt": "btOn",
}
WINDOW = {
    "bigEvent": "win.bigEvent", "wideKind": "win.wideKind", "wide": "win.wide", "forced": "win.forced", "ringing": "win.ringing",
    "tint": "String(win.tint)", "open": "[morph.target, morph.response, morph.damping, morph.closeMs]",
    "pill": "pillWidth.target", "tall": "[wideTall.target, wideTall.response, wideTall.damping]",
    "span": "[wideSpan.target, wideSpan.response, wideSpan.damping]", "headline": "body.headline", "bodyFraction": "body.fraction",
}
SETTLED = {"tint"}  # Fades: only where it ends is comparable.
CALLS = {"demo call", "end of call", "call", "accept", "hang up", "second call", "decline", "stop"}  # Their tint waits for an icon to load.
PROBE = """
    readonly property string probed: JSON.stringify({%s})
    property string printed: ""
    function printProbe() { if (probed !== printed) { printed = probed; console.log("ISLAND " + probed) } }
    onProbedChanged: Qt.callLater(printProbe)
    Component.onCompleted: printProbe()
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class IslandTrace(unittest.TestCase):
    maxDiff = None

    def ipc(self, *command):
        return subprocess.run([QS, "-p", self.source, "ipc", "call", *command], capture_output=True, text=True, timeout=20).stdout.strip()

    def island(self, *command):
        return self.ipc("island", *map(str, command))

    def notify(self, app, title, body, replaces=0, urgency=1):
        answer = subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications", "--object-path",
            "/org/freedesktop/Notifications", "--method", "org.freedesktop.Notifications.Notify", app, str(replaces), "", title, body, "[]",
            "{'urgency': <byte %d>}" % urgency, "4000"], capture_output=True, text=True, timeout=10)
        self.assertEqual(answer.returncode, 0, answer.stderr)
        return int(re.search(r"uint32 (\d+)", answer.stdout)[1])

    def scenarios(self):
        for kind in self.island("demo", "list").split("|")[0].split():
            yield "demo " + kind, lambda: self.island("demo", kind), 3.5
            yield "end of " + kind, lambda: self.island("demo", "stop"), 4 if "task" in kind else 2
        yield "short task", lambda: (self.island("begin", "a", "", "git status"), time.sleep(.3), self.island("end", "a", 0, 1, "", "git status")), 2
        yield "task", lambda: self.island("begin", "b", "", "sudo pacman -S foot"), 3
        yield "second task", lambda: self.island("begin", "c", "", "pytest -q"), 2
        yield "one ends", lambda: self.island("end", "b", 0, 12, "", "sudo  pacman -S foot"), 7
        yield "the other fails", lambda: self.island("end", "c", 2, 3, "", "pytest -q"), 7
        yield "interrupted", lambda: (self.island("begin", "d", "", "docker ps"), time.sleep(1.6), self.island("end", "d", 130, 40, "", "docker ps")), 3
        yield "quick command", lambda: self.island("cmd", 0, 4, "ls"), 2
        yield "long command", lambda: self.island("cmd", 0, 3725, "make " + "x" * 60), 7
        yield "done", lambda: self.island("done", "Finished"), 1
        yield "then fail", lambda: self.island("fail", "Broken"), 7
        yield "timer", lambda: self.island("timer", 4, "Tea"), 2
        yield "timer rings", lambda: None, 6
        yield "timer off", lambda: self.island("untimer", 1), 4
        yield "call", lambda: self.island("demo", "call"), 2
        yield "accept", lambda: self.island("call", "accept"), 3.5
        yield "hang up", lambda: self.island("call", "end"), 3
        yield "second call", lambda: self.island("demo", "call"), 2
        yield "decline", lambda: self.island("call", "decline"), 3
        yield "stop", lambda: self.island("demo", "stop"), 2
        yield "screenshot", lambda: self.island("shot", self.source + "/rosa/assets/grain.png"), 7
        yield "notification", lambda: setattr(self, "first", self.notify("Mail", "Alex", "One")), 2
        yield "same sender", lambda: self.notify("Mail", "Alex", "Two"), 2
        yield "replaced", lambda: self.notify("Mail", "Alex", "One, corrected", self.first), 2
        yield "burst", lambda: [self.notify("Chat", f"Person {n}", "Hello") for n in range(6)], 3
        yield "urgent", lambda: self.notify("System", "Battery", "Low", urgency=2), 9
        yield "pinned", lambda: self.island("pin", "true"), 2
        yield "unpinned", lambda: self.island("pin", "false"), 2

    def test_recorded_decisions(self):
        with tempfile.TemporaryDirectory() as directory, (OUTPUT / "shell.log").open("w") as log:
            settings = Path(directory, "home/.config/quickintosh/core/settings-preferences.json")
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({"notifications": {"placement": "island"}}))
            os.environ["HOME"] = directory + "/home"
            os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={directory}/bus"
            bus = subprocess.Popen(["dbus-daemon", "--session", "--nofork", f"--address=unix:path={directory}/bus"])
            self.addCleanup(bus.wait, 10)
            self.addCleanup(bus.terminate)
            self.source = shutil.copytree(SOURCE, directory + "/shell", symlinks=True)
            window = Path(self.source, "rosa/overlays/IslandWindow.qml")
            for path in (window.parent, window):
                path.chmod(0o755)
            text = window.read_text()
            fields = [f"{name}: win.hub.{value}" for name, value in HUB.items()] + [f"{name}: {value}" for name, value in WINDOW.items()]
            end = text.rindex("}")
            window.write_text(text[:end] + PROBE % ", ".join(fields) + "}\n")
            shell = subprocess.Popen([QS, "-p", self.source], stdout=log, stderr=log)
            path = OUTPUT / "shell.log"
            try:
                deadline = time.monotonic() + 60
                while not self.island("demo", "list") and time.monotonic() < deadline:
                    self.assertIsNone(shell.poll(), "The shell ended")
                    time.sleep(.5)
                time.sleep(8)  # Delayed services and the first idle Island.
                trace, state, read = {}, {}, 0
                for name, act, seconds in self.scenarios():
                    act()
                    time.sleep(seconds)
                    lines = [line.partition("ISLAND ")[2] for line in path.read_text().splitlines() if "ISLAND {" in line]
                    changes = {}
                    for line in lines[read:]:
                        now = json.loads(line.replace(self.source, "SHELL"))
                        for key, value in now.items():
                            if state.get(key, "") != value:
                                changes.setdefault(key, []).append(value)
                        state = now
                    read = len(lines)
                    trace[name] = {key: values[-1:] if key in SETTLED else values for key, values in sorted(changes.items())
                                   if key != "tint" or name not in CALLS}
            finally:
                shell.terminate()
                shell.wait(20)
        (OUTPUT / "trace.json").write_text(json.dumps(trace, indent=1, ensure_ascii=False) + "\n")
        self.assertEqual(trace, json.loads(EXPECTED.read_text()))


if __name__ == "__main__":
    unittest.main()
