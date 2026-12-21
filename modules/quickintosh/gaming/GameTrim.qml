pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtMultimedia
import qs.services

FocusScope {
    id:trim
    required property var shelf
    readonly property var service:shelf.service
    readonly property var clip:shelf.target
    readonly property real unit:shelf.unit
    readonly property int length:Math.max(500,Math.round((clip?.seconds || 0)*1000))
    readonly property bool playing:video.playbackState===MediaPlayer.PlayingState
    readonly property string lengthText:stamp(finish-begin)
    readonly property int marker:endHandle?finish:begin
    property int begin:0
    property int finish:length
    property bool endHandle:false
    property bool precise:false
    property int previewAt:0
    property int repeats:0
    property int direction:-1
    function stamp(t) {
        return Math.floor(t/60000)+":"+String(Math.floor(t/1000)%60).padStart(2,"0")+"."+Math.floor(t/100)%10
    }
    function seek(at) {
        if(playing)video.pause()
        previewAt=Math.max(0,Math.min(length-40,at))
        scrub.restart()
    }
    function handle(end) {
        endHandle=end
        seek(marker)
    }
    function position(t) {
        if(endHandle)finish=Math.max(begin+500,Math.min(length,Math.round(t)))
        else begin=Math.max(0,Math.min(finish-500,Math.round(t)))
        seek(marker)
    }
    function play() {
        if(playing){video.pause();return}
        scrub.stop()
        video.position=begin
        video.play()
    }
    function navigate(code) {
        if(code===1){shelf.flow.back();return}
        if(code===9 || code===10 || code===11 || code===12)handle(code===10 || code===12)
        if(code===13 || code===14){
            repeats=direction===code && repeatReset.running?repeats+1:0
            direction=code
            repeatReset.restart()
            const jump=repeats<6 ? 1 : repeats<14 ? 3 : Math.min(60,Math.max(4,Math.floor(length/120000)))
            const step=precise?100:Math.min(1000,Math.ceil(length/3000)*100)*jump
            position(marker+(code===13?-step:step))
        }
        if(code===2)play()
        if(code===3)precise=!precise
        if(code===0 && video.error===MediaPlayer.NoError){
            video.pause()
            shelf.operate("review")
        }
    }
    Keys.onPressed:e=>{
        Controllers.method="keyboard"
        let key=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(e.key)
        if(e.key===Qt.Key_X || e.key===Qt.Key_Space)key=2
        if(e.key===Qt.Key_Y)key=3
        if(e.key===Qt.Key_Enter)key=0
        if(key!==-1 && (key>=11 || !e.isAutoRepeat))navigate(key)
        e.accepted=true
    }
    Component.onCompleted:{
        forceActiveFocus()
        if(clip?.uri?.startsWith("file:///")) {
            service.loadTimeline(clip)
            video.source=clip.uri
            video.play()
            initial.start()
        }
    }
    Component.onDestruction:{video.stop();service?.releaseTimeline(clip?.key || "")}
    Timer {id:repeatReset;interval:260}
    onVisibleChanged:if(!visible)video.pause()
    Timer {id:initial;interval:110;onTriggered:{video.pause();video.position=0;audio.muted=false}}
    Timer {id:scrub;interval:54;onTriggered:if(video.seekable)video.position=trim.previewAt}
    MediaPlayer {
        id:video
        videoOutput:frames
        audioOutput:AudioOutput {id:audio;volume:.74;muted:true}
        onPositionChanged:if(trim.playing && position>=trim.finish && !initial.running)pause()
    }
    Rectangle {anchors.fill:parent;color:"#080b11"}
    VideoOutput {id:frames;anchors.fill:parent;fillMode:VideoOutput.PreserveAspectFit}
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#9002080f"}
            GradientStop {position:.23;color:"#0002080f"}
            GradientStop {position:.37;color:"#0002080f"}
            GradientStop {position:.64;color:"#af030910"}
            GradientStop {position:.98;color:"#fc030910"}
        }
    }
    component Label:Text {
        property real px:20
        textFormat:Text.PlainText
        color:"white";font.family:"SF Pro Text";font.weight:Font.Medium
        font.pixelSize:Math.round(px*trim.unit)
        elide:Text.ElideRight
    }
    component Hint:ControllerPrompt {
        foreground:"white";factor:trim.unit*1.24;actionable:true
        onActivated:trim.navigate(action)
    }
    Row {
        x:trim.shelf.side
        y:parent.height*.072
        spacing:14*trim.unit
        GameSymbol {iconName:"chevron-down";rotation:90;anchors.verticalCenter:parent.verticalCenter;size:23*trim.unit}
        Label {text:I18n.tr("Game clips")}
        TapHandler {onTapped:trim.shelf.flow.back()}
    }
    Label {
        anchors {right:parent.right;rightMargin:trim.shelf.side}
        width:parent.width*.58
        y:parent.height*.072
        horizontalAlignment:Text.AlignRight
        text:trim.clip?.title || ""
    }
    Label {
        x:trim.shelf.side;y:strip.y-height-trim.height*.035
        width:trim.width-2*x
        text:video.error!==MediaPlayer.NoError?I18n.tr("Couldn’t play the clip."):I18n.tr("Trim clip")
        font.family:"SF Pro Display";font.weight:Font.DemiBold
        px:trim.shelf.small?34:45
    }
    Rectangle {
        id:strip
        x:trim.shelf.side
        width:parent.width-2*x
        height:Math.min(trim.height*.14,141*trim.unit)
        y:trim.height*.684
        radius:Math.round(14*trim.unit)
        clip:true
        color:"#262c37"
        readonly property real leftPos:width*trim.begin/trim.length
        readonly property real rightPos:width*trim.finish/trim.length
        Image {
            anchors.fill:parent
            asynchronous:true
            fillMode:Image.Stretch
            visible:status===Image.Ready
            source:trim.service.timeline
            opacity:.86
        }
        Item {
            anchors.fill:parent
            visible:!trim.service.timeline
            Repeater {
                model:41
                Rectangle {
                    required property int index
                    x:index*(strip.width-1)/40
                    height:strip.height*(index%5===0?.45:.18)
                    width:1
                    anchors.verticalCenter:parent.verticalCenter
                    color:"#80dee4ec"
                }
            }
        }
        Rectangle {height:parent.height;width:strip.leftPos;color:"#c7080e16"}
        Rectangle {height:parent.height;x:strip.rightPos;width:parent.width-x;color:"#c7080e16"}
        Rectangle {
            x:strip.leftPos
            width:Math.max(2,strip.rightPos-x)
            height:parent.height
            color:"transparent"
            border.width:Math.max(2,3*trim.unit)
            border.color:"white";radius:8*trim.unit
        }
        Rectangle {x:parent.width*video.position/trim.length;height:parent.height;width:Math.max(2,3*trim.unit);color:"#ff7775"}
        Repeater {
            model:2
            Rectangle {
                required property int index
                readonly property bool chosen:index===Number(trim.endHandle)
                width:Math.min(26*trim.unit,Math.max(6,(strip.rightPos-strip.leftPos)*.45))
                height:parent.height
                radius:6*trim.unit
                x:index===0?strip.leftPos:strip.rightPos-width
                color:chosen?"white":"#bbc1d4"
                Rectangle {width:2;height:parent.height*.36;color:"#172131";anchors.centerIn:parent}
            }
        }
        MouseArea {
            anchors.fill:parent
            function update(x) {trim.position(x*trim.length/Math.max(1,width))}
            onPressed:m=>{
                trim.endHandle=Math.abs(m.x-strip.rightPos)<Math.abs(m.x-strip.leftPos)
                update(m.x)
            }
            onPositionChanged:m=>{if(pressed)update(m.x)}
        }
    }
    RowLayout {
        anchors {left:strip.left;right:strip.right;top:strip.bottom;topMargin:13*trim.unit}
        Label {
            text:trim.stamp(trim.begin);px:trim.shelf.small?16:19
            color:!trim.endHandle?"white":"#c5cfdf"
            font.weight:!trim.endHandle?Font.Bold:Font.Medium
        }
        Label {
            text:trim.lengthText;px:trim.shelf.small?16:19
            Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter
        }
        Label {
            text:trim.stamp(trim.finish);px:trim.shelf.small?16:19
            color:trim.endHandle?"white":"#c5cfdf"
            font.weight:trim.endHandle?Font.Bold:Font.Medium
        }
    }
    Row {
        id:bottom
        anchors {right:parent.right;rightMargin:trim.shelf.side;bottom:parent.bottom;bottomMargin:trim.height*.055}
        spacing:30*trim.shelf.grid
        Hint {action:1;caption:I18n.tr("Back")}
        Hint {action:0;caption:I18n.tr("Save copy");prominent:true}
    }
    RowLayout {
        x:trim.shelf.side
        width:Math.min(implicitWidth,Math.max(0,bottom.x-x-25))
        anchors.verticalCenter:bottom.verticalCenter
        spacing:30*trim.shelf.grid
        Hint {action:9;caption:I18n.tr("Start time");prominent:!trim.endHandle}
        Hint {action:10;caption:I18n.tr("End time");prominent:trim.endHandle}
        Hint {action:2;caption:I18n.tr(trim.playing?"Pause":"Preview cut")}
        Hint {action:3;caption:I18n.tr(trim.precise?"Fine adjustment":"Quick adjustment");visible:!trim.shelf.narrow}
    }
}
