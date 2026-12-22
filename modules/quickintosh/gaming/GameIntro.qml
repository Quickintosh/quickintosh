pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import Quickshell
import qs.services

// The desktop and the library are behind this surface from its first frame.
// Do not expose a "loaded" percentage. The lease and catalogue are independent.
FocusScope {
    id: intro
    required property bool prepared
    required property bool settled
    required property bool failed
    signal finished()
    signal cancel()
    property real arrival: 0
    property real departure: 0
    property real pulse: 0
    property bool releasing: false
    property bool timedOut: false
    readonly property bool still: GameMotion.scale===0
    readonly property bool simple: SettingsPreferences.accessibility.increaseContrast ||
        SettingsPreferences.accessibility.reduceTransparency
    readonly property real diameter: Math.max(72,Math.min(width*.178,height*.234))
    readonly property real advance: departure*departure*departure
    readonly property bool usable: failed || (prepared && (settled || timedOut))
    focus:true
    clip:true
    Accessible.role: Accessible.ProgressBar
    Accessible.name: I18n.tr("Opening QuickGaming…")
    MouseArea { anchors.fill:parent }
    Keys.onPressed: event=>{
        if (!event.isAutoRepeat && event.key===Qt.Key_Escape) cancel()
        event.accepted=true
    }
    function tryRelease() {
        if(releasing || !usable || arrival<1) return
        releasing=true
        if(still) Qt.callLater(finished)
        else fly.start()
    }
    onUsableChanged: Qt.callLater(tryRelease)
    onStillChanged: if(still) {
        expand.stop()
        fly.stop()
        arrival=1
        if(releasing) Qt.callLater(finished)
        else tryRelease()
    }
    Component.onCompleted: {
        forceActiveFocus()
        if(still){arrival=1;tryRelease()}
        else expand.start()
    }
    Timer {
        interval:3400;running:true
        onTriggered:intro.timedOut=true
    }
    NumberAnimation {
        id:expand
        target:intro;property:"arrival"
        from:0;to:1
        duration:GameMotion.duration(835)
        easing.type:Easing.BezierSpline
        easing.bezierCurve:[.18,.61,.23,1,1,1]
        onFinished: intro.tryRelease()
    }
    SequentialAnimation {
        running: !intro.still && intro.arrival>=1 && !intro.releasing
        loops:Animation.Infinite
        NumberAnimation {target:intro;property:"pulse";to:1;duration:Math.max(1,GameMotion.duration(880));easing.type:Easing.InOutSine}
        NumberAnimation {target:intro;property:"pulse";to:0;duration:Math.max(1,GameMotion.duration(880));easing.type:Easing.InOutSine}
    }
    NumberAnimation {
        id:fly
        target:intro;property:"departure"
        from:0;to:1;duration:GameMotion.duration(755)
        easing.type:Easing.BezierSpline
        easing.bezierCurve:[.45,.01,.32,1,1,1]
        onFinished:intro.finished()
    }
    Rectangle {
        anchors.fill:parent
        opacity:1-Math.min(1,Math.max(0,(intro.departure-.38)/.60))
        color:"#090c13"
        Shape {
            visible:!intro.simple
            anchors.fill:parent
            ShapePath {
                strokeWidth:-1
                fillGradient: RadialGradient {
                    centerX:intro.width/2; centerY:intro.height*.495
                    focalX:centerX; focalY:centerY
                    centerRadius:Math.max(intro.width*.54,intro.height*.72)
                    GradientStop {position:0;color:"#223048"}
                    GradientStop {position:.43;color:"#111a29"}
                    GradientStop {position:1;color:"#080a11"}
                }
                startX:0;startY:0
                PathLine {x:intro.width;y:0}
                PathLine {x:intro.width;y:intro.height}
                PathLine {x:0;y:intro.height}
                PathLine {x:0;y:0}
            }
        }
        Rectangle {
            anchors.fill:parent
            color:"#060810"
            opacity:(1-intro.arrival)*.92 + intro.pulse*.21
        }
    }
    Image {
        id:mark
        anchors.centerIn:parent
        width:intro.diameter*512/308
        height:width
        source:Quickshell.shellDir+"/components/logo/quickintosh.png"
        fillMode:Image.PreserveAspectFit
        mipmap:true
        smooth:true
        rotation:intro.still ? 0 : -8*(1-intro.arrival)+2*intro.advance
        scale:.34+.66*intro.arrival+.035*intro.pulse + .30*intro.departure +
            Math.max(intro.width,intro.height)/intro.diameter * 1.18*intro.advance
        opacity:(.06+.94*intro.arrival-.12*intro.pulse) *
            (1-Math.min(1,Math.max(0,(intro.departure-.26)/.63)))
    }
    Text {
        visible: delay.finishedWaiting && !intro.releasing
        anchors.horizontalCenter:parent.horizontalCenter
        y:intro.height*.5+intro.diameter*.76
        color:"#dae4f3"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(16*SettingsPreferences.accessibility.textScale)
        text:I18n.tr("Opening QuickGaming…")
        Timer { id:delay; property bool finishedWaiting:false; interval:2200; running:true; onTriggered:finishedWaiting=true }
    }
}
