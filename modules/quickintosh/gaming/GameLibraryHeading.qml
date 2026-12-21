pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import qs.services
import qs.components

Item {
    id: header
    required property var game
    required property color ink
    required property real scaleFactor
    required property bool immersive
    required property string provider
    property int favorites:0
    property string collectionTitle:I18n.tr("Favorites")
    property string collectionIcon:"heart"
    readonly property bool compact: height < 160 * scaleFactor
    readonly property bool showLogo: SettingsPreferences.accessibility.gamingLogo && immersive && !!game?.logo
    signal details()
    Accessible.name: game?.name || ""
    Accessible.role: Accessible.Button
    Accessible.onPressAction: details()
    TapHandler {onTapped: header.details()}
    ColumnLayout {
        anchors.left: parent.left
        anchors.verticalCenter: parent.verticalCenter
        width: header.width * .7
        spacing: Math.max(7, Math.round(header.height * .067))
        RowLayout {
            visible:header.favorites>0
            Layout.fillWidth:true
            spacing:11*header.scaleFactor
            GameSymbol {
                iconName:header.collectionIcon
                size:Math.round((header.compact?16:22)*header.scaleFactor)
                foreground:header.ink
            }
            Text {
                Layout.fillWidth:true
                text:header.collectionTitle+"   ·   "+(header.favorites===1?I18n.tr("1 game"):header.favorites+" "+I18n.tr("games"))
                color:header.ink
                font.family:"SF Pro Text"
                font.pixelSize:Math.round((header.compact?14:19)*header.scaleFactor)
                font.weight:Font.Medium
                elide:Text.ElideRight
            }
        }
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: header.height * (header.favorites?.47:.59)
            Image {
                id: word
                width: Math.min(header.width * .23, 326 * header.scaleFactor)
                height: parent.height
                fillMode: Image.PreserveAspectFit
                horizontalAlignment: Image.AlignLeft
                verticalAlignment: Image.AlignBottom
                source: header.showLogo ? header.game.logo : ""
                retainWhileLoading: true
                sourceSize: Qt.size(920, 490)
                asynchronous: true
                mipmap: true
                visible: status === Image.Ready || (status === Image.Loading && paintedWidth > 0)
                layer.enabled: visible && !Theme.gameMode
                layer.effect: MultiEffect {
                    shadowEnabled: true
                    shadowBlur: .64
                    shadowVerticalOffset: 3
                    shadowColor: "#be030611"
                }
            }
            Text {
                visible: !word.visible && word.status !== Image.Loading
                width: parent.width
                anchors.bottom: parent.bottom
                text: header.game?.name || ""
                textFormat: Text.PlainText
                font.family: "SF Pro Display"
                font.pixelSize: Math.round(Math.min(header.height * .43, 62 * header.scaleFactor))
                font.letterSpacing: -.9 * header.scaleFactor
                font.weight: Font.Bold
                color: header.ink
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: 18
                elide: Text.ElideRight
            }
        }
        RowLayout {
            visible:!header.favorites || header.height>103*header.scaleFactor
            Layout.fillWidth: true
            spacing: 10 * header.scaleFactor
            Text {
                Layout.fillWidth: true
                text: [header.game?.studio,header.provider,header.game?.installed ? I18n.tr("Installed") : ""]
                       .filter(Boolean).join("  ·  ")
                textFormat: Text.PlainText
                color: Qt.alpha(header.ink, .93)
                font.family: "SF Pro Text"
                font.pixelSize: Math.round((header.compact ? 14 : 19) * header.scaleFactor)
                font.weight: Font.Medium
                elide: Text.ElideRight
            }
        }
    }
    NumberAnimation {
        id: appear
        target: header
        property: "opacity"
        from: .85
        to: 1
        duration: GameMotion.duration(220)
        easing.type: Easing.OutCubic
    }
    readonly property string titleId: game?.uid || ""
    onTitleIdChanged: if (visible && GameMotion.duration(200) && !appear.running) appear.start()
}
