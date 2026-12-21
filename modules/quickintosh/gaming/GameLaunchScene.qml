pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// Shared by the local handoff and the dedicated GeForce NOW window. Keep
// this component free of shell services so either process can render it.
Rectangle {
    id: scene
    property string name
    property string caption
    property url backdrop
    property url wordmark
    property url leaf
    property bool failed:false
    property bool simple:false
    property real safe:1
    property real textScale:1
    property real motion:1
    property real age:0
    property bool continuation:false
    readonly property bool still:motion<=0
    readonly property bool settled:still || continuation || age>=1100
    readonly property real scaleFactor: Math.min(2.75, Math.max(.54, Math.min(width / 1600, height / 900)))
    readonly property real unit: scaleFactor*safe
    readonly property real textUnit: unit*Math.min(1.45,textScale)
    readonly property real labelProgress:enter(87,560)
    readonly property real ringProgress:enter(300,570)
    readonly property real artProgress:smooth(1100)
    function phase(delay,duration) {
        return still || continuation ? 1 : Math.max(0,Math.min(1,(age-delay)/duration))
    }
    function enter(delay,duration) {
        return 1-Math.pow(1-phase(delay,duration),2.7)
    }
    function smooth(duration) {
        const t=phase(0,duration)
        return t*t*(3-2*t)
    }
    NumberAnimation on age {
        from:0;to:1100;duration:Math.round(1100*scene.motion)
        running:scene.visible && !scene.still && !scene.continuation
    }
    color: "#090f19"
    clip: true
    Image {
        id: scenery
        anchors.fill: parent
        source: scene.backdrop
        asynchronous: true
        sourceSize: Qt.size(Math.min(3840, Math.round(width * 1.8)), 0)
        fillMode: Image.PreserveAspectCrop
        visible: status === Image.Ready
        opacity: scene.artProgress
        transform: Scale {
            origin.x:scenery.width/2; origin.y:scenery.height/2
            xScale:1+.073*(1-scene.enter(0,1100));yScale:xScale
        }
        NumberAnimation on scale {
            from: scene.continuation ? 1.01 : 1.0
            to: 1.06
            duration: Math.round(14000*scene.motion)
            running: scene.visible && !scene.failed && !scene.still && scenery.visible
            easing.type: Easing.OutCubic
        }
    }
    Rectangle {
        anchors.fill: parent
        opacity:scene.smooth(490)
        gradient: Gradient {
            GradientStop {position: 0; color: "#9d080d1a"}
            GradientStop {position: .22; color: "#50060c19"}
            GradientStop {position: .5; color: "#82070e1b"}
            GradientStop {position: .78; color: "#be080d17"}
            GradientStop {position: 1; color: "#f9050913"}
        }
    }
    Item {
        id: lockup
        width: (scene.failed?530:687)*scene.unit
        height: 278*scene.unit
        anchors.centerIn: parent
        anchors.verticalCenterOffset: ((scene.failed?-144:-65)+25*(1-scene.labelProgress))*scene.unit
        opacity:Math.min(1,scene.labelProgress*1.15)
        scale:1-.041*(1-scene.labelProgress)
        Image {
            id: logo
            anchors.fill: parent
            source: scene.wordmark
            sourceSize: Qt.size(1520, 830)
            asynchronous: true
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
            visible: status === Image.Ready
        }
        Text {
            visible: !logo.visible && logo.status!==Image.Loading
            anchors.centerIn: parent
            width: scene.width * .81
            horizontalAlignment: Text.AlignHCenter
            color: "white"
            text: scene.name
            textFormat: Text.PlainText
            font.family: "SF Pro Display"
            font.pixelSize: Math.round(84 * scene.textUnit)
            font.weight: Font.Bold
            font.letterSpacing: -1.4 * scene.scaleFactor
            minimumPixelSize: 23
            fontSizeMode: Text.HorizontalFit
            elide: Text.ElideRight
        }
    }
    ColumnLayout {
        anchors.horizontalCenter: parent.horizontalCenter
        visible:!scene.failed
        y:scene.height*(.5+.5*scene.safe)-(199-27*(1-scene.ringProgress))*scene.unit
        opacity:Math.min(1,scene.ringProgress*1.15)
        spacing: 23 * scene.unit
        Item {
            id: progress
            readonly property real ringWidth: Math.max(2, 3 * scene.unit)
            Layout.preferredWidth: Math.round(82 * scene.unit)
            Layout.preferredHeight: Layout.preferredWidth
            Layout.alignment: Qt.AlignHCenter
            Rectangle {
                anchors.fill: parent
                color: scene.simple ? "#16243e" : "#18061121"
                radius: width / 2
                border.width: progress.ringWidth
                border.color: "#50ffffff"
            }
            Image {
                anchors.centerIn: parent
                source: scene.leaf
                width: Math.round(progress.width*.46*512/308)
                height: width
                mipmap: true
                fillMode: Image.PreserveAspectFit
                SequentialAnimation on opacity {
                    running: scene.visible && !scene.failed && !scene.still
                    loops: Animation.Infinite
                    NumberAnimation {from: 1; to: .69; duration: Math.round(960*scene.motion); easing.type: Easing.InOutSine}
                    NumberAnimation {from: .69; to: 1; duration: Math.round(960*scene.motion); easing.type: Easing.InOutSine}
                }
            }
            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    fillColor: "transparent"
                    strokeWidth: progress.ringWidth
                    strokeColor: "#f0faff"
                    capStyle: ShapePath.RoundCap
                    PathAngleArc {
                        centerX: progress.width / 2
                        centerY: centerX
                        radiusX: (progress.width-progress.ringWidth) / 2
                        radiusY: radiusX
                        startAngle: -85
                        sweepAngle: 105
                    }
                }
                RotationAnimation on rotation {
                    running: scene.visible && !scene.failed && !scene.still
                    loops: Animation.Infinite
                    from: 0; to: 360; duration: Math.round(1160*scene.motion)
                }
            }
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: scene.width*.73*scene.safe
            visible: scene.caption.length>0
            text: scene.caption
            textFormat:Text.PlainText
            elide:Text.ElideRight
            fontSizeMode:Text.HorizontalFit
            minimumPixelSize:12
            color: "#f2ffffff"
            font.family: "SF Pro Text"
            font.pixelSize: Math.max(13,Math.round(18 * scene.textUnit))
            font.weight: Font.Medium
        }
    }
}
