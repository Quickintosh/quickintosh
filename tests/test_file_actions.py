import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

actions = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                            "modules/quickintosh/file-menu/actions.py"))
run = actions["run"]


class FileActions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "foto #1.png"

    def test_shortcut(self):
        self.path.mkdir()
        self.assertEqual(run("shortcut", self.path).resolve(), self.path)

    def test_failed_copy(self):
        self.path.touch()
        with self.assertRaises(ZeroDivisionError):
            actions["create"](self.path, ".jpg", lambda stream: 1 / 0)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_background(self):
        self.path.touch()
        with patch("subprocess.run") as invoke:
            run("wallpaper", self.path)
            self.assertTrue(invoke.call_args.args[0][-1].endswith("foto%20%231.png"))

    def test_images(self):
        from PIL import Image
        Image.new("RGB", (20, 10)).save(self.path)
        original = self.path.read_bytes()
        for action in ("rotate-right", "rotate-left", "png", "jpeg", "webp"):
            result = run(action, self.path)
            with Image.open(result) as img:
                self.assertEqual(img.size, (10, 20) if action.startswith("rotate") else (20, 10))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(len(list(self.path.parent.iterdir())), 6)


if __name__ == "__main__":
    unittest.main()
