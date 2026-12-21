pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes

Item {
    id: trace
    required property var samples
    property real maxValue: 40
    property color ink: "#b9eafb"
    property int graphHeight: height-39
    function path() {
        return samples.map((v,i)=>Qt.point(i*(width-3)/Math.max(1,samples.length-1),graphHeight*(1-Math.max(0,Math.min(v,maxValue))/maxValue)))
    }
    Repeater {
        model:4
        Rectangle {
            required property int index
            width:trace.width;height:1;y:trace.graphHeight*index/3
            color:"#23ffffff"
        }
    }
    Shape {
        anchors.fill:parent
        preferredRendererType:Shape.CurveRenderer
        ShapePath {
            strokeWidth:0
            strokeColor:"transparent"
            fillGradient:LinearGradient {
                y1:0;y2:trace.graphHeight
                GradientStop {position:0;color:Qt.alpha(trace.ink,.41)}
                GradientStop {position:1;color:Qt.alpha(trace.ink,.01)}
            }
            PathPolyline {path:trace.path().concat([Qt.point(trace.width-3,trace.graphHeight),Qt.point(0,trace.graphHeight)])}
        }
        ShapePath {
            fillColor:"transparent"
            strokeColor:trace.ink
            strokeWidth:3
            joinStyle:ShapePath.RoundJoin
            capStyle:ShapePath.RoundCap
            PathPolyline {path:trace.path()}
        }
    }
    ConsoleText {text:"Há 60 s";px:16;color:"#b6becc";y:trace.graphHeight+14}
    ConsoleText {text:"Agora";px:16;color:"#b6becc";y:trace.graphHeight+14;anchors.right:parent.right}
}
