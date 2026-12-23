"""Size, transparency and storage rules for a custom logo."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

TOOL = Path(__file__).resolve().parents[1] / "shell/src/tools/logo-import.py"


@unittest.skipUnless(Image, "Pillow is required")
class LogoImport(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.store = self.home / ".config/quickintosh/logo"
        self.tool = self.home / "logo-import.py"
        self.tool.write_text(TOOL.read_text().replace("@@librsvg@@/bin/rsvg-convert", "rsvg-convert"))

    def draw(self, name, size, mode="RGBA", color=(255, 0, 0, 255)):
        path = self.home / name
        Image.new(mode, size, color).save(path)
        return path

    def run_tool(self, path):
        result = subprocess.run([sys.executable, str(self.tool), str(path)], capture_output=True, text=True,
                                env=dict(os.environ, HOME=str(self.home)))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def stored(self):
        return sorted(self.store.glob("*")) if self.store.exists() else []

    def test_larger_than_the_limit_is_blocked(self):
        for size in ((513, 513), (513, 10), (10, 513), (4000, 4000)):
            with self.subTest(size=size):
                answer = self.run_tool(self.draw("big.png", size))
                self.assertEqual(answer, {"ok": False, "error": "too-large",
                                          "width": size[0], "height": size[1], "limit": 512})
                self.assertEqual(self.stored(), [])

    def test_exact_size_is_kept_as_is(self):
        source = self.draw("exact.png", (512, 512), color=(10, 20, 30, 128))
        answer = self.run_tool(source)
        self.assertTrue(answer["ok"])
        self.assertFalse(answer["enlarged"])
        with Image.open(answer["path"]) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.getpixel((5, 5)), (10, 20, 30, 128))

    def test_smaller_image_is_enlarged_to_the_full_size(self):
        answer = self.run_tool(self.draw("small.png", (32, 32)))
        self.assertTrue(answer["enlarged"])
        with Image.open(answer["path"]) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.getbbox(), (0, 0, 512, 512))

    def test_wide_image_keeps_its_proportions(self):
        answer = self.run_tool(self.draw("wide.png", (64, 32)))
        with Image.open(answer["path"]) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.getchannel("A").getbbox(), (0, 128, 512, 384))

    def test_transparency_is_reported(self):
        clear = Image.new("RGBA", (64, 64))
        clear.paste((255, 255, 255, 255), (16, 16, 48, 48))
        clear.save(self.home / "clear.png")
        self.assertTrue(self.run_tool(self.home / "clear.png")["transparent"])
        self.assertFalse(self.run_tool(self.draw("solid.png", (64, 64)))["transparent"])
        self.assertFalse(self.run_tool(self.draw("solid.jpg", (64, 32), "RGB", (9, 9, 9)))["transparent"])

    def test_changed_content_gets_a_new_path(self):
        first = self.run_tool(self.draw("logo.png", (64, 64)))["path"]
        again = self.run_tool(self.draw("logo.png", (64, 64)))["path"]
        other = self.run_tool(self.draw("logo.png", (64, 64), color=(0, 255, 0, 255)))["path"]
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)
        self.assertEqual(Path(first).parent, self.store)

    def test_unreadable_files_change_nothing(self):
        broken = self.home / "broken.png"
        broken.write_text("not an image")
        truncated = self.home / "truncated.png"
        truncated.write_bytes(self.draw("whole.png", (300, 300)).read_bytes()[:60])
        for path in (broken, truncated, self.home / "missing.png", self.home):
            with self.subTest(path=path.name):
                self.assertEqual(self.run_tool(path), {"ok": False, "error": "unreadable"})
        self.assertEqual(self.stored(), [])

    @unittest.skipUnless(shutil.which("rsvg-convert"), "rsvg-convert is required")
    def test_svg_is_drawn_at_the_full_size(self):
        path = self.home / "logo.svg"
        path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900">'
                        '<circle cx="450" cy="450" r="450"/></svg>')
        answer = self.run_tool(path)
        self.assertTrue(answer["ok"])
        self.assertTrue(answer["transparent"])
        with Image.open(answer["path"]) as image:
            self.assertEqual(image.size, (512, 512))


if __name__ == "__main__":
    unittest.main()
