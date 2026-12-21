pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import Quickshell
import qs.components
import qs.services

Rectangle {
    id: root
    required property var game
    property bool feature: false
    property string fallback:game?.media ? "play" : "game"
    property bool selected: false
    property bool portrait: false
    readonly property bool labeled: (portrait ? !!game?.cover : !!game?.capsule) && image.status===Image.Ready
    readonly property int tone: {
        const name = game?.uid || ""
        let seed = 0
        for(let i=0;i<name.length;i++) seed=(seed*31+name.charCodeAt(i))%997
        return seed%6
    }
    readonly property color tint: ["#366bd5","#9a4788","#187f7e","#984d3e","#4e4aa8","#236089"][tone]
    readonly property var entry: game?.uid?.startsWith("desktop:") ? DesktopEntries.byId(game.uid.slice(8)) : null
    readonly property string artwork: (feature && game?.banner) || (portrait && game?.cover && game?.image) || game?.capsule || game?.image || ""
    // Change focus and labels immediately. Avoid decoding large banners
    // for each transient selection while the user is holding a direction.
    property string displayed:""
    property bool initial:true
    function requestArt() {
        if(!feature || initial || !artwork) {
            delayed.stop()
            displayed=artwork
        } else delayed.restart()
        initial=false
    }
    onArtworkChanged: requestArt()
    Timer {id:delayed;interval:85;onTriggered:root.displayed=root.artwork}
    readonly property bool full: (!!game?.capsule || !!game?.cover || !!(feature && game?.banner))
    color: tint
    radius: Math.min(17, height * .105)
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position:0; color:Qt.darker(root.tint,2.65) }
        GradientStop { position:1; color:Qt.lighter(root.tint,1.25) }
    }
    layer.enabled: visible
    layer.smooth: true
    layer.effect: MultiEffect {
        maskEnabled: true
        maskSource: corners
        maskThresholdMin: .5
        maskSpreadAtMin: 1
    }
    Rectangle {
        id: corners
        anchors.fill: parent
        radius: root.radius
        visible: false
        layer.enabled: true
    }
    Item {
        anchors.fill: parent
        visible: !root.full
        clip: true
        Repeater {
            model: 4
            Rectangle {
                required property int index
                width: root.width*(root.feature ? 0.78:1.45)
                height: width
                radius: width/2
                x: root.width*(root.feature ? 0.39:.05)+index*width*.035
                y: root.height*.48-width*.5+index*width*.045
                border.width: 1
                border.color: "#24ffffff"
                color: Qt.rgba(1,1,1,.055)
            }
        }
    }
    Image {
        id: image
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: root.full ? parent.width : root.feature ? parent.width*.44 : parent.width
        height: root.full ? parent.height : parent.height*.65
        anchors.verticalCenterOffset: root.full || root.feature ? 0 : -parent.height*.09
        source: root.displayed || (root.entry?.icon ? Quickshell.iconPath(root.entry.icon) : "")
        sourceSize:root.feature ? Qt.size(1440,780) : root.portrait ? Qt.size(480,720) : Qt.size(600,360)
        retainWhileLoading:root.feature
        asynchronous: true
        fillMode: root.full ? Image.PreserveAspectCrop : Image.PreserveAspectFit
        visible: status!==Image.Error
    }
    Loader {
        active: root.visible && (image.status===Image.Null || image.status===Image.Error)
        sourceComponent: GameSymbol {
            iconName:root.fallback
            size:Math.max(24,Math.min(parent?.width || 0,parent?.height || 0))
            anchors.centerIn:parent
            foreground: "#bfffffff"
        }
        width: root.feature ? Math.min(root.width*.39,root.height*1.6) : root.width*.62
        height: width*.53
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: root.feature ? root.width*.26 : 0
        anchors.verticalCenterOffset: root.feature ? 0 : -root.height*.09
        rotation: root.feature ? -9 : 0
    }
    Rectangle {
        anchors.fill: parent
        radius: root.radius
        visible: !root.labeled
        gradient: Gradient {
            orientation: root.feature ? Gradient.Horizontal : Gradient.Vertical
            GradientStop { position:0; color:root.feature?"#ed080c1a":"transparent" }
            GradientStop { position:.52; color:root.feature?"#9a0a1022":"#07061120" }
            GradientStop { position:1; color:root.feature?"transparent":"#ea070b18" }
        }
        border.width: root.selected ? 3 : 1
        border.color: root.selected ? "#ffffff" : "#33ffffff"
    }
}
