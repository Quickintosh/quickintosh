"""Compare read-only Hyprland probes on a private fixture socket."""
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
        self.env = dict(os.environ, XDG_RUNTIME_DIR=tmp.name,
                        HYPRLAND_INSTANCE_SIGNATURE="quickintosh-fixture", PATH=tmp.name)
        fallback = root / "hyprctl"
        fallback.write_text('#!/bin/sh\nprintf "fallback:%s\\n" "$@"\nexit 23\n')
        fallback.chmod(0o700)

    def exchange(self, exe, args, data):
        with subprocess.Popen([exe, *args], env=self.env, stdout=subprocess.PIPE) as p:
            try:
                conn, _ = self.server.accept()
                with conn:
                    conn.settimeout(3)
                    request = conn.recv(4096)
                    for i in range(0, len(data), 8191):
                        conn.sendall(data[i:i+8191])
                output, _ = p.communicate(timeout=3)
                return request, output, p.returncode
            finally:
                if p.poll() is None:
                    p.kill()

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


if __name__ == "__main__":
    unittest.main()
