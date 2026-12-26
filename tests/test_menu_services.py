"""Check the shared menu services against disposable files and a stub installer."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "Quickshell required")
class MenuServices(unittest.TestCase):
    def test_menu_services(self):
        for populated in (False, True):
            with self.subTest(populated=populated), tempfile.TemporaryDirectory() as tmp:
                home = Path(tmp)
                cache = home / ".cache/quickshell/spotlight_todos.json"
                if populated:
                    cache.parent.mkdir(parents=True)
                    cache.write_text('[{"id":15,"done":false,"text":"Original","tag":"test"}]')
                history = home / ".local/share/recently-used.xbel"
                history.parent.mkdir(parents=True)
                history.write_text("""<xbel>
                    <bookmark visited="2026-01-02" href="file:///tmp/older"/>
                    <bookmark href="file:///tmp/a%20b%0A%23&amp;ol%C3%A1"
                              visited="2026-03-01"/>
                    <bookmark href="file:///tmp/newer" visited="2026-01-03"/>
                </xbel>""")
                services = home / "services"
                services.mkdir()
                manifest = []
                for name in ("TasksState", "RecentFiles", "InstallerLauncher", "WorkspaceWatcher", "PowerState"):
                    item = SOURCE / "services" / (name + ".qml")
                    (services / item.name).write_text(item.read_text().replace("@@python@@/bin/python3", sys.executable))
                    manifest.append(f"singleton {name} {item.name}")
                (services / "qmldir").write_text("\n".join(manifest) + "\n")
                (home / "tools").mkdir()
                shutil.copy(SOURCE / "tools/recent_files.py", home / "tools")
                stub = home / "quickshell"
                stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@" "$QUICKINTOSH_INSTALLER_PAGE" > "$HOME/args"\n')
                stub.chmod(0o700)
                with patch.dict(os.environ, HOME=tmp, PATH=tmp + ":" + os.environ["PATH"],
                                XDG_CONFIG_HOME=tmp + "/.config", XDG_DATA_HOME=tmp + "/.local/share",
                                XDG_CACHE_HOME=tmp + "/cache", XDG_STATE_HOME=tmp + "/.state",
                                DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent", HYPRLAND_INSTANCE_SIGNATURE=""):
                    log = qml.Interface.run_qml(self, tmp, SCENARIO.replace("INITIAL", str(int(populated))))
                self.assertIn("MENU_OK", log)
                self.assertNotIn("TypeError", log)
                self.assertNotIn("ReferenceError", log)
                self.assertEqual((home / "args").read_text().splitlines(), ["-p", tmp + "/installer.qml", "test page"])
                saved = json.loads(cache.read_text())
                self.assertEqual(len(saved), 1 + populated)
                self.assertEqual(saved[0]["text"], "Two")
                self.assertTrue(saved[0]["done"])
                if populated:
                    self.assertEqual(saved[-1]["tag"], "test")


SCENARIO = r"""
import QtQuick
import Quickshell
import qs.services

Scope {
    property int changes: 0
    property int stage: 0
    Connections { target: WorkspaceWatcher; function onChanged() { changes++ } }
    function expect(value, label) {
        if (!value) { console.error("FAIL", label); Qt.exit(1) }
    }
    Component.onCompleted: {
        RecentFiles.refresh()
        InstallerLauncher.open("test page")
        for (const name of ["workspace", "activespecialv2", "workspacev2", "activespecial", "workspacev3", "openwindow"])
            WorkspaceWatcher.dispatch({name})
        expect(changes === 4, "workspace filter")
        for (const kind of ["bios", "reboot", "poweroff", "logout"]) {
            PowerState.request(kind)
            expect(PowerState.action === kind, kind)
            PowerState.clear()
        }
        PowerState.request("unknown")
        expect(!PowerState.action, "unsupported action")
    }
    Timer {
        interval: 300; repeat: true; running: true
        onTriggered: {
            if (++stage === 1) {
                expect(TasksState.tasks.length === INITIAL, "existing tasks")
                TasksState.addTask(" ")
                TasksState.addTask("One")
                TasksState.addTask("Two")
                expect(TasksState.pending.length === INITIAL + 2, "added")
                TasksState.toggleTask(TasksState.tasks[0].id)
                TasksState.removeTask(TasksState.tasks[1].id)
            } else if (stage >= 3) {
                expect(TasksState.done.length === 1 && TasksState.pending.length === INITIAL, "partition")
                expect(RecentFiles.files.length === 3, "XBEL")
                expect(RecentFiles.nameOf(RecentFiles.files[0]) === "a b\n#&olá", "escaped name")
                expect(RecentFiles.files[1] === "/tmp/newer", "order")
                console.log("MENU_OK")
                Qt.quit()
            }
        }
    }
}
"""

if __name__ == "__main__":
    unittest.main()
