pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

// Only the visual delegate differs. The settings row still owns validation,
// preview/rollback and the device command for every kind of control.
Rectangle {
    id: line
    required property var entry
    readonly property var nav:entry.host?.navigator
    readonly property bool chosen:!!nav?.engaged && (nav.current===entry || nav.current===field)
    readonly property real unit:entry.host?.studio?.unit || 1
    readonly property real scaleText:Math.min(1.5,entry.controllerFont)*unit
    readonly property bool action:entry.kind!=="info" && entry.available
    readonly property bool high:SettingsPreferences.accessibility.increaseContrast
    readonly property string symbol:{
        const binding=({"Physical input":"check-circle","Gesture":"repeat","Action":"check",
            "Restore button":"rotate-ccw","Manual mapping":"game","Hold first":"layers","Layer modifier":"layers",
            "Identify by pressing":"target","Name":"edit","Player number":"user","Connection":entry.value==="Bluetooth"?"bluetooth":"radio",
            "Battery":"battery","Identify controller":"target","Setup assistant":"play","Disconnect":"log-out","Controller layout":"game"})[entry.label]
        if(binding)return binding
        const key=entry.routeIcon.split("/").pop().split(".")[0]
        return ({general:"info",keyboard:"game",games:"sliders",sound:"volume-2",display:"sun",
                trackpad:"radio",users:"users",desktop:"monitor",accessibility:"user",
                activity:"chart",bluetooth:"bluetooth",shortcuts:"settings"})[key] ||
            ({field:"edit",switch:"settings",slider:"sliders",choice:"grid",color:"eyedropper",
              button:"game",info:"info",navigate:"settings"})[entry.kind] || "settings"
    }
    implicitHeight:Math.max(Math.round(64*unit),body.implicitHeight+Math.round(18*unit))
    radius:Math.round(15*unit)
    color:chosen ? (high ? "#354862":"#23ffffff") : hover.hovered && action ? "#13ffffff":"transparent"
    border.width:chosen ? (high ? 3:2) : 0
    border.color:"white"
    Behavior on color { ColorAnimation {duration:GameMotion.duration(165)} }
    HoverHandler { id:hover;enabled:line.action;cursorShape:Qt.PointingHandCursor }
    TapHandler {
        enabled:line.action && line.entry.kind!=="field"
        onTapped:{
            line.nav?.select(line.entry)
            line.entry.padActivate()
        }
    }
    RowLayout {
        id:body
        anchors.verticalCenter:parent.verticalCenter
        anchors.left:parent.left;anchors.right:parent.right
        anchors.margins:Math.round(17*line.unit)
        spacing:Math.round(15*line.unit)
        GameSymbol {
            visible:line.width>415*line.scaleText
            iconName:line.symbol
            size:Math.round(21*line.unit)
        }
        ColumnLayout {
            Layout.fillWidth:true
            spacing:3
            Text {
                Layout.fillWidth:true
                text:I18n.tr(line.entry.label==="Player number"?"Player":line.entry.label)
                textFormat:Text.PlainText
                font.family:"SF Pro Text";font.weight:Font.Medium
                font.pixelSize:Math.round(20*line.scaleText)
                color:"white"
                wrapMode:Text.Wrap
            }
            Text {
                Layout.fillWidth:true
                text:I18n.tr(line.entry.description)
                visible:!!text
                textFormat:Text.PlainText
                font.family:"SF Pro Text";font.pixelSize:Math.round(16*line.scaleText)
                color:line.high ? "white":"#d0d5e5"
                wrapMode:Text.Wrap
            }
        }
        Rectangle {
            visible:line.entry.kind==="switch"
            implicitWidth:Math.round(53*line.unit)
            implicitHeight:Math.round(30*line.unit)
            radius:height/2
            color:line.entry.checked ? "#62dfb2":"#38ffffff"
            border.color:"#40ffffff"
            Behavior on color { ColorAnimation {duration:GameMotion.duration(175)} }
            Rectangle {
                width:parent.height-6;height:width;radius:width/2
                anchors.verticalCenter:parent.verticalCenter
                x:line.entry.checked ? parent.width-width-3:3
                color:line.entry.checked ? "#132c30":"white"
                Behavior on x { NumberAnimation { duration:GameMotion.duration(205); easing.type:Easing.OutCubic } }
            }
        }
        Rectangle {
            visible:line.entry.kind==="color"
            implicitHeight:Math.round(30*line.unit);implicitWidth:implicitHeight
            radius:height/2
            color:visible && line.entry.value ? line.entry.value:"transparent"
            border.color:"#aaffffff"
        }
        TextField {
            id:field
            visible:line.entry.kind==="field"
            enabled:line.entry.available
            Layout.preferredWidth:line.width*.41
            Layout.maximumWidth:line.width*.5
            text:visible ? line.entry.value : ""
            maximumLength:line.entry.maximumLength
            Accessible.name:I18n.tr(line.entry.label)
            color:"white";selectionColor:"#6495c9";selectedTextColor:"white"
            font.family:"SF Pro Text";font.pixelSize:Math.round(19*line.scaleText)
            horizontalAlignment:TextInput.AlignRight
            selectByMouse:true
            background:Rectangle { radius:8;color:field.activeFocus?"#45040818":"transparent" }
            onTextChanged:if(visible && line.entry.controllerLive && acceptableInput && text!==line.entry.value)line.entry.edited(text)
            onEditingFinished:if(visible && acceptableInput && text!==line.entry.value)line.entry.edited(text)
            Keys.onEscapePressed:{text=line.entry.value;focus=false}
        }
        ColumnLayout {
            spacing:5
            visible:!["field","switch"].includes(line.entry.kind) && !!value.text
            Layout.maximumWidth:line.width*.45
            Text {
                id:value
                Layout.fillWidth:true
                text:{
                    const r=line.entry
                    if(r.kind==="choice") {
                        const item=r.choices[r.selection] || ""
                        return r.label==="Player number" ? String(r.selection+1) : r.controllerLiteral ? item : I18n.tr(item)
                    }
                    return r.kind==="button" ? I18n.tr(r.buttonText) : r.value
                }
                textFormat:Text.PlainText
                font.family:"SF Pro Text";font.pixelSize:Math.round(18*line.scaleText)
                color:line.high || line.chosen ? "white":"#d1d4e1"
                horizontalAlignment:Text.AlignRight
                wrapMode:Text.Wrap
            }
            Rectangle {
                Layout.preferredWidth:Math.min(line.width*.25,137*line.unit)
                visible:line.entry.kind==="slider"
                implicitHeight:Math.round(5*line.unit)
                color:"#35ffffff"
                radius:height/2
                Rectangle {
                    radius:height/2;height:parent.height
                    width:parent.width*Math.max(0,Math.min(1,(line.entry.number-line.entry.minimum)/Math.max(.001,line.entry.maximum-line.entry.minimum)))
                    color:line.chosen && line.nav?.adjusting ? "#62dfb2":"white"
                }
                MouseArea {
                    anchors.fill:parent;anchors.topMargin:-15;anchors.bottomMargin:-15
                    enabled:line.action
                    onClicked:event=>{
                        const r=line.entry
                        const count=Math.round((r.maximum-r.minimum)*event.x/width/r.step)
                        r.committed(Math.min(r.maximum,r.minimum+r.step*count))
                    }
                }
            }
        }
        Text {
            visible:line.action && ["navigate","button","choice","color","field"].includes(line.entry.kind)
            text:"›";color:"#cff0f5ff"
            font.family:"SF Pro Text";font.pixelSize:Math.round(25*line.unit)
        }
    }
}
