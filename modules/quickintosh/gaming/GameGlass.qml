pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import qs.components.glass
import qs.services

// The menu shader samples only this control's region in the game's scene.
// Never capture desktop windows or feed a label back through its own lens.
Item {
    id: lens
    required property Item scene
    required property bool light
    required property bool solid
    property bool primary: false
    property bool focused: false
    property bool hovered: false
    property bool down: false
    property bool action: false
    readonly property color foreground: light ? "#19191c" : "#ffffff"
    property real corner: height / 2
    readonly property bool useGlass: !solid && !Theme.plainSurfaces && !Theme.gameMode && !!scene && scene.visible
    Rectangle {
        anchors.fill: parent
        radius: lens.corner
        visible: lens.action && !lens.solid
        color: lens.light ? "#57ffffff" : lens.primary ? "#3a080808" : "#6708090e"
    }
    Loader {
        anchors.fill: parent
        id:glassLayer
        active: lens.useGlass && lens.visible && lens.width > 0 && lens.height > 0
        Connections {
            target:lens
            function onXChanged(){glassLayer.item?.invalidateRegion()}
            function onYChanged(){glassLayer.item?.invalidateRegion()}
        }
        sourceComponent: Item {
            id: sample
            property Item quad: null
            readonly property bool ready: !!quad && !!lens.scene && lens.scene.visible
            readonly property bool captureSettled: ready && strip.width > 0
            readonly property var blurSource: strip
            readonly property size screenSize: Qt.size(strip.width, strip.height)
            readonly property point windowPosition: Qt.point(-strip.sourceRect.x, -strip.sourceRect.y)
            function registerQuad(item) {quad = item; invalidateRegion()}
            function unregisterQuad(item) {if (item === quad) quad = null}
            function invalidateRegion() {
                if (!ready || !quad) return
                const position = sample.mapToItem(lens.scene, 0, 0)
                strip.sourceRect = Qt.rect(position.x - height * .4, position.y - height * .48, strip.width, strip.height)
            }
            onWidthChanged: invalidateRegion()
            onHeightChanged: invalidateRegion()
            ShaderEffectSource {
                id: strip
                visible: false
                width: Math.max(1, sample.width + sample.height * .8)
                height: Math.max(1, sample.height * 1.96)
                sourceItem: lens.scene
                live: sample.ready
                smooth: true
                textureSize: Qt.size(Math.max(2, Math.ceil(width / 5)), Math.max(2, Math.ceil(height / 5)))
            }
            LiquidGlass {
                anchors.fill: parent
                backdrop: sample
                cornerRadius: lens.corner
                noise: .005
                glowWeight: .12
                powerFactor: 3.15
                opacity: lens.light ? .17 : .34
            }
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: lens.corner
        visible: lens.solid
        color: lens.light ? "#ffffff" : lens.primary || !lens.action ? "#48484b" : "#28282a"
        border.color: lens.light ? "#49494b" : "#ffffff"
        border.width: lens.focused || !lens.action || SettingsPreferences.accessibility.increaseContrast ? 2 : 1
    }
    Rectangle {
        anchors.fill: parent
        visible: !lens.solid
        radius: lens.corner
        gradient: Gradient {
            GradientStop {position: 0; color: lens.primary ? "#ffffffff" : lens.light ? "#9bffffff" : lens.action ? "#37ffffff" : "#24ffffff"}
            GradientStop {position: .46; color: lens.primary ? "#dfffffff" : lens.light ? "#67ffffff" : "#0dffffff"}
            GradientStop {position: 1; color: lens.primary ? "#efffffff" : lens.light ? "#86ffffff" : "#1cffffff"}
        }
        border.color: lens.action ? "#42ffffff" : "#31ffffff"
    }
    GlassRim {
        anchors.fill: parent
        visible: lens.useGlass
        opacity: lens.primary ? .6 : .48
        radius: lens.corner
        glowColor: "#47ffffff"
        glowEdgeBand: .035
        baseColor: "transparent"
        lightDir: Qt.vector2d(.58, 1.0)
    }
    Rectangle {
        anchors.fill: parent
        radius: lens.corner
        color: Qt.alpha(lens.foreground, lens.down ? .23 : lens.hovered ? .14 : 0)
        border.width: lens.focused ? 2 : 1
        border.color: lens.focused ? lens.foreground : lens.primary && !lens.solid ?
            "#bdffffff" : "transparent"
        Behavior on color { ColorAnimation {duration: GameMotion.duration(150)} }
    }
}
