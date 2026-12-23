"""Restart the sound server and unplug devices under Settings: it stays quiet and its sounds still play."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import unittest

REPO = Path(__file__).resolve().parents[1]
SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
SINK = ("{ factory.name=support.null-audio-sink node.name=usb node.description=USB media.class=Audio/Sink "
        "audio.position=[ FL FR ] priority.session=3000 }")
PLAY = "\n  function playSound():string{return String(NotificationAudio.play(true,null,null))}\n"


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class AudioRestart(unittest.TestCase):
    def start(self, name, *command):
        with (OUTPUT / f"{name}.log").open("a") as log:
            process = subprocess.Popen(command, stdout=log, stderr=log)
        self.addCleanup(process.wait, 10)
        self.addCleanup(process.terminate)
        return process

    def start_server(self):
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        server = [self.start("pipewire", "pipewire", "-c", str(REPO / "tests/fixtures/private-pipewire.conf"))]
        self.eventually((runtime / "pipewire-0").exists)
        server += [self.start("wireplumber", "wireplumber", "-p", "policy"), self.start("pulse", "pipewire-pulse")]
        self.eventually((runtime / "pulse/native").exists)
        time.sleep(1)
        return server

    def eventually(self, ready):
        deadline = time.monotonic() + 40
        while not (value := ready()):
            self.assertLess(time.monotonic(), deadline, "Waited too long")
            time.sleep(.1)
        return value

    def settings(self, *words):
        return subprocess.run([QS, "-p", self.path, "ipc", "call", "settingsWindow", *words],
                              capture_output=True, text=True, timeout=20)

    def playing(self):
        graph = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, check=True, timeout=10).stdout)
        return [node for node in graph if (node.get("info") or {}).get("props", {}).get("media.class") == "Stream/Output/Audio"]

    def check_sound(self):
        self.assertEqual(self.settings("playSound").stdout.strip(), "true")
        self.eventually(self.playing)

    def test_settings_outlives_the_sound_server(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        backend = re.search(r"QT_AUDIO_BACKEND:-(\w+)", (REPO / "modules/packages/launcher.nix").read_text())
        os.environ["QT_AUDIO_BACKEND"] = backend[1]
        os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={directory.name}/bus"
        self.start("bus", "dbus-daemon", "--session", "--nofork", f"--address=unix:path={directory.name}/bus")
        server = self.start_server()
        source = shutil.copytree(SOURCE, directory.name + "/shell", symlinks=True)
        page = Path(source, "settings.qml")
        for path in (page.parent, page):
            path.chmod(0o755)
        text = page.read_text()
        target = "  target:'settingsWindow'\n"
        self.assertIn(target, text)
        page.write_text(text.replace(target, target + PLAY, 1))
        self.path = str(page)
        settings = self.start("settings", QS, "-p", self.path)
        self.eventually(lambda: self.settings("state").returncode == 0)
        self.settings("open", "sound")
        time.sleep(3)
        self.check_sound()
        for _ in range(3):
            device = subprocess.Popen(["pw-cli"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
            device.stdin.write(f"create-node adapter {SINK}\n")
            device.stdin.flush()
            time.sleep(1)
            self.check_sound()
            device.kill()
            device.communicate()
            for process in reversed(server):
                process.kill()
                process.wait()
            time.sleep(1)
            self.assertNotIn("QSocketNotifier", (OUTPUT / "settings.log").read_text())
            server = self.start_server()
            time.sleep(2)
            self.check_sound()
        self.assertIsNone(settings.poll())
        self.assertNotIn("QSocketNotifier", (OUTPUT / "settings.log").read_text())


if __name__ == "__main__":
    unittest.main()
