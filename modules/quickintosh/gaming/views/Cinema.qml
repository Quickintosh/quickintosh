pragma ComponentBehavior: Bound
import QtQuick

Rectangle {
    id: surface
    property url picture
    property bool motion: false
    property real end: .79
    property real mass: .74
    property real leftEdge: .79
    property bool rightEdge: false
    property bool sideways: false
    property real alignment: Image.AlignVCenter
    anchors.fill:parent
    color:"#0b0d15"
    Image {
        width:parent.width
        height:parent.height
        source: surface.picture
        fillMode:Image.Stretch
        sourceSize:Qt.size(8,6)
        opacity:.35
        smooth:true
    }
    // Keep only the previous picture while the next artwork fades in.
    component Frame: Image {
        width:surface.width
        height:surface.height*surface.end
        sourceSize.width:Math.min(2048,width*1.1)
        fillMode:Image.PreserveAspectCrop
        verticalAlignment:surface.alignment
        clip:true
    }
    Frame {id:previous}
    Frame {id:current}
    function switchArt() {
        blend.stop()
        if(motion && current.status===Image.Ready && current.source!==picture)
            previous.source=current.source
        else previous.source=""
        current.source=picture
        current.opacity=1
        if(previous.source.toString()!=="")blend.restart()
    }
    onPictureChanged:if(ready)switchArt()
    property bool ready:false
    Component.onCompleted: {ready=true;switchArt()}
    NumberAnimation {
        id:blend
        target:current;property:"opacity";from:0;to:1
        duration:820;easing.type:Easing.BezierSpline;easing.bezierCurve:[.22,.66,.26,1,1,1]
        onFinished:previous.source=""
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:Qt.rgba(.027,.04,.075,surface.leftEdge)}
            GradientStop {position:.31;color:Qt.rgba(.03,.04,.07,surface.leftEdge*.68)}
            GradientStop {position:.65;color:surface.rightEdge?"#7d080a10":"#03080a10"}
            GradientStop {position:1;color:surface.rightEdge?"#ed080a10":"#22080a10"}
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#c8060b16"}
            GradientStop {position:.09;color:"#83060b16"}
            GradientStop {position:.23;color:"#08080e1a"}
            GradientStop {position:surface.end*.49;color:Qt.rgba(.03,.04,.08,surface.mass*.1)}
            GradientStop {position:surface.end*.74;color:Qt.rgba(.03,.04,.075,surface.mass*.77)}
            GradientStop {position:surface.end*.94;color:"#f1090d15"}
            GradientStop {position:surface.end;color:"#ff090d15"}
            GradientStop {position:1;color:"#ff080b12"}
        }
    }
}
