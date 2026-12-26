"""Check provenance records in the checkout and, optionally, a built shell."""
import hashlib
import json
import os
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULES = ROOT / "modules/quickintosh"
SHELL = ROOT / "shell/src"
BUILT = os.environ.get("QUICKINTOSH_TEST_SOURCE")


class DistributionNotices(unittest.TestCase):
    def test_documents(self):
        for name in ("README.md", "docs/presentation/en.md", "docs/presentation/pt.md",
                     "docs/presentation/es.md"):
            path = ROOT / name
            links = re.findall(r"\]\(([^)]*THIRD_PARTY\.md)\)", path.read_text())
            self.assertIn(ROOT / "THIRD_PARTY.md", [(path.parent / link).resolve() for link in links])
        notice = (ROOT / "THIRD_PARTY.md").read_text()
        for link in re.findall(r"\]\(([^)]+)\)", notice):
            if not link.startswith("https://"):
                filename, _, anchor = link.partition("#")
                target = ROOT / filename
                self.assertTrue(target.exists(), link)
                if anchor:
                    headings = re.findall(r"^#+ +(.+)$", target.read_text(), re.MULTILINE)
                    self.assertIn(anchor, [h.lower().replace(" ", "-") for h in headings], link)
        origin = json.loads((ROOT / "upstream/SOURCES.json").read_text())["quickintosh"]
        self.assertIn(origin["repository"] + "/tree/" + origin["revision"], notice)

    def test_shader_sources(self):
        folder = SHELL / "assets/shaders"
        # GlassRim still needs this single precompiled fragment.
        self.assertEqual([p.name for p in folder.rglob("*.qsb")], ["grxframe.frag.qsb"])
        entries = json.loads((ROOT / "shell/shaders.json").read_text())
        sources = {ROOT / "shell" / entry["source"] for entry in entries}
        for path in folder.rglob("*"):
            if path.suffix in {".frag", ".vert"}:
                self.assertIn(path, sources)
        if BUILT:
            compiled = Path(BUILT) / "assets/shaders"
            expected = {entry["output"] for entry in entries if entry["output"].startswith("assets/shaders/")}
            expected.add("assets/shaders/grxframe.frag.qsb")
            self.assertEqual({p.relative_to(BUILT).as_posix() for p in compiled.rglob("*.qsb")}, expected)

    def test_widget_fonts(self):
        folder = SHELL / "assets/fonts/creative"
        manifest = json.loads((folder / "SOURCES.json").read_text())
        for entry in manifest["fonts"]:
            font = folder / entry["family"] / entry["file"]
            self.assertTrue((font.parent / "OFL.txt").is_file())
            self.assertEqual(hashlib.sha256(font.read_bytes()).hexdigest(), entry["sha256"], font)
            self.assertIn(manifest["commit"], entry["source"])

    @unittest.skipUnless(BUILT, "Set QUICKINTOSH_TEST_SOURCE to the assembled shell")
    def test_packaged_notices(self):
        shell = Path(BUILT)
        self.assertFalse((shell / "core/widgets.json").exists())
        self.assertFalse(list(shell.rglob("*.kate-swp")))
        for effect in ("burn", "fade"):
            self.assertTrue((shell / f"ui/lockscreen/mac/{effect}.frag.qsb").is_file())
        notices = shell / "THIRD_PARTY_LICENSES"
        files = [(ROOT / "THIRD_PARTY.md", shell / "THIRD_PARTY.md"),
                 (ROOT / "upstream/SOURCES.json", shell / "SOURCES.json"),
                 (SHELL / "LICENSE", shell / "LICENSE")]
        files.extend((p, notices / p.name) for p in (ROOT / "THIRD_PARTY_LICENSES").iterdir() if p.is_file())
        for line in (ROOT / "shell/notices.txt").read_text().splitlines():
            if not line.startswith("#"):
                installed, name = line.split()
                files.append((SHELL / name, notices / "quickintosh" / installed))
        for p in MODULES.rglob("*"):
            if p.is_file() and re.search(r"LICENSE|COPYING|NOTICE|OFL\.txt|MIT\.txt|^SOURCES\.", p.name):
                files.append((p, notices / "quickintosh" / p.relative_to(MODULES)))
        for src, dest in files:
            with self.subTest(file=src.relative_to(ROOT)):
                self.assertTrue(dest.is_file(), dest)
                self.assertEqual(src.read_bytes(), dest.read_bytes(), dest)


if __name__ == "__main__":
    unittest.main()
