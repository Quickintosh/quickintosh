import QtQuick
import Quickshell
import QtQuick.Controls
import QtQuick.Effects
import qs.services

Item {
    id: box
    property bool trackingPaused:false

    property color color: "#10000000"
    property bool highlightEnabled: true
    property bool transparent: false
    
    property color light: '#40ffffff'
    property vector2d   lightDir: Qt.vector2d(1, 1)
    property real  rimSize: 0.01
    property real  rimStrength: 1.0

    property var negLight: ""
    property var highlight: ""
    property var shadowOpacity: ""

    
    property real rasterScale: 1
    property real radius: 50

    property int animationSpeed: 16
    property int animationSpeed2: 16

    readonly property Item registered: GlassRegistry.lookup(QsWindow.window)
    readonly property string element: registered ? registered.element : ""
    property Item backdrop: Theme.useGlass(box) && !registered?.nativeOverride ? registered : null
    readonly property bool nativePlate: !!(backdrop || registered)?.nativeOverride
    readonly property bool glassed: !nativePlate && backdrop !== null
    readonly property bool plainBackground: box.color.a >= 0.45
        && Math.max(box.color.r, box.color.g, box.color.b) - Math.min(box.color.r, box.color.g, box.color.b) < 0.12
        && Theme.luma(box.color) < 0.4

    Behavior on color { PropertyAnimation { duration: animationSpeed; easing.type: Easing.InSine } }
    
    Rectangle {
        anchors.fill: parent
        radius: Math.min(box.radius, Math.min(width, height) / 2)
        color: Theme.surfaceFor(box.element)
        visible: Theme.plainSurfaces && Theme.themed(box)
    }

    Rectangle {
        anchors.fill: parent
        radius: Math.min(box.radius, Math.min(width, height) / 2)
        color: box.transparent || box.plainBackground ? "transparent" : Theme.boxColor(box, box.color)
        visible: Theme.plainSurfaces && Theme.themed(box)
    }

    Rectangle {
        anchors.fill: parent
        radius: Math.min(box.radius, Math.min(width,height)/2)
        visible: box.nativePlate && !Theme.plainSurfaces
        readonly property color tint: Theme.glassTintFor(box.element)
        // Just above the alpha ramp even at zero tint. No fixed dark scrim.
        color: Qt.rgba(tint.r,tint.g,tint.b,Math.max(.012,tint.a))
    }
    Loader {
        anchors.fill: parent
        active: !box.nativePlate && !box.glassed && !(Theme.plainSurfaces && Theme.themed(box))

        sourceComponent: GlassRim {
            rasterScale:box.rasterScale
            baseColor: box.transparent ? "transparent" : Theme.boxColor(box, box.color)
            radius: box.radius
            glowColor: box.highlightEnabled ? Theme.boxRim(box, box.light) : "#00000000"
            lightDir: box.lightDir
            glowEdgeBand: box.rimSize
        }
    }

    Loader {
        anchors.fill: parent
        active: box.glassed

        sourceComponent: PrismSurface {
            trackingPaused:box.trackingPaused
            backdrop: box.backdrop
            cornerRadius: box.radius
            autoDarken: !(box.backdrop && box.backdrop.flat === true)
        }
    }
}
