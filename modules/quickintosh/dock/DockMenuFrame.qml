import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import qs.services

// One continuous outline keeps the translucent fill and the rim seamless
// where the panel narrows into the pointer. The content stays unrotated.
Item {
    id: frame
    required property string side
    required property real anchorOffset
    readonly property bool vertical: side === 'left' || side === 'right'
    readonly property real span: vertical ? height : width
    readonly property real tip: Math.max(22, Math.min(span - 22, anchorOffset))
    readonly property color selectionText: {
        const c = MenuBarMetrics.menuHighlight
        function linear(v) { return v <= .04045 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4) }
        return .2126 * linear(c.r) + .7152 * linear(c.g) + .0722 * linear(c.b) > .179 ? 'black' : 'white'
    }

    RectangularShadow {
        anchors.fill: parent
        visible: !MenuBarMetrics.glassEnabled
        radius: 12; blur: 22; offset.y: 6; color: '#59000000'
    }
    Item {
        id: outline
        anchors.centerIn: parent
        width: frame.span
        height: frame.vertical ? frame.width : frame.height
        rotation: frame.side === 'left' ? 90 : frame.side === 'right' ? -90 : 0
        readonly property real center: frame.side === 'right' ? width - frame.tip : frame.tip
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 1
                strokeColor: MenuBarMetrics.menuBorder
                fillColor: MenuBarMetrics.menuFill
                joinStyle: ShapePath.RoundJoin
                PathSvg {
                    path: {
                        const w = outline.width, h = outline.height, t = outline.center
                        const base = frame.side === '' ? '' :
                            ' H ' + (t+10) + ' q -2 0 -3 1 l -6 6 q -1 1 -2 0 l -6 -6 q -1 -1 -3 -1'
                        return 'M 12 0 H ' + (w-12) + ' q 12 0 12 12 V ' + (h-12)
                            + ' q 0 12 -12 12' + base + ' H 12 q -12 0 -12 -12 V 12 q 0 -12 12 -12 Z'
                    }
                }
            }
        }
    }
    // Approximate the taper for compositors accepting only rectangular blur regions.
    property alias tipBase: baseBlur
    property alias tipEnd: endBlur
    component TipBand: Item {
        required property int depth
        required property int length
        readonly property real along: frame.tip - length/2
        x: !frame.vertical ? along : frame.side === 'left' ? -depth-3 : frame.width+depth
        y: frame.vertical ? along : frame.height+depth
        width: frame.vertical ? 3 : length
        height: frame.vertical ? length : 3
    }
    TipBand { id: baseBlur; depth: 0; length: 12 }
    TipBand { id: endBlur; depth: 3; length: 6 }
}
