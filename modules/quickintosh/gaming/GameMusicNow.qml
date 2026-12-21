pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
import qs.components

FocusScope {
    id:now
    required property var flow
    readonly property var audio:flow.audio
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property bool lyrics:flow.mode==="lyrics"
    readonly property bool contrast:prefs.reduceTransparency || prefs.increaseContrast
    readonly property bool internal:audio.own || !!audio.state?.pending
    readonly property var track:internal?audio.current:null
    readonly property string title:track?.title || MprisState.trackTitle || I18n.tr("Music")
    readonly property string artist:track?.artist || MprisState.trackArtist || ""
    readonly property string album:track?.album || MprisState.trackAlbum || ""
    readonly property string art:track?.art || MprisState.nativeArtUrl || ""
    readonly property real duration:MprisState.length || audio.state?.duration || 0
    readonly property real ratio:Math.min(width/1600,height/900)
    readonly property real unit:Math.min(2.6,Math.max(.69,ratio)*Math.min(1.38,prefs.textScale))
    readonly property var sink:Pipewire.defaultAudioSink
    readonly property var upcoming:{
        const list=flow.queue.items || []
        const next=list.findIndex(t=>t.id===flow.queue.current)+1
        return list[next] || null
    }
    readonly property bool emptyLyrics:lyrics && !lines.length
    readonly property bool loadingLyrics:waiting || watchLyrics && LyricsState.status==="loading"
    property int magnification:0
    property int missingChoice:0
    PwObjectTracker {objects:now.visible && now.sink?[now.sink]:[]}
    readonly property int side:Math.round(width*.0575)
    readonly property bool compact:width<930*unit || height<570*unit
    readonly property string lyricKey:lyrics?[track?.id || "",title,artist,album].join("|"):""
    readonly property var lines:local.length?local:watchLyrics?LyricsState.lines:[]
    readonly property bool timed:local.length?localSynced:watchLyrics && LyricsState.synced
    readonly property int currentLine:{
        if(!timed || !lines.length)return -1
        let n=-1
        for(let i=0;i<lines.length && lines[i].t<=MprisState.position+.1;i++)n=i
        return n
    }
    property int choice:2
    property bool seeking:false
    property bool browsing:false
    property bool held:false
    property bool watchLyrics:false
    property bool localSynced:false
    property var local:[]
    property string fetchedKey:""
    property bool attempted:false
    property bool waiting:false
    readonly property var commands:[
        {icon:"shuffle",label:I18n.tr("Shuffle"),enabled:MprisState.shuffleSupported,marked:MprisState.shuffle},
        {icon:"skip-back",label:I18n.tr("Previous track"),enabled:MprisState.canGoPrevious},
        {icon:MprisState.isPlaying?"pause":"play",label:I18n.tr(MprisState.isPlaying?"Pause":"Play"),enabled:MprisState.canTogglePlaying || !!audio.error},
        {icon:"skip-forward",label:I18n.tr("Next track"),enabled:MprisState.canGoNext},
        {icon:"repeat",label:I18n.tr("Repeat"),enabled:MprisState.loopSupported,marked:MprisState.loopActive}]
    focus:true
    function watch(on) {
        if(watchLyrics===on)return
        watchLyrics=on
        LyricsState.watch(on)
    }
    function lookup() {
        watch(false)
        local=[]
        attempted=false
        browsing=false
        waiting=false
        if(!lyrics)return
        if(track?.provider==="local") {
            if(audio.busy){waiting=true;return}
            fetchedKey=lyricKey
            waiting=true
            audio.ask("lyrics",{id:track.id})
        } else if(LyricsState.lines.length)watch(true)
    }
    function sync() {
        if(held===visible)return
        held=visible
        MprisState.watchPosition(held)
    }
    function seek(seconds) {
        if(MprisState.canSeek)MprisState.seek(Math.min(duration,Math.max(0,seconds)))
    }
    function command(i) {
        if(!commands[i]?.enabled)return
        choice=i
        if(i===0)MprisState.toggleShuffle()
        else if(i===1)MprisState.previous()
        else if(i===2) {
            if(audio.error && track)audio.send({op:"jump",handle:track.handle})
            else MprisState.togglePlaying()
        }
        else if(i===3)MprisState.next()
        else if(i===4)MprisState.cycleLoop()
        else flow.open("effects")
    }
    function step(delta) {
        if(lyrics) {
            browsing=true
            words.currentIndex=Math.max(0,Math.min(words.count-1,words.currentIndex+delta))
            words.positionViewAtIndex(words.currentIndex,ListView.Center)
            resumeSync.restart()
        } else if(seeking)seek(MprisState.position+delta*10)
        else {
            for(let count=1;count<=commands.length;count++){
                let i=(choice+delta*count+commands.length)%commands.length
                if(commands[i].enabled){choice=i;break}
            }
        }
    }
    function like() {
        if(internal && track && !audio.busy)audio.ask("like",{id:track.id})
    }
    function follow() {
        browsing=false
        resumeSync.stop()
        if(currentLine>=0)words.currentIndex=currentLine
    }
    function findLyrics() {
        if(waiting || watchLyrics)return
        attempted=true
        watch(true)
        if(LyricsState.status==="none")LyricsState.fetch()
    }
    function navigate(b) {
        if(b===1){flow.back();return}
        if(b===2) {
            if(lyrics)flow.switchTab("now")
            else flow.open("lyrics")
        } else if(b===3)flow.open("queue")
        else if(b===6)flow.open("effects")
        else if(b===9 || b===10)flow.cycleTab(b===10)
        else if(b===4) {
            if(lyrics)follow()
            else like()
        } else if(b===7 && lyrics)magnification=(magnification+1)%3
        else if(b===8)flow.open("tone")
        else if((b===13 || b===14) && emptyLyrics)missingChoice=b===13?0:1
        else if(b===13 || b===14)step(b===13?-1:1)
        else if(b===11 || b===12) {
            if(lyrics)step(b===11?-1:1)
            else seeking=b===11 && MprisState.canSeek
        } else if(b===0){
            if(!lyrics){
                if(seeking)seeking=false
                else command(choice)
            } else if(!lines.length){
                if(missingChoice || watchLyrics || waiting)flow.switchTab("now")
                else findLyrics()
            } else if(timed && browsing && lines[words.currentIndex]) {
                seek(lines[words.currentIndex].t)
                browsing=false
            } else command(2)
        }
    }
    onVisibleChanged:sync()
    onLyricKeyChanged:Qt.callLater(lookup)
    onCurrentLineChanged:if(!browsing && currentLine>=0)words.currentIndex=currentLine
    Component.onCompleted:{sync();forceActiveFocus()}
    Component.onDestruction:{if(held)MprisState.watchPosition(false);watch(false)}
    Connections {
        target:now.audio
        function onResult(op,data) {
            if(op!=="lyrics"){if(now.waiting && now.lyrics)Qt.callLater(now.lookup);return}
            now.waiting=false
            if(now.fetchedKey!==now.lyricKey){Qt.callLater(now.lookup);return}
            if(data.lyrics?.syncedLyrics) {
                now.localSynced=true
                now.local=LyricsState.parseLrc(data.lyrics.syncedLyrics)
            } else if(data.lyrics?.plainLyrics) {
                now.localSynced=false
                now.local=data.lyrics.plainLyrics.split("\n").filter(Boolean).map(t=>({text:t}))
            }
        }
        function onErrorChanged(){if(now.audio.error)now.waiting=false}
    }
    Timer {
        id:resumeSync;interval:4000
        onTriggered:{now.browsing=false;if(now.currentLine>=0)words.currentIndex=now.currentLine}
    }
    Keys.onPressed:event=>{
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,Qt.Key_O,Qt.Key_I,
               Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Space || event.key===Qt.Key_Enter)b=0
        if(event.key===Qt.Key_X)b=2
        if(event.key===Qt.Key_Y)b=3
        if(b>=0 && (!event.isAutoRepeat || b>=11))navigate(b)
        event.accepted=true
    }
    component Label:Text {
        property int px:19
        font.family:px>=24?"SF Pro Display":"SF Pro Text"
        color:"white";font.pixelSize:Math.round(px*now.unit)
        font.weight:Font.Medium;elide:Text.ElideRight;textFormat:Text.PlainText
    }
    GameAtmosphere {
        id:scene
        picture:now.contrast || now.emptyLyrics?"":now.art
        base:now.contrast?"#08090d":now.lyrics?"#0e2230":"#281934"
        amount:now.lyrics?.57:.84
    }
    Item {
        id:top
        x:now.side
        y:Math.max(12,42*now.ratio)
        width:parent.width-2*x
        height:56*now.unit
        Row {
            anchors.verticalCenter:parent.verticalCenter
            spacing:12*now.unit
            Accessible.role:Accessible.Button
            Accessible.name:I18n.tr("Back")
            Accessible.onPressAction:now.flow.back()
            TapHandler {onTapped:now.flow.back()}
            GameSymbol {iconName:"chevron-down";rotation:90;size:Math.round(25*now.unit);anchors.verticalCenter:parent.verticalCenter}
            Label {visible:!now.compact;px:24;text:I18n.tr("Music");font.weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
        }
        GameMusicTabs {
            id:tabs
            visible:!now.emptyLyrics
            anchors.centerIn:parent
            hub:now.flow
            factor:now.unit
            hints:!now.compact
        }
        Row {
            id:output
            anchors.verticalCenter:parent.verticalCenter
            anchors.right:parent.right
            visible:!now.compact
            spacing:11*now.unit
            GameSymbol {iconName:"headphones";size:Math.round(22*now.unit);anchors.verticalCenter:parent.verticalCenter}
            Label {
                px:18
                text:now.sink?.description || MprisState.identity
                anchors.verticalCenter:parent.verticalCenter
                width:Math.min(implicitWidth,Math.max(0,(top.width-tabs.width)/2-198*now.unit))
            }
            GameSymbol {iconName:"volume-2";size:Math.round(22*now.unit);anchors.verticalCenter:parent.verticalCenter}
            Label {
                px:18
                anchors.verticalCenter:parent.verticalCenter
                text:now.internal?(now.audio.prefs.volume ?? 0)+"%":now.sink?.audio?
                     Math.round(now.sink.audio.muted?0:now.sink.audio.volume*100)+"%":""
            }
            Accessible.role:Accessible.Button
            Accessible.name:I18n.tr("Playback")
            Accessible.onPressAction:now.flow.open("effects")
            TapHandler {onTapped:now.flow.open("effects")}
        }
    }
    Item {
        id:stage
        readonly property real span:Math.min(1600*now.ratio,parent.width)
        readonly property real offset:(width-span)/2
        y:top.y+top.height+14*now.ratio
        width:parent.width
        height:Math.max(0,footer.y-y-28*now.ratio)
        readonly property real square:Math.min((now.lyrics?332:486)*now.ratio,height*.89)
        readonly property bool wide:!now.compact || now.width>800*now.unit && height>434*now.unit
        GameCover {
            id:art
            visible:stage.wide && !now.emptyLyrics
            width:now.lyrics?Math.min(stage.square,stage.height*.54):stage.square
            radius:width*.062
            x:stage.offset+(now.lyrics?196:130)*now.ratio
            y:now.lyrics?Math.max(0,(stage.height-width-252*now.unit)/2):Math.round((parent.height-height)*.5-9*now.ratio)
            picture:now.art
        }
        Item {
            id:transport
            visible:!now.emptyLyrics && (!now.lyrics || stage.wide)
            x:!stage.wide?now.side:stage.offset+(now.lyrics?153:709)*now.ratio
            width:!stage.wide?parent.width-2*x:(now.lyrics?418:710)*now.ratio
            y:now.lyrics?art.y+art.height+24*now.ratio:Math.max(0,(parent.height-height)*.5)
            height:details.height
            Column {
                id:details
                width:parent.width
                spacing:0
                Row {
                    visible:!now.lyrics && stage.height>410*now.unit
                    spacing:10*now.unit
                    GameSymbol {iconName:"list";size:Math.round(21*now.unit);anchors.verticalCenter:parent.verticalCenter}
                    Label {
                        color:"#dadce6";px:19
                        width:Math.max(0,transport.width-45*now.unit)
                        text:now.flow.activeList?.title || (now.internal?I18n.tr("Now Playing"):MprisState.identity)
                    }
                }
                Item {width:1;height:26*now.ratio;visible:!now.lyrics && stage.height>410*now.unit}
                Item {
                    width:parent.width
                    height:songTitle.implicitHeight
                    Label {
                        id:songTitle
                        width:parent.width-(likeButton.visible?likeButton.width+10*now.unit:0)
                        text:now.title
                        px:now.lyrics?32:now.compact?44:70
                        font.weight:Font.DemiBold
                        font.letterSpacing:now.lyrics?-.4*now.unit:-1.8*now.unit
                        horizontalAlignment:now.lyrics?Text.AlignHCenter:Text.AlignLeft
                    }
                    Button {
                        id:likeButton
                        anchors.right:parent.right
                        anchors.verticalCenter:parent.verticalCenter
                        width:50*now.unit
                        height:width
                        padding:0
                        visible:!!now.track && !now.lyrics
                        enabled:!now.audio.busy
                        hoverEnabled:true
                        text:I18n.tr(now.track?.liked?"Remove like":"Like song")
                        onClicked:now.like()
                        background:Rectangle {radius:width/2;color:likeButton.hovered?"#22ffffff":"transparent"}
                        contentItem:Item {
                            GameSymbol {
                                anchors.centerIn:parent
                                iconName:"heart"
                                foreground:now.track?.liked?"#ff839e":"white"
                                size:Math.round(32*now.unit)
                            }
                        }
                    }
                }
                Label {
                    visible:!!text
                    width:parent.width
                    topPadding:7*now.ratio
                    px:now.lyrics?22:25
                    color:"#e3e1e9"
                    horizontalAlignment:now.lyrics?Text.AlignHCenter:Text.AlignLeft
                    text:now.audio.error?now.audio.reason(now.audio.error):now.audio.state?.pending?I18n.tr("Loading…"):
                        now.lyrics?now.artist:[now.artist,now.album].filter(Boolean).join("   ·   ")
                }
                Item {width:1;height:(now.lyrics?14:now.compact?22:38)*now.ratio}
                Slider {
                    id:slider
                    width:parent.width
                    height:Math.round(24*now.unit)
                    from:0
                    to:Math.max(1,now.duration)
                    focusPolicy:Qt.NoFocus
                    enabled:MprisState.canSeek
                    value:MprisState.position
                    padding:0
                    hoverEnabled:true
                    onMoved:now.seek(value)
                    Accessible.name:I18n.tr("Playback position")
                    background:Rectangle {
                        width:slider.availableWidth
                        height:Math.max(3,(now.seeking?9:5)*now.unit)
                        x:slider.leftPadding
                        y:(slider.height-height)*.5
                        radius:height/2
                        color:"#48ffffff"
                        Rectangle {width:slider.visualPosition*parent.width;height:parent.height;radius:parent.radius;color:"white"}
                    }
                    handle:Rectangle {
                        x:slider.leftPadding+slider.visualPosition*(slider.availableWidth-width)
                        y:(slider.height-height)/2
                        height:Math.round(19*now.unit)
                        width:height
                        radius:height/2
                        color:"white"
                        visible:slider.enabled && (now.seeking || slider.hovered || slider.pressed)
                    }
                }
                Item {
                    width:parent.width
                    height:time.implicitHeight
                    Label {id:time;text:now.audio.stamp(MprisState.position);px:17}
                    Label {text:now.audio.stamp(now.duration);px:17;anchors.right:parent.right}
                }
                Item {width:1;height:(now.lyrics?9:16)*now.ratio}
                Row {
                    id:keys
                    anchors.horizontalCenter:parent.horizontalCenter
                    spacing:Math.round((now.lyrics?7:17)*now.ratio)
                    Repeater {
                        model:now.commands.slice(0,5)
                        Button {
                            id:key
                            required property var modelData
                            required property int index
                            readonly property bool marked:!now.lyrics && now.choice===index && !now.seeking
                            text:modelData.label
                            Accessible.name:text
                            enabled:!!modelData.enabled
                            hoverEnabled:true
                            padding:0
                            width:Math.min((now.lyrics?55:72)*now.unit,(transport.width-keys.spacing*4)/5)
                            height:width
                            opacity:enabled?1:.36
                            scale:down?.92:marked && !now.prefs.reduceMotion?1.045:1
                            Behavior on scale {NumberAnimation {duration:GameMotion.duration(180);easing.type:Easing.OutCubic}}
                            onClicked:now.command(index)
                            background:Rectangle {
                                radius:width/2
                                color:key.marked?"#f6f7fc":key.hovered || key.index===2?"#35ffffff":"transparent"
                                Behavior on color {ColorAnimation {duration:GameMotion.duration(150)}}
                            }
                            contentItem:Item {
                                GameSymbol {
                                    anchors.centerIn:parent
                                    size:Math.round(key.height*(key.index===2?.48:.39))
                                    foreground:key.marked?"#0a101c":"white"
                                    iconName:key.modelData.icon
                                }
                                Rectangle {
                                    visible:!!key.modelData.marked
                                    anchors.horizontalCenter:parent.horizontalCenter
                                    y:parent.height*.81
                                    width:6*now.unit
                                    height:width
                                    radius:height/2
                                    color:key.marked?"#141822":"white"
                                }
                            }
                        }
                    }
                }
                Item {width:1;height:36*now.ratio;visible:next.visible}
                Item {
                    id:next
                    visible:!now.lyrics && !!now.upcoming && stage.height>452*now.unit
                    width:parent.width
                    height:54*now.ratio
                    Accessible.role:Accessible.Button
                    Accessible.name:I18n.tr("Playing Next")
                    Accessible.onPressAction:now.flow.open("queue")
                    TapHandler {onTapped:now.flow.open("queue")}
                    GameCover {width:parent.height;picture:now.upcoming?.art || "";radius:width*.17}
                    Column {
                        x:parent.height+14*now.unit
                        width:parent.width-x
                        anchors.verticalCenter:parent.verticalCenter
                        spacing:3*now.unit
                        Label {px:16;color:"#d7d7e4";text:I18n.tr("Playing Next")}
                        Label {px:19;width:parent.width;text:[now.upcoming?.title,now.upcoming?.artist].filter(Boolean).join("  ·  ")}
                    }
                }
            }
        }
        Column {
            visible:now.emptyLyrics
            anchors.centerIn:parent
            width:parent.width*.8
            spacing:18*now.ratio
            GameSymbol {anchors.horizontalCenter:parent.horizontalCenter;iconName:"music";size:Math.round(55*now.unit)}
            Label {
                width:parent.width
                px:now.compact?33:44
                font.weight:Font.DemiBold
                horizontalAlignment:Text.AlignHCenter
                text:I18n.tr(now.loadingLyrics?"Finding lyrics…":"No lyrics available")
            }
            Label {
                visible:!now.loadingLyrics
                width:parent.width
                px:21
                wrapMode:Text.Wrap
                horizontalAlignment:Text.AlignHCenter
                color:"#d6def1"
                text:now.audio.error?now.audio.reason(now.audio.error):now.watchLyrics?now.title:
                    I18n.tr("Find lyrics online using the title, artist, album and duration.")
            }
            Item {height:12*now.ratio;width:1}
            Row {
                anchors.horizontalCenter:parent.horizontalCenter
                spacing:17*now.unit
                GamePlayButton {
                    visible:!now.watchLyrics && !now.waiting
                    text:I18n.tr("Find lyrics")
                    detailsOnly:true
                    marked:!now.missingChoice
                    scene:scene;factor:now.unit;solid:true;onClicked:now.findLyrics()
                }
                GamePlayButton {
                    text:I18n.tr("Back to player")
                    detailsOnly:true
                    marked:!!now.missingChoice || now.watchLyrics
                    scene:scene;factor:now.unit;solid:true;onClicked:now.flow.switchTab("now")
                }
            }
        }
        ListView {
            id:words
            visible:now.lyrics && !!now.lines.length
            x:stage.wide?stage.offset+667*now.ratio:now.side
            width:parent.width-x-now.side
            y:19*now.ratio
            height:parent.height-2*y
            model:now.lines
            clip:true
            spacing:Math.round(25*now.ratio)
            preferredHighlightBegin:height*.42
            preferredHighlightEnd:height*.53
            highlightRangeMode:ListView.StrictlyEnforceRange
            boundsBehavior:Flickable.StopAtBounds
            highlightMoveDuration:GameMotion.duration(455)
            highlightMoveVelocity:-1
            onMovementStarted:{now.browsing=true;resumeSync.stop()}
            onMovementEnded:resumeSync.restart()
            delegate:Label {
                id:line
                required property var modelData
                required property int index
                width:words.width-10
                px:(now.compact?30:40)+now.magnification*5
                font.weight:Font.DemiBold
                font.letterSpacing:-.8*now.unit
                wrapMode:Text.Wrap
                readonly property bool karaoke:now.timed && index===now.currentLine && !!modelData.words?.length
                textFormat:karaoke?Text.RichText:Text.PlainText
                text:karaoke?LyricsState.wordMarkup(modelData,MprisState.position):modelData.text
                opacity:!now.timed?1:Math.max(.12,1-.22*Math.abs(index-(now.browsing?words.currentIndex:now.currentLine)))
                Behavior on opacity {NumberAnimation{duration:GameMotion.duration(300)}}
                TapHandler {enabled:now.timed;onTapped:now.seek(line.modelData.t)}
            }
        }
    }
    component Command:ControllerPrompt {
        factor:now.unit*1.12
        foreground:"white"
        actionable:true
        onActivated:now.navigate(action)
    }
    RowLayout {
        id:footer
        x:now.side
        width:parent.width-2*x
        anchors.bottom:parent.bottom
        anchors.bottomMargin:now.height*.052
        spacing:Math.round(33*now.ratio)
        Command {visible:!now.compact && !now.emptyLyrics && (now.lyrics || !!now.track);action:4;caption:I18n.tr(now.lyrics?"Follow lyrics":now.track?.liked?"Remove like":"Like song")}
        Command {visible:now.lyrics && !now.emptyLyrics;action:7;caption:I18n.tr("Lyrics text size")}
        Command {visible:!now.lyrics;action:2;caption:I18n.tr("Lyrics")}
        Command {visible:!now.lyrics && !now.compact;action:3;caption:I18n.tr("Playing Next")}
        Command {visible:!now.compact && !now.emptyLyrics;action:6;caption:I18n.tr("Playback")}
        Item {Layout.fillWidth:true}
        Command {action:1;caption:I18n.tr("Back")}
        Command {
            visible:now.width>630*now.unit
            action:0
            prominent:true
            caption:now.lyrics?now.emptyLyrics?I18n.tr(!now.missingChoice && !now.watchLyrics && !now.waiting?"Find lyrics":"Back to player"):
                now.timed && now.browsing?I18n.tr("Play from here"):now.commands[2].label:
                now.seeking?I18n.tr("Done"):now.commands[now.choice].label
        }
    }
}
