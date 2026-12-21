"""Exercise the assembled palette in independent Settings and shell processes."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

QML = """import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot {
    IpcHandler {
        target: "glassQA"
        function mode(name: string): void { Theme.setMode(name) }
        function tint(target: string, value: real): void {
            Theme.setGlassParam(target, "tintAlpha", value)
        }
        function customize(): void {
            Theme.setGlassParam("menus", "blurRadius", 12)
            Theme.setGlassParam("dock", "tintAlpha", .23)
        }
        function option(name: string, enabled: bool): void {
            if (name === "native") SettingsPreferences.input("native-glass:menus:enabled", enabled ? null : false)
            else if (name === "render") RenderingState.options.glassEnabled = enabled
            else SettingsPreferences.accessibility[name] = enabled
        }
        function read(): string {
            return JSON.stringify({
                ready: ShellConfig.ready, mode: Theme.mode, density: MenuBarMetrics.menuDensity,
                tint: Theme.glassValue("menus", "tintAlpha"), global: Theme.glassValue("*", "tintAlpha"),
                alpha: [MenuBarMetrics.menuFill.a, MenuBarMetrics.submenuFill.a, MenuBarMetrics.darkPopupFill.a],
                dock: Theme.glassValue("dock", "tintAlpha"), radius: Theme.glassValue("menus", "blurRadius"),
                custom: Theme.glassOverridden("menus", "tintAlpha"), blur: MenuBarMetrics.blurMenus
            })
        }
    }
}
"""


def main():
    source = Path(os.environ["QUICKINTOSH_TEST_SOURCE"])
    qs = os.environ["QUICKINTOSH_TEST_QS"]
    assert Path.home().is_relative_to("/tmp") and Path(os.environ["XDG_RUNTIME_DIR"]).is_relative_to("/tmp")
    with tempfile.TemporaryDirectory() as tmp:
        processes = {}

        def call(role, *args):
            return sp.check_output([qs, "-p", str(Path(tmp)/role), "ipc", "call", "glassQA", *map(str, args)],
                                   text=True, stderr=sp.DEVNULL, timeout=5)

        def wait(role, check):
            state = None
            for _ in range(100):
                assert processes[role].poll() is None, (Path(tmp)/(role+".log")).read_text()[-1600:]
                try:
                    state = json.loads(call(role, "read"))
                    if state["ready"] and check(state):
                        return state
                except (sp.CalledProcessError, ValueError):
                    pass
                time.sleep(.06)
            raise AssertionError((role, state, (Path(tmp)/(role+".log")).read_text()[-750:]))

        def start(role):
            folder = Path(tmp)/role
            folder.mkdir()
            for child in source.iterdir():
                if child.name != "shell.qml":
                    (folder/child.name).symlink_to(child)
            (folder/"shell.qml").write_text(QML)
            with (Path(tmp)/(role+".log")).open("w") as log:
                processes[role] = sp.Popen([qs, "-p", str(folder)], stdout=log, stderr=log)
            return wait(role, lambda state: True)

        try:
            start("settings")
            start("shell")
            for mode in ("light", "dark", "glass"):
                call("settings", "mode", mode)
                wait("shell", lambda s: s["mode"] == mode)
                last = [0, 0, 0]
                for i in range(5):
                    call("settings", "tint", "*", .225*i)
                    state = wait("shell", lambda s: abs(s["density"] - i/4) < .001)
                    assert all(a > b for a, b in zip(state["alpha"], last)), state
                    assert state["blur"] == (i < 4), state
                    last = state["alpha"]
                assert last == [1, 1, 1]
                print("PASS", mode, "0 / 25 / 50 / 75 / 100%")
            call("settings", "customize")
            call("settings", "tint", "menus", .225)
            wait("shell", lambda s: s["custom"] and s["density"] == .25 and s["global"] == .9)
            call("settings", "tint", "*", .45)
            wait("shell", lambda s: not s["custom"] and s["density"] == .5 and s["dock"] == .23 and s["radius"] == 12)
            for key in ["increaseContrast", "reduceTransparency", "native", "render"]:
                on = key in ("increaseContrast", "reduceTransparency")
                call("shell", "option", key, str(on).lower())
                wait("shell", lambda s: s["alpha"] == [1, 1, 1] and not s["blur"])
                call("shell", "option", key, str(not on).lower())
                wait("shell", lambda s: s["blur"] and s["density"] == .5)
            time.sleep(.4)
            for proc in processes.values():
                proc.terminate()
                proc.wait(timeout=6)
            state = start("restored")
            assert state["density"] == .5 and state["radius"] == 12 and state["dock"] == .23, state
            for log in Path(tmp).glob("*.log"):
                errors = [line for line in log.read_text().splitlines()
                          if any(t in line for t in ["ReferenceError", "TypeError", "Binding loop", "Cannot assign"])]
                assert not errors, errors[:3]
            print("PASS live sync, override, accessibility, persistence")
        finally:
            for proc in processes.values():
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=6)


if __name__ == "__main__":
    main()
