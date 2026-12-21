pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import Quickshell
import qs.services
import qs.components

Item {
    id: ring
    required property var accessory
    property bool empty: false
    property color ink: Theme.textPrimary
    property color track: Qt.alpha(ink,0.15)
    property bool light: false
    readonly property int level: accessory?.battery ?? -1
    readonly property real diameter: Math.min(width,height)
    readonly property real stroke: Math.max(2.5,diameter*.083)
    readonly property real radius: (diameter-stroke)/2
    readonly property color charge: level<=15 && !accessory?.charging ? (light?"#dc2627":"#ff6159")
        : (light?"#24ae4a":"#3ce970")
    readonly property string label: level<0 ? I18n.tr("Unavailable") :
        level+"%"+(accessory?.charging ? " · "+I18n.tr("Charging") : accessory?.full ? " · "+I18n.tr("Fully charged") : "")
    implicitHeight: 44
    implicitWidth: 44
    Accessible.role: Accessible.Indicator
    Accessible.name: (accessory?.name || "")+" "+label
    Rectangle {
        anchors.centerIn: parent
        width: ring.diameter
        height: width
        radius: width/2
        color: "transparent"
        border.color: ring.track
        border.width: ring.stroke
    }
    Shape {
        anchors.fill: parent
        visible: ring.level>=0
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            strokeColor: ring.charge
            strokeWidth: ring.stroke
            PathAngleArc {
                centerX: ring.width/2
                centerY: ring.height/2
                radiusX: ring.radius
                radiusY: radiusX
                startAngle: -90
                sweepAngle: Math.max(0.1,ring.level*3.6)
            }
        }
    }
    GalleryPngIcon {
        anchors.centerIn: parent
        size: Math.round(ring.diameter*.55)
        iconName: "game"
        visible: !!ring.accessory?.gamepad
        foreground: ring.ink
    }
    Image {
        visible: !ring.empty && !ring.accessory?.gamepad
        anchors.centerIn: parent
        readonly property string fileName: ring.accessory?.icon==="devices/airpods-pro.svg"
            ? "notch/headphones.svg" : ring.accessory?.icon || "notch/battery.svg"
        source: visible ? Quickshell.shellDir+"/assets/icons/"+fileName : ""
        width: Math.max(12,Math.round(ring.diameter*.49))
        height: width
        sourceSize: Qt.size(width*2,height*2)
        layer.enabled: visible
        layer.effect: MultiEffect {
            brightness: ring.light ? -1 : 1
            colorization: 1
            colorizationColor: ring.ink
        }
    }
    Rectangle {
        visible: !!ring.accessory && (ring.level<0 || !!ring.accessory.charging)
        width: Math.round(ring.diameter*.36)
        height: width
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        radius: width/2
        color: ring.level<0 ? (ring.light ? "#73747c" : "#55565c") : "#108d3d"
        Text {
            anchors.centerIn: parent
            text: ring.level<0 ? "?" : "ϟ"
            font.pixelSize: Math.max(10,parent.height*.81)
            font.weight: Font.DemiBold
            color: "#fff"
        }
    }
}
