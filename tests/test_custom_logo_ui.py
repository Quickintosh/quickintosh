"""Render the menu bar and startup logo offscreen, and check how both are assembled."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

import private_screen as screen

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "modules/quickintosh/logo"
SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")


class Wiring(unittest.TestCase):
    def test_startup_screen_uses_the_chosen_logo(self):
        screen = (ROOT / "modules/quickintosh/BootScreen.qml").read_text()
        self.assertIn("StartupLogo", screen)
        self.assertNotIn("uf179", screen)

    def test_drawings_are_vector_sources_with_transparent_background(self):
        for name in ("claude", "chatgpt", "gemini"):
            text = (LOGO / "artwork" / (name + ".svg")).read_text()
            self.assertIn('viewBox="0 0 512 512"', text)
            self.assertNotIn("<rect width=\"512\"", text)


@unittest.skipUnless(SOURCE, "Set QUICKINTOSH_TEST_SOURCE to a built shell")
class Assembled(unittest.TestCase):
    def setUp(self):
        self.root = Path(SOURCE)

    def test_appearance_page_offers_the_logo(self):
        page = (self.root / "ui/settings/pages/AppearanceControls.qml").read_text()
        self.assertEqual(page.count("LogoSettings{"), 1)
        catalog = json.loads((self.root / "settingsapp/catalog.json").read_text())
        terms = next(p for p in catalog if p["id"] == "appearance")["terms"]
        self.assertIn("Logo", terms)

    def test_menu_bar_page_has_no_unchecked_image_path(self):
        page = (self.root / "ui/settings/pages/TopBarPage.qml").read_text()
        self.assertNotIn("logoSource", page)
        self.assertIn("logoVisible", page)
        self.assertIn("logoSize", page)
        self.assertIn("navigate('appearance')", page)

    def test_every_picture_uses_the_same_slot_in_the_bar(self):
        bar = (self.root / "ui/topbar/menubar/MenuBar.qml").read_text()
        self.assertIn("Layout.preferredWidth:!logo.isText ? 48 :", bar)

    @unittest.skipUnless(Image, "Pillow is required")
    def test_presets_are_full_size_and_transparent(self):
        for name in ("claude", "chatgpt", "gemini"):
            with Image.open(self.root / "components/logo" / (name + ".png")) as image:
                self.assertEqual((image.size, image.mode), ((512, 512), "RGBA"), name)
                self.assertEqual(image.getpixel((0, 0))[3], 0)


@unittest.skipUnless(SOURCE and screen.AVAILABLE and Image,
                     "Requires a built shell, Quickshell, sway, grim and Pillow")
class StartupScreen(unittest.TestCase):
    """The real splash, which reads the saved settings before the shell exists."""

    def render(self, topbar):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            if topbar is not None:
                config = root / ".config/quickintosh"
                config.mkdir(parents=True)
                (config / "shell-config.json").write_text(
                    topbar if isinstance(topbar, str) else json.dumps({"topbar": topbar}))
            with screen.PrivateScreen(root, "400x400", {"QUICKINTOSH_SPLASH_MODE": "login"}) as private:
                private.shell(Path(SOURCE) / "BootScreen.qml")
                for _ in range(40):
                    time.sleep(.25)
                    private.capture(root / "out.png")
                    with Image.open(root / "out.png") as image:
                        image = image.convert("RGB")
                    # The progress track is on screen together with the logo.
                    if image.getpixel((200, 275)) == (0x34, 0x34, 0x34):
                        break
                else:
                    self.fail((root / "qs.log").read_text())
            return image.crop((100, 80, 300, 240))

    def colors(self, topbar):
        image = self.render(topbar)
        return {color for count, color in image.getcolors(1 << 20) if count > 60 and color != (0, 0, 0)}

    def test_default_and_broken_configuration_show_a_white_logo(self):
        for topbar in (None, "{", {}, {"logoType": "image", "logoSource": "/missing.png"}):
            with self.subTest(topbar=topbar):
                self.assertIn((255, 255, 255), self.colors(topbar))

    def test_original_and_custom_colors(self):
        self.assertIn((0xd9, 0x77, 0x57), self.colors({"logoType": "claude", "logoColorMode": "original"}))
        blue = self.colors({"logoType": "claude", "logoColorMode": "custom", "logoColor": "#3366ff"})
        self.assertIn((0x33, 0x66, 0xff), blue)
        self.assertNotIn((0xd9, 0x77, 0x57), blue)
        self.assertIn((255, 255, 255), self.colors({"logoType": "chatgpt", "logoColorMode": "original"}))


SCENE = """
import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
import qs.ui.settings.pages
ShellRoot {
 FloatingWindow {
  id: window
  visible: true; implicitWidth: 560; implicitHeight: 700; color: Theme.isLight ? "#f0f0f2" : "#1e1e20"
  TestCase { id: pointer; when: false; name: "LogoPointer" }
  LogoSettings { id: settings; x: 20; y: 80; width: 520 }
  Rectangle { width: 560; height: 60; color: "#000000"; BarLogo { id: bar; anchors.centerIn: parent } }
 }
 function find(item, name) {
  if (item.objectName === name) return item
  for (const child of item.children || []) { const found = find(child, name); if (found) return found }
  return null
 }
 IpcHandler {
  target: "qa"
  function pick(key: string): void { const tile = find(settings, "logo-choice-" + key); pointer.mouseClick(tile, tile.width / 2, 30) }
  function load(path: string): void { settings.importPicture(path) }
  function color(mode: string, value: string): void { ShellConfig.options.topbar.logoColorMode = mode; ShellConfig.options.topbar.logoColor = value }
  function state(): string {
   const o = ShellConfig.options.topbar
   return JSON.stringify({ready: ShellConfig.ready, type: o.logoType, source: o.logoSource, mode: o.logoColorMode,
    problem: settings.problem, note: settings.note, shown: find(settings, "logo-message").visible, bar: String(bar.wanted), tint: bar.tint})
  }
 }
}
"""


@unittest.skipUnless(SOURCE and screen.AVAILABLE and Image,
                     "Requires a built shell, Quickshell, sway, grim and Pillow")
class AppearanceControls(unittest.TestCase):
    """Real controls, settings service, importer and menu bar logo together."""

    def wait(self, condition):
        state = None
        for _ in range(60):
            answer = self.private.ipc("qa", "state")
            # Before the window exists the client prints a message instead.
            state = json.loads(answer) if answer and answer.startswith("{") else None
            if state and condition(state):
                return state
            time.sleep(.1)
        self.fail(f"{state}\n{(self.root / 'qs.log').read_text()[-4000:]}")

    def bar_colors(self):
        time.sleep(.5)
        self.private.capture(self.root / "bar.png")
        with Image.open(self.root / "bar.png") as image:
            # The settings sit below the strip that holds the menu bar logo.
            strip = image.convert("RGB").crop((270, 10, 290, 50)) if image.width == 560 else image.convert("RGB")
        return {color for count, color in strip.getcolors(1 << 20) if count > 3}

    def test_choosing_importing_and_coloring(self):
        with tempfile.TemporaryDirectory() as directory:
            self.root = root = Path(directory)
            app = root / "app"
            app.mkdir()
            for entry in Path(SOURCE).iterdir():
                if entry.name != "shell.qml":
                    (app / entry.name).symlink_to(entry)
            (app / "shell.qml").write_text(SCENE)
            Image.new("RGBA", (600, 600), (0, 255, 0, 255)).save(root / "big.png")
            small = Image.new("RGBA", (40, 40))
            small.paste((0, 200, 0, 255), (5, 5, 35, 35))
            small.save(root / "small.png")
            Image.new("RGB", (64, 64), (200, 0, 200)).save(root / "solid.png")
            with screen.PrivateScreen(root, "560x700") as self.private:
                self.private.shell(app)
                self.wait(lambda s: s["ready"])
                for key in ("claude", "chatgpt", "gemini", "linux", "apple"):
                    self.private.ipc("qa", "pick", key)
                    state = self.wait(lambda s: s["type"] == key)
                    self.assertTrue(state["bar"].endswith(".png"))
                self.private.ipc("qa", "pick", "claude")
                self.private.ipc("qa", "color", "original", "#fafafa")
                self.assertEqual(self.wait(lambda s: s["mode"] == "original")["tint"], "")
                self.assertIn((0xd9, 0x77, 0x57), self.bar_colors())
                self.private.ipc("qa", "color", "custom", "#3366ff")
                self.wait(lambda s: s["tint"] == "#3366ff")
                self.assertIn((0x33, 0x66, 0xff), self.bar_colors())

                self.private.ipc("qa", "load", str(root / "big.png"))
                blocked = self.wait(lambda s: s["problem"])
                self.assertIn("600 × 600", blocked["problem"])
                self.assertIn("512 × 512", blocked["problem"])
                self.assertTrue(blocked["shown"])
                self.assertEqual((blocked["type"], blocked["source"]), ("claude", ""))

                self.private.ipc("qa", "load", str(root / "small.png"))
                state = self.wait(lambda s: s["type"] == "image")
                self.assertEqual(state["problem"], "")
                self.assertIn("512 × 512", state["note"])
                self.assertEqual(state["mode"], "custom")
                with Image.open(state["source"]) as image:
                    self.assertEqual(image.size, (512, 512))

                first = state["source"]
                self.private.ipc("qa", "load", str(root / "solid.png"))
                state = self.wait(lambda s: s["source"] != first)
                self.assertEqual(state["mode"], "original")
                self.assertIn((200, 0, 200), self.bar_colors())
                if os.environ.get("QUICKINTOSH_TEST_OUTPUT"):
                    self.private.capture(Path(os.environ["QUICKINTOSH_TEST_OUTPUT"]) / "logo-settings.png")
                log = (root / "qs.log").read_text()
                for issue in ("ReferenceError", "TypeError", "Binding loop", "Cannot assign"):
                    self.assertNotIn(issue, log, log[-4000:])

    def test_menu_bar_page_leads_to_the_logo(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = root / "app"
            app.mkdir()
            for entry in Path(SOURCE).iterdir():
                if entry.name != "settings.qml":
                    (app / entry.name).symlink_to(entry)
            text = (Path(SOURCE) / "settings.qml").read_text()
            anchor = "  function navigate(page:string):void{"
            self.assertEqual(text.count(anchor), 1)
            (app / "settings.qml").write_text(text.replace(anchor, """  function pressLogo():bool{
   function press(item){if(item.label===I18n.tr('Logo') && item.kind==='button'){item.activated();return true}
    for(const child of item.children || [])if(press(child))return true
    return false}
   return press(loader.item)}
""" + anchor))

            def route():
                answer = private.ipc("settingsWindow", "state")
                state = json.loads(answer) if answer and answer.startswith("{") else {}
                return state.get("page") if state.get("loaded") else None

            def wait(expected):
                for _ in range(80):
                    if route() == expected:
                        return
                    time.sleep(.1)
                self.fail((root / "qs.log").read_text()[-4000:])

            with screen.PrivateScreen(root, "1000x800", {"QUICKINTOSH_PAGE": "menubar"}) as private:
                private.shell(app / "settings.qml")
                wait("menubar")
                self.assertEqual(private.ipc("settingsWindow", "pressLogo"), "true")
                wait("appearance")


if __name__ == "__main__":
    unittest.main()
