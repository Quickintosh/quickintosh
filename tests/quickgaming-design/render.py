"""Render the native QML studies outside the shell. Never access personal data."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve()
VIEWS = SOURCE.parents[2]/"modules/quickintosh/gaming/views"


def fixture(shell, games, folder):
    data = {"art": {}, "music": {}, "pads": {}}
    def file(path):
        return path.resolve().as_uri() if path.is_file() else ""
    for item in games.glob("*/index.json"):
        if not item.parent.name.isdecimal():
            continue
        raw = json.loads(item.read_text())
        files = {k: file(item.parent/v) for k, v in raw["files"].items() if Path(v).name == v}
        data["art"][item.parent.name] = dict(files, title=raw["name"], studio=raw["studio"])
    for image in (folder/"art").iterdir():
        if image.suffix in {".jpg", ".webp", ".png"}:
            data["music"][image.stem] = file(image)
    for image in (folder.parent/"photos").glob("*.webp"):
        data["pads"][image.stem] = file(image)
    data["music"]["aurora"] = file(shell/"assets/wallpapers/jonatan.jpg")
    data["leaf"] = file(shell/"components/logo/quickintosh.png")
    data["icons"] = file(folder/"icons.ttf")
    data["glyphs"] = {k: chr(int(v, 16)) for k, v in re.findall(
        r'\.icon-([\w-]+)::before\s*\{\s*content:\s*"\\([0-9a-f]+)"', (folder/"icons.css").read_text())}
    for prefix, family in (("display", "SFPD"), ("text", "SFPT")):
        for weight in ("Regular", "Medium", "Semibold", "Bold"):
            path = next((shell/"assets/fonts"/family).glob("*-"+weight+".otf"))
            data[prefix+weight] = file(path)
    return data


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for key in ("shell", "games", "folder", "qml"):
        args.add_argument(key, type=Path)
    args.add_argument("--width", type=int, default=1600)
    args.add_argument("--height", type=int, default=900)
    args.add_argument("--wayland", action="store_true")
    args.add_argument("--live", action="store_true", help="Include motion during a still capture")
    args.add_argument("--tour", action="store_true", help="Record the session switcher walkthrough on a private output")
    args.add_argument("--cards", action="store_true", help="Short round trip through the running game cards")
    args.add_argument("screens", nargs="+")
    values = args.parse_args()
    values.tour = values.tour or values.cards
    if values.tour and (not values.wayland or values.screens != ["quickHome-multi"]):
        args.error("--tour requires --wayland quickHome-multi")
    assert all(re.fullmatch(r"[a-z][a-zA-Z0-9_-]{0,55}", name) for name in values.screens)
    out = values.folder.resolve()/"preview"
    out.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="quickgaming-design-") as workspace:
        home = Path(workspace)
        data = fixture(values.shell, values.games, values.folder)
        data.update(width=values.width, height=values.height, scenes=values.screens, out=str(home), live=values.live, tour=values.tour, cards=values.cards)
        for path in (*VIEWS.glob("*.qml"), *VIEWS.glob("*.js"), *SOURCE.parent.glob("*.qml"), *SOURCE.parent.glob("*.js")):
            shutil.copyfile(path, home/path.name)
        for part in ("PadGeometry.js","ControllerGlyph.qml"):
            shutil.copyfile(VIEWS.parent.parent/"controllers"/part, home/part)
        (home/"Glyphs.js").write_text(".pragma library\nvar icons = " + json.dumps(data["glyphs"]))
        (home/"Fixture.qml").write_text('import QtQuick\nQtObject { readonly property var data: (' +
                                        json.dumps(data, ensure_ascii=True) + ') }\n')
        env = {k: os.getenv(k, "") for k in ("PATH", "QT_PLUGIN_PATH", "QML_IMPORT_PATH")}
        qml_root = values.qml.resolve().parents[1]/"lib/qt-6/qml"
        env["QML_IMPORT_PATH"] = str(qml_root) + ":" + env["QML_IMPORT_PATH"]
        env.update(HOME=str(home), XDG_RUNTIME_DIR=str(home), LANG="C.UTF-8", QML_DISABLE_DISK_CACHE="1",
                   QT_FORCE_STDERR_LOGGING="1",
                   QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QSG_RENDER_LOOP="basic",
                   DBUS_SESSION_BUS_ADDRESS="unix:path="+str(home/"no-bus"))
        cmd = [str(values.qml), str(home/"Review.qml")]
        if values.wayland:
            del env["QT_QUICK_BACKEND"]
            env.update(QT_QPA_PLATFORM="wayland", WLR_RENDERER="gles2", WLR_BACKENDS="headless",
                       WLR_LIBINPUT_NO_DEVICES="1", DBUS_SYSTEM_BUS_ADDRESS="unix:path="+str(home/"no-sysbus"))
            (home/"sway.conf").write_text(f"output * mode {values.width}x{values.height}\ndefault_border none\n")
            if values.tour:
                env["PREVIEW_TOUR"] = "sessions"
            cmd = ["dbus-run-session", "--", "bash", str(SOURCE.parent/"private.sh"), *cmd]
        subprocess.run(cmd, env=env, cwd=home, check=True, timeout=max(120 if values.tour else 60, len(values.screens)*5))
        if values.tour:
            subprocess.run(["ffmpeg","-v","error","-nostdin","-y","-i",str(home/"tour.mkv"),"-ss","0.37",
                            "-an","-vf","scale=out_range=tv,format=yuv420p","-color_range","tv","-threads","2","-c:v","libx264","-crf","18","-preset","veryfast",
                            "-pix_fmt","yuv420p","-movflags","+faststart",str(out/("cartoes-420ms.mp4" if values.cards else "jogos-abertos-v3.mp4"))],
                           env=env, cwd=home, check=True, timeout=120)
        else:
            from PIL import Image
            for name in values.screens:
                png = home/(name+".png")
                with Image.open(png) as frame:
                    assert frame.size == (values.width, values.height) and frame.getbbox(), name
                    frame.convert("RGB").save(out/(name+".jpg"), quality=93, subsampling=0)
                png.unlink()


if __name__ == "__main__":
    main()
