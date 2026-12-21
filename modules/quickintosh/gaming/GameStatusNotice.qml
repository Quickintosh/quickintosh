pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Widgets
import qs.services
import qs.components

// This layer acknowledges a user action. It never requests a work area,
// keyboard focus or a pointer region, including during the exit animation.
PanelWindow {
    id: notice
    required property var coordinator
    readonly property bool award:coordinator.statusIcon==="award"
    readonly property bool preview:!!coordinator.statusPreview
    readonly property bool recording:["record","paused"].includes(coordinator.statusIcon)
    readonly property bool featured:preview || recording || award
    readonly property real unit:featured?Math.max(.72,Math.min(2,(screen?.width || 1600)/1600,(screen?.height || 900)/900)):1
    readonly property real factor:unit*Math.min(1.6,SettingsPreferences.accessibility.textScale)
    readonly property bool opaque: SettingsPreferences.accessibility.increaseContrast ||
        SettingsPreferences.accessibility.reduceTransparency
    readonly property int inset:GamePresentation.safeInset(screen)+Math.round(featured?43*unit:Math.max(12, Math.min(38, (screen?.height || 800)*.035)))
    readonly property int sideInset:inset+(featured?Math.round(9*unit):0)
    screen: Quickshell.screens.find(s=>s.name===coordinator.statusScreen) || Quickshell.screens[0]
    readonly property int corner:coordinator.statusAlert ? SettingsPreferences.accessibility.gamingNoticePosition:0
    anchors { right:corner%2===0; left:corner%2===1; top:corner<2; bottom:corner>=2 }
    margins { top:inset; bottom:inset; left:sideInset; right:sideInset }
    exclusiveZone:-1
    WlrLayershell.namespace:"quickintosh:gaming"
    WlrLayershell.layer:WlrLayer.Overlay
    WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
    color:"transparent"
    mask: Region {}
    visible:coordinator.active && !coordinator.locked && !Controllers.locked && !Controllers.page &&
            !!coordinator.statusTitle && (coordinator.statusVisible || card.opacity>0)
    implicitWidth:Math.min((screen?.width || 800)-2*sideInset,Math.round((preview?473:recording?425:award?495:380)*factor),
                           Math.max(Math.round((preview?473:recording?425:award?374:262)*factor),Math.ceil(Math.max(head.implicitWidth,detail.implicitWidth)+(preview?206:award?132:91)*factor)))
    implicitHeight:Math.max(Math.round((featured?110:68)*factor),Math.ceil(words.implicitHeight+24*factor))
    Rectangle {
        id: card
        width:parent.width
        height:parent.height
        radius:notice.featured?Math.round(29*notice.factor):height*.49
        Accessible.role:Accessible.AlertMessage
        Accessible.name:[head.text,detail.text].filter(Boolean).join(" · ")
        color: notice.award?"#fb211e18":notice.opaque?"#090b10":"#f0101219"
        border.color:SettingsPreferences.accessibility.increaseContrast?"white":notice.award?"#77ffd78f":"#36ffffff"
        border.width:1
        opacity:0
        transform: Translate { y:Math.round((card.opacity-1)*10*notice.factor) }
        Behavior on opacity {NumberAnimation{duration:GameMotion.duration(245);easing.type:Easing.OutCubic}}
        Component.onCompleted: opacity=Qt.binding(()=>notice.coordinator.statusVisible?1:0)
        ClippingRectangle {
            anchors {left:parent.left;leftMargin:15*notice.factor;verticalCenter:parent.verticalCenter}
            width:Math.round(141*notice.factor)
            height:Math.round(80*notice.factor)
            visible:notice.preview
            radius:Math.round(17*notice.factor)
            color:"#273044"
            Image {
                anchors.fill:parent
                source:notice.coordinator.statusPreview
                fillMode:Image.PreserveAspectCrop
                asynchronous:true
            }
        }
        Rectangle {
            visible:notice.preview
            x:Math.round(131*notice.factor)
            anchors.verticalCenter:parent.verticalCenter
            anchors.verticalCenterOffset:Math.round(29*notice.factor)
            width:Math.round(34*notice.factor)
            height:width
            radius:width/2
            color:"#afeccc"
            border.color:"#0e1016"
            border.width:Math.round(3*notice.factor)
            GameSymbol {anchors.centerIn:parent;iconName:"check";foreground:"#101b1c";size:Math.round(18*notice.factor)}
        }
        GameBrand {
            anchors.left:parent.left
            anchors.leftMargin:Math.round(22*notice.factor)
            anchors.verticalCenter:parent.verticalCenter
            visible:!notice.preview && !notice.coordinator.statusIcon
            ink:"white"
            size:Math.round(27*notice.factor)
            wordmark:false
        }
        Rectangle {
            anchors.left:parent.left
            anchors.leftMargin:Math.round(23*notice.factor)
            anchors.verticalCenter:parent.verticalCenter
            visible:notice.recording
            width:Math.round(60*notice.factor)
            height:width
            radius:height/2
            color:notice.coordinator.statusIcon==="paused"?"#ffdb94":"#ff9089"
            GameSymbol {
                visible:notice.coordinator.statusIcon==="paused"
                anchors.centerIn:parent
                iconName:"pause"
                foreground:"#321d19"
                size:Math.round(23*notice.factor)
            }
            Rectangle {
                visible:notice.coordinator.statusIcon==="record"
                anchors.centerIn:parent
                width:Math.round(21*notice.factor)
                height:width
                radius:width/2
                color:"transparent"
                border.width:Math.max(2,Math.round(2*notice.factor))
                border.color:"#361613"
                Rectangle {anchors.centerIn:parent;width:parent.width*.5;height:width;radius:width/2;color:parent.border.color}
            }
        }
        GameSymbol {
            anchors.left:parent.left
            anchors.leftMargin:Math.round(22*notice.factor)
            anchors.verticalCenter:parent.verticalCenter
            visible:!notice.preview && !notice.recording && !!notice.coordinator.statusIcon
            iconName:notice.recording?"check":notice.coordinator.statusIcon || "check"
            size:Math.round((notice.award?56:25)*notice.factor)
            foreground:notice.award?"#ffdc93":"white"
            SequentialAnimation on scale {
                running:notice.award && notice.coordinator.statusVisible
                NumberAnimation {from:.64;to:1.15;duration:GameMotion.duration(290);easing.type:Easing.OutCubic}
                NumberAnimation {to:1;duration:GameMotion.duration(280);easing.type:Easing.InOutSine}
            }
        }
        Column {
            id: words
            anchors.verticalCenter:parent.verticalCenter
            anchors.left:parent.left
            anchors.leftMargin:Math.round((notice.preview?187:notice.recording || notice.award?106:63)*notice.factor)
            anchors.right:parent.right
            anchors.rightMargin:Math.round(24*notice.factor)
            spacing:Math.round((notice.featured?5:2)*notice.factor)
            Text {
                width:parent.width
                id:head
                text:notice.coordinator.statusTitle
                font.family:"SF Pro Display"
                font.pixelSize:Math.round((notice.recording || notice.preview?25:17)*notice.factor)
                font.weight:Font.DemiBold
                textFormat:Text.PlainText
                color:notice.award?"#ffdc93":"white"
                elide:Text.ElideRight
            }
            Text {
                width:parent.width
                id:detail
                text:notice.coordinator.statusDetail
                visible:!!text
                textFormat:Text.PlainText
                color:notice.opaque || notice.award?"white":"#c5c7cf"
                font.weight:notice.award?Font.DemiBold:Font.Normal
                font.family:"SF Pro Text"
                font.pixelSize:Math.round((notice.award?26:notice.featured?18:14)*notice.factor)
                elide:Text.ElideRight
            }
        }
    }
}
