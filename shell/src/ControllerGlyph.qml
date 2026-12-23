pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes

// The bounding box of a letter is smaller than the line box. Centring the line
// makes capitals drift with font fallback, font leading and fractional scaling.
Item {
    id: glyph
    required property string text
    required property color color
    required property real pixels
    readonly property bool shape: ["×","○","□","△"].includes(text)
    readonly property bool face: shape || ["A","B","X","Y"].includes(text)
    implicitWidth: shape ? Math.ceil(pixels) : letter.implicitWidth
    implicitHeight: Math.ceil(pixels)
    Accessible.ignored: true
    TextMetrics {
        id: metrics
        font: letter.font
        text: letter.text
        renderType: Text.QtRendering
    }
    Text {
        id: letter
        visible: !glyph.shape
        text: glyph.shape ? "" : glyph.text
        color: glyph.color
        textFormat: Text.PlainText
        renderType: Text.QtRendering
        font.family: "SF Pro Text"
        font.pixelSize: Math.max(1, Math.round(glyph.pixels))
        font.weight: Font.Bold
        x: Math.round((glyph.width - metrics.tightBoundingRect.width)*.5 - metrics.tightBoundingRect.x)
        y: Math.round((glyph.height - metrics.tightBoundingRect.height)*.5 - metrics.tightBoundingRect.y - baselineOffset)
    }
    // Symbols share a single centred square, independent of installed fonts.
    Loader {
        anchors.centerIn: parent
        active: glyph.shape
        width: Math.round(Math.min(glyph.width*.64, glyph.height*.64, glyph.pixels))
        height: width
        sourceComponent: Item {
            id: box
            readonly property real line: Math.max(1.45, width*.14)
            readonly property real inset: line/2
            readonly property real span: width-2*inset
            Rectangle {
                visible: glyph.text==="○" || glyph.text==="□"
                anchors.centerIn:parent
                width: glyph.text==="○" ? box.width : Math.round(box.width*.91)
                height:width
                radius:glyph.text==="○" ? height/2 : width*.09
                color:"transparent"
                border.color:glyph.color
                border.width:box.line
                border.pixelAligned:false
                antialiasing:true
            }
            Repeater {
                model: glyph.text==="×" ? 2 : 0
                Rectangle {
                    required property int index
                    anchors.centerIn:parent
                    width:box.width*1.17
                    height:box.line*1.1
                    radius:height/2
                    color:glyph.color
                    rotation:index===0 ? 45:-45
                    antialiasing:true
                }
            }
            Loader {
                active:glyph.text==="△"
                anchors.fill:parent
                sourceComponent: Shape {
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        fillColor:"transparent"
                        strokeColor:glyph.color
                        strokeWidth:box.line
                        joinStyle:ShapePath.RoundJoin
                        capStyle:ShapePath.RoundCap
                        startX:box.width/2
                        startY:box.inset
                        PathLine { x:box.width-box.inset; y:box.width-box.inset }
                        PathLine { x:box.inset; y:box.width-box.inset }
                        PathLine { x:box.width/2; y:box.inset }
                    }
                }
            }
        }
    }
}
