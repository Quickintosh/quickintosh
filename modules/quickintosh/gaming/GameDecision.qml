pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

// GameSheet still owns the focus path, shortcuts and selected action.
// Destructive decisions are never preselected by this presentation.
Item {
    id:decision
    required property var dialog
    readonly property real unit:Math.min(dialog.unit,width/910,height/540)
    readonly property bool high:dialog.prefs.increaseContrast
    readonly property bool leading:dialog.leadingDecision && width>=810*unit
    component Copy:Text {
        width:parent.width
        color:"white"
        font.family:"SF Pro Text"
        horizontalAlignment:decision.leading?Text.AlignLeft:Text.AlignHCenter
        wrapMode:Text.Wrap
        maximumLineCount:3
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    Column {
        id:content
        anchors.verticalCenter:parent.verticalCenter
        x:decision.leading?decision.dialog.side:(parent.width-width)/2
        width:decision.leading?parent.width*.59:Math.min(parent.width*.84,990*decision.unit)
        spacing:28*decision.unit
        opacity:decision.dialog.entrance
        transform:Translate {y:16*(1-decision.dialog.entrance)*decision.unit}
        Loader {
            visible:active
            active:!!decision.dialog.feature && !decision.dialog.decisionPicker
            width:Math.min(content.width*.74,decision.height*decision.dialog.decisionWidth)
            height:width*decision.dialog.decisionAspect
            anchors.horizontalCenter:decision.leading?undefined:parent.horizontalCenter
            sourceComponent:decision.dialog.feature
        }
        GameSymbol {
            visible:!decision.dialog.feature && !decision.dialog.busy && !!iconName
            anchors.horizontalCenter:decision.leading?undefined:parent.horizontalCenter
            iconName:decision.dialog.symbol
            size:Math.round(54*decision.unit)
        }
        GameBrand {
            visible:!decision.dialog.feature && decision.dialog.busy
            anchors.horizontalCenter:decision.leading?undefined:parent.horizontalCenter
            size:62*decision.unit;wordmark:false;ink:"white"
            SequentialAnimation on opacity {
                running:decision.dialog.visible && decision.dialog.busy && GameMotion.scale>0
                loops:Animation.Infinite
                NumberAnimation {from:1;to:.54;duration:Math.max(1,GameMotion.duration(710));easing.type:Easing.InOutSine}
                NumberAnimation {to:1;duration:Math.max(1,GameMotion.duration(710));easing.type:Easing.InOutSine}
            }
        }
        Copy {
            text:decision.dialog.title
            font.family:"SF Pro Display"
            font.pixelSize:Math.round(49*decision.unit)
            font.weight:Font.DemiBold
            font.letterSpacing:-decision.unit
            maximumLineCount:2
        }
        Loader {
            visible:active
            active:decision.dialog.decisionPicker && !!decision.dialog.feature
            width:Math.min(content.width*.86,decision.height*.70)
            height:width*decision.dialog.decisionAspect
            anchors.horizontalCenter:decision.leading?undefined:parent.horizontalCenter
            sourceComponent:decision.dialog.feature
        }
        Copy {
            text:decision.dialog.description
            visible:text!=="" && text!==decision.dialog.title
            font.pixelSize:Math.round(21*decision.unit)
            lineHeight:1.24
            color:decision.high?"white":"#dee7f6"
        }
        Rectangle {
            visible:decision.dialog.decisionProgress>=0
            width:Math.min(content.width,626*decision.unit)
            height:Math.max(3,6*decision.unit)
            radius:height/2
            color:"#42ffffff"
            Rectangle {
                width:parent.width*Math.max(0,Math.min(1,decision.dialog.decisionProgress))
                height:parent.height
                radius:height/2
                color:"white"
                Behavior on width {NumberAnimation {duration:GameMotion.duration(175);easing.type:Easing.OutCubic}}
            }
        }
        Item {visible:!decision.dialog.decisionPicker;height:3*decision.unit;width:1}
        Row {
            visible:!decision.dialog.busy && !decision.dialog.decisionPicker
            anchors.horizontalCenter:decision.leading?undefined:parent.horizontalCenter
            spacing:21*decision.unit
            Repeater {
                model:decision.dialog.rows.length
                delegate:Button {
                    id:button
                    required property int index
                    readonly property var item:decision.dialog.rows[index]
                    readonly property bool chosen:index===decision.dialog.index
                    width:Math.min((content.width-30*decision.unit)/Math.max(1,decision.dialog.rows.length),Math.max(130*decision.unit,label.implicitWidth+58*decision.unit))
                    height:65*decision.unit
                    enabled:!!item && !item.disabled && !decision.dialog.busy
                    focusPolicy:Qt.NoFocus
                    text:item?.label || ""
                    opacity:enabled?1:.55
                    Accessible.name:text
                    Accessible.selected:chosen
                    onClicked:decision.dialog.command(index,0)
                    scale:down?.966:1
                    Behavior on scale {NumberAnimation {duration:GameMotion.duration(115)}}
                    background:Rectangle {
                        radius:height/2
                        color:button.chosen?"#f9fbff":button.hovered?"#48ffffff":"#29ffffff"
                        Rectangle {
                            anchors.fill:parent;anchors.margins:-5*decision.unit
                            visible:button.chosen
                            radius:height/2
                            border.color:"white"
                            border.width:Math.max(decision.high?3:1,2*decision.unit)
                            color:"transparent"
                        }
                    }
                    contentItem:Text {
                        id:label
                        horizontalAlignment:Text.AlignHCenter
                        verticalAlignment:Text.AlignVCenter
                        text:button.text
                        textFormat:Text.PlainText
                        color:button.chosen?"#0c1622":"white"
                        font.family:"SF Pro Text"
                        font.pixelSize:Math.round(21*decision.unit)
                        font.weight:Font.DemiBold
                        fontSizeMode:Text.HorizontalFit
                        minimumPixelSize:Math.round(14*decision.unit)
                        elide:Text.ElideRight
                    }
                }
            }
        }
    }
}
