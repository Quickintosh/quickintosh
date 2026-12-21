pragma ComponentBehavior: Bound
import QtQuick

// Sample a tiny version of the local cover. No blur, readback or live capture.
Rectangle {
    id: scene
    required property url picture
    property color base: "#101524"
    property real amount: .78
    anchors.fill:parent
    color:base
    Image {
        anchors.fill:parent
        fillMode:Image.Stretch
        source:scene.picture
        sourceSize:Qt.size(5,4)
        smooth:true
        opacity:scene.amount
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#1808101e"}
            GradientStop {position:.47;color:"#33060b18"}
            GradientStop {position:1;color:"#a0050a14"}
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#90090b16"}
            GradientStop {position:.4;color:"#18050911"}
            GradientStop {position:.68;color:"#5a080b13"}
            GradientStop {position:1;color:"#e4070a12"}
        }
    }
}
