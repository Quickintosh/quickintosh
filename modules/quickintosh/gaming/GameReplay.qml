pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services

// The editor is shared by the initial opt-in and later duration changes.
// Nothing is recorded, or written to preferences, while editing the draft.
Column {
    id:form
    required property var menu
    readonly property var sheet:menu.sheet
    readonly property var capture:menu.capture
    readonly property bool duration:menu.timing
    readonly property bool stopping:menu.mode==="stop"
    readonly property bool compact:sheet.compact || sheet.height<690*sheet.unit
    readonly property real unit:sheet.unit
    readonly property bool highlighted:sheet.index===0
    readonly property var command:sheet.rows.find(row=>row.id===(duration?"apply":stopping?"save":"remove"))
    readonly property real line:Math.min(unit,width/378)
    spacing:Math.round((compact?12:23)*unit)
    enabled:!sheet.busy
    component Copy:Text {
        color:"white"
        font.family:"SF Pro Text"
        font.weight:Font.Medium
        font.pixelSize:Math.round(19*form.unit)
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    RowLayout {
        visible:form.stopping && !form.sheet.compact
        width:parent.width
        spacing:21*form.unit
        GameCover {
            visible:!!form.sheet.artwork
            Layout.preferredWidth:Math.min(form.width*.4,182*form.unit)
            Layout.preferredHeight:width*9/16
            picture:form.sheet.artwork
        }
        ColumnLayout {
            spacing:5*form.unit
            Layout.fillWidth:true
            Copy {Layout.fillWidth:true;text:form.menu.host.activeTitle}
            Copy {
                Layout.fillWidth:true
                font.pixelSize:Math.round(36*form.unit)
                font.family:"SF Pro Display"
                text:form.capture.time(form.capture.recorded)
            }
        }
    }
    Copy {
        width:parent.width
        visible:!!text
        text:form.sheet.description
        wrapMode:Text.Wrap
        maximumLineCount:form.compact?3:5
        font.pixelSize:Math.round((form.compact?16:20)*form.unit)
        lineHeight:1.22
        color:"#edeff5"
    }
    Column {
        width:parent.width
        visible:form.duration
        spacing:10*form.line
        Rectangle {
            width:parent.width
            height:Math.round((form.compact?66:86)*form.line)
            radius:Math.round(18*form.line)
            color:form.sheet.simple?"#263345":"#20ffffff"
            border.color:form.highlighted?"#ffffff":"#54ffffff"
            border.width:form.highlighted?2*form.line:1
            Accessible.role:Accessible.SpinBox
            Accessible.name:I18n.tr("Replay duration")+" "+value.text
            Accessible.onIncreaseAction:form.menu.adjust(1)
            Accessible.onDecreaseAction:form.menu.adjust(-1)
            Row {
                anchors.centerIn:parent
                spacing:15*form.line
                Copy {
                    id:value
                    text:form.capture.time(form.menu.draft)
                    font.family:"SF Pro Display"
                    font.weight:Font.DemiBold
                    font.pixelSize:Math.round(42*form.line)
                    font.letterSpacing:-1.1*form.line
                }
                Copy {
                    anchors.baseline:value.baseline
                    text:"min / s"
                    font.pixelSize:Math.round(15*form.line)
                    color:"#c4cbd7"
                }
            }
            Repeater {
                model:2
                delegate:Button {
                    required property int index
                    height:parent.height
                    width:Math.min(parent.width*.22,74*form.line)
                    x:index===0?0:parent.width-width
                    enabled:index===0?form.menu.draft>5:form.menu.draft<900
                    opacity:enabled?1:.32
                    focusPolicy:Qt.NoFocus
                    autoRepeat:true
                    autoRepeatInterval:95
                    Accessible.name:I18n.tr(index===0?"Less":"More")
                    background:Rectangle {radius:15*form.line;color:parent.down?"#24ffffff":parent.hovered?"#13ffffff":"transparent"}
                    contentItem:Item {
                        GameSymbol {
                            anchors.centerIn:parent
                            iconName:"chevron-down"
                            rotation:index===0?90:-90
                            size:Math.round(21*form.line)
                        }
                    }
                    onClicked:form.menu.adjust(index===0?-1:1)
                }
            }
        }
        Row {
            width:parent.width
            Repeater {
                model:form.capture.periods
                delegate:Button {
                    required property int modelData
                    readonly property bool selected:modelData===form.menu.draft
                    readonly property bool longLabel:modelData>=60
                    width:form.width*(longLabel?.14:.1)
                    height:Math.round(34*form.line)
                    padding:0
                    focusPolicy:Qt.NoFocus
                    text:form.capture.period(modelData)
                    Accessible.selected:selected
                    onClicked:{form.menu.draft=modelData;form.sheet.index=0}
                    background:Rectangle {
                        radius:8*form.line
                        color:parent.hovered?"#1affffff":"transparent"
                        Rectangle {
                            visible:parent.parent.selected
                            width:parent.width*.58
                            height:2*form.line
                            radius:height/2
                            anchors.bottom:parent.bottom
                            anchors.horizontalCenter:parent.horizontalCenter
                            color:"white"
                        }
                    }
                    contentItem:Copy {
                        text:parent.text
                        font.pixelSize:Math.round(13.2*form.line)
                        horizontalAlignment:Text.AlignHCenter
                        verticalAlignment:Text.AlignVCenter
                        color:parent.selected?"#ffffff":"#d1d7e1"
                        font.weight:parent.selected?Font.Bold:Font.Medium
                    }
                }
            }
        }
    }
    Copy {
        visible:form.duration && !form.sheet.compact
        width:parent.width
        font.pixelSize:Math.round(15*form.unit)
        text:I18n.tr(form.capture.sound?"System audio · Microphone off":"Microphone off")
        color:"#ced5df"
    }
    Row {
        spacing:Math.round(20*form.line)
        GamePlayButton {
            scene:form
            solid:true
            factor:form.line*(form.compact?.82:.92)
            text:form.command?.label || ""
            symbol:form.menu.mode==="discard"?"trash":"check"
            marked:form.sheet.selected?.id===form.command?.id
            enabled:!!form.command && !form.command.disabled
            opacity:enabled?1:.55
            focusPolicy:Qt.NoFocus
            width:Math.min(implicitWidth,form.width*(form.duration?1:.63))
            onClicked:form.menu.choose(form.command.id,0)
        }
        Button {
            visible:!form.duration
            focusPolicy:Qt.NoFocus
            height:Math.round((form.compact?46:52)*form.line)
            width:Math.min(implicitContentWidth+54*form.line,form.width*.3)
            text:I18n.tr("Back")
            onClicked:form.menu.back()
            background:Rectangle {
                radius:height/2
                color:parent.hovered?"#32ffffff":"#22ffffff"
                border.color:form.sheet.selected?.id==="cancel"?"white":"transparent"
                border.width:Math.round(2*form.unit)
            }
            contentItem:Copy {
                text:parent.text
                font.pixelSize:Math.round(18*form.line)
                horizontalAlignment:Text.AlignHCenter
                verticalAlignment:Text.AlignVCenter
            }
        }
    }
}
