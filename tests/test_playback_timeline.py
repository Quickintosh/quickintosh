"""Exercise the packaged timeline with synthetic positions and no player service."""
import os
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class PlaybackTimeline(unittest.TestCase):
    def test_position_sources_and_cue_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "lock").symlink_to(SOURCE / "ui/lockscreen/mac", target_is_directory=True)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.lock as Lock
Scope {
    component Player: QtObject {
        property real length: 3900
        property real position: 72
        property bool lengthSupported: true
        property bool positionSupported: true
        property bool canSeek: true
        property bool isPlaying: false
        property int reads: 0
        onPositionChanged: ++reads
    }
    Player { id: a }
    Player { id: b; position: 100 }
    Window { visible: true; width: 340; height: 50
        Lock.PlaybackTimeline {
            id: bar
            player: a
            family: "Sans"
            unit: 1
            width: 300
            height: 16
            tracking: true
        }
    }
    Timer {
        property int step: 0
        property int baseline: 0
        repeat: true
        running: true
        interval: 100
        onTriggered: {
            if (step === 0) {
                if (bar.seconds !== 72 || bar.extrapolating || bar.timestamp(3900.9) !== "65:00" ||
                    bar.timestamp(-2) !== "0:00" || bar.timestamp(65.9) !== "1:05") { Qt.exit(2); return }
                const cues = [{t: 72.25}, {t: 72.25}, {t: 74}]
                if (bar.cueIndex(cues) !== 1 || bar.cueIndex([]) !== -1) { Qt.exit(3); return }
                let probes = 0
                const many = Array.from({length: 4096}, (_, i) => ({
                    get t() { ++probes; return i / 4 }
                }))
                if (bar.cueIndex(many) !== 289 || probes > 13) { Qt.exit(12); return }
                bar.seek(0)
                if (a.position !== 0 || bar.cueIndex(cues) !== -1) { Qt.exit(4); return }
                a.canSeek = false
                bar.seek(20)
                if (a.position !== 0 || bar.seekable) { Qt.exit(5); return }
                bar.player = b
                if (bar.seconds !== 100 || bar.fraction !== 100/3900) { Qt.exit(6); return }
                b.isPlaying = true
            } else if (step === 1) {
                if (!bar.extrapolating || bar.estimate <= 100) { Qt.exit(7); return }
                bar.visible = false
                baseline = b.reads
            } else if (step === 8) {
                if (bar.extrapolating || baseline !== b.reads) { Qt.exit(8); return }
                b.position = 42
                bar.visible = true
                if (bar.seconds !== 42) { Qt.exit(9); return }
                b.lengthSupported = false
                if (bar.fraction !== 0 || bar.seekable) { Qt.exit(10); return }
                b.positionSupported = false
                if (bar.seconds !== 0 || bar.extrapolating) { Qt.exit(11); return }
                bar.player = null
                console.log("TIMELINE_OK")
                Qt.quit()
            }
            ++step
        }
    }
}''')
            self.assertIn("TIMELINE_OK", output)
            self.assertNotRegex(output, "TypeError|ReferenceError|Binding loop")
