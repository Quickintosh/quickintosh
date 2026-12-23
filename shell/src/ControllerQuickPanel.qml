pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
import qs.components

FocusScope {
    id: panel
    signal back()
    signal closePanel()
    property Item backdrop
    property int selected: Controllers.primary?.id ?? 0
    readonly property var device: Controllers.devices.find(d=>d.id===selected) || Controllers.primary
    readonly property bool editable: Controllers.quickAllowed(device)
    readonly property real textScale: SettingsPreferences.accessibility.textScale
    readonly property bool contrast: SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid: contrast || SettingsPreferences.accessibility.reduceTransparency || Theme.gameMode
    readonly property color secondary: contrast ? Theme.textPrimary:Theme.textSecondary
    implicitHeight: contents.implicitHeight+32
    implicitWidth: 332
    focus: true
    Keys.onEscapePressed: back()
    Component.onCompleted: forceActiveFocus()
    Accessible.name: I18n.tr("Game Controllers")
    Accessible.role: Accessible.Pane
    Rectangle {
        visible:panel.solid
        anchors.fill:parent
        radius:28
        color:Theme.window
        border.color:panel.contrast ? Theme.textSecondary : Theme.panelRim
    }
    GalleryMaterial {
        visible:!panel.solid
        anchors.fill: parent
        radius: 28
        backdrop: panel.solid ? null:panel.backdrop
        tintAlpha: Theme.isLight ? .82 : .7
    }
    MouseArea { anchors.fill:parent }
    ControllerScope {
        area:"controllerPanel"
        active:panel.visible
        scope:contents
        priority:68
        onDismissed:panel.back()
    }
    component QuickButton: Button {
        id: action
        property string symbol: ""
        readonly property color ink:Theme.textPrimary
        implicitHeight: Math.max(38,contentItem.implicitHeight+14)
        padding: 9
        spacing: 7
        hoverEnabled: true
        Accessible.name: text
        opacity: enabled ? 1 : .5
        background: Rectangle {
            color: Qt.alpha(Theme.textPrimary,action.down ? .19 : action.hovered ? .14 : .075)
            radius: action.width<=44 ? height/2:12
            border.color: action.visualFocus ? Theme.accent : panel.secondary
            border.width: action.visualFocus && Controllers.method!=="controller" ? 2 : panel.contrast ? 1:0
        }
        contentItem: RowLayout {
            spacing: action.spacing
            GalleryPngIcon {
                Layout.alignment: Qt.AlignVCenter | Qt.AlignHCenter
                visible: !!action.symbol
                iconName: action.symbol || "game"
                size: action.width<=44 ? 19 : 18
                rotation: action.symbol==="back" ? 180:0
                foreground: action.ink
            }
            Text {
                visible: action.width>44
                Layout.fillWidth: true
                elide: Text.ElideRight
                text: action.text
                textFormat: Text.PlainText
                wrapMode:Text.WordWrap
                maximumLineCount: 2
                horizontalAlignment: action.symbol ? Text.AlignLeft : Text.AlignHCenter
                color: action.ink
                font.family:"SF Pro Text"
                font.pixelSize: 13*panel.textScale
                font.weight: Font.Medium
            }
        }
    }
    Flickable {
        id: scroll
        anchors.fill: parent
        anchors.margins: 8
        contentWidth: width
        contentHeight: contents.implicitHeight+16
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        ColumnLayout {
            id: contents
            x: 8
            y: 8
            width: scroll.width-16
            spacing: 8
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Layout.bottomMargin:4
                QuickButton { Layout.preferredWidth:38; symbol:"back"; text:I18n.tr("Back"); onClicked:panel.back() }
                Text {
                    Layout.fillWidth: true
                    font.family:"SF Pro Display"
                    font.pixelSize: Math.round(17*panel.textScale)
                    maximumLineCount:2
                    wrapMode:Text.WordWrap
                    font.weight: Font.DemiBold
                    text: I18n.tr("Game Controllers")
                    elide: Text.ElideRight
                    color: Theme.textPrimary
                }
                QuickButton {
                    Layout.preferredWidth:38
                    symbol:"settings"
                    text:I18n.tr("Settings")
                    onClicked: { panel.closePanel(); SettingsLauncher.open("controllers") }
                }
            }
            Text {
                visible: !panel.device
                Layout.fillWidth: true
                Layout.minimumHeight: 65
                text: I18n.tr("No controllers connected")
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                wrapMode: Text.WordWrap
                font.family:"SF Pro Text"
                font.pixelSize: 14*panel.textScale
                color: panel.secondary
            }
            Repeater {
                model:Controllers.playerRows
                delegate: Button {
                    id: row
                    required property int padId
                    readonly property var pad: Controllers.devices.find(d=>d.id===padId)
                    readonly property bool selected: row.padId===panel.device?.id
                    Layout.fillWidth: true
                    implicitHeight: Math.max(58,contentItem.implicitHeight+16)
                    hoverEnabled: true
                    padding: 10
                    onClicked: panel.selected=padId
                    Accessible.name: name.text+", "+transport.text+", "+meter.label
                    Accessible.selected: selected
                    background: Rectangle {
                        radius: 16
                        color: row.selected ? Qt.alpha(Theme.accent,Theme.isLight ? .12 : .24)
                            : Qt.alpha(Theme.textPrimary,row.hovered ? .12 : .06)
                        border.width: row.selected || row.visualFocus ? 1.5 : panel.contrast ? 1:0
                        border.color: row.selected || row.visualFocus ? Theme.accent:panel.secondary
                    }
                    contentItem: RowLayout {
                        spacing: 10
                        AccessoryRing {
                            id:meter
                            accessory:row.pad
                            light:Theme.isLight
                            Layout.preferredHeight:38
                            Layout.preferredWidth:38
                        }
                        ColumnLayout {
                            Layout.fillWidth:true
                            spacing: 1
                            Text {
                                id: name
                                Layout.fillWidth:true
                                text: row.pad?.name ?? ""
                                textFormat:Text.PlainText
                                font.family:"SF Pro Text"
                                font.pixelSize: 14*panel.textScale
                                font.weight:Font.DemiBold
                                color:Theme.textPrimary
                                elide:Text.ElideRight
                            }
                            Text {
                                id: transport
                                Layout.fillWidth:true
                                text: "P"+(row.pad?.player ?? "–")+"  ·  "+I18n.tr(row.pad?.connection || "Connected")+
                                    (row.pad?.charging ? "  ·  "+I18n.tr("Charging") : "")
                                textFormat: Text.PlainText
                                font.family:"SF Pro Text"
                                font.pixelSize: 12*panel.textScale
                                elide:Text.ElideRight
                                color:panel.secondary
                            }
                        }
                        Text {
                            font.family:"SF Pro Text"
                            font.pixelSize: 16*panel.textScale
                            font.weight:Font.Medium
                            color:meter.level<0 ? panel.secondary : Theme.textPrimary
                            text:meter.level<0 ? "—" : meter.level+"%"
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth:true
                visible: !!panel.device && (Controllers.profiles.length>0 || Controllers.canIdentify(panel.device))
                spacing: 8
                Layout.topMargin:4
                ControllerChoice {
                    heading: I18n.tr("Active profile")
                    model: [I18n.tr("Automatic")].concat(Controllers.profiles.map(p=>p.name))
                    enabled: panel.editable && Controllers.profiles.length>0
                    currentIndex: Controllers.profiles.findIndex(p=>p.id===panel.device?.override)+1
                    displayText: currentIndex===0 && panel.device?.profile ? Controllers.named(panel.device.profile) : currentText
                    onActivated: index=>Controllers.quickProfile(panel.device,index)
                }
                QuickButton {
                    visible: Controllers.canIdentify(panel.device)
                    Layout.preferredWidth: Math.min(contents.width*.44,Math.max(85,implicitWidth))
                    Layout.fillHeight:true
                    text: I18n.tr("Identify")
                    enabled: panel.editable
                    onClicked: Controllers.identify(panel.device)
                }
            }
            GameSwitch {
                Layout.fillWidth: true
                text:I18n.tr("Desktop navigation")
                checked: Controllers.desktop
                onToggled: SettingsPreferences.accessibility.controllerNavigation=checked
            }
            GameSwitch {
                id: feedback
                Layout.fillWidth:true
                visible: Controllers.supportsFeedback(panel.device) && panel.device.rumble
                enabled: panel.editable && Controllers.canIdentify(panel.device)
                opacity: enabled ? 1 : .55
                text:I18n.tr("Navigation feedback")
                checked: !!panel.device?.haptic
                onToggled: Controllers.send({type:"quick",id:panel.device.id,haptic:checked})
            }
            QuickButton {
                Layout.fillWidth:true
                symbol:"bluetooth"
                text:I18n.tr("Bluetooth")
                onClicked: { panel.closePanel(); SettingsLauncher.open("bluetooth") }
            }
        }
    }
}
