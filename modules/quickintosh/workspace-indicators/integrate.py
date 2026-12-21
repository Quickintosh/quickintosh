"""Opt-in, sparse workspace selectors beside the existing compact island."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(__file__).parent
# Give indicators a versioned client inventory without changing the renderer's
# existing snapshots. A query started before a workspace event cannot publish
# stale occupancy; its completion schedules one fresh, coalesced query.
p=root/'components/glass/GlassTracker.qml';s=p.read_text()
anchor='    property var clientsSnapshot: []';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
    property int workspaceEpoch: 0
    property var workspaceInventory: ({epoch: 0, clients: []})
    readonly property var workspaceInventoryEvents: ["workspace", "workspacev2", "focusedmon", "movewindow", "movewindowv2", "openwindow", "closewindow", "minimized", "pin", "changefloatingmode"]
''',1)
anchor='        id:clientsQuery';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
        property int workspaceQueryEpoch: 0
        onRunningChanged: if (running) workspaceQueryEpoch = root.workspaceEpoch
''',1)
anchor='                    const data=JSON.parse(text),signature=JSON.stringify(data)';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
                    if (clientsQuery.workspaceQueryEpoch === root.workspaceEpoch) {
                        if (root.workspaceInventory.epoch !== root.workspaceEpoch || signature !== root.clientsSignature)
                            root.workspaceInventory = {epoch: root.workspaceEpoch, clients: data}
                    } else root.snapshotAgain = true
''',1)
anchor='            var n = event.name';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
            if (root.workspaceInventoryEvents.indexOf(n) !== -1) {
                root.workspaceEpoch++
                root.clientsUpdated = 0
                if (root.inventoryUsers > 0) windowSettle.restart()
            }
''',1)
p.write_text(s)
for name in ['WorkspaceIndicators.qml','WorkspacePolicy.js','WorkspaceTooltip.qml','WorkspaceDot.qml']:
 shutil.copyfile(here/name,root/'island-shelf'/name)
shutil.copytree(here/'assets',root/'island-shelf/workspace-indicators')
p=root/'island-shelf/qmldir';p.write_text(p.read_text()+'\nWorkspaceIndicators WorkspaceIndicators.qml\nWorkspaceTooltip WorkspaceTooltip.qml\nWorkspaceDot WorkspaceDot.qml\n')
p=root/'rosa/services/IslandConfig.qml';s=p.read_text()
anchor='readonly property var spec: ({';assert anchor in s
s=s.replace(anchor,anchor+'workspaceIndicators:{type:"bool",def:false},',1)
s=s.replace('"srcKeys", "srcDesk",','"srcKeys",',1)
anchor='    function on(key) {';assert anchor in s
s=s.replace(anchor,anchor+'\n        if(key === "desk")return false // Replaced by the opt-in persistent selector.',1)
p.write_text(s)
p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text()
anchor='    readonly property bool wanted: ';assert anchor in s
s=s.replace(anchor,anchor+'IslandConfig.s("workspaceIndicators") || ',1)
anchor='        id: stage';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
        readonly property real workspaceReserve: workspaceSelector.item && workspaceSelector.width>0 ? (workspaceSelector.width+12)*workspaceSelector.item.displayProgress:0
        Loader {
            id:workspaceSelector
            active:IslandConfig.s("workspaceIndicators")
            width:item ? item.implicitWidth:0
            height:stage.pillH
            sourceComponent:ShelfVisual.WorkspaceIndicators {
                output:win.modelData
                maximumWidth:Math.max(0,win.width*.35)
                compact:win.sideActivitiesVisible && !win.wide && !win.seeking
                    && !win.dashboardRequested && !win.dashboardCover
                    && Math.abs(morph.value)<.02 && Math.abs(seek.value)<.02
            }
        }
''',1)
anchor='            stage.headDetach * (stage.headGap + stage.headSize)';assert s.count(anchor)==1
s=s.replace(anchor,'            stage.workspaceReserve + stage.headDetach * (stage.headGap + stage.headSize)',1)
p.write_text(s)
p=root/'ui/settings/pages/RosaPage.qml';s=p.read_text();anchor='    ContentSection{title:I18n.tr("Navigation & Favorites");';assert anchor in s
s=s.replace(anchor,'''    ContentSection {
        title:I18n.tr("Workspaces")
        ConfigSwitch {
            objectName:"island-workspace-setting"
            text:I18n.tr("Show workspace indicators")
            checked:Rosa.IslandConfig.s("workspaceIndicators")
            onToggled:value=>Rosa.IslandConfig.setStyle("workspaceIndicators",value)
        }
    }
'''+anchor,1);p.write_text(s)

# Use the dock's existing balloon with an upward pointer for top-of-screen dots.
p=root/'tahoedock/DockTooltip.qml';s=p.read_text()
anchor="return 'M '+r+' 0 H '+(w-r)"
assert anchor in s
s=s.replace(anchor,"return 'M '+r+' 0 '+(root.position==='top' ? 'H '+(m-5)+' L '+m+' -5 L '+(m+5)+' 0 ':'')+'H '+(w-r)",1)
p.write_text(s)

# The menu bar owns its own selector. The classic notch and Rosa share a
# single exclusion rule, including when hovering/idle temporarily hides one.
shutil.copyfile(here/'MenuWorkspaces.qml', root/'island-shelf/MenuWorkspaces.qml')
with (root/'island-shelf/qmldir').open('a') as f:
    f.write('MenuWorkspaces MenuWorkspaces.qml\n')

def insert(name, anchor, addition, after=False):
    p=root/name
    text=p.read_text()
    assert text.count(anchor)==1, (name, anchor)
    if p.is_symlink(): p.unlink()
    else: p.chmod(p.stat().st_mode | 0o200)
    p.write_text(text.replace(anchor, (anchor+addition if after else addition+anchor), 1))

insert('services/ShellConfig.qml', 'property JsonObject topbar: JsonObject {', '''
                property bool showWorkspaceManager: false
                property bool workspaceNumbers: true
                property string workspaceColorMode: "bar"
                property string workspaceCustomColor: "#007aff"''', True)
insert('services/MenuBarMetrics.qml', 'import QtQuick\n', 'import qs.rosa.services as Rosa\n')
insert('services/MenuBarMetrics.qml', 'QtObject {', '''
    readonly property bool islandInUse: ShellConfig.options.topbar.notchVisible &&
        (ShellConfig.options.topbar.islandProvider !== "rosa" || Rosa.IslandConfig.s("enabled"))
    function setIslandVisible(show) {
        // Hide the master surface first. When restoring, prepare the provider
        // before showing it so the island and the strip never share a frame.
        if (!show) ShellConfig.options.topbar.notchVisible = false
        if (ShellConfig.options.topbar.islandProvider === "rosa")
            Rosa.IslandConfig.setStyle("enabled", show)
        if (show) ShellConfig.options.topbar.notchVisible = true
    }
    readonly property bool showWorkspaceManager: !islandInUse && ShellConfig.options.topbar.showWorkspaceManager
''', True)
insert('ui/topbar/TopBar.qml', 'import QtQuick\n', 'import "../../island-shelf" as Shelf\n')
insert('ui/topbar/TopBar.qml','    readonly property bool notchIdle:', '''
    Loader {
        id: workspaceLoader
        objectName: "workspace-manager-loader"
        active: MenuBarMetrics.showWorkspaceManager
        visible: active && !root.overviewVisible && width > 0
        enabled: visible
        readonly property real start: root.notchZoneLeft + 8
        readonly property real end: root.notchZoneRight - 8
        width: Math.max(0, Math.min(end - start, item ? item.implicitWidth : 0))
        height: root.height
        x: Math.round(Math.max(start, Math.min((root.width-width)/2, end-width)))
        sourceComponent: Shelf.MenuWorkspaces {
            output: root.hostWindow?.screen ?? Quickshell.screens[0]
            numbered: ShellConfig.options.topbar.workspaceNumbers
        }
    }

''')
insert('ui/settings/pages/TopBarPage.qml', 'import QtQuick\n', 'import "../../../island-shelf" as Shelf\n')
# Keep the visibility control with other indicators. The settings-flow
# adapter converts switches in this section to MenuIndicatorRow.
insert('ui/settings/pages/TopBarPage.qml', '        ConfigSwitch {\n            text: I18n.tr("Spotlight")', '''
        ConfigSwitch {
            objectName: "menu-island-setting"
            text: I18n.tr("Show Dynamic Island")
            checked: MenuBarMetrics.islandInUse
            onToggled: value => MenuBarMetrics.setIslandVisible(value)
        }

''')
insert('ui/settings/pages/TopBarPage.qml', '    ContentSection {\n        title: I18n.tr("Éléments affichés")', '''
    ContentSection {
        title: I18n.tr("Workspace Manager")
        ConfigSwitch {
            objectName: "menu-workspace-setting"
            text: I18n.tr("Show Workspace Manager")
            description: MenuBarMetrics.islandInUse ? I18n.tr("Turn off Dynamic Island to use the Workspace Manager.") : ""
            enabled: !MenuBarMetrics.islandInUse
            opacity: enabled ? 1 : 0.55
            checked: MenuBarMetrics.showWorkspaceManager
            onToggled: value => { if (enabled) ShellConfig.options.topbar.showWorkspaceManager = value }
        }
        ConfigSwitch {
            objectName: "menu-workspace-numbers"
            text: I18n.tr("Show workspace numbers")
            enabled: !MenuBarMetrics.islandInUse
            opacity: enabled ? 1 : 0.55
            checked: ShellConfig.options.topbar.workspaceNumbers
            onToggled: value => { if (enabled) ShellConfig.options.topbar.workspaceNumbers = value }
        }
        SettingsRow {
            objectName: "menu-workspace-color-mode"
            label: I18n.tr("Indicator color")
            kind: "choice"
            property var modes: ["bar", "light", "dark", "custom"]
            choices: [I18n.tr("Follow menu bar"), I18n.tr("Light"), I18n.tr("Dark"), I18n.tr("Custom color")]
            selection: Math.max(0, modes.indexOf(ShellConfig.options.topbar.workspaceColorMode))
            onPicked: index => { if (modes[index]) ShellConfig.options.topbar.workspaceColorMode = modes[index] }
        }
        ColorSetting {
            objectName: "menu-workspace-custom-color"
            visible: ShellConfig.options.topbar.workspaceColorMode === "custom"
            label: I18n.tr("Custom color")
            value: ShellConfig.options.topbar.workspaceCustomColor
            onPicked: value => ShellConfig.options.topbar.workspaceCustomColor = String(value)
        }
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 8
            Layout.bottomMargin: 10
            implicitWidth: sample.implicitWidth + 28
            implicitHeight: 34
            radius: 12
            color: sample.lightInk ? "#343439" : "#ebebef"
            Shelf.MenuWorkspaces {
                id: sample
                objectName: "menu-workspace-preview"
                anchors.centerIn: parent
                output: root.Window.window?.screen ?? Quickshell.screens[0]
                preview: true
                numbered: ShellConfig.options.topbar.workspaceNumbers
            }
        }
    }
''')
