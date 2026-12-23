"""Compare read-only Hyprland probes on a private fixture socket."""
import json
import sys
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import unittest

QUERY = os.getenv("QUICKINTOSH_TEST_QUERY")
CLI = os.getenv("QUICKINTOSH_TEST_HYPRCTL")
SOURCE = Path(__file__).resolve().parents[1] / "modules/quickintosh/runtime-efficiency/query.c"


@unittest.skipUnless(QUERY or shutil.which("cc"), "Set QUICKINTOSH_TEST_QUERY or provide cc")
class InventoryQuery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build = tempfile.TemporaryDirectory()
        cls.addClassCleanup(build.cleanup)
        cls.binary = QUERY or str(Path(build.name) / "query")
        if not QUERY:
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", str(SOURCE),
                            "-o", cls.binary], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        ipc = root / "hypr/quickintosh-fixture"
        ipc.mkdir(parents=True)
        self.server = socket.socket(socket.AF_UNIX)
        self.addCleanup(self.server.close)
        self.server.settimeout(3)
        self.server.bind(str(ipc / ".socket.sock"))
        self.server.listen()
        self.env = dict(os.environ, XDG_RUNTIME_DIR=tmp.name, HOME=tmp.name, XDG_STATE_HOME=tmp.name,
                        HYPRLAND_INSTANCE_SIGNATURE="quickintosh-fixture", PATH=tmp.name)
        self.env.pop("QUICKINTOSH_HYPRCTL", None)
        fallback = root / "hyprctl"
        fallback.write_text('#!/bin/sh\nprintf "fallback:%s\\n" "$@"\nexit 23\n')
        fallback.chmod(0o700)

    def exchange(self, exe, args, data, before_response=None):
        with subprocess.Popen([exe, *args], env=self.env, stdout=subprocess.PIPE) as p:
            try:
                conn, _ = self.server.accept()
                with conn:
                    conn.settimeout(3)
                    request = conn.recv(4096)
                    if before_response:
                        before_response()
                    for i in range(0, len(data), 8191):
                        conn.sendall(data[i:i+8191])
                output, _ = p.communicate(timeout=3)
                return request, output, p.returncode
            finally:
                if p.poll() is None:
                    p.kill()

    def test_dock_only_bypasses_python_for_empty_registries(self):
        root = Path(self.env["HOME"])
        fallback = root / "inventory"
        fallback.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        fallback.chmod(0o700)
        args = ["--dock", str(fallback), "window_state.py", "clients"]
        state = root / ".local/state/quickintosh"
        controls = state / "window-controls"
        controls.mkdir(parents=True)
        (controls / ".temp").touch()
        self.env.pop("XDG_STATE_HOME")
        self.assertEqual(self.exchange(self.binary, args, b"[]"), (b"j/clients", b"[]\n", 0))

        # A minimize racing with a socket read must still use the registry.
        record = controls / "test.json"
        self.assertEqual(self.exchange(self.binary, args, b"[]", record.touch),
                         (b"j/clients", b"window_state.py\nclients\n", 0))
        record.unlink()
        (state / "finder-minimized.json").touch()
        self.assertEqual(subprocess.check_output([self.binary, *args], env=self.env,
                                                 timeout=2), b"window_state.py\nclients\n")

    def test_dock_combines_real_shell_and_finder_records(self):
        root = Path(self.env["HOME"])
        shell = SOURCE.parents[3] / "shell/src"
        script = root / "window_state.py"
        shutil.copyfile(shell / "window-controls/window_state.py", script)
        shutil.copyfile(shell / "tahoedock/finder_windows.py", root / "finder_windows.py")
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"
        cmd = [sys.executable, str(script)]
        record = dict(pid=os.getpid(), title="Settings", token="wc_1", target="wc_1",
                      client={"class":"settings", "address":"0xabc"})
        subprocess.run([*cmd, "remember", json.dumps(record)], env=self.env, check=True)
        args = ["--dock", *cmd, "clients"]
        data = b'[{"address":"0xdef","class":"Terminal"}]'
        for finder in (False, True):
            if finder:
                path = Path(self.env["XDG_STATE_HOME"]) / "quickintosh/finder-minimized.json"
                path.write_text(json.dumps({"finder-minimized:1": dict(
                    session=self.env["HYPRLAND_INSTANCE_SIGNATURE"], pid=os.getpid(),
                    title="Files", originalAddress="0xaaa", size=[300, 400])}))
            request, out, status = self.exchange(self.binary, args, data)
            self.assertEqual((request, status), (b"j/clients", 0))
            addresses = [item["address"] for item in json.loads(out)]
            self.assertEqual(addresses, ["0xdef"] + (["finder-minimized:1"] if finder else [])
                             + ["shell-minimized:wc_1"])
        # An explicit compositor command must take precedence even on empty state.
        self.env.update(XDG_STATE_HOME=str(root / "empty"), QUICKINTOSH_HYPRCTL=str(root / "override"))
        override = root / "override"
        override.write_text('#!/bin/sh\necho \'[{"class":"override"}]\'\n')
        override.chmod(0o700)
        result = subprocess.check_output([self.binary, *args], env=self.env, timeout=3)
        self.assertEqual(json.loads(result), [{"class":"override"}])

    def test_protocol(self):
        window = '{"class":"試験","title":"a,b"}'.encode()
        monitors = b'[{"name":"HDMI-A-1"}]'
        for args, wire, data in [
            (["activewindow", "-j"], b"j/activewindow", window),
            (["activewindow", "-j"], b"j/activewindow", b"{}"),
            (["clients", "-j"], b"j/clients", b"[" + (window+b",")*4096 + window + b"]"),
            (["monitors", "-j"], b"j/monitors", monitors),
            (["-j", "--batch", "activewindow;monitors"],
             b"[[BATCH]]j/activewindow;j/monitors", window + b"\n\n\n" + monitors),
        ]:
            with self.subTest(args=args):
                result = self.exchange(self.binary, args, data)
                self.assertEqual(result, (wire, data+b"\n", 0))
                if CLI:
                    self.assertEqual(result, self.exchange(CLI, args, data))

    def test_incomplete_read_never_leaks_into_fallback(self):
        for data in (b"", b'[{"pid":12}', b"unknown request", b"{}"):
            result = self.exchange(self.binary, ["clients", "-j"], data)
            self.assertEqual(result, (b"j/clients", b"fallback:clients\nfallback:-j\n", 23))

    def test_missing_socket_and_other_arguments_preserve_cli(self):
        for signature, args in [("missing", ["clients", "-j"]),
                                ("quickintosh-fixture", ["clients", "-j", "extra argument"])]:
            result = subprocess.run([self.binary, *args], env=dict(self.env,
                                    HYPRLAND_INSTANCE_SIGNATURE=signature),
                                    capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 23)
            self.assertEqual(result.stdout.decode(), "".join("fallback:"+x+"\n" for x in args))


