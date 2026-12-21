pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

// Render the guide at the physical limits of the QuickGaming surface.
// The candidate affects only the frame until the user explicitly accepts.
FocusScope {
    id:guide
    required property var panel
    property int candidate:GamePresentation.percent
    readonly property real unit:Math.min(2.4,width/1310,height/740)*Math.min(1.35,panel.prefs.textScale)
    readonly property int margin:Math.round((100-candidate)*width/200)
    readonly property int vertical:Math.round((100-candidate)*height/200)
    readonly property color line:panel.prefs.increaseContrast?"#ffffff":"#78edfbff"
    focus:true
    Accessible.name:I18n.tr("Adjust TV screen")
    Accessible.role:Accessible.Dialog
    function step(amount){candidate=Math.min(100,Math.max(85,candidate+amount))}
    function navigate(b) {
        if(b===1)panel.back()
        else if(b===2)candidate=100
        else if(b===13 || b===12)step(-1)
        else if(b===14 || b===11)step(1)
        else if(b===0){panel.prefs.gamingSafePercent=candidate;panel.back()}
    }
    Component.onCompleted:forceActiveFocus()
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        if(event.key===Qt.Key_Escape || event.key===Qt.Key_Backspace)navigate(1)
        else if(event.key===Qt.Key_Return || event.key===Qt.Key_Space || event.key===Qt.Key_Enter){if(!event.isAutoRepeat)navigate(0)}
        else if(event.key===Qt.Key_F || event.key===Qt.Key_X)navigate(2)
        else if(event.key===Qt.Key_Right || event.key===Qt.Key_Up)step(1)
        else if(event.key===Qt.Key_Left || event.key===Qt.Key_Down)step(-1)
        event.accepted=true
    }
    Rectangle {anchors.fill:parent;color:"#07111d"}
    Loader {
        active:!guide.panel.prefs.increaseContrast && !guide.panel.prefs.reduceTransparency
        anchors.fill:parent
        sourceComponent:GameAtmosphere {picture:"";base:"#103d60";amount:.72}
    }
    Rectangle {
        id:bounds
        x:Math.max(2,guide.margin)
        y:Math.max(2,guide.vertical)
        width:guide.width-2*x;height:guide.height-2*y
        color:"transparent"
        border.width:1;border.color:guide.line
        Behavior on x {NumberAnimation{duration:GameMotion.duration(174);easing.type:Easing.OutCubic}}
        Behavior on y {NumberAnimation{duration:GameMotion.duration(174);easing.type:Easing.OutCubic}}
        Repeater {
            model:4
            delegate:Item {
                required property int index
                x:index%2?bounds.width-width:0;y:index>1?bounds.height-height:0
                width:Math.round(44*guide.unit);height:width
                Rectangle {
                    y:parent.index>1?parent.height-height:0
                    width:parent.width;height:Math.max(2,Math.round(6*guide.unit));color:"white"
                }
                Rectangle {
                    x:parent.index%2?parent.width-width:0
                    height:parent.height;width:Math.max(2,Math.round(6*guide.unit));color:"white"
                }
            }
        }
        ControllerPrompt {
            anchors.left:parent.left;anchors.bottom:parent.bottom;anchors.margins:25*guide.unit
            foreground:"white";factor:guide.unit;action:2;caption:I18n.tr("Reset")
            actionable:true;onActivated:guide.navigate(2)
        }
        Row {
            anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:25*guide.unit
            spacing:32*guide.unit
            ControllerPrompt {
                foreground:"white";factor:guide.unit;action:1;caption:I18n.tr("Back")
                actionable:true;onActivated:guide.navigate(1)
            }
            ControllerPrompt {
                foreground:"white";factor:guide.unit;action:0;caption:I18n.tr("Confirm")
                actionable:true;onActivated:guide.navigate(0)
            }
        }
    }
    component Arrow:Button {
        required property int delta
        anchors.verticalCenter:parent.verticalCenter
        width:68*guide.unit;height:width
        focusPolicy:Qt.NoFocus
        enabled:delta>0?guide.candidate<100:guide.candidate>85
        Accessible.name:I18n.tr(delta>0?"Increase":"Decrease")
        autoRepeat:true
        onClicked:guide.step(delta)
        background:Rectangle {color:parent.hovered?"#23ffffff":"transparent";radius:width/2}
        GameSymbol {
            anchors.centerIn:parent
            iconName:"chevron-down";size:Math.round(24*guide.unit)
            opacity:parent.enabled?1:.38;rotation:parent.delta>0?-90:90
        }
    }
    Column {
        anchors.centerIn:parent
        spacing:Math.round(22*guide.unit)
        width:Math.min(guide.width*.72,840*guide.unit)
        Text {
            width:parent.width;horizontalAlignment:Text.AlignHCenter
            text:I18n.tr("Adjust TV screen");color:"white"
            font.family:"SF Pro Display";font.pixelSize:Math.round(42*guide.unit);font.weight:Font.DemiBold
        }
        Text {
            width:parent.width;horizontalAlignment:Text.AlignHCenter
            text:I18n.tr("Adjust until all four corners are visible.");color:"#e8f0ff"
            font.family:"SF Pro Text";font.pixelSize:Math.round(19*guide.unit)
            wrapMode:Text.Wrap
        }
        Row {
            anchors.horizontalCenter:parent.horizontalCenter
            spacing:22*guide.unit
            Arrow {delta:-1}
            Text {
                text:guide.candidate+"%";color:"white"
                font.family:"SF Pro Display";font.pixelSize:Math.round(55*guide.unit);font.weight:Font.DemiBold
                horizontalAlignment:Text.AlignHCenter
                width:Math.round(163*guide.unit)
                Accessible.role:Accessible.StaticText
            }
            Arrow {delta:1}
        }
    }
}
