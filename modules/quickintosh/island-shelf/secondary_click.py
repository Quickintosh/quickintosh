"""Own compact secondary presses across the main capsule and its satellites."""
from pathlib import Path


def patch_window(text):
    if "objectName:'island-secondary-click'" in text:
        return text
    anchor='    property bool dashboardPointerInside: false'
    assert text.count(anchor)==1
    text=text.replace(anchor,'''    function toggleDashboardFromPointer(){
        if(!win.presentationWanted || !IslandConfig.s("dashboardEnabled"))return;
        pointerLeave.stop();
        win.dashboardRequested=!win.dashboardRequested;
    }
'''+anchor,1)
    old='''            TapHandler {
                acceptedButtons: Qt.RightButton
                onTapped: win.dashboardRequested = !win.dashboardRequested
            }'''
    assert text.count(old)==1
    text=text.replace(old,'''            TapHandler {
                enabled:win.opened
                acceptedButtons: Qt.RightButton
                onPressedChanged:if(pressed)win.toggleDashboardFromPointer()
            }''',1)
    anchor='        id: stage\n'
    assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'''
        // A secondary press is a command, not a drag-threshold tap. Keep its
        // grab until release, even when opening the dashboard changes geometry.
        MouseArea {
            objectName:'island-secondary-click'
            anchors.fill:parent
            z:1000
            acceptedButtons:Qt.RightButton
            preventStealing:true
            enabled:win.presentationWanted && !win.opened && !win.seeking
                    && IslandConfig.s("dashboardEnabled")
            onPressed:win.toggleDashboardFromPointer()
        }
''',1)
    return text



def patch_input(text):
    if "function expandCompactActivity()" in text:
        return text
    # Wait for the actual presentation flags as well as the opening edge.
    anchor="    property bool pointerIn: false"
    assert text.count(anchor)==1
    text=text.replace(anchor,'''    // If the first frame was delayed, wide may already be true when
    // the presentation crosses its threshold. No second wideChanged follows.
    readonly property bool canFinishOpening:win.wide && win.visible && win.presentationWanted
        && hiddenEventReveal.allowExpansion && idleVisibility.progress>=.985 && win.presentationProgress>=.985
    onCanFinishOpeningChanged:if(canFinishOpening && !opened && !windupHold.running)opened=true
    // A dropped collapse notification must not leave an invisible input surface.
    Timer {
        interval:Math.max(450,IslandConfig.s("shelfAnimationMs")+250)
        running:win.dashboardCover && !win.dashboardRequested
        onTriggered:if(!win.dashboardRequested)win.dashboardCover=false
    }
    function expandCompactActivity(){
        if(!presentationWanted || seeking || dashboardRequested)return
        pointerLeave.stop()
        if(dashboardCover)dashboardCover=false
        if(hub.kind==="tray"){NativeSettings.ShelfState.reveal(6);return}
        if(wideKind===""){toggleDashboardFromPointer();return}
        force.stop()
        hushed=false
        forced=true
        if(canFinishOpening && !windupHold.running)opened=true
        bump()
    }
'''+anchor,1)
    anchor='''                onPressedChanged: win.pressed = pressed
                onTapped: {'''
    assert text.count(anchor)==1
    text=text.replace(anchor,'''                property bool handledPress:false
                onPressedChanged: {
                    win.pressed=pressed
                    if(!pressed)return
                    // Leave notification swipes and expanded controls to their own handlers.
                    handledPress=!win.opened && win.hub.kind!=="notif" && !win.seeking
                    if(handledPress)win.expandCompactActivity()
                }
                onTapped: {
                    if(handledPress)return''',1)
    return text


def integrate(root):
    path=Path(root)/'rosa/overlays/IslandWindow.qml'
    path.write_text(patch_input(patch_window(path.read_text())))
