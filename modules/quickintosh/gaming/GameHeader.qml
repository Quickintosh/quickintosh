pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

Item {
    id: bar
    required property Item scene
    required property var tabs
    required property int current
    required property real factor
    required property color ink
    required property bool playing
    property var runningEntry: null
    property string runningTitle: ""
    property int runningCount:0
    readonly property bool hasSession: playing && !!runningTitle
    required property bool solid
    required property bool seeking
    readonly property var pad: Controllers.driver || Controllers.pad
    readonly property bool compact: width < 1290 * factor
    readonly property int line: Math.round((compact ? 44 : 54) * factor)
    readonly property bool narrow: width < 630 * factor
    readonly property real room: width - 2 * (Math.max(status.width, running.visible ? running.x + running.width : brand.width) + 18 * factor)
    readonly property bool navigation:tabs.length>0
    property bool minimal: !navigation
    readonly property bool wrap: navigation && room < choices.implicitWidth + 10
    readonly property real available: wrap ? width : room
    readonly property bool shoulders: !!pad && Controllers.method !== "pointer" &&
        available > choices.implicitWidth + 50 + previous.implicitWidth + next.implicitWidth
    readonly property bool light: Theme.luma(ink) < .5
    readonly property color glass: solid ? (light ? "#e6e6e8" : "#242426") :
        light ? "#69ffffff" : "#5808080a"
    readonly property color edge: Qt.alpha(ink, SettingsPreferences.accessibility.increaseContrast ? .62 : .14)
    property string returnLabel:""
    signal returnRequested()
    signal change(int index)
    signal cycle(bool next)
    signal settings()
    signal findGames()
    property int downloading:0
    property var community:null
    readonly property int unread:community?.unread || 0
    signal social()
    signal downloads()
    signal resume()
    implicitHeight: wrap ? line * 2 + Math.round(11 * factor) : line

    Button {
        visible:!!bar.returnLabel && !bar.hasSession
        height:bar.line
        width:Math.min(implicitWidth, Math.max(0,bar.width-status.width-12*bar.factor))
        text:bar.returnLabel
        onClicked:bar.returnRequested()
        leftPadding:0
        background:Rectangle {radius:height/2;color:parent.hovered?Qt.alpha(bar.ink,.12):"transparent"}
        contentItem: RowLayout {
            spacing:9*bar.factor
            GameSymbol {iconName:"back";size:Math.round(22*bar.factor);foreground:bar.ink}
            Text {
                Layout.fillWidth:true
                text:bar.returnLabel
                elide:Text.ElideRight
                color:bar.ink
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(18*bar.factor)
                font.weight:Font.Medium
            }
        }
    }
    GameBrand {
        id: brand
        visible:!bar.returnLabel || bar.hasSession
        y: Math.round((bar.line - height) / 2)
        ink: bar.ink
        wordmark: !bar.hasSession && widthLimit > 194 * bar.factor
        readonly property real widthLimit: bar.width - status.width
        size: Math.round((bar.compact ? 26 : 34) * bar.factor)
    }
    Button {
        id: running
        objectName: "quickgaming-session"
        visible: bar.hasSession
        anchors.left: brand.right
        anchors.leftMargin: Math.round(14 * bar.factor)
        height: bar.line
        width: Math.max(0, Math.min((bar.runningCount>1?305:268) * bar.factor, bar.width - x - status.width - 8))
        hoverEnabled: true
        padding: 0
        Accessible.name: bar.runningTitle + ". " + I18n.tr("Game running") + ". " + I18n.tr("Open games")
        ToolTip.visible: hovered || visualFocus
        ToolTip.text: bar.runningTitle + " · " + I18n.tr("Open games")
        ToolTip.delay: 450
        onClicked: bar.resume()
        background: Rectangle {
            radius: 12 * bar.factor
            color: running.down || running.hovered ? Qt.alpha(bar.ink,.13) : "transparent"
            border.width: running.visualFocus ? 2 : 0
            border.color: bar.ink
        }
        contentItem: RowLayout {
            spacing: 10 * bar.factor
            Loader {
                active: running.visible && running.width > 212 * bar.factor && !!bar.runningEntry
                visible: active
                Layout.preferredHeight: bar.line - 5 * bar.factor
                Layout.preferredWidth: Math.round(Layout.preferredHeight * 1.68)
                sourceComponent: GameArt {game:bar.runningEntry}
            }
            ColumnLayout {
                spacing: 1
                Layout.fillWidth: true
                Text {
                    Layout.fillWidth: true
                    text: bar.runningTitle
                    font.family: "SF Pro Display"
                    font.pixelSize: Math.round((bar.compact ? 18 : 23) * bar.factor)
                    font.weight: Font.DemiBold
                    color: bar.ink
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 7 * bar.factor
                    Rectangle {
                        implicitHeight: Math.round(8 * bar.factor)
                        implicitWidth: implicitHeight
                        radius: height / 2
                        color: bar.light ? "#14713c" : "#85eeb2"
                    }
                    Text {
                        Layout.fillWidth: true
                        text: I18n.tr("Game running")
                        font.family: "SF Pro Text"
                        font.pixelSize: Math.round(13 * bar.factor)
                        color: bar.ink
                        elide: Text.ElideRight
                    }
                }
            }
            Rectangle {
                visible:bar.runningCount>1
                radius:height/2
                implicitWidth:count.implicitWidth+17*bar.factor
                implicitHeight:Math.round(29*bar.factor)
                color:Qt.alpha(bar.ink,.16)
                border.color:bar.edge
                Text {
                    id:count;anchors.centerIn:parent
                    text:"+"+Math.max(0,bar.runningCount-1)
                    color:bar.ink;font.family:"SF Pro Text"
                    font.pixelSize:Math.round(15*bar.factor);font.weight:Font.DemiBold
                }
            }
        }
    }
    component IconButton: Button {
        id: key
        required property string symbol
        property string information: ""
        property bool selected: false
        implicitHeight: bar.line
        implicitWidth: keyInfo.visible ? keyInfo.implicitWidth + 48 * bar.factor : Math.round((bar.compact ? 40 : 46) * bar.factor)
        padding: 0
        hoverEnabled: true
        Accessible.name: text
        ToolTip.text: text
        ToolTip.visible: hovered
        ToolTip.delay: 500
        background: Rectangle {
            radius: height / 2
            color: key.down || key.hovered ? Qt.alpha(bar.ink, .16) : key.selected ? "#55ffffff" : "transparent"
            border.width: key.visualFocus ? 2 : 0
            border.color: bar.ink
            Behavior on color {ColorAnimation {duration: GameMotion.duration(140)}}
        }
        contentItem: Item {
            Row {
                anchors.centerIn: parent
                spacing: Math.round(6 * bar.factor)
                GameSymbol {
                    anchors.verticalCenter:parent.verticalCenter
                    size:Math.round((bar.compact ? 20 : 23)*bar.factor)
                    foreground:bar.ink
                    iconName:key.symbol
                }
                Text {
                    id: keyInfo
                    anchors.verticalCenter: parent.verticalCenter
                    visible: text.length > 0
                    text: key.information
                    color: bar.ink
                    font.family: "SF Pro Text"
                    font.pixelSize: Math.round(15 * bar.factor)
                    font.weight: Font.DemiBold
                }
            }
        }
    }
    Row {
        id: status
        anchors.right: parent.right
        height: bar.line
        spacing: Math.round((bar.narrow ? 0 : 3) * bar.factor)
        IconButton {
            visible: !bar.minimal
            text: I18n.tr("Search games")
            symbol: "search"
            selected: bar.seeking
            onClicked: bar.findGames()
        }
        IconButton {
            visible: (!bar.minimal && !bar.narrow) || bar.downloading>0
            text: I18n.tr("Downloads")
            symbol: "download"
            information:bar.downloading>0 ? String(bar.downloading) : ""
            onClicked:bar.downloads()
        }
        IconButton {
            visible: !bar.minimal
            text: I18n.tr("Settings")
            symbol: "settings"
            onClicked: bar.settings()
        }
        SystemClock {id: clock; precision: SystemClock.Minutes}
        Text {
            visible: !bar.narrow
            anchors.verticalCenter: parent.verticalCenter
            leftPadding: 9 * bar.factor
            rightPadding: 18 * bar.factor
            text: GamePresentation.time(clock.date)
            color: bar.ink
            font.family: "SF Pro Text"
            font.pixelSize: Math.round((bar.compact ? 18 : 23) * bar.factor)
            font.weight: Font.DemiBold
        }
        Button {
            id:profile
            visible:!!bar.community && (!bar.narrow || bar.width>410*bar.factor)
            width:Math.round((bar.compact?36:44)*bar.factor)
            height:width
            anchors.verticalCenter:parent.verticalCenter
            padding:0
            hoverEnabled:true
            Accessible.name:I18n.tr("My profile") + (bar.unread ? " · " + bar.unread : "")
            ToolTip.visible:hovered || visualFocus
            ToolTip.text:Accessible.name
            ToolTip.delay:450
            onClicked:bar.social()
            background:Rectangle {
                anchors.fill:parent
                anchors.margins:-4
                radius:width/2
                color:"transparent"
                border.color:bar.ink
                border.width:profile.hovered || profile.visualFocus?2:0
            }
            contentItem:GameAvatar {
                icon:bar.community?.person.avatar || "game"
                picture:bar.community?.person.picture || ""
                presence:bar.community?.state?.network==="off" ? "off":bar.community?.person.status || ""
                Rectangle {
                    visible:bar.unread>0
                    anchors.right:parent.right
                    anchors.top:parent.top
                    height:Math.round(19*bar.factor)
                    width:Math.max(height,unreadLabel.implicitWidth+9)
                    radius:height/2
                    color:"#dc3546"
                    Text {
                        id:unreadLabel
                        anchors.centerIn:parent
                        color:"white"
                        font.family:"SF Pro Text"
                        font.pixelSize:Math.round(12*bar.factor)
                        font.weight:Font.DemiBold
                        text:Math.min(99,bar.unread)
                    }
                }
            }
        }
    }
    Rectangle {
        id: tabsPlate
        visible: bar.navigation
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        width: Math.min(bar.available, choices.implicitWidth + 10)
        height: bar.line
        radius: height / 2
        color: bar.glass
        border.color: bar.edge
        ControllerPrompt {
            id: previous
            visible: bar.shoulders
            anchors.right: parent.left
            anchors.rightMargin: 16 * bar.factor
            anchors.verticalCenter: parent.verticalCenter
            factor: bar.factor * .94
            foreground: bar.ink
            action: 9
            caption: ""
            actionable: true
            onActivated: bar.cycle(false)
        }
        ControllerPrompt {
            id: next
            visible: bar.shoulders
            anchors.left: parent.right
            anchors.leftMargin: 16 * bar.factor
            anchors.verticalCenter: parent.verticalCenter
            factor: bar.factor * .94
            foreground: bar.ink
            action: 10
            caption: ""
            actionable: true
            onActivated: bar.cycle(true)
        }
        Flickable {
            id: nav
            anchors.fill: parent
            anchors.margins: 5
            contentWidth: choices.implicitWidth
            contentHeight: height
            clip: true
            interactive: contentWidth > width
            boundsBehavior: Flickable.StopAtBounds
            readonly property var selected: items.count > bar.current ? items.itemAt(bar.current) : null
            function center() {
                if (selected) contentX = Math.max(0, Math.min(contentWidth - width, selected.x + (selected.width - width) / 2))
            }
            onSelectedChanged: Qt.callLater(center)
            onWidthChanged: Qt.callLater(center)
            onContentWidthChanged: Qt.callLater(center)
            GameGlass {
                x: nav.selected?.x ?? 0
                width: nav.selected?.width ?? 0
                height: nav.height
                scene: bar.scene
                light: bar.light
                solid: bar.solid
                Behavior on x {NumberAnimation {duration: GameMotion.duration(220); easing.type: Easing.OutCubic}}
                Behavior on width {NumberAnimation {duration: GameMotion.duration(220); easing.type: Easing.OutCubic}}
            }
            Row {
                id: choices
                spacing: 0
                height: nav.height
                Repeater {
                    id: items
                    model: bar.tabs
                    Button {
                        id: tab
                        required property int index
                        required property string modelData
                        readonly property bool chosen: bar.current === index
                        width: Math.ceil(label.implicitWidth + (bar.compact ? 23 : 38) * bar.factor)
                        height: choices.height
                        text: modelData
                        padding: 0
                        Accessible.name: text
                        Accessible.role: Accessible.PageTab
                        Accessible.selected: chosen
                        onClicked: bar.change(index)
                        contentItem: Text {
                            id: label
                            text: tab.text
                            font.family: "SF Pro Text"
                            font.pixelSize: Math.round((bar.compact ? 15 : 18) * bar.factor)
                            font.weight: tab.chosen ? Font.DemiBold : Font.Medium
                            color: tab.chosen ? (bar.light ? "#171718" : "#ffffff") : Qt.alpha(bar.ink, bar.solid ? 1 : .86)
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            Behavior on color {ColorAnimation {duration: GameMotion.duration(145)}}
                        }
                        background: Rectangle {
                            radius: height / 2
                            color: tab.hovered && !tab.chosen ? Qt.alpha(bar.ink, .1) : "transparent"
                            border.width: tab.visualFocus ? 2 : 0
                            border.color: Theme.accent
                        }
                    }
                }
            }
        }
    }
}
