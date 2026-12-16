"""A private headless compositor for pixel checks; never touches the user's display."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

QS = os.environ.get("QUICKINTOSH_TEST_QS") or shutil.which("qs")
SWAY = os.environ.get("QUICKINTOSH_TEST_SWAY") or shutil.which("sway")
GRIM = shutil.which("grim")
# Optional launcher that provides OpenGL to Nix programs on another distribution.
GL = os.environ.get("QUICKINTOSH_TEST_GL")
AVAILABLE = bool(QS and SWAY and GRIM)


class PrivateScreen:
    def __init__(self, home, size="900x900", extra=None):
        self.home = Path(home)
        self.size = size
        self.processes = []
        self.env = {
            "HOME": str(self.home), "PATH": os.environ["PATH"], "LANG": "C.UTF-8",
            "XDG_RUNTIME_DIR": str(self.home / "run"), "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
            "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=/nonexistent", "LIBGL_ALWAYS_SOFTWARE": "1",
            "WLR_BACKENDS": "headless", "WLR_RENDERER": "pixman", "WLR_LIBINPUT_NO_DEVICES": "1",
            "QT_QPA_PLATFORM": "wayland", "NO_COLOR": "1",
            # Qt modules of the built bundle, as exported by its runtime/bin/quickintosh.
            **{key: os.environ[key] for key in ("QML_IMPORT_PATH", "QT_PLUGIN_PATH") if key in os.environ},
            **(extra or {})}

    def start(self, command, log):
        with (self.home / log).open("w") as output:
            process = subprocess.Popen(command, env=self.env, stdout=output, stderr=output, start_new_session=True)
        self.processes.append(process)
        return process

    def __enter__(self):
        (self.home / "run").mkdir(mode=0o700, exist_ok=True)
        config = self.home / "sway.conf"
        config.write_text(f"output * mode {self.size}\ndefault_border none\nxwayland disable\n")
        self.start([SWAY, "-c", str(config)], "sway.log")
        for _ in range(100):
            sockets = [p for p in (self.home / "run").glob("wayland-*") if p.suffix != ".lock"]
            if sockets:
                self.env["WAYLAND_DISPLAY"] = sockets[0].name
                return self
            time.sleep(.05)
        self.__exit__()
        raise RuntimeError((self.home / "sway.log").read_text())

    def __exit__(self, *_):
        for process in reversed(self.processes):
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)

    def shell(self, path, log="qs.log"):
        self.config = str(path)
        return self.start([*([GL] if GL else []), QS, "-p", self.config], log)

    def ipc(self, *arguments):
        result = subprocess.run([QS, "-p", self.config, "ipc", "call", *arguments], env=self.env,
                                capture_output=True, text=True, timeout=10)
        return result.stdout.strip() if result.returncode == 0 else None

    def capture(self, path):
        subprocess.run([GRIM, str(path)], env=self.env, check=True, timeout=15)
