"""Exercise wallpaper migration and changes in an isolated, assembled shell."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

QML = '''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot {
    IpcHandler {
        target: "wallpaperQA"
        function select(name:string, path:string, video:bool): void {
            WallpaperSettings.apply(name, "desktop", {path:path,video:video})
        }
        function read():string {
            const w=ShellConfig.options.wallpaper
            return JSON.stringify({ready:ShellConfig.ready, saved:w.path, video:w.videoPath,
                desktop:WallpaperSettings.pictureFor("DP-1"), other:WallpaperSettings.pictureFor("DP-2"),
                preview:WallpaperSettings.previewPath("", "desktop"), lock:w.lockscreenPath,
                favorites:w.favorites, legacy:Object.keys(w.perWorkspace)})
        }
    }
}
'''


def main():
    assert Path.home().is_relative_to("/tmp") and Path(os.environ["XDG_RUNTIME_DIR"]).is_relative_to("/tmp")
    source = Path(os.environ["QUICKINTOSH_TEST_SOURCE"])
    qs = os.environ["QUICKINTOSH_TEST_QS"]
    config = Path(os.environ["XDG_CONFIG_HOME"])/"quickintosh/shell-config.json"
    wallpaper = {"path": "/old.jpg", "videoPath": "/old.mp4", "pathLight": "/light.jpg",
                 "pathDark": "/dark.jpg", "lockscreenPath": "/lock.jpg", "favorites": ["/f.jpg"],
                 "perDisplay": {"DP-2": {"path": "/other.jpg", "fit": "fit"}},
                 "perWorkspace": {"1": {"": {"path": "/one.jpg", "videoPath": "", "engine": {},
                                              "pathLight": "", "pathDark": ""}},
                                  "2": {"": {"path": "/two.jpg"}}}}
    config.write_text(json.dumps({"wallpaper": wallpaper}))

    for iteration in [0, 1]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for item in source.iterdir():
                if item.name != "shell.qml":
                    (root/item.name).symlink_to(item)
            (root/"shell.qml").write_text(QML)
            log = root/"run.log"
            with log.open("w") as stream:
                proc = subprocess.Popen([qs, "-p", tmp], stdout=stream, stderr=stream)

            def call(*args):
                return subprocess.check_output([qs, "-p", tmp, "ipc", "call", "wallpaperQA", *args],
                                               text=True, stderr=subprocess.DEVNULL, timeout=5)

            def check(path, video=""):
                for _ in range(80):
                    try:
                        state = json.loads(call("read"))
                        if state["ready"]:
                            break
                    except (subprocess.CalledProcessError, ValueError):
                        pass
                    time.sleep(.08)
                else:
                    raise AssertionError(log.read_text()[-1600:])
                assert state == dict(ready=True, saved=path, desktop=path, other="/other.jpg",
                                     preview=video or path, video=video, legacy=[], lock="/lock.jpg",
                                     favorites=["/f.jpg"]), state
            try:
                if not iteration:
                    check("/one.jpg")
                    call("select", "", "/clip.mp4", "true")
                    check("/one.jpg", "/clip.mp4")
                    call("select", "", "/new.jpg", "false")
                check("/new.jpg")
                time.sleep(.35)
                saved = json.loads(config.read_text())["wallpaper"]
                assert saved["path"] == "/new.jpg" and not saved["perWorkspace"]
                assert saved["perDisplay"] == wallpaper["perDisplay"]
                assert not any(err in log.read_text() for err in ["TypeError", "ReferenceError", "Binding loop"])
            finally:
                proc.terminate()
                proc.wait(timeout=5)
    print("PASS shared wallpaper, migration, monitor override, video, lock, favorites and restart")


if __name__ == "__main__":
    main()
