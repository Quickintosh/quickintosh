"""Every control of Control Center: its place, how the panels grow out of the tiles frame by frame,
what a controller and a screen reader find, and what a click does.

tests/control_center.json is a recording of the desktop, oddities included: Night Shift and the hotspot stay
visible under a panel, the hotspot is out of a controller's reach, and the stopwatch jumps back to its column
as it closes. The test leaves a new recording beside its log."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
EXPECTED = Path(__file__).with_name("control_center.json")
PLACES = {
    "wifiWidget": (0, 0), "musicWidget": (2, 0), "btWidget": (0, 1), "adWidget": (1, 1), "focusWidget": (0, 2),
    "stageManagerWidget": (2, 2), "mirrorWidget": (3, 2), "displayWidget": (0, 3), "volumeWidget": (0, 4),
    "darkWidget": (0, 5), "calcWidget": (1, 5), "timerWidget": (2, 5), "shareWidget": (3, 5), "alarmWidget": (0, 6),
    "stopwatchWidget": (1, 6), "stageWidget": (2, 6), "gameModeWidget": (3, 6), "controllersWidget": (0, 7),
    "keepAwakeWidget": (1, 7), "nightShiftWidget": (2, 7), "hotspotWidget": (3, 7), "workspacesWidget": (0, 8),
    "extra_clipboard": (2, 8), "extra_notifications": (3, 8), "extra_microphone": (0, 9), "extra_ocr": (1, 9),
    "extra_color": (2, 9), "extra_wallpaper": (3, 9), "extra_settings": (0, 10), "extra_quicknote": (1, 10),
}
PANELS = {"wifiOpened": "wifiWidget", "btOpened": "btWidget", "themeOpened": "darkWidget", "playerExpanded": "musicWidget",
          "timerOpened": "timerWidget", "alarmOpened": "alarmWidget", "stopwatchOpened": "stopwatchWidget"}
COMMANDS = ["quickintosh", "quickintosh-calculator", "localsend_app", "quickshell"]
PROBE = """
import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs as PadUI
import qs.services
import qs.ui.topbar.statusarea.notifcenter
import qs.ui.topbar.statusarea.controlcenter

