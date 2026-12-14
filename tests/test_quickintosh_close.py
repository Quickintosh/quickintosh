"""Exercise the installed toggle's timeout logic without touching a desktop."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "modules/rice/close-active.sh"


class CloseActive(unittest.TestCase):
    def test_ipc_success_does_not_imply_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".local/state/quickintosh-arch/rice").mkdir(parents=True)
            config = root / "fake-quickintosh-source-test/shell.qml"
            config.parent.mkdir()
            helper = root / "close"
            helper.write_text(SCRIPT.read_text().replace("/nix/store/", tmp + "/"))
            qs = root / "qs"
            qs.write_text('#!/bin/sh\necho "$@" > "$HOME/request"\n')
            qs.chmod(0o755)
            # Match the bundle, which puts util-linux ahead of procps.
            kill = Path(shutil.which("flock")).resolve().with_name("kill")
            if not kill.exists() or "--timeout" not in subprocess.check_output(
                    [kill, "--help"], text=True):
                self.skipTest("Requires util-linux kill with pidfd timeouts")
            (root / "kill").symlink_to(kill)
            env = dict(HOME=tmp, XDG_RUNTIME_DIR=tmp, QUICKINTOSH_SESSION="1",
                       PATH=tmp + ":" + os.environ["PATH"])
            for ignore, expected in [(False, signal.SIGTERM), (True, signal.SIGKILL)]:
                with self.subTest(ignore_term=ignore):
                    # A private surrogate for Qt stuck after the IPC reply.
                    config.write_text(("trap '' TERM\n" if ignore else "") +
                                      "echo ready\nread -r line\n")
                    proc = subprocess.Popen(
                        [tmp + "/bin/quickshell", "-p", str(config), "--no-duplicate"],
                        executable=shutil.which("bash"), stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, env=env)
                    with proc:
                        try:
                            self.assertEqual(proc.stdout.readline(), b"ready\n")
                            cache = root / "quickintosh-ipc-path.json"
                            cache.write_text(json.dumps(dict(pid=proc.pid, path=str(config))))
                            subprocess.run(["bash", "-eu", helper], env=env, check=True, timeout=3)
                            self.assertEqual(proc.wait(timeout=1), -expected)
                            self.assertEqual((root / "request").read_text().strip(),
                                             f"kill --pid {proc.pid}")
                        finally:
                            if proc.poll() is None:
                                proc.kill()


if __name__ == "__main__":
    unittest.main()
