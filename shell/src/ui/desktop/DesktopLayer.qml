import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.ui.widgets
import qs.components.glass

Scope {
    id: root
    Connections {
        target: WorkspaceWatcher
        function onChanged() {
            if (WidgetState.galleryZone === "desktop" || WidgetState.resizingId !== "") {
                if (WidgetState.editingZone === "desktop") WidgetState.editingId = ""
                WidgetState.closeGallery()
            }
        }
    }
    Component.onCompleted:{KeepAwake.claimOwner(root);ShelfState.claimStatistics(root)}
    Component.onDestruction:{KeepAwake.releaseOwner(root);ShelfState.releaseStatistics(root)}

    PanelWindow {
    visible: !Startup.Gate.pending

        id: win
        updatesEnabled: !RenderingState.covered
        Shortcut{sequence:"Escape";context:Qt.ApplicationShortcut;enabled:WidgetState.resizingId!=="";onActivated:WidgetState.resizingId=""}
        mask: DesktopInputMask {output:win.screen}

        screen: Quickshell.screens[0]

        WlrLayershell.namespace: "quickshell:desktop"
        WlrLayershell.layer:GameMode.enabled ? WlrLayer.Bottom:WidgetState.resizingId!=="" || WidgetState.galleryZone==="desktop" ? WlrLayer.Top:WlrLayer.Bottom
        WlrLayershell.keyboardFocus:GameMode.enabled ? WlrKeyboardFocus.None: QuickLookState.returnToDesktop || WidgetState.resizingId!=="" ? WlrKeyboardFocus.Exclusive : DesktopFiles.renaming !== "" || WidgetState.typing ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.OnDemand
        exclusionMode: ExclusionMode.Ignore
        color: "transparent"
        anchors { top: true; right: true; bottom: true; left: true }

        IdleInhibitor {
            window: win
            enabled: KeepAwake.enabled
        }

        GlassBackdrop {
            visible:!GameMode.enabled
            id:desktopWidgetBackdrop; element:"widgets"
            needed:WidgetState.desktop.length>0 || WidgetState.galleryZone!=="" || WidgetState.galleryDrag!==null || WidgetState.resizingId!==""
            Component.onCompleted:WidgetState.desktopBackdrop=desktopWidgetBackdrop
            Component.onDestruction:if(WidgetState.desktopBackdrop===desktopWidgetBackdrop)WidgetState.desktopBackdrop=null
            captureWindows: false
            gateEnabled: false
            showDesktopWidgets: false
            wholeScreen: true // Glass clocks and texts read it directly.
        }

        DesktopIconGrid {
            id: stage
            contextMenu: menu
            anchors.fill: parent
            anchors.topMargin: WidgetState.desktopOffsetY
            anchors.leftMargin: WidgetState.desktopOffsetX
            anchors.rightMargin: 4
            anchors.bottomMargin: 0

            PadUI.ControllerScope {
                area: "widgets"
                scope: stage
                priority: 11
                active: win.visible && PadServices.Controllers.desktopArea==="widgets"
                onDismissed: { PadServices.Controllers.desktopArea="" }
                handler:code=>{if(code===6){WidgetState.openGallery("desktop");return true}return false}
            }

            Repeater {
                model: ScriptModel {
                    values: WidgetState.desktop
                    objectProp: "id"
                }

                delegate: DesktopWidgetSlot {
                    area: stage
                    contextMenu: menu
                }
            }

            Rectangle {
                id: dropGuide
                property var shape: null
                property real gx: 0
                property real gy: 0
                property bool active: false
                x: dropGuide.gx
                y: dropGuide.gy
                width: dropGuide.shape ? dropGuide.shape.w : 0
                height: dropGuide.shape ? dropGuide.shape.h : 0
                radius: 22
                color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.18)
                border.width: 2
                border.color: Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,0.75)
                opacity: dropGuide.active ? 1 : 0
                visible: opacity > 0
                Behavior on x {
                    enabled: dropGuide.opacity > 0.5
                    NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                }
                Behavior on y {
                    enabled: dropGuide.opacity > 0.5
                    NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
                }
                Behavior on opacity {
                    NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                }
            }

            Item{
                readonly property var dragSpec:WidgetState.galleryDrag
                readonly property var target:dragSpec ? WidgetState.snap(dragSpec,dragSpec.x-WidgetState.desktopSize(dragSpec).w/2,dragSpec.y-WidgetState.desktopSize(dragSpec).h/2,!!dragSpec.free):null
                visible:!!dragSpec && dragSpec.outside && dragSpec.screen===win.screen.name
                x:target ? target.x:0
                y:target ? target.y:0
                width:dragSpec ? WidgetState.desktopSize(dragSpec).w:0;height:dragSpec ? WidgetState.desktopSize(dragSpec).h:0
                opacity:.65;z:500
                WidgetView{anchors.fill:parent;visible:!!parent.dragSpec;widgetData:parent.dragSpec || ({type:'personalclock',size:'s',theme:'transparent'})}
            }
            DropArea {
                anchors.fill: parent
                keys: ["text/plain"]

                function parse(drag) {
                    if (!drag.hasText || drag.text.indexOf("widget:") !== 0) return null
                    var parts = drag.text.split(":")
                    return { type: parts[1], size: parts[2], variant: parts[3] || "", theme: parts[4] || "glass" }
                }

                function track(drag) {
                    var spec = parse(drag)
                    if (!spec) return
                    var d = WidgetState.desktopSize(spec)
                    var p = WidgetState.snap(spec, drag.x - d.w / 2, drag.y - d.h / 2)
                    dropGuide.shape = d
                    dropGuide.gx = p.x
                    dropGuide.gy = p.y
                    dropGuide.active = true
                }

                onEntered: function(drag) {
                    drag.accepted = WidgetState.galleryZone === "desktop" && parse(drag) !== null
                    if (drag.accepted) track(drag)
                }
                onPositionChanged: function(drag) { track(drag) }
                onExited: dropGuide.active = false
                onDropped: function(drop) {
                    var spec = parse(drop)
                    dropGuide.active = false
                    if (!spec) return
                    drop.accept(Qt.CopyAction)
                    WidgetState.addWidgetAt("desktop", spec.type, spec.size, spec.variant, dropGuide.gx, dropGuide.gy, spec.theme)
                }
            }
        }

        DesktopInfoCard {}

        WidgetContextMenu {
            id: menu

            property var target: ({ kind: "desktop" })
            function show(target, item, x, y, entries) {
                menu.target = target
                const p = item.mapToItem(menu, x, y)
                menu.openAt(p.x, p.y, entries)
            }

            onChosen: function(action) {
                if (menu.target.kind === "widget") {
                    const id=menu.target.id
                    Qt.callLater(function(){
                        if(!WidgetState.entryOf("desktop",id))return
                        DesktopFiles.desktopFocused=true
                        WidgetState.applyAction("desktop",id,action)
                    })
                }
                else DesktopFiles.handle(action, menu.target)
            }
        }
    }
}
