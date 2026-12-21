pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

// One controller focus path for the centered save/export decisions and the
// two-column Trash preview. Cancellation is always the first choice for Trash.
FocusScope {
    id:confirm
    required property var flow
    readonly property var dialog:flow.options
    readonly property var current:flow.target
    readonly property bool trash:flow.section==="trash"
    readonly property var rows:dialog?.rows || []
    readonly property int at:dialog?.index ?? 0
    readonly property real unit:flow.unit
    readonly property real side:flow.side
    readonly property bool wide:trash && !flow.narrow
    readonly property real available:width-2*side
    readonly property real fontUnit:Math.min(unit,width/880)
    focus:true
    Accessible.name:dialog?.title || ""
    Accessible.role:Accessible.Dialog
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        const code=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
                    Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(!event.isAutoRepeat) {
            if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)flow.navigate(0)
            else if(code>=0)flow.navigate(code)
        }
        event.accepted=true
    }
    Component.onCompleted:forceActiveFocus()
    component Label:Text {
        property real px:20
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(px*confirm.fontUnit)
        textFormat:Text.PlainText
        elide:Text.ElideRight
        color:"#fafbff"
    }
    GameSceneBackground {
        picture:GameImages.enabled?confirm.current?.preview || "":""
        end:1;mass:.98;leftEdge:.88;rightEdge:true
        Rectangle {anchors.fill:parent;color:confirm.flow.solid?"#0a0e17":"#a0060911"}
    }
    MouseArea {anchors.fill:parent;onClicked:confirm.flow.navigate(1)}
    Row {
        x:confirm.side;y:height*.1+confirm.height*.07
        spacing:14*confirm.fontUnit
        GameSymbol {iconName:"chevron-down";rotation:90;anchors.verticalCenter:parent.verticalCenter;size:Math.round(23*confirm.fontUnit)}
        Label {text:I18n.tr("Captures");font.weight:Font.DemiBold}
        TapHandler {onTapped:confirm.flow.navigate(1)}
    }
    Label {
        anchors {right:parent.right;rightMargin:confirm.side}
        y:parent.height*.073
        width:confirm.available*.56
        horizontalAlignment:Text.AlignRight
        text:confirm.trash?confirm.current?.game || "":I18n.tr("Game clips")
    }
    Column {
        id:left
        visible:confirm.wide
        width:Math.min(confirm.available*.418,confirm.height*.72)
        x:confirm.side
        anchors.verticalCenter:parent.verticalCenter
        spacing:Math.round(23*confirm.fontUnit)
        Label {
            width:parent.width
            text:confirm.dialog?.title || ""
            px:47;font.family:"SF Pro Display";font.weight:Font.DemiBold
        }
        Item {width:1;height:6*confirm.fontUnit}
        GameCover {
            width:parent.width;height:width*.5625
            radius:20*confirm.fontUnit
            symbol:"video";picture:confirm.current?.preview || ""
        }
        Column {
            width:parent.width;spacing:8*confirm.fontUnit
            Label {width:parent.width;text:confirm.current?.title || "";font.weight:Font.DemiBold;px:24}
            Label {
                width:parent.width
                color:"#cdd4df";px:17
                text:[confirm.flow.dateLabel(confirm.current),confirm.current?.seconds?confirm.flow.service.time(confirm.current.seconds):"",
                    confirm.current?.height?confirm.current.height+"p":"",confirm.current?.bytes?confirm.flow.host.commerce.format(confirm.current.bytes):""].filter(Boolean).join("  ·  ")
            }
        }
    }
    Column {
        id:content
        x:confirm.wide?parent.width*.515:(parent.width-width)/2
        width:confirm.wide?parent.width-x-confirm.side:Math.min(confirm.available,1030*confirm.unit)
        spacing:Math.round((confirm.flow.small?24:36)*confirm.fontUnit)
        anchors.verticalCenter:parent.verticalCenter
        GameSymbol {
            visible:!confirm.wide
            x:(parent.width-width)/2
            iconName:confirm.trash?"trash":"video";size:Math.round(59*confirm.fontUnit)
        }
        Label {
            width:parent.width
            px:confirm.wide?32:confirm.flow.small?41:54
            font.family:"SF Pro Display";font.weight:Font.DemiBold
            font.letterSpacing:-1*confirm.fontUnit
            horizontalAlignment:confirm.wide?Text.AlignLeft:Text.AlignHCenter
            text:confirm.wide?I18n.tr("Move to Trash"):confirm.dialog?.title || ""
        }
        Label {
            width:parent.width
            text:confirm.dialog?.description || ""
            color:"#eef0f6"
            px:confirm.wide?21:20
            font.weight:Font.Medium
            wrapMode:Text.Wrap
            lineHeight:1.27
            maximumLineCount:4
            horizontalAlignment:confirm.wide?Text.AlignLeft:Text.AlignHCenter
        }
        Row {
            x:confirm.wide?0:(parent.width-width)/2
            spacing:20*confirm.fontUnit
            Repeater {
                model:confirm.rows.length
                delegate:Button {
                    required property int index
                    id:option
                    readonly property var entry:confirm.rows[index]
                    readonly property bool selected:confirm.at===index
                    focusPolicy:Qt.NoFocus
                    enabled:!confirm.flow.busy
                    height:Math.round(63*confirm.fontUnit)
                    width:Math.min((content.width-20*confirm.fontUnit)*.5,body.implicitWidth+59*confirm.fontUnit)
                    padding:0
                    text:entry?.label || ""
                    Accessible.selected:selected
                    Accessible.name:text
                    onClicked:confirm.dialog.command(index,0)
                    background:Rectangle {
                        color:option.selected?"#fafbff":option.hovered?"#50ffffff":"#29ffffff"
                        radius:height/2
                        Rectangle {
                            visible:option.selected
                            anchors.fill:parent;anchors.margins:-5*confirm.fontUnit
                            color:"transparent";radius:height/2
                            border.width:Math.max(1,2*confirm.fontUnit);border.color:"white"
                        }
                    }
                    contentItem:Item {
                        Row {
                            id:body
                            anchors.centerIn:parent
                            spacing:12*confirm.fontUnit
                            GameSymbol {
                                visible:option.entry?.id==="remove"
                                anchors.verticalCenter:parent.verticalCenter
                                iconName:"trash"
                                foreground:option.selected?"#c12e39":"#ffffff"
                                size:Math.round(21*confirm.fontUnit)
                            }
                            Label {
                                text:option.text
                                width:Math.min(implicitWidth,(content.width-20*confirm.fontUnit)*.5-64*confirm.fontUnit)
                                font.weight:Font.DemiBold
                                fontSizeMode:Text.HorizontalFit;minimumPixelSize:Math.round(14*confirm.fontUnit)
                                color:option.selected?"#0c111b":"#f9faff"
                                px:21
                            }
                        }
                    }
                }
            }
        }
    }
    Row {
        anchors {bottom:parent.bottom;bottomMargin:confirm.height*.054;right:parent.right;rightMargin:confirm.side}
        spacing:37*confirm.fontUnit
        ControllerPrompt {action:1;caption:I18n.tr("Back");foreground:"white";factor:confirm.fontUnit*1.2;actionable:true;onActivated:confirm.flow.navigate(1)}
        ControllerPrompt {
            action:0;caption:confirm.trash?I18n.tr("Select"):confirm.rows[confirm.at]?.label || ""
            foreground:"white";factor:confirm.fontUnit*1.2;actionable:true;prominent:true
            visible:!confirm.flow.busy;onActivated:confirm.flow.navigate(0)
        }
    }
}
