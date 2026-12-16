"""CFClippingRect and GlassRim draw on a private headless compositor.

QUICKINTOSH_TEST_SOURCE is a built quickintosh-source directory. Set
QUICKINTOSH_TEST_DRM to a render node to test a real driver (NVIDIA gives Qt an
OpenGL ES context) instead of software rendering.
"""
import os
from pathlib import Path
import tempfile
import time
import unittest

import private_screen

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
DRM = os.environ.get("QUICKINTOSH_TEST_DRM")
SHELL = '''import QtQuick
import Quickshell
import qs.components
import qs.components.glass
ShellRoot { PanelWindow {
 anchors { top: true; bottom: true; left: true; right: true }
 exclusionMode: ExclusionMode.Ignore
 color: "#000000"
 CFClippingRect { x: 20; y: 20; width: 100; height: 100; radius: 50; color: "#0000ff"
  Rectangle { anchors.centerIn: parent; width: 40; height: 40; color: "#ff0000" } }
 GlassRim { x: 150; y: 20; width: 100; height: 100; radius: 20; baseColor: "#00ff00" }
} }'''


@unittest.skipUnless(SOURCE and private_screen.AVAILABLE, "needs QUICKINTOSH_TEST_SOURCE, qs, sway and grim")
class ClipShaders(unittest.TestCase):
    def test_content_background_and_clip(self):
        from PIL import Image
        extra = {"WLR_RENDERER": "gles2", "LIBGL_ALWAYS_SOFTWARE": "0", "WLR_RENDER_DRM_DEVICE": DRM} if DRM else {}
        # Driver locations of the host, when the caller exports them.
        for key in ("LD_LIBRARY_PATH", "__EGL_VENDOR_LIBRARY_FILENAMES", "GBM_BACKENDS_PATH", "LIBGL_DRIVERS_PATH"):
            if key in os.environ:
                extra[key] = os.environ[key]
        with tempfile.TemporaryDirectory(prefix="qi-clip-") as temp:
            home = Path(temp)
            app = home / "app"
            app.mkdir()
            for item in Path(SOURCE).iterdir():
                if item.name != "shell.qml":
                    (app / item.name).symlink_to(item)
            (app / "shell.qml").write_text(SHELL)
            shot = home / "shot.png"
            with private_screen.PrivateScreen(home, "400x200", extra) as screen:
                screen.shell(app)
                deadline = time.monotonic() + 15
                pixels = {}
                while time.monotonic() < deadline:
                    screen.capture(shot)
                    with Image.open(shot) as image:
                        image = image.convert("RGB")
                        pixels = {name: image.getpixel(at) for name, at in {
                            "content": (70, 70), "background": (70, 35), "clipped": (23, 23), "rim": (200, 70)}.items()}
                    if pixels["content"] == (255, 0, 0):
                        break
                    time.sleep(.25)
            log = (home / "qs.log").read_text()
        expected = {"content": (255, 0, 0), "background": (0, 0, 255), "clipped": (0, 0, 0), "rim": (0, 255, 0)}
        self.assertEqual(pixels, expected, log[-2000:])


if __name__ == "__main__":
    unittest.main()
