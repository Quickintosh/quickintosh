"""Real Qt wheel events with an isolated audio object."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

RUNNER = os.getenv("QUICKINTOSH_TEST_QMLTESTRUNNER") or shutil.which("qmltestrunner")


@unittest.skipUnless(RUNNER, "Qt Quick Test required")
class VolumeWheel(unittest.TestCase):
    def test_status_wheel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(Path(__file__).resolve().parents[1] / "shell/src/ui/topbar/statusarea/volume/VolumeWheel.qml", root)
            (root / "tst_volume.qml").write_text("""
import QtQuick
import QtTest
Item {
    width:100; height:100
    QtObject {
        id: device
        property QtObject audio: QtObject {
            property real volume: .43
            property bool muted: false
        }
    }
    Item {
        id: icon
        anchors.centerIn:parent; width:20; height:20
        VolumeWheel { id: wheel; sink:device; margin:4 }
        MouseArea { anchors.fill:parent; anchors.margins:-4; acceptedButtons:Qt.LeftButton | Qt.RightButton; onClicked:tests.clicks++ }
    }
    TestCase {
        id: tests
        property int clicks:0
        name:"Volume"; when:windowShown
        function turn(delta){mouseWheel(icon,10,10,0,delta)}
        function test_volume(){
            turn(120);compare(device.audio.volume,.48)
            turn(-120);compare(device.audio.volume,.43)
            turn(240);compare(device.audio.volume,.53)
            turn(60);compare(device.audio.volume,.53)
            turn(60);compare(device.audio.volume,.58)
            mouseWheel(icon,10,10,120,0);compare(device.audio.volume,.58)
            mouseWheel(icon,1,1,0,-120);compare(device.audio.volume,.53)
            device.audio.volume=.99;turn(120);compare(device.audio.volume,1)
            device.audio.volume=.02;turn(-120);compare(device.audio.volume,0)
            device.audio.muted=true;turn(120);verify(!device.audio.muted)
            compare(device.audio.volume,.05)
            wheel.sink=null;turn(120);compare(device.audio.volume,.05)
            compare(clicks,0)
            mouseClick(icon,10,10,Qt.LeftButton);mouseClick(icon,10,10,Qt.RightButton)
            compare(clicks,2)
        }
    }
}""")
            env = dict(os.environ, HOME=tmp, XDG_RUNTIME_DIR=tmp, QT_QPA_PLATFORM="offscreen",
                       QT_QUICK_BACKEND="software", DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent")
            result = subprocess.run([RUNNER, "-input", tmp], env=env, text=True,
                                    capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("QWARN", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
