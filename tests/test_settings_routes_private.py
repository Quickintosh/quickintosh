"""Visit each assembled Settings page on a disposable compositor without changing preferences on the host."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")
QS = os.getenv("QUICKINTOSH_TEST_QS")
RUNTIME = os.getenv("QUICKINTOSH_TEST_PRIVATE_RUNTIME")
SOCKET = os.getenv("QUICKINTOSH_TEST_PRIVATE_WAYLAND")
SIGNATURE = os.getenv("QUICKINTOSH_TEST_PRIVATE_HYPRLAND")


@unittest.skipUnless(all([SOURCE, QS, RUNTIME, SOCKET, SIGNATURE]), "private compositor required")
class SettingsRoutes(unittest.TestCase):
    def test_all_routes(self):
        runtime = Path(RUNTIME).resolve()
        self.assertTrue(runtime.is_relative_to("/tmp"))
        self.assertNotEqual(runtime, Path(os.environ["XDG_RUNTIME_DIR"]).resolve())
        self.assertTrue(SIGNATURE.startswith("quickintosh-"))
        self.assertEqual(SOCKET, Path(SOCKET).name)
        self.assertTrue((runtime / SOCKET).is_socket())
        source = Path(SOURCE)
        pages = [p["id"] for p in json.loads((source / "settingsapp/catalog.json").read_text())]
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp+"/.config", XDG_STATE_HOME=tmp+"/.state",
                       XDG_DATA_HOME=tmp+"/.local/share", XDG_CACHE_HOME=tmp+"/.cache",
                       XDG_RUNTIME_DIR=RUNTIME, WAYLAND_DISPLAY=SOCKET, QT_QPA_PLATFORM="wayland",
                       DBUS_SYSTEM_BUS_ADDRESS="unix:path="+tmp+"/none",
                       HYPRLAND_INSTANCE_SIGNATURE=SIGNATURE, QUICKINTOSH_PAGE="general")
            env.pop("DISPLAY", None)
            env.pop("SWAYSOCK", None)
            cmd = [QS, "-p", str(source / "settings.qml")]
            log = Path(tmp) / "settings.log"
            with log.open("w") as output:
                process = subprocess.Popen(cmd, env=env, stdout=output, stderr=output)
            def ipc(*args):
                result = subprocess.run(cmd + ["ipc", "call", "settingsWindow", *args],
                                        env=env, capture_output=True, text=True, timeout=10)
                if result.returncode:
                    raise RuntimeError(result.stderr)
                return result.stdout

            def ready(page):
                deadline = time.monotonic() + 15
                state = {}
                while time.monotonic() < deadline:
                    self.assertIsNone(process.poll(), log.read_text()[-1800:])
                    try:
                        state = json.loads(ipc("state"))
                    except (RuntimeError, ValueError):
                        time.sleep(.1)
                        continue
                    if state["page"] == page and state["pages"] and (state["loaded"] or state["loadError"]):
                        return state
                    time.sleep(.05)
                self.fail(f"route {page} timed out, current page {state.get('page')}")

            try:
                initial = ready("general")
                self.assertEqual(set(initial["pages"]), set(pages))
                for page in pages:
                    start = time.monotonic()
                    ipc("navigate", page)
                    state = ready(page)
                    ms = round((time.monotonic()-start)*1000, 1)
                    time.sleep(.25)
                    state = json.loads(ipc("state"))
                    self.assertEqual(state["page"], page)
                    if state["error"] and os.environ.get("QUICKINTOSH_TEST_SETTINGS_DIAGNOSTICS") == "1":
                        print("Backend", page, state["error"][:160], flush=True)
                    mem = Path(f"/proc/{process.pid}/smaps_rollup").read_text().splitlines()
                    pss = int(next(row.split()[1] for row in mem if row.startswith("Pss:")))
                    print(json.dumps({"route":page, "ipc_roundtrip_ms":ms, "pss_kib":pss,
                                      "loaded":state["loaded"], "backend_error":bool(state["error"])}), flush=True)
                    with self.subTest(page=page):
                        self.assertTrue(state["loaded"] and not state["loadError"], log.read_text()[-1200:])
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                errors = [line for line in log.read_text().splitlines()
                          if any(key in line for key in ("ReferenceError:", "TypeError:", "Binding loop detected"))]
                self.assertFalse(errors, "\n".join(sorted(set(errors))[:12]))


if __name__ == "__main__":
    unittest.main()
