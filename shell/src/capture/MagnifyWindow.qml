import qs.startup as Startup
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components.glass

PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

    id: win
    screen: Quickshell.screens.find(s=>s.name===CaptureState.frame.monitor) || Quickshell.screens[0]
    visible: CaptureState.enabled && CaptureState.opened && CaptureState.mode==='magnify'
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    anchors { left:true; right:true; top:true; bottom:true }
    WlrLayershell.namespace: 'quickintosh:magnify'
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    property real zoom: 2
    property int diameter: 260
    property real eyeX: 0
    property real eyeY: 0
    onVisibleChanged: if (visible) {
        eyeX=CaptureState.frame.cursorX
        eyeY=CaptureState.frame.cursorY
        pointer.forceActiveFocus()
        help.restart()
    }
    Timer { id:help; interval:2400 }
    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.BlankCursor
        focus: true
        onPositionChanged: m=>{win.eyeX=m.x;win.eyeY=m.y}
        onClicked: CaptureState.cancel()
        Keys.onEscapePressed: CaptureState.cancel()
        onWheel: e=>{
            const delta=Math.sign(e.angleDelta.y || e.pixelDelta.y)
            if (e.modifiers & Qt.ControlModifier) win.diameter=Math.max(120,Math.min(540,win.diameter+delta*20))
            else win.zoom=Math.max(1.25,Math.min(8,win.zoom+delta*.25))
            help.restart()
        }
    }
    Rectangle {
        id: mask
        visible: false
        layer.enabled: win.visible
        width: win.diameter; height: width; radius: width/2
    }
    Item {
        id: lens
        x: win.eyeX-width/2; y: win.eyeY-height/2
        width: win.diameter; height: width
        clip: true
        layer.enabled: win.visible
        layer.effect: MultiEffect { maskEnabled:true; maskSource:mask }
        Item {
            width:win.width; height:win.height
            x:lens.width/2-win.eyeX*scale; y:lens.height/2-win.eyeY*scale
            transformOrigin:Item.TopLeft
            scale:win.zoom
            Image {
                anchors.fill:parent
                source:win.visible && CaptureState.frame.path ? 'file://'+CaptureState.frame.path : ''
                cache:false
                fillMode:Image.Stretch
            }
            // Only toplevels can refresh. Layer surfaces never feed the lens back into itself.
            Loader {
                anchors.fill:parent
                active:win.visible && ShellConfig.options.glass.captureWindows
                sourceComponent: GlassWindows {
                    monitorName:win.screen.name
                    readonly property real span:win.diameter/win.zoom
                    region:Qt.rect(win.eyeX-span/2,win.eyeY-span/2,span,span)
                    attachMargin:0
                }
            }
        }
    }
    Rectangle {
        anchors.fill:lens; radius:width/2
        color:'transparent';border.width:3;border.color:'#aaffffff'
        Rectangle {anchors.fill:parent;anchors.margins:3;radius:width/2;color:'transparent';border.color:'#44000000'}
    }
    Rectangle {
        visible:help.running
        anchors.horizontalCenter:parent.horizontalCenter
        anchors.bottom:parent.bottom;anchors.bottomMargin:28
        width:caption.implicitWidth+32;height:36;radius:18;color:'#ed161619'
        Text {
            id:caption;anchors.centerIn:parent;color:'white';font.pixelSize:13
            text:I18n.tr('%1×  ·  Scroll to zoom  ·  Ctrl + scroll to resize  ·  Click or Esc to close').arg(win.zoom)
        }
    }
}
