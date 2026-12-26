"""Check cancellation and reuse of local image and video previews."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class WallpaperLifecycle(unittest.TestCase):
    def test_late_ready_and_reselection(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            shutil.copyfile(SOURCE / "components/glass/WallpaperCrossfade.qml", home / "WallpaperCrossfade.qml")
            # Signal readiness by hand, independent of the disk cache and decoder.
            (home / "WallpaperSlot.qml").write_text('''import QtQuick
Item {
    property size targetSize
    property string path
    property int imageStatus: Image.Loading
    signal ready()
    onPathChanged: imageStatus = Image.Loading
    function complete() { imageStatus = Image.Ready; ready() }
}''')
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
Scope {
    WallpaperCrossfade { id: wall; path: "first"; duration: 100 }
    Timer {
        property int stage: 0
        interval: 40; repeat: true; running: true
        onTriggered: {
            if (stage === 0) {
                wall.displayed.complete()
                wall.path = "slow"
                wall.path = "first"
                wall.pending.complete()
                if (wall.pending.path || wall.displayed.path !== "first") { Qt.exit(2); return }
                wall.path = "next"
                wall.pending.complete()
            } else if (stage === 1) {
                wall.path = "first"
            } else if (stage === 6) {
                if (wall.displayed.path !== "first" || wall.pending.path) { Qt.exit(3); return }
                wall.path = "last"
                wall.pending.complete()
            } else if (stage === 11) {
                if (wall.displayed.path !== "last" || wall.pending.path) { Qt.exit(4); return }
                console.log("WALLPAPER_RESELECTED")
                Qt.quit()
            }
            stage++
        }
    }
}''')
            self.assertIn("WALLPAPER_RESELECTED", output)


@unittest.skipUnless(qml.QS and shutil.which("ffmpeg"), "requires Quickshell and FFmpeg")
class PreviewLifecycle(unittest.TestCase):
    def test_video_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            shutil.copyfile(SOURCE / "components/VideoFrame.qml", home / "VideoFrame.qml")
            for name, color, seconds in (("one.mp4", "red", 3), ("two #50%?.mp4", "blue", 5)):
                subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i",
                                f"color=c={color}:s=96x64:r=24:d={seconds}", "-an", "-c:v", "mpeg4",
                                str(home / name)], check=True, timeout=10)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import QtMultimedia
import Quickshell
Scope {
    id: test
    property string selected: "one.mp4"
    property string folder: "''' + directory + '''/"
    property int attempts: 0
    FloatingWindow {
        implicitWidth: 160; implicitHeight: 90
        Loader {
            id: preview
            anchors.fill: parent
            source: "VideoFrame.qml"
            onLoaded: item.source = Qt.binding(() => test.folder + test.selected)
        }
    }
    Timer {
        interval: 100; repeat: true; running: true
        onTriggered: {
            if (++test.attempts > 55) { Qt.exit(6); return }
            const player = preview.item?.data.find(obj => obj.playbackState !== undefined)
            if (!player || player.playbackState !== MediaPlayer.PausedState) return
            // A stale paused frame from the previous selection must not pass.
            if (player.duration !== (test.selected === "one.mp4" ? 3000 : 5000)) return
            if (player.position <= 0 || player.audioOutput || player.position >= player.duration) {
                Qt.exit(7)
                return
            }
            console.log("PREVIEW_PAUSED", test.selected, player.position)
            if (test.selected === "one.mp4") test.selected = "two #50%?.mp4"
            else Qt.quit()
        }
    }
}''', bundle_modules=True)
            self.assertIn("PREVIEW_PAUSED one.mp4", output)
            self.assertIn("PREVIEW_PAUSED two #50%?.mp4", output)
            self.assertNotIn("Injection of parameters", output)


if __name__ == "__main__":
    unittest.main()
