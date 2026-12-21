pragma ComponentBehavior: Bound
import QtQuick

// One clock per pair of scenes. A shared title or card is drawn only by
// the receiving view. Work on transforms so navigation and layout stay live.
Matrix4x4 {
    id: cue
    required property var ui
    required property Item subject
    property string match:""
    property string part:"lead"
    property int offset:0
    property real distance:0
    property bool morph:false
    property var origin:null
    property bool handedOff:false
    property real exitLevel:1
    property real exitX:0
    property real exitY:0
    property real exitScale:1
    readonly property bool leaving:ui.departing
    readonly property bool linked:!!origin && !leaving
    readonly property bool sending:handedOff && leaving
    readonly property bool backdrop:part==="art"||part==="launchArt"||part==="shade"
    readonly property bool lateral:part==="panel"||part==="cover"||part==="lead"||part==="heading"
    readonly property real amount:distance || ({panel:143,cover:97,lead:52,heading:33,strip:96,footer:18,
        buttons:34,rail:74,headingLogo:25,bar:12,notice:36,loading:27,detail:30})[part] || 0
    readonly property real delay:linked||leaving?0:offset+({lead:100,heading:115,buttons:170,rail:125,cover:89,headingLogo:87,
        footer:112,detail:115,loading:300,bar:45,strip:26,notice:54})[part] || 0
    readonly property real duration:linked?(part==="cover"?420:680):leaving?(part==="panel"?355:280):
        ({art:820,launchArt:1100,shade:490,panel:500,strip:500,cover:420,lead:480,heading:480,
            headingLogo:560,buttons:420,footer:325,rail:520,loading:570,notice:440,bar:370,detail:470})[part] || 420
    readonly property real progress:Math.min(1,Math.max(0,(ui.clockMs-delay)/duration))
    readonly property real eased:progress===1?1:linked?
        progress*progress*(3-2*progress):
        1-Math.pow(1-progress,part==="panel"||part==="strip"?3.65:2.7)
    readonly property real alpha:part==="idle"?1:sending?0:linked?1:
        leaving?(backdrop?exitLevel:exitLevel*(1-progress)*(1-progress)):
        backdrop?progress*progress*(3-2*progress):Math.min(1,eased*1.15)
    readonly property real sign:ui.backwards?-1:1
    readonly property real dx:linked?(1-eased)*origin.x:leaving?
        exitX+(part==="panel"?91:part==="cover"?-56*sign:lateral?-34*sign:0)*eased:
        (1-eased)*(part==="lead"||part==="heading"?-amount*sign:lateral?amount:0)
    readonly property real dy:linked?(1-eased)*origin.y-(part==="cover"?Math.sin(eased*Math.PI)*54:0):
        leaving?exitY+eased*(part==="rail"||part==="strip"?69:part==="footer"?12:part==="buttons"?17:0):
        (1-eased)*(lateral||backdrop?0:part==="bar"?-amount:amount)
    readonly property real zoom:linked?1+(origin.scale-1)*(1-eased)-(part==="cover"?.042*Math.sin(eased*Math.PI):0):
        leaving?exitScale-(part==="rail"?.044:part==="cover"?.058:part==="headingLogo"?.028:0)*eased:
        1+(1-eased)*(part==="launchArt"?.073:part==="art"?(ui.zoomArt?.039:0):
            part==="cover"?-.054:part==="rail"?-.023:part==="headingLogo"?-.041:0)
    readonly property real tx:dx+(1-zoom)*subject.width*.5
    readonly property real ty:dy+(1-zoom)*subject.height*.5
    matrix:Qt.matrix4x4(zoom,0,0,tx, 0,zoom,0,ty, 0,0,1,0, 0,0,0,1)
    property Binding blend: Binding {target:cue.subject;property:"opacity";value:cue.alpha}
    function freeze() {
        exitLevel=alpha
        exitX=dx
        exitY=dy
        exitScale=zoom
    }
    function mapFrom(other) {
        const here=subject.mapToItem(null,subject.width/2,subject.height/2)
        const there=other.subject.mapToItem(null,other.subject.width/2,other.subject.height/2)
        const unit=ui.compactScale
        origin={x:(there.x-here.x)/unit+dx,y:(there.y-here.y)/unit+dy,
            scale:other.zoom*other.subject.width/Math.max(1,subject.width)}
        other.handedOff=true
    }
    Component.onCompleted:ui.addCue(cue)
    Component.onDestruction:if(ui)ui.removeCue(cue)
}
