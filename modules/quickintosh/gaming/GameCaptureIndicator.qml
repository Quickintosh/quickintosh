pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.services

// The compositor includes this optional surface in the MP4. It has no
// input region, focus, timer or polling loop. The encoder reports seconds.
PanelWindow {
    id:indicator
    required property var service
    readonly property bool paused:service.record==="paused"
    readonly property real factor:Math.min(1.55,Math.max(.86,(screen?.height || 900)/900)*SettingsPreferences.accessibility.textScale)
    readonly property int inset:GamePresentation.safeInset(screen)+Math.round(Math.max(14,Math.min(42,(screen?.height || 900)*.044)))
    readonly property var targetOutput:Quickshell.screens.find(output=>output.name===service.display) || null
    screen:targetOutput || Quickshell.screens[0]
    anchors {top:true;left:true}
    margins {top:inset;left:inset}
    exclusiveZone:-1
    WlrLayershell.namespace:"quickintosh:gaming"
    WlrLayershell.layer:WlrLayer.Overlay
    WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
    color:"transparent"
    mask:Region {}
    visible:service.timerVisible && !!targetOutput
    implicitHeight:Math.round(42*factor)
    implicitWidth:Math.ceil(Math.max(109*factor,stamp.implicitWidth+60*factor))
    Rectangle {
        anchors.fill:parent
        radius:height/2
        color:SettingsPreferences.accessibility.reduceTransparency?"#080c14":"#f0090d16"
        border.color:SettingsPreferences.accessibility.increaseContrast?"white":"#3bffffff"
        Row {
            anchors.centerIn:parent
            spacing:Math.round(10*indicator.factor)
            Item {
                width:Math.round(14*indicator.factor)
                height:stamp.implicitHeight
                Rectangle {
                    anchors.centerIn:parent
                    width:parent.width
                    height:width
                    radius:width/2
                    color:"#ff605c"
                    visible:!indicator.paused
                }
                GameSymbol {
                    anchors.centerIn:parent
                    visible:indicator.paused
                    size:parent.width+2
                    iconName:"pause"
                    foreground:"#ffd58b"
                }
            }
            Text {
                id:stamp
                text:indicator.service.recordingTime
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(17*indicator.factor)
                font.weight:Font.DemiBold
                font.features:({"tnum":1})
                color:indicator.paused?"#ffda9c":"white"
                Accessible.name:I18n.tr(indicator.paused?"Recording paused":"Recording")+" "+text
            }
        }
    }
}
