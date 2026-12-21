pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Effects
import qs.services
import qs.components

Item {
    id: hero
    required property var game
    required property Item scene
    required property bool solid
    required property color ink
    required property bool immersive
    property string playtime:""
    property bool playing: false
    property bool activeGame: false
    readonly property bool detailsOnly: game?.available === false && !activeGame
    property real factor: SettingsPreferences.accessibility.textScale
    readonly property bool small: height < 225 * factor || width < 730 * factor
    readonly property bool light: Theme.luma(ink) < .5
    readonly property real buttonSize: Math.round(Math.min(height * .29, (small ? 44 : 62) * factor))
    property int cursor: -1
    signal launch()
    signal details()
    signal favorite()

    readonly property string titleId: game?.uid || ""
    onTitleIdChanged: if (GameMotion.duration(1) && !enter.running) enter.start()
    NumberAnimation {
        id: enter
        target: heading
        property: "opacity"
        from: .82
        to: 1
        duration: GameMotion.duration(270)
        easing.type: Easing.OutCubic
    }

    ColumnLayout {
        id: group
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: Math.max(0, Math.min((hero.height-implicitHeight)/2, Math.round(hero.height * .10)))
        width: hero.width
        spacing: Math.min(hero.height * .075, 28 * hero.factor)
        Item {
            id: heading
            Layout.preferredWidth: hero.width * (hero.small ? .59 : .44)
            Layout.preferredHeight: hero.height * .44
            Image {
                id: emblem
                width: Math.min(parent.width, hero.width * .33, 490 * hero.factor)
                height: hero.height * .44
                anchors.verticalCenter: parent.verticalCenter
                horizontalAlignment: Image.AlignLeft
                fillMode: Image.PreserveAspectFit
                source: hero.immersive && SettingsPreferences.accessibility.gamingLogo ? hero.game?.logo || "" : ""
                asynchronous: true
                retainWhileLoading: true
                mipmap: true
                sourceSize: Qt.size(1100, 520)
                visible: status === Image.Ready || (status === Image.Loading && paintedWidth > 0)
                Accessible.name: hero.game?.name || ""
                layer.enabled: visible && hero.immersive && !Theme.gameMode
                layer.effect: MultiEffect {
                    shadowEnabled: true
                    shadowColor: "#ad030817"
                    shadowBlur: .64
                    shadowVerticalOffset: 4
                }
            }
            Text {
                id: title
                width: hero.width * .73
                anchors.verticalCenter: parent.verticalCenter
                visible: !emblem.visible && emblem.status !== Image.Loading
                font.family: "SF Pro Display"
                font.weight: Font.Bold
                font.pixelSize: Math.round(Math.min(hero.height * .22, hero.width * .068, 85 * hero.factor))
                font.letterSpacing: -Math.min(hero.height * .22, hero.width * .068, 85 * hero.factor) * .035
                text: hero.game?.name || ""
                textFormat: Text.PlainText
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 20
                elide: Text.ElideRight
                color: hero.ink
            }
        }
        Row {
            visible: hero.height > 205 * hero.factor
            spacing: Math.round(11 * hero.factor)
            Text {
                color: hero.ink
                font.family: "SF Pro Text"
                font.pixelSize: Math.round((hero.small ? 16 : 21) * hero.factor)
                font.weight: Font.DemiBold
                text: I18n.tr(hero.game?.recent ? "Continue Playing" : "Library")
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                visible: detail.visible
                width: 4 * hero.factor
                height: width
                radius: width / 2
                color: Qt.alpha(hero.ink,.7)
            }
            Text {
                id: detail
                visible: text !== ""
                text: [hero.playtime,hero.game?.category || (hero.game?.source==="steam" ? "Steam" : "")].filter(Boolean).join("  ·  ")
                font.family: "SF Pro Text"
                font.pixelSize: Math.round((hero.small ? 16 : 21) * hero.factor)
                color: Qt.alpha(hero.ink,.9)
                width: Math.min(implicitWidth, hero.width*.38)
                elide: Text.ElideRight
                textFormat: Text.PlainText
            }
        }
        Row {
            spacing: Math.round(15 * hero.factor)
            GamePlayButton {
                marked: hero.cursor===0
                scene: hero.scene
                text: I18n.tr(hero.detailsOnly ? "Game details" : hero.activeGame ? "Resume" : "Play game")
                height: hero.buttonSize
                factor: hero.factor
                detailsOnly: hero.detailsOnly
                onClicked: hero.launch()
            }
            Button {
                id: more
                visible: !hero.detailsOnly
                text: I18n.tr("Game details")
                height: hero.buttonSize
                width: height
                padding: 0
                Accessible.name: text
                ToolTip.visible: hovered
                ToolTip.text: text
                onClicked: hero.details()
                background: GameGlass {
                    scene: hero.scene
                    action: true
                    light: hero.light
                    solid: hero.solid
                    focused: more.visualFocus || hero.cursor===1
                    hovered: more.hovered
                    down: more.down
                }
                contentItem: Item {
                    Row {
                        anchors.centerIn: parent
                        spacing: Math.round(3 * hero.factor)
                        Repeater {
                            model: 3
                            Rectangle {
                                width: Math.round(4.5 * hero.factor)
                                height: width
                                radius: width/2
                                color: hero.ink
                            }
                        }
                    }
                }
            }
        }
    }
}
