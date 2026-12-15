import importlib.util
import os
from pathlib import Path
import shutil
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / "tools/performance/inventory.py"
spec = importlib.util.spec_from_file_location("inventory", path)
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)
DOM = os.getenv("QUICKINTOSH_QMLDOM") or shutil.which("qmldom")


class Inventory(unittest.TestCase):
    def test_python_symbols_are_structural(self):
        with tempfile.TemporaryDirectory() as folder:
            unit = Path(folder) / "worker.py"
            unit.write_text("# def skipped(): ...\nasync def receive():\n    def nested(): pass\n")
            row = inventory.inspect_file(unit, "worker.py", None)
            self.assertEqual(row["symbols"], [("function", 2, "receive"), ("function", 3, "nested")])
            self.assertEqual(row["status"], "unmeasured")
            unit.write_text("def invalid(")
            self.assertEqual(inventory.inspect_file(unit, "worker.py", None)["parser"], "error")

    @unittest.skipUnless(DOM, "Qt qmldom required")
    def test_repeated_qml_objects_and_bound_children(self):
        with tempfile.TemporaryDirectory() as folder:
            unit = Path(folder) / "Example.qml"
            unit.write_text("""import QtQuick
Item {
    // Timer { id: omitted }
    Timer { id: first; onTriggered: parent.advance() }
    property Timer other: Timer { id: second }
    function advance() {}
}""")
            row = inventory.inspect_file(unit, "Example.qml", DOM)
            self.assertEqual(row["parser"], "qmldom", row)
            timers = [s for s in row["symbols"] if s[0] == "object" and s[2] == "Timer"]
            self.assertEqual({s[3] for s in timers}, {"first", "second"})
            self.assertEqual(len({s[1] for s in timers}), 2)
            self.assertIn(("method", "advance"), [(s[0], s[2]) for s in row["symbols"]])
            self.assertIn(("handler", "onTriggered"), [(s[0], s[2]) for s in row["symbols"]])
