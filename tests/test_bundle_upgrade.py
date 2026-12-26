"""Activate two real Nix outputs in temporary homes, without starting a session."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_arch_installer import mod as installer


@unittest.skipUnless(os.getenv("QI_REFERENCE_BUNDLE") and os.getenv("QI_CANDIDATE_BUNDLE"),
                     "set QI_REFERENCE_BUNDLE and QI_CANDIDATE_BUNDLE to two Arch outputs")
class BundleUpgrade(unittest.TestCase):
    def test_install_and_upgrade(self):
        baseline = Path(os.environ["QI_REFERENCE_BUNDLE"]).resolve(strict=True)
        candidate = Path(os.environ["QI_CANDIDATE_BUNDLE"]).resolve(strict=True)
        self.assertNotEqual(baseline, candidate)
        for bundles in ((candidate,), (baseline, candidate)):
            with self.subTest(upgrade=len(bundles) > 1), tempfile.TemporaryDirectory() as tmp, \
                    patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp + "/.config",
                               XDG_STATE_HOME=tmp + "/.local/state", DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent"):
                home = Path(tmp)
                generations = []
                preferences = {
                    ".config/hypr/hyprland.conf": "monitor=,preferred,auto,1.25\n",
                    ".config/quickintosh/core/alarms.json": '{"list":[]}\n',
                    ".cache/quickshell/spotlight_todos.json": '[{"id":1,"done":false,"text":"test"}]\n',
                    ".config/quickintosh/shell-config.json": '{"appearance":{"mode":"dark"}}\n',
                }
                for name, data in preferences.items():
                    (home / name).parent.mkdir(parents=True, exist_ok=True)
                    (home / name).write_text(data)
                for bundle in bundles:
                    activation = installer.Activation(home, "arch")
                    activation.activate(bundle)
                    current = installer.Activation(home, "arch")
                    link = Path(current.data["bundle"])
                    self.assertTrue(link.is_symlink())
                    self.assertTrue((link / "runtime/bin/quickintosh").is_file())
                    generations.append((link, bundle))
                    for path, target in generations:
                        self.assertEqual(path.resolve(strict=True), target)
                    for name, data in preferences.items():
                        self.assertEqual((home / name).read_text(), data)
                current.uninstall()
                for name, data in preferences.items():
                    self.assertEqual((home / name).read_text(), data)


if __name__ == "__main__":
    unittest.main()
