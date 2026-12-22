"""Applications grid columns and rows: More menu, Settings and keyboard stride, offscreen."""
from pathlib import Path
import re
import tempfile
import unittest

import test_qml_interface as qml

BROWSER = qml.ROOT / "modules/quickintosh/spotlight-search/browser"
INTEGRATE = (BROWSER / "integrate.py").read_text()
LOCALIZATION = qml.ROOT / "modules/quickintosh/localization/authored.tsv"


def between(text, start, end):
    a = text.index(start) + len(start)
    return text[a:text.index(end, a)]


SINGLETONS = {
    "I18n": 'property string lang: "en"\nproperty string localeName: "en"\n'
            'function tr(text, context) { return "[" + text + "]" }',
    "SettingsLauncher": 'property string page: ""\nfunction open(name) { page = name }',
    "Theme": 'property color textPrimary: "black"\nproperty color textSecondary: "gray"\n'
             'property color separator: "gray"\nproperty color fillHover: "gray"\nproperty color fillControl: "gray"\n'
             'property color controlTrack: "gray"\nproperty color panel: "white"\nproperty color panelRim: "gray"\n'
             'property bool plainSurfaces: true',
    "AppearanceState": 'property color wallpaperAccent: "blue"',
    "LayeredIcons": 'property bool customApps: false\nproperty string appsSymbol: ""',
    "SettingsPreferences": 'property var accessibility: ({reduceMotion: true})',
}

SHELL = """import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import "ui/topbar/statusarea/spotlight"
import "ui/settings/pages"
ShellRoot {
 id: shell
 function fail(message) { console.error("FAIL", message); Qt.exit(3) }
 function check(value, expected, message) {
  if (JSON.stringify(value) !== JSON.stringify(expected))
   fail(message + ": " + JSON.stringify(value) + " != " + JSON.stringify(expected))
  return JSON.stringify(value) === JSON.stringify(expected)
 }
 FloatingWindow {
  id: window
  visible: true; implicitWidth: 1200; implicitHeight: 760
  QtObject {
   id: win
   property string selectedAction: "applications"
   property var answers: Array.from({length: 40}, (_, i) => ({id: "app" + i, name: "App " + i, execute: function() {}}))
   property var appItems: answers
   property int currentIdx: 0
   property bool visible: true
   function clickAction(action) { selectedAction = action }
   function focusInput() {}
   function closeGracefully() {}
   function doClose() {}
  }
  QtObject {
   id: host
   property bool askMode: false
   property var appCategoryOrder: []
   property var appUsage: ({})
   function queueFileSearch(query) {}
   function askAssistant(draft, voice) {}
  }
  Item { id: field; property string text: ""; property bool hasPreedit: false; function applyPrefix(prefix) {} }
  Item { id: results; property real contentY: 0; function positionViewAtIndex(i, mode) {} function positionViewAtBeginning() {} function run(row) {} }
  Item {
   id: grid
   // Same panel geometry as Spotlight: panel margins 4 + 4 and grid margins 10 + 10.
   width: Math.min(shell.screenWidth - 24, nav.panelWidth) - 28
   property real offset: 0
   GRID_COLUMNS_FORMULA
   function reveal(index) {}
   function resetPosition() {}
  }
  SpotlightBrowser { id: nav; win: win; host: host; field: field; grid: grid; results: results }
  ColumnLayout { width: 600; SpotlightPage { id: page } }
 }
 function menu() {
  for (const child of nav.data) if (child.objectName === "spotlight-options") return child
  fail("no options menu")
 }
 function keys() { return menu().commands.map(row => row.key) }
 function row(name) {
  const stack = [page]
  while (stack.length) {
   const item = stack.pop()
   if (item.objectName === name) return item
   for (const child of item.children) stack.push(child)
  }
  fail("no settings row " + name)
 }
 function key(code) { return nav.key({key: code, modifiers: Qt.NoModifier, text: ""}) }
 property int step: 0
 property int screenWidth: 1200
 Timer {
  interval: 30; running: true; repeat: true
  onTriggered: {
   const prefs = ShellConfig.options.spotlight
   const columns = shell.row("spotlight-grid-columns"), rows = shell.row("spotlight-grid-rows")
   switch (shell.step++) {
   case 0:
    shell.check([prefs.gridColumns, nav.gridColumns, nav.panelWidth, grid.columns], [7, 7, 680, 7], "default keeps seven columns at 680 px")
    nav.options()
    break
   case 1: {
    const list = menu().commands
    const index = keys().indexOf("columns")
    if (index < 0) { shell.fail("More menu lacks Columns: " + keys()); return }
    shell.check(list[index].label, "[Columns] · 7", "columns label")
    shell.check(list[keys().indexOf("rows")].label, "[Visible rows] · 4", "rows label")
    shell.check(list.filter(item => item.divider).map(item => item.key), ["applications", "changeSearch", "settings"], "dividers")
    menu().pick(index)
    break
   }
   case 2:
    shell.check(keys(), ["columns:4", "columns:5", "columns:6", "columns:7", "columns:8", "columns:9", "columns:10"], "column choices")
    shell.check(menu().commands.filter(item => item.checked).map(item => item.key), ["columns:7"], "current column")
    menu().pick(keys().indexOf("columns:9"))
    break
   case 3:
    shell.check([prefs.gridColumns, nav.gridColumns, nav.panelWidth, grid.columns], [9, 9, 856, 9], "nine columns widen the panel")
    shell.check(columns.selection, 9 - 4, "Settings follows the More menu")
    nav.explicitSelection = true
    win.currentIdx = 0
    key(Qt.Key_Down)
    shell.check(win.currentIdx, 9, "Down moves one row of nine")
    key(Qt.Key_Right)
    shell.check(win.currentIdx, 10, "Right moves one tile")
    key(Qt.Key_Up)
    shell.check(win.currentIdx, 1, "Up moves one row of nine")
    columns.picked(0)
    rows.picked(6 - 2)
    break
   case 4:
    shell.check([prefs.gridColumns, nav.gridColumns, nav.panelWidth, grid.columns], [4, 4, 416, 4], "Settings sets four columns")
    shell.check([prefs.gridRows, nav.visibleRows], [6, 6], "Settings sets the rows")
    win.currentIdx = 1
    key(Qt.Key_Down)
    shell.check(win.currentIdx, 5, "Down moves one row of four")
    nav.options()
    break
   case 5:
    shell.check(menu().commands[keys().indexOf("columns")].label, "[Columns] · 4", "menu follows Settings")
    menu().close()
    prefs.gridColumns = 10
    shell.screenWidth = 800
    break
   case 6:
    // Ten columns need 944 px; a narrow screen keeps the tile size and fits fewer.
    shell.check([nav.panelWidth, grid.columns, columns.selection], [944, 8, 6], "narrow screen fits fewer columns")
    prefs.gridColumns = 99
    prefs.gridRows = 0
    break
   case 7:
    shell.check([nav.gridColumns, nav.visibleRows, columns.selection, rows.selection], [10, 2, 6, 0], "stored values are clamped")
    prefs.layoutMode = "list"
    nav.options()
    break
   case 8:
    shell.check(nav.panelWidth, 680, "list layout keeps its width")
    shell.check(keys().includes("columns"), false, "list layout has no Columns entry")
    menu().close()
    prefs.layoutMode = "auto"
    win.selectedAction = "files"
    break
   case 9:
    shell.check(nav.panelWidth, 680, "Files keep their width")
    console.log("COLUMNS_OK")
    Qt.quit()
   }
  }
 }
}
"""

