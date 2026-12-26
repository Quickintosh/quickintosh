"""Exercise cover replacement without accessing any media service."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class AlbumTransition(unittest.TestCase):
    def test_cancel_return_fallback_and_clear(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "lock").symlink_to(SOURCE / "ui/lockscreen/mac", target_is_directory=True)
            for name in ("daniel-leone.jpg", "jonatan.jpg"):
                shutil.copy(SOURCE / "assets/wallpapers" / name, directory)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.lock as Lock
Scope {
    id: test
    readonly property string a: Qt.resolvedUrl("daniel-leone.jpg")
    readonly property string b: Qt.resolvedUrl("jonatan.jpg")
    property int errors: 0
    Lock.AlbumTransition {
        id: album
        primary: false
        url: test.a
        onRejected: address => {
            ++test.errors
            url = test.b
        }
    }
    Timer {
        interval: 25
        running: true
        repeat: true
        property int phase: 0
        property int ticks: 0
        onTriggered: {
            if (++ticks > 280) { Qt.exit(10 + phase); return }
            if (phase === 0) {
                if (album.front.status !== Image.Null) { Qt.exit(2); return }
                album.primary = true
            } else if (phase === 1) {
                if (album.front.status !== Image.Ready) return
                album.url = test.b
                album.url = test.a
            } else if (phase === 2) {
                if (album.back.status === Image.Loading) return
                if (album.front.source.toString() !== test.a || album.dissolve !== 1) {
                    Qt.exit(3); return
                }
                album.url = Qt.resolvedUrl("missing.jpg")
            } else if (phase === 3) {
                if (album.front.source.toString() !== test.b || album.front.status !== Image.Ready) return
                if (test.errors !== 1 || album.back.source.toString() !== test.a) { Qt.exit(4); return }
                album.url = ""
            } else {
                if (album.front.status !== Image.Null || album.back.status !== Image.Null ||
                    album.dissolve !== 1 || album.backdrop !== 1) { Qt.exit(5); return }
                console.log("ALBUM_RESET")
                Qt.quit()
            }
            ++phase
        }
    }
}''')
            self.assertIn("ALBUM_RESET", output)
            self.assertNotRegex(output, "TypeError|ReferenceError|Binding loop")
