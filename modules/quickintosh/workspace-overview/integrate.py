"""Control Center workspace button and the full-screen workspace overview."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent


def edit(name, *changes):
    """Insert each text after its anchor, which must occur exactly once."""
    path = root / name
    source = path.read_text()
    for anchor, addition in changes:
        if source.count(anchor) != 1:
            raise ValueError(f"{name}: expected one anchor: {anchor!r}")
        source = source.replace(anchor, anchor + addition)
    path.write_text(source)


module = root / "workspaceoverview"
module.mkdir()
views = ["WorkspaceOverview", "DesktopTile", "WindowCard", "WindowPreview"]
for name in [view + ".qml" for view in views] + ["OverviewModel.js"]:
    shutil.copyfile(here / name, module / name)
(module / "qmldir").write_text("".join(f"{view} {view}.qml\n" for view in views))
shutil.copyfile(here / "WorkspaceOverviewState.qml", root / "services/WorkspaceOverviewState.qml")
qmldir = root / "services/qmldir"
qmldir.write_text(qmldir.read_text() + "\nsingleton WorkspaceOverviewState WorkspaceOverviewState.qml\n")

edit("shell.qml",
     ("            exclusiveZone: topBarWindow.hideBar ? 0 : barHeight\n",
      '            Binding { target: WorkspaceOverviewState; property: "menuBarZone"; '
      'when: topBarWindow.screen?.name === WorkspaceOverviewState.output; value: topBarWindow.exclusiveZone }\n'),
     ("import qs.ui.switcher\n", "import qs.workspaceoverview\n"),
     ("    WindowSwitcher {}\n", "    WorkspaceOverview { id: missionControl }\n"),
     ("            id: topBarWindow\n",
      "            readonly property bool overviewVisible: missionControl.presented && screen?.name === WorkspaceOverviewState.output\n"),
     ("                anchors.fill:_topBarItem\n", "                overviewVisible: topBarWindow.overviewVisible\n"),
     ("                id: _topBarItem\n", "                overviewVisible: topBarWindow.overviewVisible\n"))

edit("components/MenuBarBackground.qml",
     (" property bool fullscreen:false\n", " property bool overviewVisible:false\n"),
     ("\n visible:", "!root.overviewVisible && "))
# Hide only the menu/status row. Keep the island, layer and reserved height intact.
edit("ui/topbar/TopBar.qml",
     ("    id: root\n", "    property bool overviewVisible: false\n"),
     ("        opacity: NotchState.expanded || root.rosaTakeover ? 0 : 1\n",
      "        visible: !root.overviewVisible\n"))

edit("services/ControlCatalog.qml",
     ("readonly property var controls: ExtraControls.entries.concat([\n",
      '        { id: "workspacesWidget", title: I18n.tr("Workspaces"), icon: "imac.svg", '
      'category: "utilities", w: 2, h: 1, subtitle: "" },\n'))
controls = "ui/topbar/statusarea/controlcenter/"
edit(controls + "ControlPreview.qml", ("readonly property var glyphs:({", "workspacesWidget:'grid',"))

# The button sits with the other delegates, immediately before Wi-Fi's.
path = root / controls / "ControlCenter.qml"
source = path.read_text()
wifi = source.index('ControlCatalog.instancesOfType("wifiWidget")')
start = source.rindex("                    Repeater {", 0, wifi)
source = source[:start] + (here / "stage-tile.qml.inc").read_text() + (here / "tile.qml.inc").read_text() + source[start:]
path.write_text(source)
edit(controls + "ControlCenter.qml",
     ("    signal closing()\n",
      '    Binding { target: WorkspaceOverviewState; property: "tileShown"; '
      'value: root.opened && ShellConfig.ccWidgetVisible("workspacesWidget") }\n'))

# Opt-in: nothing here places the button. It is offered by Edit Controls (the
# catalog entry above) and by this Settings switch.
icons = root / "assets/icons/settings-png"
icons.chmod(icons.stat().st_mode | 0o200)
for name in ["workspacesWidget.png", "light-workspacesWidget.png"]:
    shutil.copyfile(here / "assets" / name, icons / name)
edit("ui/settings/pages/ControlCenterPage.qml",
     ("    readonly property var _widgets: [\n",
      '        { id: "workspacesWidget", name: I18n.tr("Workspaces"), icon: "settings-png/workspacesWidget.png", locked: false },\n'),
     ('{title:I18n.tr("Tools"),ids:[', '"workspacesWidget",'))

# Stage Manager is separate from stageWidget, the existing capture-region tool.
import json
for name in ["StageManager.qml", "StageModel.js"]:
    shutil.copyfile(here / name, module / name)
with (module / "qmldir").open("a") as out:
    out.write("StageManager StageManager.qml\n")
shutil.copyfile(here / "StageManagerState.qml", root / "services/StageManagerState.qml")
with qmldir.open("a") as out:
    out.write("singleton StageManagerState StageManagerState.qml\n")
edit("shell.qml", ("    WorkspaceOverview { id: missionControl }\n", "    StageManager {}\n"))
for name in ["stageManagerWidget.png", "light-stageManagerWidget.png"]:
    shutil.copyfile(here / "assets" / name, icons / name)
gallery = root / "assets/control-gallery"
gallery.chmod(gallery.stat().st_mode | 0o200)
shutil.copyfile(here / "assets/stageManagerWidget.png", gallery / "stageManager.png")
edit("services/ControlCatalog.qml",
     ("readonly property var controls: ExtraControls.entries.concat([\n",
      '        { id: "stageManagerWidget", title: "Stage Manager", icon: "settings-png/stageManagerWidget.png", category: "utilities", w: 1, h: 1, subtitle: "" },\n'))
edit(controls + "ControlPreview.qml", ("readonly property var glyphs:({", "stageManagerWidget:'stageManager',"))
edit("ui/settings/pages/ControlCenterPage.qml",
     ("    readonly property var _widgets: [\n",
      '        { id: "stageManagerWidget", name: "Stage Manager", icon: "settings-png/stageManagerWidget.png", locked: false },\n'),
     ('{title:I18n.tr("Tools"),ids:[', '"stageManagerWidget",'))

rows = [
    ("enabled", "Stage Manager", "Stage Manager", "Stage Manager", "Stage Manager"),
    ("recents", "Show recent apps", "Mostrar aplicativos recentes", "Mostrar apps recientes", "Afficher les apps récentes"),
    ("together", "Show all windows of an app together", "Mostrar juntas as janelas de cada aplicativo", "Agrupar ventanas de cada app", "Regrouper les fenêtres de chaque app"),
    ("desktopItems", "Show desktop items", "Mostrar itens da mesa", "Mostrar elementos del escritorio", "Afficher les éléments du bureau"),
    ("reduceMotion", "Reduce motion", "Reduzir movimento", "Reducir movimiento", "Réduire les animations"),
]
section = '    ContentSection {\n        title: "Stage Manager"\n'
for key, label, *_ in rows:
    prop = "SettingsPreferences." + ("accessibility" if key == "reduceMotion" else "stageManager") + "." + key
    section += f'''        ConfigSwitch {{
            text: I18n.tr("{label}")
            checked: {prop}
            onToggled: v => {prop} = v
        }}
'''
edit("ui/settings/pages/DockPage.qml", ("    DockSettingsPreview{}\n", section + "    }\n"))
for i, lang in enumerate(["en", "pt_BR", "es", "fr"], 1):
    file = root / "assets/i18n" / (lang + ".json")
    data = json.loads(file.read_text())
    for row in rows:
        data.setdefault(row[1], row[i])
    data["Remove Workspace"] = ["Remove Workspace", "Remover mesa", "Eliminar escritorio", "Supprimer le bureau"][i-1]
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2))
edit("ui/desktop/DesktopLayer.qml", ("model: WidgetState.showDesktopIcons", " && (!SettingsPreferences.stageManager.enabled || SettingsPreferences.stageManager.desktopItems)"))

dock = root / "tahoedock/TahoeDockSurface.qml"
text = dock.read_text().replace("namespace:'quickshell:dock';WlrLayershell.layer:WlrLayer.Top", "namespace:'quickshell:dock';WlrLayershell.layer:WorkspaceOverviewState.opened ? WlrLayer.Overlay : WlrLayer.Top")
text = text.replace("function focusWindow(address,candidates){", "function focusWindow(address,candidates){\n  if (StageManagerState.selectAddress(address)) return")
zone = "exclusiveZone:options.hoverToReveal || controller.fullscreenActive ? 0 : root.thickness+8"
assert text.count(zone) == 1
text = text.replace(zone, "exclusiveZone:WorkspaceOverviewState.opened && screen.name === WorkspaceOverviewState.output ? root.thickness+8 : (options.hoverToReveal || controller.fullscreenActive ? 0 : root.thickness+8)")
dock.write_text(text.replace("readonly property bool shown:", "readonly property bool shown:WorkspaceOverviewState.opened || "))
