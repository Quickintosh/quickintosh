import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components

PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

    id: root
    required property var menuHandle
    required property real anchorX
    signal closeRequested()
    property var path: []
    Component.onCompleted: StatusMenuState.activate(root)
    Component.onDestruction: StatusMenuState.release(root)
    anchors { left:true; right:true; top:true; bottom:true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quickshell:statusmenu"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
    Shortcut { sequence:"Escape"; onActivated:root.closeRequested() }
    MouseArea {
        anchors.fill:parent
        acceptedButtons:Qt.AllButtons
        onClicked: padActivate()
function padActivate() { root.closeRequested() }

    }

    ListModel { id:depths; ListElement { level:0 } }
    function prune(depth) {
        if (depth < path.length && !path[depth]) select(depth, null)
    }
    function select(depth, row) {
        if (path[depth] === row) return
        const next = path.slice(0, depth)
        if (row) next.push(row)
        while(depths.count>next.length+1) depths.remove(depths.count-1)
        path = next
        if(depths.count<next.length+1) depths.append({level:next.length})
    }

    BackgroundEffect.blurRegion: Region {
        Region { item:MenuBarMetrics.blurMenus ? panels.count ? panels.itemAt(0):null:null; radius:12 }
        Region { item:MenuBarMetrics.blurMenus && panels.count>1 ? panels.itemAt(1):null; radius:12 }
        Region { item:MenuBarMetrics.blurMenus && panels.count>2 ? panels.itemAt(2):null; radius:12 }
    }

    Repeater {
        id: panels
        model:depths
        delegate: Rectangle {
            id: panel

PadUI.ControllerScope {
        area: "tray"
        scope: panel
        priority: 80+panel.index
        active: root.visible && panel.visible
        onDismissed: { if(panel.index)root.select(panel.index-1,null);else root.closeRequested() }
        
    }
            required property int index
            readonly property var owner: index ? root.path[index-1]:null
            readonly property var previous: owner?.panelItem
            x: Math.max(8,Math.min(root.width-width-8,!previous ? root.anchorX-width/2 :
                previous.x+previous.width+width+8<=root.width ? previous.x+previous.width-2 : previous.x-width+2))
            y: Math.max(MenuBarMetrics.panelTop, Math.min(root.height-height-8,
                previous ? previous.y+owner.y-previous.scrollOffset : MenuBarMetrics.panelTop))
            readonly property real scrollOffset:viewport.contentY
            width: Math.min(root.width-16,MenuBarMetrics.menuWidth(rows,180,320))
            height: Math.min(root.height-MenuBarMetrics.panelTop-8,rows.height+12)
            radius:12
            color:MenuBarMetrics.menuFill
            border.color:MenuBarMetrics.menuBorder
            border.width:1
            RectangularShadow {
                visible:!MenuBarMetrics.glassEnabled
                anchors.fill:parent; z:-1; radius:12; blur:22; offset.y:6; color:"#59000000"
            }
            QsMenuOpener {
                id: opener
                menu:panel.index ? panel.owner?.entry ?? null : root.menuHandle
            }
            MouseArea { anchors.fill:parent; acceptedButtons:Qt.AllButtons }
            Flickable {
                id: viewport
                anchors.fill:parent; anchors.margins:6
                clip:true
                contentHeight:rows.height
                contentWidth:width
                boundsBehavior:Flickable.StopAtBounds
                onMovementStarted:root.select(panel.index,null)
                Column {
                    id: rows
                    width:viewport.width
                    Repeater {
                        model:opener.children
                        delegate: Item {
                            id: row
                            required property var modelData
                            readonly property var entry:modelData
                            readonly property var panelItem:panel
                            readonly property bool separator:entry.isSeparator
                            readonly property bool expandable:entry.hasChildren
                            readonly property bool checked:entry.checkState===2
                            readonly property bool selected:hit.containsMouse || root.path[panel.index]===row
                            width:rows.width
                            implicitWidth:label.implicitWidth+20+(checked || expandable ? 22:0)
                            height:separator ? 9:MenuBarMetrics.menuRowHeight
                            Component.onDestruction:{
                                const depth=panel.index
                                if(root.path[depth]===row) Qt.callLater(root.prune,depth)
                            }
                            Rectangle {
                                visible:row.separator
                                anchors.centerIn:parent; width:parent.width-12; height:1
                                color:MenuBarMetrics.menuBorder
                            }
                            Rectangle {
                                anchors.fill:parent; radius:6
                                color:row.selected && hit.enabled ? MenuBarMetrics.menuHighlight:"transparent"
                                Behavior on color { ColorAnimation { duration:ShellMotion.duration(80) } }
                            }
                            CFText {
                                id:label
                                anchors { left:parent.left; leftMargin:10; right:parent.right; rightMargin:row.checked || row.expandable ? 30:10; verticalCenter:parent.verticalCenter }
                                text:row.separator ? "" : row.entry.text
                                textFormat:Text.PlainText
                                elide:Text.ElideRight
                                font.pixelSize:13
                                color:!hit.enabled ? Theme.textSecondary : row.selected ? "white":Theme.textPrimary
                            }
                            GalleryPngIcon {
                                visible:!row.separator && (row.checked || row.expandable)
                                anchors { right:parent.right; rightMargin:8; verticalCenter:parent.verticalCenter }
                                iconName:row.expandable ? "back":"check"
                                rotation:row.expandable && panel.x+panel.width+320>root.width ? 180:0
                                size:14; foreground:label.color
                            }
                            Timer {
                                id: delay
                                interval:130
                                onTriggered:if(hit.containsMouse)root.select(panel.index,row.expandable ? row:null)
                            }
                            MouseArea {
                                id:hit
                                anchors.fill:parent; hoverEnabled:true
                                enabled:!row.separator && row.entry.enabled
                                onEntered:delay.restart()
                                onExited:delay.stop()
                                onClicked: padActivate()
function padActivate() {
                                    delay.stop()
                                    if(row.expandable)root.select(panel.index,row)
                                    else {
                                        row.entry.triggered()
                                        root.closeRequested()
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
