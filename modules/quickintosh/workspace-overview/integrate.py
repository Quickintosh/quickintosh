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
     ("import qs.ui.switcher\n", "import qs.workspaceoverview\n"),
     ("    WindowSwitcher {}\n", "    WorkspaceOverview {}\n"))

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
source = source[:start] + (here / "tile.qml.inc").read_text() + source[start:]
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
     ("readonly property var symbolBounds:({", '"workspacesWidget.png": [33, 33, 62, 62], '),
     ("    readonly property var _widgets: [\n",
      '        { id: "workspacesWidget", name: I18n.tr("Workspaces"), icon: "settings-png/workspacesWidget.png", locked: false },\n'),
     ('{title:I18n.tr("Tools"),ids:[', '"workspacesWidget",'))
