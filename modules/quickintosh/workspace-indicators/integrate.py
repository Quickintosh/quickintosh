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
