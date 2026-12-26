"""Run the Spotlight expression language in the same JS engine as the shell."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class SpotlightMath(unittest.TestCase):
    def test_expressions(self):
        with tempfile.TemporaryDirectory() as directory:
            shutil.copyfile(SOURCE / "ui/topbar/statusarea/spotlight/SpotlightCalc.js",
                            Path(directory) / "Calculator.js")
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import "Calculator.js" as Calculator
Scope {
    Timer { running: true; interval: 1; onTriggered: verify() }
    function verify() {
        const cases = [
            ["-2^2", "-4"], ["2^-3", "0.125"], ["2^3^2", "512"],
            ["1/2(3+4)", "0.0714285714286"], ["3!!", "720"], ["0!", "1"],
            ["2×3÷4", "1.5"], ["40%2", "0.8"], ["2PI/tau", "1"],
            ["max(2,min(4,5),sqrt(9))", "4"], ["log(100)+ln(e)", "3"],
            [".25e+2", "25"], ["ln(0)", "-∞"], ["1e17", "1.00000000000e+17"],
            ["1/0", "Division par zéro"], ["(1", "Parenthèse fermante manquante"],
            ["171!", "Nombre trop grand pour la factorielle"], ["2+", "Expression incomplète"],
            ["sqrt(-1)", "Résultat indéfini"], ["constructor(2)", "Fonction inconnue : constructor"]
        ]
        for (const entry of cases) {
            const input = entry[0], expected = entry[1]
            const result = Calculator.evaluate(input)
            if ((result.ok ? result.display : result.error) !== expected) {
                console.error(input, JSON.stringify(result), expected)
                Qt.exit(2)
                return
            }
        }
        console.log("EXPRESSIONS_OK")
        Qt.quit()
    }
}''')
            self.assertIn("EXPRESSIONS_OK", output)
