pragma ComponentBehavior: Bound
import QtQuick
import qs.services
import qs.components

// One controller stack for the store, queue and game overlay.
FocusScope {
    id:manager
    required property var flow
    readonly property var market:flow.market
    readonly property var host:market.host
    readonly property var page:flow.sheet
    readonly property string mode:flow.mode
    readonly property var prefs:market.prefs
    readonly property bool queue:mode==="downloads" || mode==="history"
    readonly property bool playing:!host.browser && market.playing
    readonly property bool overlay:playing && queue
    readonly property bool storage:mode==="disk"
    readonly property bool network:mode==="preferences" || mode==="schedule"
    readonly property bool history:mode==="history"
    readonly property bool account:mode==="accounts"
    readonly property bool managingSource:mode==="manage"
    readonly property bool idleQueue:mode==="downloads" && !market.playing && !market.jobs.length
    readonly property bool solid:SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
    readonly property real grid:Math.min(width/1600,height/900)
    readonly property real unit:Math.max(.68,grid)*Math.min(1.4,SettingsPreferences.accessibility.textScale)
    readonly property real side:width*.0575
    readonly property bool small:width<1150*unit || height<690*unit
    readonly property var tabs:[I18n.tr("Queue"),I18n.tr("Sources"),I18n.tr("Accounts"),I18n.tr("Storage"),I18n.tr("Network")]
    readonly property var sections:["downloads","sources","accounts","disk","preferences"]
    readonly property int tab:history?0:managingSource?1:network?4:Math.max(0,sections.indexOf(mode))
    readonly property var selected:page.selected || null
    readonly property var job:selected?.job
    readonly property var source:managingSource?flow.source:selected?.source
    readonly property var active:market.working.find(j=>j.stage==="active") || null
    readonly property string selectedId:selected?.id || ""
    readonly property var sample:account?market.products.filter(item=>item.origins.some(o=>o.kind==="store" && o.provider!=="public" &&
        (!selectedId.startsWith("store:") || o.label===selected?.label))).slice(0,3):flow.artForSource(source)
    readonly property var game:job?flow.illustration(job):sample[0] || flow.product || host.entry || host.browser?.release || null
    readonly property string image:GameImages.landscape(overlay?host.entry:game,!idleQueue && !managingSource) || GameImages.landscape(flow.product || host.entry,true)
    readonly property bool canMove:!history && !!job && market.pending.length>1 && market.pending.some(j=>j.id===job.id)
    readonly property bool pausable:!!job && (job.stage==="active" || job.stage==="waiting")
    readonly property bool resumable:!!job && ["paused","interrupted","failed"].includes(job.stage)
    readonly property bool empty:history?!market.finished.length:!market.jobs.length
    readonly property string title:moving?I18n.tr("Reorder queue"):page.title
    readonly property string caption:market.error?market.reason(market.error):flow.busy?I18n.tr("Loading…"):
        queue && empty?I18n.tr(history?"Transfer history is empty.":"Your download queue is empty."):
        storage?prefs.folder || "":mode==="schedule"?I18n.tr("Outside the scheduled hours, downloads pause and resume automatically at the next start time."):
        network?page.description:source?source.domain+"    ·    "+I18n.tr("Source updated %1").arg(GamePresentation.time(new Date(source.checked*1000),"dd MMM, ")):
        account && selectedId.startsWith("store:")?selected.detail:!queue?page.description:""
    readonly property string rightHeading:history?job?.name || I18n.tr("History"):
        storage?I18n.tr("Download folder"):mode==="schedule"?I18n.tr("Every day"):
        network?I18n.tr("Download settings"):managingSource?I18n.tr("Games from this source"):source?source.title:
        account && selectedId.startsWith("store:")?selected.label:account?I18n.tr("Store libraries"):I18n.tr("Add source")
    readonly property string rate:market.speed>0?market.format(market.speed)+"/s":"—"
    readonly property string eta:market.estimate(job?.stage==="active"?job:active) || "—"
    readonly property string rule:market.restricted?I18n.tr("Scheduled for %1").arg(market.timeOfDay(prefs.start)):
        !prefs.during?I18n.tr("After the game"):prefs.gameRate?I18n.tr("Up to %1 while playing").arg(page.rate(prefs.gameRate)):I18n.tr("Download while playing")
    property string movingId:""
    readonly property bool moving:!!movingId
    property bool tracking:false
    readonly property var list:jobs
    Accessible.role:Accessible.Pane
    Accessible.name:title
    function jump(index) {
        if(flow.busy || moving || index<0 || index>=sections.length || sections[index]===mode)return
        const target=sections[index]
        const first=flow.stack.findIndex(p=>sections.includes(p.page))
        if(first>=0)flow.stack=flow.stack.slice(0,first)
        flow.jump(target)
    }
    function shift(delta) {
        if(!moving || market.pending.length<2)return
        market.enqueue({op:"move",id:movingId,delta:delta})
    }
    function endMove() {movingId=""}
    function pick(i) {
        if(moving){endMove();return}
        page.command(i,0)
    }
    function headerInput(b) {
        return !overlay && !moving && !flow.busy && header.navigate(b,page.index<=0 || !selected)
    }
    function navigate(button) {
        if(button===1){flow.back();return}
        if(flow.busy)return
        if(moving) {
            if([0,3].includes(button))endMove()
            else if(button===11 || button===12)shift(button===11?-1:1)
            else if(button===2 && ["waiting","paused","interrupted"].includes(job?.stage))market.enqueue({op:"first",id:movingId})
            return
        }
        if(button===9 || button===10){jump((tab+(button===9?-1:1)+sections.length)%sections.length);return}
        if(button===6){flow.open("queueOptions");return}
        if(button===4 && queue && !history){flow.open("history");return}
        if(button===3 && mode==="sources"){flow.choose("sourceUrl",0);return}
        if(button===3 && canMove){movingId=job.id;return}
        if(button===3 && queue){flow.open("newDownload");return}
        if(button===2){
            if(queue && (pausable || resumable))market.enqueue({op:pausable?"pause":"resume",id:job.id})
            else if(source){flow.selectedSource=source.id;flow.choose("update",0)}
            else if(account)flow.choose("refresh",0)
            else if(mode==="downloads")flow.open("preferences")
            else if(network)flow.open("schedule")
            return
        }
        if(button===0 && idleQueue){flow.choose("explore",0);return}
        if(button===0 && !selected){flow.back();return}
        page.navigate(button)
    }
    function mark(){
        if(!flow.managing || tracking)return
        flow.focusKey=page.rows[page.index]?.id || ""
    }
    function recover(){
        if(!flow.managing)return
        const key=moving?"job:"+movingId:flow.queuedId?"job:"+flow.queuedId:flow.focusKey
        if(flow.queuedId && market.jobs.some(j=>j.id===flow.queuedId))flow.queuedId=""
        if(moving && !market.pending.some(j=>j.id===movingId))endMove()
        flow.restoreKey(key)
        tracking=false
        mark()
    }
    Connections {
        target:manager.market
        function onJobsChanging() {manager.tracking=true}
        function onJobsUpdated() {manager.recover()}
    }
    Connections {
        target:manager.page
        function onIndexChanged(){manager.mark()}
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)b=0
        if(event.key===Qt.Key_F)b=2
        if(event.key===Qt.Key_S)b=3
        if(b>=0 && (!event.isAutoRepeat || b>=11))flow.navigate(b)
        event.accepted=true
    }
    Component.onCompleted:forceActiveFocus()
    GameSceneBackground {
        id:scene
        picture:manager.image
        motion:GameMotion.duration(1)>0
        end:1
        leftEdge:manager.overlay?.31:.92
        rightEdge:true
        mass:.98
        Rectangle {
            anchors.fill:parent
            color:manager.solid?"#0a0b15":manager.overlay?"#36080b16":"#a20a0e1c"
        }
    }
    component Label:Text {
        property int px:20
        font.family:px>=24?"SF Pro Display":"SF Pro Text"
        font.pixelSize:Math.round(px*manager.unit)
        color:"white"
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    GameHeader {
        id:header
        x:manager.side
        y:40*manager.grid
        width:parent.width-2*x
        height:implicitHeight
        scene:scene
        factor:manager.unit
        tabs:manager.overlay?[]:manager.tabs
        current:manager.tab
        community:manager.host.community
        playing:!!manager.host.browser?.playing
        runningEntry:manager.host.browser?.runningEntry || null
        runningTitle:manager.host.browser?.runningTitle || ""
        runningCount:manager.host.running.games.length
        downloading:manager.market.working.length
        seeking:false
        minimal:true
        solid:manager.solid
        ink:"white"
        onChange:index=>manager.jump(index)
        onCycle:next=>manager.navigate(next?10:9)
        onSocial:{manager.market.close();manager.host.community.open("home")}
        onDownloads:manager.jump(0)
        onResume:{manager.market.close();manager.host.running.manage()}
    }
    Item {
        id:body
        width:parent.width-2*manager.side
        x:manager.side
        y:Math.max((manager.overlay?144:160)*manager.grid,header.y+header.height+20*manager.grid)
        height:Math.max(0,footer.y-y-26*manager.grid)
        readonly property real listWidth:width*(manager.overlay?(manager.small?.59:.43):manager.queue && !manager.history?.594:manager.small?.52:.457)
        Label {
            id:heading
            x:manager.overlay?parent.width-body.listWidth:0
            text:manager.title
            width:Math.min(body.listWidth,parent.width-x)
            px:manager.small?36:46
            font.weight:Font.DemiBold
            font.letterSpacing:-1.4*manager.unit
        }
        Row {
            visible:!manager.small && !manager.overlay && !!manager.prefs.capacity
            anchors.right:parent.right
            anchors.verticalCenter:heading.verticalCenter
            spacing:12*manager.unit
            GameSymbol {iconName:"drive";size:Math.round(22*manager.unit)}
            Label {px:18;color:"#e2e6ef";text:manager.market.format(manager.prefs.free)+" "+I18n.tr("free")}
        }
        Column {
            visible:manager.idleQueue
            y:heading.height+Math.max(14,(body.height-height-heading.height)*.31)
            spacing:Math.round(15*manager.unit)
            width:body.width*(manager.small?.83:.56)
            GameSymbol {
                iconName:manager.market.error?"alert-triangle":"check-circle"
                size:Math.round(41*manager.unit)
                foreground:manager.market.error?"#ffcd8c":"#98eec4"
            }
            Label {
                text:manager.market.error?I18n.tr("Downloads"):I18n.tr("All caught up")
                width:parent.width
                px:manager.small?31:41
                font.weight:Font.DemiBold
            }
            Label {
                text:manager.market.error?manager.caption:I18n.tr("New downloads will appear here.")
                width:parent.width
                wrapMode:Text.Wrap
                maximumLineCount:2
                color:"#d9dfec"
            }
            Item {width:1;height:manager.small?0:14*manager.unit}
            GamePlayButton {
                scene:scene
                factor:manager.unit
                text:I18n.tr("Explore store")
                symbol:"plus"
                marked:!header.cursor
                onClicked:manager.flow.navigate(0)
            }
        }
        GameTransferList {
            id:jobs
            x:heading.x-8*manager.grid
            y:heading.height+(manager.small?30:57)*manager.grid
            visible:manager.queue && !manager.idleQueue
            width:body.listWidth+16*manager.grid
            height:Math.max(0,parent.height-y-(manager.overlay?65*manager.grid:0))
            panel:manager
        }
        GameSplitList {
            id:options
            visible:!manager.queue
            x:-8*manager.grid
            y:jobs.y
            width:body.listWidth+16*manager.grid
            height:Math.max(0,parent.height-y)
            model:visible?manager.page.rows:[]
            chosen:manager.page.index
            marked:!header.cursor
            preferences:true
            factor:manager.unit
            line:Math.max(54,Math.min(82,(height/Math.max(1,count))/factor-5))
            onPicked:i=>manager.pick(i)
        }
        Column {
            id:summary
            visible:!manager.overlay && !manager.idleQueue
            x:body.listWidth+(manager.small?42:85)*manager.grid
            y:jobs.y
            width:parent.width-x
            spacing:Math.min(body.height*.045,25*manager.unit)
            Row {
                visible:manager.mode==="downloads"
                width:parent.width
                Repeater {
                    model:[{label:I18n.tr("Download speed"),value:manager.rate},{label:I18n.tr("Time remaining"),value:manager.eta}]
                    Column {
                        required property var modelData
                        width:summary.width/2
                        spacing:7*manager.unit
                        Label {text:modelData.label;width:parent.width;px:17;color:"#d5dbe4"}
                        Label {text:modelData.value;width:parent.width;px:manager.small?26:37;font.weight:Font.DemiBold}
                    }
                }
            }
            GameTransferGraph {
                visible:manager.mode==="downloads"
                width:parent.width
                height:Math.max(10,Math.min(body.height*.32,210*manager.grid))
                factor:manager.unit
                samples:visible?manager.market.speeds:[]
            }
            GameArt {
                width:Math.min(parent.width,body.height*.72)
                height:width*9/16
                visible:manager.history && !!manager.job
                game:manager.game
            }
            Label {
                visible:manager.mode!=="downloads"
                width:parent.width
                text:manager.rightHeading
                font.weight:Font.DemiBold
                px:manager.small?27:33
            }
            Label {
                visible:!!text
                width:parent.width
                text:manager.caption
                color:manager.market.error?"#ffb390":"#dce1eb"
                wrapMode:Text.Wrap
                maximumLineCount:manager.small?3:4
                px:manager.small?17:20
            }
            Row {
                visible:manager.sample.length>0 && (manager.account || !!manager.source)
                spacing:18*manager.grid
                Repeater {
                    model:manager.sample
                    GameArt {
                        required property var modelData
                        width:(summary.width-36*manager.grid)/3
                        height:width*9/16
                        game:modelData
                        Label {
                            visible:!parent.labeled
                            width:parent.width*.9
                            anchors.centerIn:parent
                            text:parent.modelData.name
                            px:16
                        }
                    }
                }
            }
            Column {
                visible:manager.storage
                width:parent.width
                spacing:19*manager.grid
                Rectangle {
                    height:Math.round(29*manager.grid)
                    width:parent.width
                    radius:height*.27
                    color:"#38ffffff"
                    Rectangle {
                        width:parent.width*(manager.prefs.capacity?Math.max(0,1-manager.prefs.free/manager.prefs.capacity):0)
                        height:parent.height
                        radius:parent.radius
                        color:"#b8c9ea"
                    }
                }
                Repeater {
                    model:manager.storage?[
                        {name:I18n.tr("Used"),bytes:manager.prefs.capacity-manager.prefs.free},
                        {name:I18n.tr("free"),bytes:manager.prefs.free},
                        {name:I18n.tr("Total capacity"),bytes:manager.prefs.capacity}]:[]
                    Item {
                        required property var modelData
                        width:summary.width
                        height:Math.ceil(33*manager.unit)
                        Label {text:parent.modelData.name;width:parent.width*.52}
                        Label {text:manager.market.format(parent.modelData.bytes);anchors.right:parent.right}
                    }
                }
            }
            Row {
                visible:!!manager.source && !manager.managingSource
                spacing:12*manager.unit
                GameSymbol {iconName:manager.source?.enabled?"check-circle":"eye-off";size:Math.round(23*manager.unit)}
                Label {text:I18n.tr(manager.source?.enabled?"Show in store":"Off")}
                TapHandler {onTapped:manager.pick(manager.page.index)}
            }
        }
        Row {
            visible:(manager.mode==="downloads" && !manager.idleQueue) || manager.network
            x:manager.overlay?heading.x:summary.x
            width:manager.overlay?body.listWidth:summary.width
            y:manager.overlay?body.height-height:Math.max(summary.y+summary.height+19*manager.grid,body.height*.72)
            spacing:12*manager.grid
            GameSymbol {
                iconName:manager.prefs.during?"check-circle":"clock"
                size:Math.round(23*manager.unit)
                foreground:manager.prefs.during?"#8de8b6":"white"
            }
            Label {
                text:(manager.overlay && (manager.market.error || manager.empty))?manager.caption:manager.rule
                color:"#f1f3fa"
                width:Math.max(0,parent.width-40*manager.unit)
                px:manager.small?17:19
                wrapMode:Text.Wrap
                maximumLineCount:2
            }
            TapHandler {onTapped:manager.jump(4)}
        }
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:manager.unit*1.12
        actionable:true
        onActivated:manager.flow.navigate(action)
    }
    Item {
        id:footer
        x:manager.side
        y:parent.height-78*manager.grid
        width:parent.width-2*x
        Row {
            spacing:25*manager.unit
            Hint {
                action:2
                visible:manager.moving?["waiting","paused","interrupted"].includes(manager.job?.stage):
                    manager.pausable || manager.resumable || !!manager.source || manager.account || manager.mode==="downloads"
                caption:I18n.tr(manager.moving?"Move to front":manager.pausable?"Pause":manager.resumable?"Resume download":
                    manager.account || manager.source?"Refresh":"Download settings")
            }
            Hint {
                visible:manager.mode==="sources" || manager.queue && !manager.moving && !(manager.small && !manager.canMove)
                action:3
                caption:I18n.tr(manager.mode==="sources"?"Add source":manager.canMove?"Reorder":"New download")
            }
            Hint {visible:manager.mode==="downloads" && !manager.moving && !manager.small;action:4;caption:I18n.tr("History")}
            Hint {visible:manager.moving;action:11;caption:I18n.tr("Move")}
            Hint {visible:manager.moving;action:12;caption:""}
        }
        Row {
            anchors.right:parent.right
            spacing:25*manager.unit
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {action:0;caption:header.cursor?I18n.tr("Select"):I18n.tr(manager.idleQueue?"Explore store":manager.job && !manager.moving?"Transfer details":"Select");prominent:true}
        }
    }
}
