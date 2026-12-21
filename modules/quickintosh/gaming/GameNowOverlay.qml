pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell.Widgets
import qs.components
import qs.services

// Presentation only. The same GameMusic instance owns the Island queue,
// transport, active player and subscriptions on both pages.
Item {
    id: stage
    required property var session
    readonly property var panel:session.panel
    readonly property real u:panel.factor
    readonly property bool small:width<1080*u || height<570*u
    readonly property int pageSize:pages.perPage
    readonly property int pageIndex:pages.page
    readonly property bool showingQueue:expanded && session.playerAvailable
    readonly property bool canEdit:!!session.queue.editable
    readonly property var firstControl:!session.playerAvailable ? library :
        showingQueue ? rows.itemAt(0) || queueClose :
        playback.primary.enabled ? playback.primary : nextUp.enabled ? nextUp : album
    property bool expanded:false
    property string moving:""
    property string focusedId:""
    readonly property int position:focusedId ? session.tracks.findIndex(t=>t.id===focusedId) : -1
    readonly property var selected:position<0 || position<pages.start || position>=pages.start+pageSize ? null : session.tracks[position]
    readonly property bool canMove:!!selected && !!session.queue.reorderable && selected.reorderable!==false
    readonly property string warning:ShelfState.queueMoveError ? I18n.tr("Could not change the queue.") :
        session.tracks.length ? "" : session.queue.supported ? I18n.tr("This queue is empty.") :
        session.queue.status==="bridge_required" ? I18n.tr("Reopen Spotify to connect Playing Next.") :
        session.queue.status==="error" || (session.timeout && !session.queue.fetched) ? I18n.tr("Could not load the queue. Retrying…") :
        session.queue.status==="unavailable" ? I18n.tr("This player is no longer available.") :
        session.queue.fetched ? I18n.tr("This player does not expose Playing Next.") : I18n.tr("Loading Playing Next…")
    function focusItem(item) {
        if(!visible || !enabled || !item?.visible || !item.enabled)return
        if(Controllers.method==="controller" && !panel.blocked)panel.navigator.select(item)
        else if(Controllers.method!=="pointer")item.forceActiveFocus()
        if(item.entry)focusedId=item.entry.id
    }
    function openQueue() {
        if(!session.playerAvailable)return
        if(!session.tracks.length){panel.host.audio.open("discover");return}
        expanded=true
        session.queuedFocus=0
        focusRow()
    }
    function back() {
        if(moving){moving="";return true}
        if(!expanded)return false
        expanded=false
        focusedId=""
        Qt.callLater(()=>stage.focusItem(stage.firstControl))
        return true
    }
    function changePage(delta) {
        if(!showingQueue || pages.pages<2)return false
        pages.go(delta)
        return true
    }
    function focusRow() {
        if(!showingQueue || session.queuedFocus<0)return
        const n=Math.max(0,Math.min(session.tracks.length-1,session.queuedFocus))
        session.queuedFocus=-1
        pages.page=Math.floor(n/pages.perPage)
        const next=session.tracks[n]?.id || ""
        focusedId=next
        Qt.callLater(()=>{
            if(stage.showingQueue && stage.focusedId===next)
                stage.focusItem(rows.itemAt(n-pages.start) || queueClose)
        })
    }
    function shortcut(code) {
        if(!showingQueue) {
            if(code===3){panel.host.audio.open("find");return true}
            if(code===6){panel.host.audio.open("discover");return true}
            if(code===2 && session.playerAvailable){openQueue();return true}
            return false
        }
        if(code===3 && canEdit && selected && !moving && !ShelfState.queueReordering) {
            session.operate(selected,"remove")
            return true
        }
        if(code===2 && canMove) {moving=moving?"":focusedId;return true}
        if(moving && [9,10,13,14].includes(code))return true
        if(moving && (code===11 || code===12 || code===0)) {
            if(code===0)moving=""
            else if(selected?.id===moving)session.move(selected,code===11?-1:1)
            return true
        }
        return false
    }
    Connections {
        target:stage.session
        function onPlayerChanged() {stage.expanded=false;stage.moving="";stage.focusedId=""}
        function onTracksChanged() {
            if(!stage.showingQueue)return
            if(!stage.session.tracks.length) {stage.moving="";stage.back();return}
            if(stage.moving && !stage.session.tracks.some(t=>t.id===stage.moving))stage.moving=""
            if(stage.session.queuedFocus>=0 || !stage.focusedId)return
            // A remote skip can reorder the entire queue without changing
            // the number of delegates. Follow the song, never its old slot.
            const index=stage.session.tracks.findIndex(t=>t.id===stage.focusedId)
            stage.session.queuedFocus=Math.max(0,index)
            Qt.callLater(stage.focusRow)
        }
    }
    component Cover:ClippingRectangle {
        id:art
        required property string url
        radius:Math.min(width*.17,16*stage.u)
        color:"#21ffffff"
        GameSymbol {
            anchors.centerIn:parent
            iconName:"music";size:Math.round(art.width*.44)
            visible:photo.status!==Image.Ready
        }
        Image {
            id:photo
            anchors.fill:parent
            asynchronous:true
            source:art.url
            sourceSize:Qt.size(Math.max(1,Math.round(width*Screen.devicePixelRatio)),Math.max(1,Math.round(height*Screen.devicePixelRatio)))
            fillMode:Image.PreserveAspectCrop
            opacity:status===Image.Ready?1:0
            Behavior on opacity {NumberAnimation {duration:GameMotion.duration(230)}}
        }
    }
    component Copy:GamePanelText {
        panel:stage.panel
        points:18
        font.letterSpacing:points>=25?-.8*stage.u:0
    }
    component RowSong:RowLayout {
        id:line
        required property var entry
        property bool durationVisible:false
        spacing:13*stage.u
        Cover {
            url:line.entry?.art || ""
            Layout.preferredWidth:Math.round((line.durationVisible?59:51)*stage.u)
            Layout.preferredHeight:Layout.preferredWidth
        }
        ColumnLayout {
            Layout.fillWidth:true
            Layout.minimumWidth:0
            spacing:3*stage.u
            Copy {text:line.entry?.title || ""}
            Copy {visible:!!text;text:line.entry?.artist || "";quiet:true;points:15}
        }
        Copy {
            Layout.fillWidth:false
            visible:line.durationVisible && !!line.entry?.length
            text:stage.session.timestamp(line.entry?.length)
            quiet:true;points:15
        }
    }
    component Hint:ControllerPrompt {
        factor:stage.u*1.08
        foreground:"white"
        actionable:true
        onActivated:{
            if(action===0 && stage.selected && !stage.moving)stage.session.operate(stage.selected,"jump")
            else stage.panel.navigate(action)
        }
    }
    RowLayout {
        id:now
        visible:stage.session.playerAvailable && (!stage.showingQueue || !stage.small)
        x:stage.panel.side
        y:stage.height-(stage.showingQueue?.173:.226)*stage.height-height
        width:stage.showingQueue?Math.min(stage.width*.43,554*stage.u):stage.width-2*x
        spacing:(stage.showingQueue?24:30)*stage.u
        Button {
            id:album
            objectName:"quickgaming-track"
            Layout.preferredWidth:stage.showingQueue?132*stage.u:Math.min(208*stage.u,stage.width*.17)
            Layout.preferredHeight:Layout.preferredWidth
            padding:0
            hoverEnabled:true
            text:MprisState.players.length>1?I18n.tr("Switch player"):I18n.tr("Music library")
            Accessible.name:[text,stage.session.title,stage.session.subtitle].join(", ")
            ToolTip.visible:hovered || visualFocus
            ToolTip.text:text
            onClicked:if(MprisState.players.length>1)stage.session.cyclePlayer();else stage.panel.host.audio.open("discover")
            background:null
            contentItem:Cover {url:MprisState.expandedArtUrl || ""}
        }
        ColumnLayout {
            Layout.fillWidth:true
            Layout.minimumWidth:0
            Layout.maximumWidth:stage.showingQueue?342*stage.u:stage.small?stage.width*.54:stage.width*.373
            Layout.preferredWidth:Layout.maximumWidth
            spacing:6*stage.u
            RowLayout {
                Layout.fillWidth:true
                GameSymbol {iconName:"music";size:Math.round(18*stage.u)}
                Copy {text:I18n.tr("Now Playing");points:16}
                Copy {
                    visible:MprisState.players.length>1
                    Layout.maximumWidth:parent.width*.42
                    text:MprisState.identity;quiet:true;points:14
                }
            }
            Copy {
                text:stage.session.title
                points:stage.showingQueue?35:stage.small?33:45
            }
            Copy {text:stage.showingQueue?MprisState.trackArtist || "":stage.session.subtitle;points:18;quiet:true}
            GameTransport {
                id:playback
                visible:!stage.showingQueue
                session:stage.session
                wide:true
                Layout.fillWidth:true
                Layout.topMargin:10*stage.u
            }
            ColumnLayout {
                visible:stage.showingQueue && MprisState.length>0
                Layout.fillWidth:true
                Layout.topMargin:10*stage.u
                spacing:6*stage.u
                Rectangle {
                    Layout.fillWidth:true
                    implicitHeight:4*stage.u
                    radius:height/2
                    color:"#42ffffff"
                    Rectangle {
                        height:parent.height;radius:height/2;color:"white"
                        width:parent.width*Math.max(0,Math.min(1,MprisState.position/Math.max(1,MprisState.length)))
                    }
                }
                RowLayout {
                    Layout.fillWidth:true
                    Copy {text:stage.session.timestamp(MprisState.position);points:14;quiet:true}
                    Copy {Layout.fillWidth:false;text:stage.session.timestamp(MprisState.length);points:14;quiet:true}
                }
            }
        }
        Item {Layout.fillWidth:true;Layout.preferredWidth:stage.showingQueue?0:stage.width*.03;Layout.maximumWidth:stage.showingQueue?0:stage.width*.12}
        Button {
            id:nextUp
            objectName:"quickgaming-up-next"
            visible:!stage.showingQueue && !stage.small
            Layout.preferredWidth:stage.width*.258
            Layout.minimumWidth:stage.width*.22
            Layout.maximumWidth:stage.width*.265
            padding:10*stage.u
            hoverEnabled:true
            text:I18n.tr("Playing Next")
            onClicked:stage.openQueue()
            background:Rectangle {color:nextUp.hovered?"#18ffffff":"transparent";radius:16*stage.u}
            contentItem:ColumnLayout {
                spacing:15*stage.u
                RowLayout {
                    GameSymbol {iconName:"music";size:Math.round(20*stage.u)}
                    Copy {text:nextUp.text;Layout.fillWidth:false;points:19}
                    GalleryPngIcon {iconName:"back";size:Math.round(14*stage.u);foreground:stage.panel.secondary}
                }
                Repeater {
                    model:stage.showingQueue?0:Math.min(stage.session.tracks.length,2)
                    RowSong {
                        required property int index
                        Layout.fillWidth:true
                        entry:stage.session.tracks[index]
                    }
                }
                Copy {visible:!!text;text:stage.warning;quiet:true;points:16;wrapMode:Text.Wrap;maximumLineCount:3}
            }
        }
    }
    ColumnLayout {
        id:queueView
        visible:stage.showingQueue
        anchors.right:parent.right
        anchors.rightMargin:stage.panel.side
        y:stage.height*.159
        width:stage.small?stage.width-stage.panel.side*2:Math.min(stage.width*.405,466*stage.u)
        spacing:7*stage.u
        RowLayout {
            Layout.fillWidth:true
            Layout.bottomMargin:15*stage.u
            Layout.leftMargin:15*stage.u
            Copy {text:I18n.tr("Playback queue");points:33}
            GamePager {
                id:pages
                panel:stage.panel
                count:stage.session.tracks.length
                perPage:Math.max(1,Math.min(5,Math.floor((stage.height*.70-64*stage.u)/(82*stage.u))))
                onMoved:{stage.moving="";stage.session.queuedFocus=start;stage.focusRow()}
            }
            Copy {visible:pages.pages<=1 && pages.count>0;text:I18n.tr(pages.count===1?"%1 song":"%1 songs").arg(pages.count);points:16;Layout.fillWidth:false;quiet:true}
        }
        Copy {visible:!!text;text:stage.warning;quiet:true;points:16;wrapMode:Text.Wrap;maximumLineCount:3}
        Repeater {
            id:rows
            model:stage.showingQueue?Math.max(0,Math.min(pages.perPage,stage.session.tracks.length-pages.start)):0
            Button {
                id:line
                required property int index
                readonly property int number:pages.start+index
                readonly property var entry:stage.session.tracks[number]
                readonly property bool customFocus:true
                readonly property bool picked:activeFocus || hovered || (stage.panel.navigator.current===line && stage.panel.navigator.engaged)
                objectName:"quickgaming-queue-"+number
                Layout.fillWidth:true
                Layout.preferredHeight:81*stage.u
                horizontalPadding:15*stage.u
                verticalPadding:6*stage.u
                hoverEnabled:true
                text:entry?.title || ""
                Accessible.name:[text,entry?.artist].filter(Boolean).join(", ")
                onActiveFocusChanged:if(activeFocus)stage.focusedId=entry?.id || ""
                onClicked:if(stage.moving)stage.moving="";else if(entry)stage.session.operate(entry,"jump")
                background:Rectangle {
                    radius:16*stage.u
                    color:line.picked?"#21ffffff":"transparent"
                    border.width:line.picked?(stage.panel.contrast?3:2):0
                    border.color:stage.moving && stage.moving===line.entry?.id?"#ffe098":"#f1f5ff"
                }
                contentItem:RowSong {
                    entry:line.entry
                    durationVisible:true
                }
            }
        }
    }
    ColumnLayout {
        visible:!stage.session.playerAvailable
        x:stage.panel.side
        y:stage.height*.73-height
        width:stage.width-2*x
        spacing:15*stage.u
        Copy {text:I18n.tr("No music playing");points:36}
        GamePanelButton {
            id:library
            panel:stage.panel
            single:false
            text:I18n.tr("Music library")
            glyph:"notch/headphones"
            onClicked:stage.panel.host.audio.open("discover")
        }
    }
    Row {
        visible:stage.showingQueue
        x:stage.panel.side
        y:stage.height*.932-height/2
        spacing:26*stage.u
        Hint {visible:stage.canMove;action:2;caption:I18n.tr(stage.moving?"Done":"Move track")}
        Hint {visible:stage.canEdit && !!stage.selected && !stage.moving;action:3;caption:I18n.tr("Remove from queue")}
    }
    Row {
        visible:stage.showingQueue
        anchors.right:parent.right
        anchors.rightMargin:stage.panel.side
        y:stage.height*.932-height/2
        spacing:26*stage.u
        Hint {id:queueClose;action:1;caption:I18n.tr("Back")}
        Hint {visible:!!stage.selected;action:0;caption:I18n.tr(stage.moving?"Done":"Listen now");prominent:true}
    }
}
