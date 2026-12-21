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

# Fade the whole Island surface, then unmap it so it cannot intercept input.
edit("rosa/overlays/IslandWindow.qml",
     ("    id: win\n", """    readonly property bool inOverview: NativeSettings.WorkspaceOverviewState.opened
        && win.modelData.name === NativeSettings.WorkspaceOverviewState.output
    property real overviewOpacity: inOverview ? 0 : 1
    Behavior on overviewOpacity {
        NumberAnimation {
            duration: NativeSettings.ShellMotion.duration(win.inOverview ? 150 : 220)
            easing.type: Easing.OutCubic
        }
    }
    Binding { target: win.contentItem; property: "opacity"; value: win.overviewOpacity }
"""),
     ("    visible: win.presentationProgress>0.001", " && win.overviewOpacity > 0"))
# Hide only the menu/status row. Keep its reserved height intact.
edit("ui/topbar/TopBar.qml",
     ("    id: root\n", "    property bool overviewVisible: false\n"),
     ("        opacity: NotchState.expanded || ", "root.overviewVisible || "))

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

for name in ["close.png", "expand_more.png"]:
    shutil.copyfile(here / "assets" / name, gallery / name)
for view in ("StageManagerDialog", "StageManagerPreview"):
    shutil.copyfile(here / (view + ".qml"), root / "settingsapp" / (view + ".qml"))
    with (root / "settingsapp/qmldir").open("a") as out:
        out.write(f"\n{view} {view}.qml\n")
section = (here / "DesktopOptions.qml.inc").read_text()
edit("ui/settings/pages/DockPage.qml", ("import QtQuick\n", "import qs.tahoedock as Dock\n"),
     ("    DockSettingsPreview{}\n", section))
rows = [
    ("", "Desktop %1", "Mesa %1", "Escritorio %1", "Bureau %1"),
    ("", "Windows & Apps", "Janelas e Apps", "Ventanas y apps", "Fenêtres et apps"),
    ("", "Customize…", "Personalizar…", "Personalizar…", "Personnaliser…"),
    ("", "Recent applications", "Aplicativos recentes", "Aplicaciones recientes", "Applications récentes"),
    ("", "Desktop items", "Itens da mesa", "Ítems del escritorio", "Éléments du bureau"),
    ("", "Show windows from an application", "Mostrar janelas de um aplicativo", "Mostrar ventanas de una aplicación", "Afficher les fenêtres d’une application"),
    ("", "One at a Time", "Uma por vez", "De una en una", "Une à la fois"),
    ("", "All at Once", "Todas de uma vez", "Todas a la vez", "Toutes à la fois"),
    ("", "Default web browser", "Navegador padrão", "Navegador por omisión", "Navigateur par défaut"),
    ("", "None", "Nenhuma", "Ninguna", "Aucune"),
    ("", "Assign To", "Atribuir a", "Asignar a", "Attribuer à"),
    ("", "All Desktops", "Todas as Mesas", "Todos los escritorios", "Tous les bureaux"),
    ("", "This Desktop", "Esta Mesa", "Este escritorio", "Ce bureau"),
    ("", "Show windows of this app", "Mostrar janelas deste app", "Mostrar ventanas de esta app", "Afficher les fenêtres de cette app"),
]
for i, lang in enumerate(["en", "pt_BR", "es", "fr"], 1):
    file = root / "assets/i18n" / (lang + ".json")
    data = json.loads(file.read_text())
    for row in rows:
        data[row[1]] = row[i]
    data["Remove Workspace"] = ["Remove Workspace", "Remover mesa", "Eliminar escritorio", "Supprimer le bureau"][i-1]
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2))
edit("ui/desktop/DesktopLayer.qml", ("model: WidgetState.showDesktopIcons", " && (!SettingsPreferences.stageManager.enabled || SettingsPreferences.stageManager.desktopItems)"))

dock = root / "tahoedock/TahoeDockSurface.qml"
edit("tahoedock/TahoeDockSurface.qml",
     ("function focusWindow(address,candidates){", """
  if (WorkspaceOverviewState.opened && /^0x[0-9a-f]+$/i.test(address)) {
   WorkspaceOverviewState.showWindow(address)
   return
  }
  if (StageManagerState.selectAddress(address)) return"""),
     ("  id:dock\n", """  readonly property bool inOverview:WorkspaceOverviewState.opened && screen?.name === WorkspaceOverviewState.output
  visible:!inOverview || WorkspaceOverviewState.raiseDock
"""),
     ("readonly property bool shown:", "dock.inOverview || "))
# Keep the reserved edge alive while remapping the visible surface above the
# overview. A layer change alone doesn't bring an existing surface to front.
text = dock.read_text()
zone = "exclusiveZone:options.hoverToReveal || controller.fullscreenActive ? 0 : root.thickness+root.metrics.edge"
anchor = " PanelWindow {\n  id:dock"
assert text.count(zone) == 1 and text.count(anchor) == 1
text = text.replace(zone, "exclusionMode:ExclusionMode.Ignore")
text = text.replace(anchor, """ PanelWindow {
  screen:dock.screen
  anchors{bottom:!root.vertical;top:root.vertical;left:options.position==='left' || !root.vertical;right:options.position==='right' || !root.vertical}
  implicitWidth:1;implicitHeight:1
  color:"transparent"
  mask:Region{}
  WlrLayershell.namespace:"quickintosh:dock-inset"
  exclusiveZone:options.hoverToReveal || controller.fullscreenActive ? 0 : root.thickness+root.metrics.edge
 }
""" + anchor)
dock.write_text(text.replace("namespace:'quickshell:dock';WlrLayershell.layer:WlrLayer.Top",
                             "namespace:'quickshell:dock';WlrLayershell.layer:dock.inOverview ? WlrLayer.Overlay : WlrLayer.Top"))
