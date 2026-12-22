pragma ComponentBehavior: Bound
import QtQuick
import QtMultimedia
import qs.services

FocusScope {
    id:viewer
    required property string uri
    required property string title
    signal closed()
    focus:true
    readonly property var player:video
    readonly property bool playing:video.playbackState===MediaPlayer.PlayingState
    readonly property real factor:Math.min(1.8,Math.max(.85,Math.min(width/1280,height/720)))*SettingsPreferences.accessibility.textScale
    function navigate(b) {
        if(b===1){closed();return}
        if(b===0) {if(playing)video.pause();else {
            if(video.mediaStatus===MediaPlayer.EndOfMedia)video.position=0
            video.play()
        }}
        if((b===9 || b===10) && video.seekable)
            video.position=b===9?0:Math.max(0,video.duration-1000)
        if((b===13 || b===14) && video.seekable)
            video.position=Math.max(0,Math.min(video.duration,video.position+(b===14?5000:-5000)))
        fade.restart()
    }
    Keys.onPressed:e=>{
        Controllers.method="keyboard"
        e.accepted=true
        if(e.isAutoRepeat && e.key!==Qt.Key_Left && e.key!==Qt.Key_Right)return
        if(e.key===Qt.Key_Escape || e.key===Qt.Key_Backspace)navigate(1)
        if(e.key===Qt.Key_Space || e.key===Qt.Key_Return || e.key===Qt.Key_Enter)navigate(0)
        if(e.key===Qt.Key_Left || e.key===Qt.Key_Right)navigate(e.key===Qt.Key_Left?13:14)
        if(e.key===Qt.Key_Q || e.key===Qt.Key_E)navigate(e.key===Qt.Key_Q?9:10)
    }
    Component.onCompleted:{
        forceActiveFocus()
        if(/^file:\/\/\//.test(uri)){video.source=uri;video.play();fade.restart()}
    }
    Component.onDestruction:video.stop()
    onVisibleChanged:if(!visible)video.pause()
    MediaPlayer {
        id:video
        videoOutput:frames
        audioOutput:AudioOutput {volume:.74}
    }
    Rectangle {anchors.fill:parent;color:"#070a10"}
    VideoOutput {id:frames;anchors.fill:parent;fillMode:VideoOutput.PreserveAspectFit}
    MouseArea {anchors.fill:parent;onClicked:viewer.navigate(0);hoverEnabled:true;onPositionChanged:fade.restart()}
    Timer {id:fade;interval:2500}
    Rectangle {
        anchors {bottom:parent.bottom;left:parent.left;right:parent.right}
        height:Math.min(parent.height,182*viewer.factor)
        opacity:!viewer.playing || fade.running?1:0
        Behavior on opacity {NumberAnimation{duration:GameMotion.duration(240)}}
        gradient:Gradient {
            GradientStop {position:0;color:"#00080c16"}
            GradientStop {position:.62;color:"#e4080c16"}
            GradientStop {position:1;color:"#fc080c16"}
        }
        Text {
            anchors.left:bar.left
            anchors.bottom:bar.top
            anchors.bottomMargin:14*viewer.factor
            width:Math.max(0,bar.width-clock.implicitWidth-16)
            text:video.error===MediaPlayer.NoError?viewer.title:I18n.tr("Couldn’t play the clip.")
            textFormat:Text.PlainText
            color:"white"
            font.family:"SF Pro Display"
            font.pixelSize:Math.round(22*viewer.factor)
            elide:Text.ElideRight
        }
        Text {
            id:clock
            function stamp(value) {
                const t=Math.floor(value/1000)
                return Math.floor(t/60)+":"+String(t%60).padStart(2,"0")
            }
            anchors {right:bar.right;bottom:bar.top;bottomMargin:14*viewer.factor}
            text:stamp(video.position)+"  /  "+stamp(video.duration)
            font.family:"SF Pro Text"
            font.pixelSize:Math.round(18*viewer.factor)
            color:"#ebeff7"
        }
        Rectangle {
            id:bar
            width:parent.width*.89
            height:Math.max(3,Math.round(4*viewer.factor))
            anchors.centerIn:parent
            color:"#60ffffff"
            radius:height/2
            Rectangle {height:parent.height;radius:height/2;color:"white";width:parent.width*video.position/Math.max(1,video.duration)}
            MouseArea {anchors.fill:parent;anchors.margins:-9;onClicked:mouse=>video.position=video.duration*mouse.x/width}
        }
        Row {
            spacing:26*viewer.factor
            anchors {right:bar.right;top:bar.bottom;topMargin:24*viewer.factor}
            ControllerPrompt {action:1;caption:I18n.tr("Back");foreground:"white";factor:viewer.factor;actionable:true;onActivated:viewer.closed()}
            ControllerPrompt {action:0;caption:I18n.tr(viewer.playing?"Pause":"Play");foreground:"white";factor:viewer.factor;actionable:true;onActivated:viewer.navigate(0)}
        }
    }
}
