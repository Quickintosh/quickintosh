"""Every QML file of the built shell compiles: no import, type or property it names is missing."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
PROBE = """import QtQuick
import Quickshell
Scope {
    readonly property var files: %s
    Component.onCompleted: {
        for (const file of files) {
            const component = Qt.createComponent(Quickshell.shellPath(file))
            if (component.status === Component.Error) console.log("BROKEN", component.errorString())
        }
        console.log("COMPILED", files.length)
        Qt.callLater(Qt.quit)
    }
}
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class ShellCompiles(unittest.TestCase):
    def test_every_file(self):
        source = Path(SOURCE)
        files = sorted(str(path.relative_to(source)) for path in source.rglob("*.qml") if path != source / "shell.qml")
        with tempfile.TemporaryDirectory() as directory:
            for entry in source.iterdir():
                if entry.name != "shell.qml":
                    (Path(directory) / entry.name).symlink_to(entry)
            (Path(directory) / "shell.qml").write_text(PROBE % json.dumps(files))
            # The Intelligence window is a separate process with web modules of its own.
            modules = os.environ["NIXPKGS_QT6_QML_IMPORT_PATH"] + ":" + os.environ["QUICKINTOSH_INTELIGENCE_QML_IMPORTS"]
            environment = {**os.environ, "NIXPKGS_QT6_QML_IMPORT_PATH": modules}
            result = subprocess.run([QS, "-p", directory], env=environment, capture_output=True, text=True, timeout=240)
        output = result.stdout + result.stderr
        broken = [line for line in output.splitlines() if "BROKEN" in line]
        self.assertEqual(broken, [])
        self.assertIn(f"COMPILED {len(files)}", output)


if __name__ == "__main__":
    unittest.main()