STUBS = {
    "components/glass/BoxGlass.qml": "import QtQuick\nRectangle { property bool transparent; property bool highlightEnabled }\n",
    "components/ContentSection.qml": "import QtQuick\nimport QtQuick.Layouts\nColumnLayout { property string title }\n",
    "components/ConfigSwitch.qml": "import QtQuick\nItem { property string text; property bool checked; signal toggled(bool value) }\n",
    "components/SettingsRow.qml": """import QtQuick
import QtQuick.Layouts
Item {
 property string label; property string kind; property var choices: []; property int selection: 0
 property string buttonText; signal picked(int index); signal activated()
}
""",
}


@unittest.skipUnless(qml.QS, "requires QuickShell")
class GridColumns(unittest.TestCase):
    def build(self, root):
        spot = root / "ui/topbar/statusarea/spotlight"
        spot.mkdir(parents=True)
        for name in ("SpotlightBrowser.qml", "SpotlightMenu.qml", "SpotlightButton.qml", "Library.js"):
            (spot / name).write_text((BROWSER / name).read_text())
        services = root / "services"
        services.mkdir()
        spotlight = between(INTEGRATE, "save(config, once(config.read_text(), anchor, anchor + '''", "'''))")
        SINGLETONS["ShellConfig"] = ("property QtObject options: QtObject {\n property QtObject spotlight: QtObject {"
                                     + spotlight + "\n  property var sources: ({applications: true, files: true, actions: true})\n }\n}")
        for name, body in SINGLETONS.items():
            (services / f"{name}.qml").write_text(f"pragma Singleton\nimport QtQuick\nimport Quickshell\nSingleton {{\n{body}\n}}\n")
        for name, text in STUBS.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text)
        section = between(INTEGRATE, "save(settings, ", "    ContentSection {\n        title: I18n.tr(\"Spotlight\")")
        imports = re.findall(r"'(import [^']+)\\n'", section)
        body = between(INTEGRATE, "settings.read_text().replace(anchor, '''", "''' + anchor, 1)")
        pages = root / "ui/settings/pages"
        pages.mkdir(parents=True)
        (pages / "SpotlightPage.qml").write_text("\n".join(imports) + "\nimport QtQuick\nimport QtQuick.Layouts\n"
                                                 "import Quickshell\nimport qs.services\nimport qs.components\n"
                                                 "ColumnLayout {\n" + body + "\n}\n")
        columns = (qml.ROOT / "modules/quickintosh/optimize.py").read_text()
        columns = re.search(r"readonly property int columns: .*", columns)[0].replace("root.", "grid.")
        return SHELL.replace("GRID_COLUMNS_FORMULA", columns)

    def test_more_menu_settings_and_keyboard_share_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            program = self.build(Path(directory))
            output = qml.Interface.run_qml(self, directory, program)
        self.assertNotIn("FAIL", output)
        self.assertNotRegex(output, r"(?:ReferenceError|TypeError|Binding loop|Unable to assign)")
        self.assertIn("COLUMNS_OK", output)


class Integration(unittest.TestCase):
    def test_spotlight_sizes_follow_the_columns(self):
        self.assertIn("? nav.panelWidth : 680", INTEGRATE)
        # Row estimation uses the grid's own column count rather than a copy of its formula.
        self.assertIn("win.answers.length / grid.columns", INTEGRATE)
        self.assertIn("property int gridColumns: 7", INTEGRATE)

    def test_labels_are_localized(self):
        rows = {line.split("|")[0]: line.split("|")[1:] for line in LOCALIZATION.read_text().splitlines()
                if line and not line.startswith("#")}
        for key in ("Columns", "Visible rows", "Applications grid columns", "Applications grid rows"):
            with self.subTest(key=key):
                self.assertTrue(key in rows, key)
                self.assertEqual(len(rows[key]), 2)
                self.assertTrue(all(rows[key]))


if __name__ == "__main__":
    unittest.main()