ShellRoot {
    id: qa
    ControlCenter { id: cc; onClosing: opened = false }
    TestCase { id: pointer; when: false }
    PadUI.SpatialFocus { id: focus; enabled: false }
    readonly property var panels: %s
    property Item content: null
    property string panel: ""
    property var frames: []
    property int left: 0

    function round(value) { return Math.round(value * 100) / 100 }
    function walk(item, visit) { visit(item); for (const child of item.children) walk(child, visit) }
    function named(name) { let hit = null; walk(cc.qaWindow.contentItem, item => { if (item.objectName === name) hit = item }); return hit }
    function tiles() { return content.children.filter(item => item.widgetId) }
    function tile(id) { return tiles().find(item => item.widgetId === id) }
    function place(item) { return [item.x, item.y, item.width, item.height, item.radius, item.opacity, item.z].map(round) }
    function sample() {
        const fan = named("appearance-surface").parent
        frames.push({ tile: place(tile(panels[panel])), calculator: round(tile("calcWidget").opacity), nightShift: round(tile("nightShiftWidget").opacity),
                      height: round(content.height), themes: round(fan.opacity) })
    }
    FrameAnimation {
        running: qa.left > 0
        onTriggered: {
            if (!qa.frames.length) cc[qa.panel] = !cc[qa.panel]
            qa.sample()
            qa.left--
        }
    }
    IpcHandler {
        target: "qa"
        function ready(): bool {
            if (!cc.qaWindow || !ShellConfig.ready) return false
            qa.content = qa.named("control-item-calcWidget")?.parent ?? null
            return !!qa.content
        }
        function open(): void {
            for (const name in qa.panels) cc[name] = false
            cc.controllerExpanded = ControlCatalog.galleryOpen = WorkspaceOverviewState.opened = false
            cc.opened = true
        }
        function still(): void { SettingsPreferences.accessibility.reduceMotion = true }
        function turn(panel: string): void { qa.panel = panel; qa.frames = []; qa.left = 41 }
        function turned(): string { return qa.left ? "null" : JSON.stringify(qa.frames.filter((frame, index) => index %% 4 === 0)) }
        function places(): string { return JSON.stringify(qa.tiles().map(item => [item.widgetId].concat(qa.place(item)))) }
        function reached(): string {
            focus.scope = qa.content
            return JSON.stringify(focus.targets().map(item => { const p = item.mapToItem(qa.content, 0, 0); return [p.x, p.y, item.width, item.height].map(qa.round).join(" ") }))
        }
        function spoken(): string {
            const names = []
            qa.walk(qa.content, item => { if (item.visible && item.Accessible.name) names.push([item.Accessible.name, item.Accessible.role]) })
            return JSON.stringify(names)
        }
        function click(id: string): void { const item = qa.tile(id); pointer.mouseClick(item, item.width / 2, 8) }
        function hold(id: string): void { const item = qa.tile(id); pointer.mousePress(item, item.width / 2, 8) }
        function release(id: string): void { const item = qa.tile(id); pointer.mouseRelease(item, item.width / 2, 8) }
        function state(): string {
            const on = { "Control Center": cc.opened, "controllers": cc.controllerExpanded, "stage manager": StageManagerState.enabled, "focus": NotifService.dndEnabled,
                         "workspaces": WorkspaceOverviewState.opened, "keep awake": KeepAwake.enabled, "night shift": NightShift.enabled, "game mode": GameMode.enabled }
            for (const name in qa.panels) on[name] = cc[name]
            return JSON.stringify(Object.keys(on).filter(name => on[name]))
        }
    }
}
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class ControlCenter(unittest.TestCase):
    maxDiff = None

    def ipc(self, *command):
        result = subprocess.run([QS, "-p", self.shell, "ipc", "call", "qa", *command], env=self.environment, capture_output=True, text=True, timeout=30)
        return result.stdout.strip() if result.returncode == 0 else None

    def value(self, *command):
        answer = self.ipc(*command)
        self.assertTrue(answer, command)
        return json.loads(answer)

    def turn(self, panel):
        self.ipc("turn", panel)
        deadline = time.monotonic() + 30
        while (frames := self.value("turned")) is None:
            self.assertLess(time.monotonic(), deadline, panel)
            time.sleep(.05)
        return frames

    def outcome(self, act):
        self.ipc("open")
        time.sleep(.2)
        self.calls.write_text("")
        before = self.value("state")
        act()
        time.sleep(.25)
        after = self.value("state")
        return {"on": sorted(set(after) - set(before)), "off": sorted(set(before) - set(after)), "ran": self.calls.read_text().splitlines()}

    def prepare(self, directory):
        self.shell = shutil.copytree(SOURCE, directory / "shell", symlinks=True)
        folder = self.shell / "ui/topbar/statusarea/controlcenter"
        source = folder / "ControlCenter.qml"
        for path in (self.shell, self.shell / "shell.qml", folder, source):
            path.chmod(0o755)
        text = source.read_text()
        for line, added in (("    id: root\n", "    property var qaWindow: null\n"),
                            ("                id: ccWindow\n", "                Component.onCompleted: root.qaWindow = ccWindow\n")):
            self.assertIn(line, text)
            text = text.replace(line, line + added, 1)
        source.write_text(text)
        (self.shell / "shell.qml").write_text(PROBE % json.dumps(PANELS))

        programs = directory / "programs"
        programs.mkdir()
        self.calls = directory / "calls"
        for name in COMMANDS:
            (programs / name).write_text(f'#!/bin/sh\necho {name} "$@" | sed "s#{self.shell}#SHELL#g" >> {self.calls}\n')
            (programs / name).chmod(0o755)
        config = Path(os.environ["XDG_CONFIG_HOME"], "quickintosh")
        config.mkdir(parents=True, exist_ok=True)
        items = [{"type": name, "uid": name, "x": x, "y": y} for name, (x, y) in PLACES.items()]
        (config / "shell-config.json").write_text(json.dumps({"glass": {"captureWindows": False}, "controlCenter": {"keepAwakeSeeded": True, "items": items}}))
        # Animations and timers advance by one frame's worth of time per frame, however slow the machine is.
        self.environment = {**os.environ, "PATH": f"{programs}:{os.environ['PATH']}", "QSG_FIXED_ANIMATION_STEP": "1"}

    def record(self):
        recording = {}
        self.ipc("open")
        time.sleep(2)
        recording["places"] = self.value("places")
        recording["a controller reaches"] = self.value("reached")
        recording["spoken"] = self.value("spoken")
        for panel in PANELS:
            for step in ("opening", "closing"):
                recording[f"{panel} {step}"] = self.turn(panel)
                time.sleep(1)
        self.ipc("still")
        for name in PLACES:
            recording[f"click {name}"] = self.outcome(lambda: self.ipc("click", name))
            if recording[f"click {name}"]["on"]:  # Leave every switch off again.
                self.outcome(lambda: self.ipc("click", name))
        for name in ("wifiWidget", "btWidget"):
            def hold():
                self.ipc("hold", name)
                time.sleep(.6)
                self.ipc("release", name)
            recording[f"hold {name}"] = self.outcome(hold)
        return recording

    def test_recording(self):
        with tempfile.TemporaryDirectory() as directory, (OUTPUT / "shell.log").open("w") as log:
            self.prepare(Path(directory))
            process = subprocess.Popen([QS, "-p", self.shell], env=self.environment, stdout=log, stderr=log)
            try:
                deadline = time.monotonic() + 60
                while self.ipc("ready") != "true":
                    self.assertIsNone(process.poll(), "The shell ended")
                    self.assertLess(time.monotonic(), deadline, "Control Center did not load")
                    time.sleep(.3)
                time.sleep(3)
                recording = self.record()
            finally:
                process.terminate()
                process.wait(20)
        text = "{\n" + ",\n".join(f" {json.dumps(name)}: {json.dumps(value)}" for name, value in recording.items()) + "\n}\n"
        (OUTPUT / EXPECTED.name).write_text(text)
        expected = json.loads(EXPECTED.read_text())
        self.assertEqual(list(recording), list(expected))
        for name in expected:
            with self.subTest(name):
                self.assertEqual(recording[name], expected[name])


if __name__ == "__main__":
    unittest.main()
