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
                enabled:win.wide
                acceptedButtons: Qt.RightButton
                onTapped:win.toggleDashboardFromPointer()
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
            enabled:win.presentationWanted && !win.wide && !win.seeking
                    && IslandConfig.s("dashboardEnabled")
            onPressed:win.toggleDashboardFromPointer()
        }
''',1)
    return text



def integrate(root):
    path=Path(root)/'rosa/overlays/IslandWindow.qml'
    path.write_text(patch_window(path.read_text()))
