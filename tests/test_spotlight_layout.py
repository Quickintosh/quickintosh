"""Exercise the packaged grid geometry and row grouping without opening a panel."""
import os
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")


@unittest.skipUnless(SOURCE and qml.QS, "requires built shell and QuickShell")
class SpotlightLayout(unittest.TestCase):
    def test_hidden_grid_does_not_reflow(self):
        base = Path(SOURCE) / "ui/topbar/statusarea/spotlight"
        window = (base / "SpotlightWindow.qml").read_text()
        grid = (base / "SpotlightCategoryGrid.qml").read_text()
        geometry = window.split("SpotlightCategoryGrid {", 1)[1].split("items:", 1)[0]
        grouping = grid[grid.index("readonly property int columns:"):grid.index("component Tile:")]
        program = """import QtQuick
import Quickshell
Scope {
 id:win
 property bool gridMode:true
 property bool showingShellOutput:false
 property int changes:0
 property int step:0
 Item {
  id:resultsContainer
  width:672; height:480
  Item {
   GEOMETRY
   property var filteredItems:Array.from({length:400}, (_,i)=>i)
   property bool sectioned:false
   GROUPING
   onRowModelChanged: win.changes++
  }
 }
 Timer {
  interval:1; running:true; repeat:true
  onTriggered:{
   if (win.step===0) {
    if(grid.x!==10 || grid.y!==10 || grid.width!==652 || grid.height!==460 || grid.rowModel.length!==58) {Qt.exit(2);return}
    // Issue #15: the same margin on both sides, and tiles 78 px wide that never overlap.
    const at=Array.from({length:grid.columns},(_,i)=>grid.columnX(i))
    if(grid.columns!==7 || at[0]!==0 || at[6]!==652-78 || at.some((x,i)=>i && x-at[i-1]<88)) {console.log('COLUMNS',at);Qt.exit(4);return}
    win.gridMode=false
    win.changes=0
   } else if(win.step<=20) {
    resultsContainer.width-=17
    resultsContainer.height-=20
   } else if(win.step===21) {
    console.log("HIDDEN_REFLOWS",win.changes)
    win.gridMode=true
   } else {
    if(grid.width!==312 || grid.height!==60 || grid.rowModel.length!==134) {Qt.exit(3);return}
    console.log("GRID_OK")
    Qt.quit()
   }
   win.step++
  }
 }
}
"""
        program = program.replace("GEOMETRY", geometry).replace(
            "GROUPING", grouping.replace("I18n.tr", "qsTr").replace("root.", "grid."))
        with tempfile.TemporaryDirectory() as directory:
            output = qml.Interface.run_qml(self, directory, program)
        self.assertIn("GRID_OK", output)
        self.assertIn("HIDDEN_REFLOWS 0", output)