@unittest.skipUnless(os.getenv("QUICKINTOSH_TEST_SOURCE") and os.getenv("QUICKINTOSH_TEST_QS"),
                     "Packaged Dock and Quickshell required")
class DockCommands(unittest.TestCase):
    def test_bundled_and_external_sessions(self):
        from unittest.mock import patch
        import test_qml_interface as qml
        dock = (Path(os.environ["QUICKINTOSH_TEST_SOURCE"]) / "ui/dock/Dock.qml").read_text()
        def command(name):
            return dock.split("id: " + name + "\n", 1)[1].split("command: ", 1)[1].splitlines()[0]

        scenario = """import QtQuick
import Quickshell
import Quickshell.Io
Scope {
    Process { id: clients; command: CLIENTS }
    Process { id: active; command: ACTIVE }
    Timer { interval: 50; running: true; onTriggered: {
        console.log("DOCK_COMMANDS", JSON.stringify([clients.command, active.command]))
        Qt.quit()
    }
    }
}
""".replace("CLIENTS", command("_hyprClients")).replace("ACTIVE", command("_hyprActive"))
        for isolated in ("0", "1"):
            with tempfile.TemporaryDirectory() as t, patch.dict(
                    os.environ, {"QUICKINTOSH_ISOLATED": isolated}):
                result = qml.Interface.run_qml(self, t, scenario)
                clients, active = json.loads(result.split("DOCK_COMMANDS ", 1)[1].splitlines()[0])
                self.assertEqual(Path(clients[-3]).name, "python3")
                self.assertTrue(clients[-2].endswith("/tahoedock/window_state.py"))
                self.assertEqual(clients[-1], "clients")
                if isolated == "1":
                    self.assertEqual(Path(clients[0]).name, "quickintosh-query")
                    self.assertTrue(os.access(clients[0], os.X_OK))
                    self.assertEqual(clients[1], "--dock")
                    if QUERY:
                        self.assertEqual(clients[0], QUERY)
                    self.assertEqual(active, [clients[0], "activewindow", "-j"])
                else:
                    self.assertEqual(len(clients), 3)
                    self.assertEqual(active, ["sh", "-c", "hyprctl activewindow -j 2>/dev/null"])


if __name__ == "__main__":
    unittest.main()
